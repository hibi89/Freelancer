"""Inventory license evidence actually present in a development bundle."""
import argparse
import hashlib
import json
from email.parser import BytesParser
from pathlib import Path
import stat

OUTPUT = 'license-inventory.json'
MAX_ENTRIES = 100000
MAX_METADATA = 1024 * 1024
MAX_NOTICE = 64 * 1024 * 1024


def _plain(path):
    info = path.lstat()
    if stat.S_ISLNK(info.st_mode) or getattr(info, 'st_file_attributes', 0) & 0x400:
        raise ValueError('LICENSE_LINK_DENIED')
    return info


def _files(root):
    pending = [root]
    count = 0
    while pending:
        for path in pending.pop().iterdir():
            info = _plain(path)
            count += 1
            if count > MAX_ENTRIES:
                raise ValueError('LICENSE_ENTRY_LIMIT')
            if stat.S_ISDIR(info.st_mode):
                pending.append(path)
            elif stat.S_ISREG(info.st_mode):
                yield path
            else:
                raise ValueError('LICENSE_FILE_INVALID')


def _notice(name):
    name = name.upper()
    return name.startswith(('LICENSE', 'LICENCE', 'NOTICE', 'COPYING', 'THIRD_PARTY', 'THIRD-PARTY', 'COPYRIGHT'))


def _bounded(path, limit):
    with path.open('rb') as f:
        data = f.read(limit + 1)
    if len(data) > limit:
        raise ValueError('LICENSE_FILE_LIMIT')
    return data


def _npm_package(path):
    parts = path.parts
    if path.name != 'package.json' or 'node_modules' not in parts:
        return False
    i = max(j for j, part in enumerate(parts) if part == 'node_modules')
    rest = parts[i + 1:]
    return len(rest) == 2 or (len(rest) == 3 and rest[0].startswith('@'))


def _label(value):
    if isinstance(value, dict):
        value = value.get('type')
    return value.strip()[:512] if isinstance(value, str) and value.strip() else None


def inventory(directory, *, installed_chrome=False):
    if installed_chrome:
        if __package__:
            from .native_inventory import reject_bundled_browser
        else:
            from native_inventory import reject_bundled_browser
        reject_bundled_browser(directory)
    root = Path(directory).absolute()
    if not stat.S_ISDIR(_plain(root).st_mode):
        raise ValueError('LICENSE_ROOT_INVALID')
    notices, packages, issues = [], [], []
    paths = sorted(_files(root))
    for path in paths:
        relative = path.relative_to(root)
        name = relative.as_posix()
        if name == OUTPUT:
            continue  # Do not count our generated inventory as an upstream notice.
        if _notice(path.name):
            try:
                raw = _bounded(path, MAX_NOTICE)
                if not raw.strip():
                    issues.append({'path': name, 'reason': 'NOTICE_EMPTY'})
                else:
                    notices.append({'path': name, 'sha256': hashlib.sha256(raw).hexdigest(), 'bytes': len(raw)})
            except ValueError:
                issues.append({'path': name, 'reason': 'NOTICE_TOO_LARGE'})
        if not (_npm_package(relative) or (path.name == 'METADATA' and path.parent.name.endswith('.dist-info'))):
            continue
        kind = 'npm' if path.name == 'package.json' else 'python'
        try:
            raw = _bounded(path, MAX_METADATA)
            if kind == 'npm':
                meta = json.loads(raw)
                if not isinstance(meta, dict):
                    raise ValueError
                fields = meta.get('name'), meta.get('version'), meta.get('license')
            else:
                meta = BytesParser().parsebytes(raw, headersonly=True)
                fields = meta.get('Name'), meta.get('Version'), meta.get('License-Expression') or meta.get('License')
            package, version, license_name = map(_label, fields)
            if not package or not version:
                raise ValueError
            packages.append({'kind': kind, 'path': name, 'name': package, 'version': version, 'declared_license': license_name})
        except (ValueError, UnicodeError):
            issues.append({'path': name, 'reason': 'PACKAGE_METADATA_INVALID'})
    for package in packages:
        parent = Path(package['path']).parent.as_posix() + '/'
        package['notice_paths'] = [n['path'] for n in notices if n['path'].startswith(parent) and
                                   (len(Path(n['path'][len(parent):]).parts) == 1 or
                                    (package['kind'] == 'python' and n['path'][len(parent):].startswith('licenses/')))]
        identity = {key: package[key] for key in ('kind', 'path', 'name', 'version', 'declared_license')}
        if not package['declared_license']:
            issues.append({**identity, 'reason': 'DECLARATION_MISSING'})
        if not package['notice_paths']:
            issues.append({**identity, 'reason': 'PACKAGE_NOTICE_NOT_LOCATED'})
    components = {}
    for component in ('chromium', 'node'):
        prefix = f'runtime/{component}/'
        components[component] = {'present': any(p.relative_to(root).as_posix().startswith(prefix) for p in paths),
                                 'notice_paths': [n['path'] for n in notices if n['path'].startswith(prefix)]}
        if installed_chrome and component == 'chromium':
            components[component]['supply'] = 'EXTERNAL_CUSTOMER_INSTALL'
            components[component]['rights_status'] = 'UNASSESSED'
            continue
        if not components[component]['notice_paths']:
            issues.append({'path': prefix, 'component': component, 'reason': 'COMPONENT_NOTICE_NOT_LOCATED'})
    return {'schema': 1, 'kind': 'DEVELOPMENT_LICENSE_EVIDENCE', 'packages': packages, 'notices': notices,
            'components': components, 'issues': issues, 'browser_supply': 'INSTALLED_CHROME' if installed_chrome else 'DEVELOPMENT_CHROMIUM', 'rights_status': 'UNASSESSED', 'release_approved': False}


def write_inventory(directory, *, installed_chrome=False):
    root = Path(directory)
    data = inventory(root, installed_chrome=installed_chrome)
    with (root / OUTPUT).open('x', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=True, indent=2)
    return {'package_count': len(data['packages']), 'notice_count': len(data['notices']),
            'issue_count': len(data['issues']), 'rights_status': 'UNASSESSED'}


def main(argv=None):
    """Read-only inspection of an existing bundle, without rewriting its manifest."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--bundle', required=True)
    parser.add_argument('--installed-chrome', action='store_true')
    args = parser.parse_args(argv)
    try:
        data = inventory(args.bundle, installed_chrome=args.installed_chrome)
    except (OSError, ValueError, RecursionError):
        print(json.dumps({'status': 'LICENSE_SCAN_FAILED', 'rights_status': 'UNASSESSED', 'release_approved': False}))
        return 2
    print(json.dumps(data, ensure_ascii=True, indent=2))
    return 2 if data['issues'] else 0


if __name__ == '__main__':
    raise SystemExit(main())

"""Read-only native binary/font inventory, not a release or rights approval."""
import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re

if __package__:
    from .bundle_manifest import _entries, file_digest
    from .chromium_notice_stage import windows_file_version
else:
    from bundle_manifest import _entries, file_digest
    from chromium_notice_stage import windows_file_version

OUTPUT = 'native-inventory.json'
NATIVE = frozenset(('.exe', '.dll', '.pyd', '.node', '.so', '.dylib', '.ocx'))
FONTS = frozenset(('.ttf', '.otf', '.ttc', '.otc', '.woff', '.woff2'))
CRITICAL = ('chromium_exe', 'chromium_dll', 'lighthouse_node', 'playwright_node',
            'python_runtime', 'openssl_ssl', 'openssl_crypto')


def role_for(name):
    path = PurePosixPath(name.casefold())
    if path.parts[:2] == ('runtime', 'chromium'):
        if path.name == 'chrome.exe':
            return 'chromium_exe'
        if path.name == 'chrome.dll':
            return 'chromium_dll'
    if path.as_posix() == 'runtime/node/node.exe':
        return 'lighthouse_node'
    if path.parts[-3:] == ('playwright', 'driver', 'node.exe'):
        return 'playwright_node'
    if re.fullmatch(r'python\d{2,3}\.dll', path.name):
        return 'python_runtime'
    if re.fullmatch(r'libssl[^/]*\.dll', path.name):
        return 'openssl_ssl'
    if re.fullmatch(r'libcrypto[^/]*\.dll', path.name):
        return 'openssl_crypto'
    if path.suffix in FONTS:
        return 'font_file'
    return 'other_native'


def inventory(directory):
    rows = []
    for name, path in _entries(directory, skip_manifest=True):
        if path.suffix.casefold() not in NATIVE | FONTS:
            continue
        role = role_for(name)
        info = file_digest(path)
        version = None
        state = 'NOT_RUN'
        if role in CRITICAL and os.name == 'nt':
            try:
                version = '.'.join(map(str, windows_file_version(path)))
                state = 'OBSERVED_PE_RESOURCE'
            except (OSError, ValueError):
                state = 'UNAVAILABLE'
            if file_digest(path) != info:
                raise ValueError('NATIVE_FILE_CHANGED')
        rows.append({'path': name, 'role': role, **info, 'version': version,
                     'version_status': state, 'source_status': 'UNASSESSED',
                     'rights_status': 'UNASSESSED'})
    gaps = []
    for role in CRITICAL:
        matches = [r for r in rows if r['role'] == role]
        if len(matches) != 1:
            reason = 'MISSING' if not matches else 'MULTIPLE_CANDIDATES'
        elif not matches[0]['version'] or not matches[0]['bytes']:
            reason = 'VERSION_OR_CONTENT_UNCONFIRMED'
        else:
            continue
        gaps.append({'role': role, 'reason': reason})
    return {'schema': 1, 'kind': 'DEVELOPMENT_NATIVE_EVIDENCE', 'files': rows,
            'critical_gaps': gaps, 'security_status': 'UNASSESSED',
            'rights_status': 'UNASSESSED', 'embedded_pdf_fonts': 'NOT_RUN',
            'release_approved': False}


def write_native_inventory(directory, *, expected_lock=None):
    root = Path(directory)
    data = inventory(root)
    if expected_lock is not None:
        if __package__:
            from .runtime_lock import compare_expected_inventory
        else:
            from runtime_lock import compare_expected_inventory
        data['runtime_lock'] = compare_expected_inventory(data, *expected_lock)
    raw = json.dumps(data, ensure_ascii=True, separators=(',', ':')).encode('utf-8')
    with (root / OUTPUT).open('xb') as stream:
        stream.write(raw)
    summary = {'sha256': hashlib.sha256(raw).hexdigest(), 'file_count': len(data['files']),
               'critical_gap_count': len(data['critical_gaps']),
               'security_status': 'UNASSESSED', 'rights_status': 'UNASSESSED',
               'runtime_lock': data.get('runtime_lock', {'status': 'NOT_PROVIDED'})}
    if expected_lock is not None and (data['critical_gaps'] or summary['runtime_lock']['status'] != 'MATCHED'):
        raise ValueError('RUNTIME_LOCK_MISMATCH')
    return summary


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--bundle', required=True)
    parser.add_argument('--expected-lock', help='Independently supplied local runtime identity lock')
    args = parser.parse_args(argv)
    try:
        data = inventory(args.bundle)
        if args.expected_lock is not None:
            if __package__:
                from .runtime_lock import compare_inventory
            else:
                from runtime_lock import compare_inventory
            data['runtime_lock'] = compare_inventory(data, args.expected_lock)
    except (OSError, ValueError):
        print(json.dumps({'status': 'NATIVE_INVENTORY_FAILED', 'release_approved': False}))
        return 2
    print(json.dumps(data, ensure_ascii=True, indent=2))
    return 2 if data['critical_gaps'] or data.get('runtime_lock', {}).get('status') == 'MISMATCH' else 0


if __name__ == '__main__':
    raise SystemExit(main())

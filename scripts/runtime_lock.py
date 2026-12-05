"""Compare independently supplied expected runtime identities to actual bundle files."""
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import stat

if __package__:
    from .bundle_manifest import _plain, file_digest
    from .native_inventory import CRITICAL, critical_roles, role_for, windows_file_version
else:
    from bundle_manifest import _plain, file_digest
    from native_inventory import CRITICAL, critical_roles, role_for, windows_file_version

MAX_LOCK = 64 * 1024


def _strict_pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError('RUNTIME_LOCK_DUPLICATE_KEY')
        result[key] = value
    return result


def read_lock(path, *, installed_chrome=False):
    """Read only a local caller-selected lock; no network or executable launch."""
    roles = critical_roles(installed_chrome)
    kind = 'EXPECTED_NATIVE_RUNTIME_INSTALLED_CHROME' if installed_chrome else 'EXPECTED_NATIVE_RUNTIME'
    path = Path(path)
    before = _plain(path)
    if not stat.S_ISREG(before.st_mode) or not 0 < before.st_size <= MAX_LOCK:
        raise ValueError('RUNTIME_LOCK_INVALID')
    with path.open('rb') as stream:
        raw = stream.read(MAX_LOCK + 1)
    after = _plain(path)
    if (len(raw) != before.st_size or len(raw) > MAX_LOCK or
            (before.st_dev, before.st_ino, before.st_size, before.st_mtime_ns) !=
            (after.st_dev, after.st_ino, after.st_size, after.st_mtime_ns)):
        raise ValueError('RUNTIME_LOCK_CHANGED')
    try:
        body = json.loads(raw, object_pairs_hook=_strict_pairs)
    except (ValueError, RecursionError):
        raise ValueError('RUNTIME_LOCK_INVALID') from None
    if (not isinstance(body, dict) or set(body) != {'schema', 'kind', 'files'} or
            type(body['schema']) is not int or body['schema'] != 1 or
            body['kind'] != kind or not isinstance(body['files'], list) or
            len(body['files']) != len(roles)):
        raise ValueError('RUNTIME_LOCK_INVALID')
    rows = {}
    for row in body['files']:
        if not isinstance(row, dict) or set(row) != {'role', 'path', 'version', 'sha256'}:
            raise ValueError('RUNTIME_LOCK_INVALID')
        role, name, version, digest = (row[k] for k in ('role', 'path', 'version', 'sha256'))
        if any(type(v) is not str for v in (role, name, version, digest)):
            raise ValueError('RUNTIME_LOCK_INVALID')
        if (role not in roles or role in rows or not 0 < len(name) <= 2048 or
                '\\' in name or ':' in name or any(ord(c) < 32 for c in name) or
                PurePosixPath(name).is_absolute() or any(p in ('', '.', '..') for p in name.split('/')) or
                role_for(name) != role or not re.fullmatch(r'\d{1,5}(?:\.\d{1,5}){3}', version) or
                any(int(p) > 65535 for p in version.split('.')) or not re.fullmatch(r'[0-9a-f]{64}', digest)):
            raise ValueError('RUNTIME_LOCK_INVALID')
        rows[role] = row
    return rows, hashlib.sha256(raw).hexdigest()


def compare_inventory(data, lock_path):
    return compare_expected_inventory(data, *read_lock(lock_path, installed_chrome=data.get('browser_supply') == 'INSTALLED_CHROME'))


def compare_expected_inventory(data, expected, lock_hash):
    """Never use lock-supplied filenames to open files. Match observed rows only."""
    roles = critical_roles(data.get('browser_supply') == 'INSTALLED_CHROME')
    if set(expected) != set(roles):
        raise ValueError('RUNTIME_LOCK_MODE_MISMATCH')
    mismatches = []
    for role in roles:
        matches = [row for row in data['files'] if row['role'] == role]
        if len(matches) != 1:
            reason = 'MISSING' if not matches else 'MULTIPLE_CANDIDATES'
        else:
            actual = matches[0]
            wanted = expected[role]
            if actual['version_status'] != 'OBSERVED_PE_RESOURCE' or not actual['bytes']:
                reason = 'VERSION_OR_CONTENT_UNCONFIRMED'
            elif any(actual[k] != wanted[k] for k in ('path', 'version', 'sha256')):
                reason = 'IDENTITY_MISMATCH'
            else:
                continue
        mismatches.append({'role': role, 'reason': reason})
    return {'lock_sha256': lock_hash, 'status': 'MATCHED' if not mismatches else 'MISMATCH',
            'mismatches': mismatches, 'security_status': 'UNASSESSED',
            'rights_status': 'UNASSESSED', 'release_approved': False}


def verify_external_inputs(expected, chromium_dir, node_exe, *, installed_chrome=False):
    """Check the three explicitly supplied native files before expensive packaging.

    The independent lock is already parsed; never open a lock-supplied path.
    The four PyInstaller-managed roles and all copied identities are still
    checked against the same snapshot by the final bundle inventory.
    """
    inputs = [('lighthouse_node', 'runtime/node/node.exe', Path(node_exe))]
    if installed_chrome:
        if chromium_dir is not None or set(expected) != set(critical_roles(True)):
            raise ValueError('RUNTIME_LOCK_MODE_MISMATCH')
    else:
        inputs[:0] = [
            ('chromium_exe', 'runtime/chromium/chrome.exe', Path(chromium_dir) / 'chrome.exe'),
            ('chromium_dll', 'runtime/chromium/chrome.dll', Path(chromium_dir) / 'chrome.dll'),
        ]
    for role, destination, source in inputs:
        wanted = expected[role]
        try:
            before = file_digest(source)
            version = '.'.join(map(str, windows_file_version(source)))
            after = file_digest(source)
        except (OSError, ValueError):
            raise ValueError('RUNTIME_LOCK_INPUT_MISMATCH') from None
        if (before != after or not before['bytes'] or wanted['path'] != destination or
                wanted['version'] != version or wanted['sha256'] != before['sha256']):
            raise ValueError('RUNTIME_LOCK_INPUT_MISMATCH')

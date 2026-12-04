"""Read-only integrity inventory for a Windows onedir development bundle."""
import hashlib
import json
import os
from pathlib import Path
import stat

MANIFEST = 'bundle-manifest.json'
MAX_FILES = 100_000
MAX_MANIFEST = 64 * 1024 * 1024


def _plain(path):
    info = path.lstat()
    if stat.S_ISLNK(info.st_mode) or getattr(info, 'st_file_attributes', 0) & 0x400:
        raise ValueError('BUNDLE_LINK_DENIED')
    return info


def _root(directory):
    path = Path(directory).absolute()
    if not stat.S_ISDIR(_plain(path).st_mode):
        raise ValueError('BUNDLE_DIRECTORY_REQUIRED')
    return path.resolve(strict=True)


def file_digest(path):
    before = _plain(path)
    if not stat.S_ISREG(before.st_mode):
        raise ValueError('BUNDLE_FILE_INVALID')
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(block)
    after = _plain(path)
    if (before.st_size, before.st_mtime_ns, before.st_ino) != (after.st_size, after.st_mtime_ns, after.st_ino):
        raise ValueError('BUNDLE_FILE_CHANGED')
    return {'bytes': after.st_size, 'sha256': digest.hexdigest()}


def _entries(directory, *, skip_manifest=False):
    root = _root(directory)
    paths, seen = [], set()
    pending = [root]
    while pending:
        for path in pending.pop().iterdir():
            info = _plain(path)
            name = path.relative_to(root).as_posix()
            key = name.casefold()
            if key in seen:
                raise ValueError('BUNDLE_CASE_COLLISION')
            seen.add(key)
            if len(seen) > MAX_FILES:
                raise ValueError('BUNDLE_ENTRY_LIMIT')
            if key == MANIFEST.casefold():
                if skip_manifest and name == MANIFEST and stat.S_ISREG(info.st_mode):
                    continue
                raise ValueError('BUNDLE_MANIFEST_COLLISION')
            if stat.S_ISDIR(info.st_mode):
                pending.append(path)
            elif stat.S_ISREG(info.st_mode):
                paths.append((name, path))
            else:
                raise ValueError('BUNDLE_FILE_INVALID')
    return sorted(paths)


def check_source(directory):
    """Reject links/reparse points and unexpected special files before copying."""
    _entries(directory)


def _inventory(directory, *, skip_manifest=False):
    return [{'path': name, **file_digest(path)} for name, path in
            _entries(directory, skip_manifest=skip_manifest)]


def write_manifest(directory):
    root = _root(directory)
    files = _inventory(root)
    if not files:
        raise ValueError('BUNDLE_EMPTY')
    body = {'schema': 1, 'kind': 'DEVELOPMENT_BUNDLE_INTEGRITY', 'release_approved': False,
            'files': files, 'total_bytes': sum(row['bytes'] for row in files)}
    raw = json.dumps(body, ensure_ascii=True, separators=(',', ':')).encode('utf-8')
    if len(raw) > MAX_MANIFEST:
        raise ValueError('BUNDLE_MANIFEST_LIMIT')
    with (root / MANIFEST).open('xb') as stream:
        stream.write(raw)
    return {'sha256': hashlib.sha256(raw).hexdigest(), 'file_count': len(files),
            'total_bytes': body['total_bytes']}


def verify_manifest(directory, *, expected_sha256=None):
    root = _root(directory)
    manifest = root / MANIFEST
    if not stat.S_ISREG(_plain(manifest).st_mode):
        raise ValueError('BUNDLE_MANIFEST_INVALID')
    with manifest.open('rb') as stream:
        raw = stream.read(MAX_MANIFEST + 1)
    if len(raw) > MAX_MANIFEST:
        raise ValueError('BUNDLE_MANIFEST_LIMIT')
    digest = hashlib.sha256(raw).hexdigest()
    if expected_sha256 is not None and digest != expected_sha256:
        raise ValueError('BUNDLE_MANIFEST_HASH_MISMATCH')
    try:
        body = json.loads(raw)
    except (ValueError, UnicodeError):
        raise ValueError('BUNDLE_MANIFEST_INVALID') from None
    if not isinstance(body, dict) or body.get('schema') != 1 or body.get('kind') != 'DEVELOPMENT_BUNDLE_INTEGRITY' or body.get('release_approved') is not False:
        raise ValueError('BUNDLE_MANIFEST_INVALID')
    # Never open paths supplied by JSON. Enumerate the real tree independently.
    files = _inventory(root, skip_manifest=True)
    total = sum(row['bytes'] for row in files)
    if not files or body.get('files') != files or body.get('total_bytes') != total:
        raise ValueError('BUNDLE_CONTENT_MISMATCH')
    return {'sha256': digest, 'file_count': len(files), 'total_bytes': total,
            'release_approved': False}

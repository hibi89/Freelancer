"""Offline source-access evidence for the reviewed axe-core distribution."""
import base64
import hashlib
import io
import json
from pathlib import Path
import tarfile

if __package__:
    from .bundle_manifest import _inventory, file_digest
else:
    from bundle_manifest import _inventory, file_digest

VERSION = '4.14.1'
INTEGRITY = 'sha512-FHfa+lmNjQZfJz1q8wKqIDwC6DExcHt/pkjNQb09a3NPjCKg2rhu5qb2S4r76ASyFNNtuFooJpZe37OgudVGtQ=='
SOURCE = 'https://github.com/dequelabs/axe-core/tree/c3f48c6357ceafa6677492091adbf89a72cad527'
NOTICE = 'THIRD_PARTY_SOURCE_ACCESS.txt'
MAX_ARCHIVE = 16 * 1024 * 1024
MAX_UNPACKED = 64 * 1024 * 1024


def _package_snapshot(modules):
    package = Path(modules) / 'axe-core'
    if not package.exists() and not package.is_symlink():
        return None
    files = _inventory(package)
    meta = package / 'package.json'
    if file_digest(meta)['bytes'] > 1024 * 1024:
        raise ValueError('AXE_SOURCE_METADATA_INVALID')
    with meta.open('rb') as stream:
        raw = stream.read(1024 * 1024 + 1)
    if len(raw) > 1024 * 1024:
        raise ValueError('AXE_SOURCE_METADATA_INVALID')
    if not any(row['path'] == 'package.json' and row['sha256'] == hashlib.sha256(raw).hexdigest() for row in files):
        raise ValueError('AXE_SOURCE_PACKAGE_CHANGED')
    data = json.loads(raw)
    if not isinstance(data, dict):
        raise ValueError('AXE_SOURCE_METADATA_INVALID')
    if (data.get('name'), data.get('version'), data.get('license')) != ('axe-core', VERSION, 'MPL-2.0'):
        return None
    return files


def _verify_tarball(path, files):
    path = Path(path)
    info = file_digest(path)
    if not 0 < info['bytes'] <= MAX_ARCHIVE:
        raise ValueError('AXE_TARBALL_INVALID')
    with path.open('rb') as stream:
        raw = stream.read(MAX_ARCHIVE + 1)
    digest = 'sha512-' + base64.b64encode(hashlib.sha512(raw).digest()).decode('ascii')
    if len(raw) != info['bytes'] or digest != INTEGRITY:
        raise ValueError('AXE_TARBALL_INTEGRITY_MISMATCH')
    wanted = {row['path']: row for row in files}
    seen = set()
    total = 0
    try:
        with tarfile.open(fileobj=io.BytesIO(raw), mode='r:gz') as archive:
            for member in archive:
                if member.isdir():
                    continue
                name = member.name.removeprefix('package/')
                if (not member.isfile() or not member.name.startswith('package/') or
                        name not in wanted or name in seen or member.size != wanted[name]['bytes']):
                    raise ValueError('AXE_TARBALL_PACKAGE_MISMATCH')
                total += member.size
                if total > MAX_UNPACKED:
                    raise ValueError('AXE_TARBALL_INVALID')
                stream = archive.extractfile(member)
                if stream is None:
                    raise ValueError('AXE_TARBALL_INVALID')
                with stream:
                    data = stream.read(member.size + 1)
                if len(data) != member.size or hashlib.sha256(data).hexdigest() != wanted[name]['sha256']:
                    raise ValueError('AXE_TARBALL_PACKAGE_MISMATCH')
                seen.add(name)
    except (tarfile.TarError, OSError, EOFError):
        raise ValueError('AXE_TARBALL_INVALID') from None
    if seen != set(wanted):
        raise ValueError('AXE_TARBALL_PACKAGE_MISMATCH')


def prepare_axe_source(modules, tarball=None):
    files = _package_snapshot(modules)
    if files is None:
        if tarball is not None:
            raise ValueError('AXE_SOURCE_VERSION_UNREVIEWED')
        return {'status': 'UNREVIEWED_PACKAGE', 'rights_status': 'UNASSESSED'}
    if tarball is not None:
        _verify_tarball(tarball, files)
    return {'status': 'SOURCE_REFERENCE_PREPARED', 'files': files,
            'npm_archive_status': 'MATCHED' if tarball is not None else 'NOT_RUN',
            'source_correspondence': 'UNASSESSED', 'rights_status': 'UNASSESSED'}


def stage_axe_source(bundle, expected):
    bundle = Path(bundle)
    files = _package_snapshot(bundle / 'runtime/lighthouse/node_modules')
    if files != expected.get('files'):
        raise ValueError('AXE_SOURCE_PACKAGE_CHANGED')
    summary = {k: v for k, v in expected.items() if k != 'files'}
    if files is None:
        return summary
    body = ('axe-core 4.14.1 — Mozilla Public License 2.0\n'
            'Upstream source reference (available without a separate license fee):\n' + SOURCE + '\n'
            'License: https://www.mozilla.org/en-US/MPL/2.0/\n'
            'Development candidate: exact source correspondence and redistribution review remain required before release.\n'
            'This notice does not restrict your rights under the MPL.\n')
    with (bundle / NOTICE).open('xb') as stream:
        stream.write(body.encode('utf-8'))
    return {**summary, 'notice': NOTICE, 'source_url': SOURCE}

"""Reproduce three reviewed npm notices from local, hash-pinned files only."""
import hashlib
import json
from pathlib import Path
import stat

# Exact versions and SHA-256 from the retained 2026-12-04 Windows evidence.
NOTICES = (
    ('@puppeteer/browsers', '3.3.1', 'puppeteer-browsers.LICENSE', 'LICENSE', 'a27ca07269b3518550b2e83aed13eadd7d14d924b5864e14889b40cf227530ca'),
    ('puppeteer-core', '26.0.0', 'puppeteer-core.LICENSE', 'LICENSE', 'a27ca07269b3518550b2e83aed13eadd7d14d924b5864e14889b40cf227530ca'),
    ('speedline-core', '1.4.3', 'speedline-core.LICENSE', 'license', 'b00891eed6af8209b62d55813d49905a78becc38116244881a6498a13cf6ae4a'),
)


def _plain(path, directory=False):
    info = path.lstat()
    if getattr(info, 'st_file_attributes', 0) & 0x400 or not (stat.S_ISDIR(info.st_mode) if directory else stat.S_ISREG(info.st_mode)):
        raise ValueError('NOTICE_PATH_INVALID')


def _read(path):
    _plain(path)
    with path.open('rb') as stream:
        data = stream.read(1024 * 1024 + 1)
    if not data.strip() or len(data) > 1024 * 1024:
        raise ValueError('NOTICE_CONTENT_INVALID')
    return data



REVIEWED_NOTICE_DIR = (Path(__file__).resolve().parents[1] /
                       'docs/audits/evidence/20261206/npm-reviewed-notices')


def select_notice_source(modules, explicit=None):
    """Use retained upstream bytes only for the exact reviewed package identities.

    Explicit caller input retains the existing strict staging behavior. A different
    development dependency set remains unassessed, not silently given these notices.
    """
    if explicit is not None:
        return Path(explicit)
    modules = Path(modules)
    try:
        _plain(modules, True)
        for name, version, _, _, _ in NOTICES:
            package = modules
            for segment in name.split('/'):
                package = package / segment
                _plain(package, True)
            meta = json.loads(_read(package / 'package.json'))
            if not isinstance(meta, dict) or (meta.get('name'), meta.get('version')) != (name, version):
                return None
    except (OSError, ValueError, RecursionError):
        return None
    return REVIEWED_NOTICE_DIR


def stage_npm_notices(modules, source, *, validate_only=False):
    """Validate all inputs before copying; never modify the input runtime or replace a notice."""
    modules, source = Path(modules), Path(source)
    _plain(modules, True)
    _plain(source, True)
    pending = []
    for name, version, filename, dest_name, digest in NOTICES:
        package = modules
        for segment in name.split('/'):
            package = package / segment
            _plain(package, True)
        metadata = json.loads(_read(package / 'package.json'))
        if not isinstance(metadata, dict) or (metadata.get('name'), metadata.get('version')) != (name, version):
            raise ValueError('NOTICE_PACKAGE_VERSION_MISMATCH')
        raw = _read(source / filename)
        if hashlib.sha256(raw).hexdigest() != digest:
            raise ValueError('NOTICE_HASH_MISMATCH')
        existing = [p for p in package.iterdir() if p.name.casefold() == dest_name.casefold()]
        if existing:
            if len(existing) != 1 or _read(existing[0]) != raw:
                raise ValueError('NOTICE_EXISTING_CONFLICT')
        else:
            pending.append((package / dest_name, raw))
    if validate_only:
        return {'copied': 0, 'verified': len(NOTICES), 'rights_status': 'UNASSESSED'}
    for target, raw in pending:
        with target.open('xb') as stream:
            stream.write(raw)
    return {'copied': len(pending), 'verified': len(NOTICES), 'rights_status': 'UNASSESSED'}

"""Stage a retained Node source notice for an independently identified binary."""
import hashlib
from pathlib import Path

if __package__:
    from .bundle_manifest import file_digest
else:
    from bundle_manifest import file_digest

NODE_SHA256 = '86fc4785327db5f5c7558dc6156c543b433c313e813a222e088086222ab4afa6'
NOTICE_SHA256 = '5888dbb9a1d2b18f2c3e6c5f6af1b39de658372b402a0577b002777f14c62ace'
NOTICE_NAME = 'LICENSE.node-v24.22.3'
NOTICE_SOURCE = (Path(__file__).resolve().parents[1] /
                 'docs/audits/evidence/20261206/node-v24.22.3-source/LICENSE')


def stage_node_notice(node_exe, *, validate_only=False, expected_binary_sha256=None):
    node_exe = Path(node_exe)
    digest = file_digest(node_exe)['sha256']
    if expected_binary_sha256 is not None and digest != expected_binary_sha256:
        raise ValueError('NODE_NOTICE_BINARY_CHANGED')
    result = {'binary_sha256': digest, 'copied': False, 'rights_status': 'UNASSESSED'}
    if digest != NODE_SHA256:
        return {**result, 'status': 'UNREVIEWED_BINARY'}
    info = file_digest(NOTICE_SOURCE)
    if info['sha256'] != NOTICE_SHA256 or not 0 < info['bytes'] <= 1024 * 1024:
        raise ValueError('NODE_NOTICE_HASH_MISMATCH')
    with NOTICE_SOURCE.open('rb') as stream:
        raw = stream.read(1024 * 1024 + 1)
    if len(raw) != info['bytes'] or hashlib.sha256(raw).hexdigest() != NOTICE_SHA256:
        raise ValueError('NODE_NOTICE_HASH_MISMATCH')
    existing = [p for p in node_exe.parent.iterdir() if p.name.casefold() == NOTICE_NAME.casefold()]
    if existing and (len(existing) != 1 or file_digest(existing[0]) != info):
        raise ValueError('NODE_NOTICE_EXISTING_CONFLICT')
    if not validate_only and not existing:
        with (node_exe.parent / NOTICE_NAME).open('xb') as stream:
            stream.write(raw)
        result['copied'] = True
    return {**result, 'status': 'SOURCE_NOTICE_VERIFIED', 'notice_sha256': NOTICE_SHA256,
            'distribution_notice_status': 'UNASSESSED'}

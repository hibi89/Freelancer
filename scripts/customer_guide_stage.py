"""Copy the installed-Chrome development quick-start into the bundle."""
from pathlib import Path

if __package__:
    from .bundle_manifest import file_digest
else:
    from bundle_manifest import file_digest

GUIDE = Path(__file__).resolve().parents[1] / 'packaging' / 'START_HERE_KO.txt'
FILENAME = 'START_HERE_KO.txt'


def stage_customer_guide(bundle):
    info = file_digest(GUIDE)
    if not 0 < info['bytes'] <= 64 * 1024:
        raise ValueError('CUSTOMER_GUIDE_INVALID')
    with GUIDE.open('rb') as stream:
        raw = stream.read(64 * 1024 + 1)
    if len(raw) != info['bytes']:
        raise ValueError('CUSTOMER_GUIDE_CHANGED')
    raw.decode('utf-8', errors='strict')
    path = Path(bundle) / FILENAME
    with path.open('xb') as stream:
        stream.write(raw)
    if file_digest(path) != info:
        raise ValueError('CUSTOMER_GUIDE_CHANGED')
    return {'path': FILENAME, **info}

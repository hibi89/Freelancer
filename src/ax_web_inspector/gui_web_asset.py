"""Load only the shipped offline UI, including zipapp and frozen layouts."""
from importlib.resources import files
from .scope import ScopeError

MAX_HTML_BYTES = 512 * 1024


def read_web_html():
    try:
        resource = files(__package__).joinpath('gui_web').joinpath('index.html')
        with resource.open('rb') as stream:
            raw = stream.read(MAX_HTML_BYTES + 1)
        if not 0 < len(raw) <= MAX_HTML_BYTES:
            raise ValueError('UI_ASSET_SIZE')
        return raw.decode('utf-8')
    except (OSError, ValueError, UnicodeError) as exc:
        raise ScopeError('WEB_UI_ASSET_INVALID') from None

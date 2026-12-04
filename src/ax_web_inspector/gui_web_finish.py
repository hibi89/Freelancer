"""Local web UI finishing helpers; no renderer-supplied filesystem paths."""
from pathlib import Path
import os

from .scope import ScopeError

OUTCOMES = ('PASS', 'FAIL', 'WARN', 'NOT_RUN', 'ERROR')
SEVERITIES = ('HIGH', 'MEDIUM', 'INFO')
REQS = tuple('R%02d' % i for i in range(4, 11)) + ('R12',)
PAGE_SIZE = 100


def filter_findings(rows, data):
    if not isinstance(data, dict) or set(data) != {'outcome', 'severity', 'req', 'page', 'offset'}:
        raise ScopeError('FILTER_INVALID')
    for key, choices in (('outcome', OUTCOMES), ('severity', SEVERITIES), ('req', REQS)):
        if type(data[key]) is not str or data[key] not in ('', *choices):
            raise ScopeError('FILTER_INVALID')
    page, offset = data['page'], data['offset']
    if type(page) is not int or not -2 <= page <= 9 or type(offset) is not int or not 0 <= offset <= 5000 or offset % PAGE_SIZE:
        raise ScopeError('FILTER_INVALID')
    selected = [row for row in rows if all(not data[k] or row[k] == data[k] for k in ('outcome', 'severity', 'req')) and (page == -2 or row['page'] == page)]
    if offset and offset >= len(selected):
        raise ScopeError('FILTER_INVALID')
    return {'rows': selected[offset:offset+PAGE_SIZE], 'matched': len(selected), 'total': len(rows), 'offset': offset, 'page_size': PAGE_SIZE}


def _local_directory(value):
    path = Path(value)
    if not path.is_absolute():
        raise ScopeError('OUTPUT_PARENT_INVALID')
    if os.name == 'nt':
        import ctypes
        if not path.drive or path.drive.startswith('\\\\') or ctypes.windll.kernel32.GetDriveTypeW(path.anchor) not in (2, 3, 6):
            raise ScopeError('OUTPUT_PARENT_INVALID')
    try:
        path = path.resolve(strict=True)
        if os.name == 'nt' and (path.drive.startswith('\\\\') or ctypes.windll.kernel32.GetDriveTypeW(path.anchor) not in (2, 3, 6)):
            raise ScopeError('OUTPUT_PARENT_INVALID')
        if not path.is_dir():
            raise ScopeError('OUTPUT_PARENT_INVALID')
    except (OSError, RuntimeError):
        raise ScopeError('OUTPUT_PARENT_INVALID') from None
    return path


def choose_output(current):
    """Explicit OS-native folder dialog; cancel leaves the caller's state intact."""
    import tkinter as tk
    from tkinter import filedialog
    root = None
    try:
        root = tk.Tk()
        root.withdraw()
        chosen = filedialog.askdirectory(parent=root, initialdir=str(current), mustexist=True, title='AX Web Inspector 보고서 저장 폴더')
        return _local_directory(chosen) if chosen else None
    except tk.TclError:
        raise ScopeError('FOLDER_DIALOG_UNAVAILABLE') from None
    finally:
        if root is not None:
            root.destroy()

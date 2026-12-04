"""Stage the retained Chromium notice, pinned to Windows file-version metadata."""
import ctypes
import hashlib
import os
from pathlib import Path
import stat

VERSION = (156, 0, 8078, 4)
NOTICE_SHA256 = '368cca1106be99d39ecd32a38d8305585d802a475effb66380b91ffc9bcf709b'


def _plain(path, directory=False):
    info = path.lstat()
    if getattr(info, 'st_file_attributes', 0) & 0x400 or not (stat.S_ISDIR(info.st_mode) if directory else stat.S_ISREG(info.st_mode)):
        raise ValueError('CHROMIUM_NOTICE_PATH_INVALID')


def _read_notice(path):
    _plain(path)
    with path.open('rb') as stream:
        data = stream.read(1024 * 1024 + 1)
    if not data.strip() or len(data) > 1024 * 1024:
        raise ValueError('CHROMIUM_NOTICE_INVALID')
    return data


def windows_file_version(path):
    """Read PE version resources via Windows API, without launching Chromium."""
    if os.name != 'nt':
        raise ValueError('CHROMIUM_VERSION_WINDOWS_REQUIRED')
    from ctypes import wintypes
    _plain(path)
    api = ctypes.WinDLL('version.dll', use_last_error=True, winmode=0x800)
    size_fn = api.GetFileVersionInfoSizeW
    size_fn.argtypes = [wintypes.LPCWSTR, ctypes.POINTER(wintypes.DWORD)]
    size_fn.restype = wintypes.DWORD
    read_fn = api.GetFileVersionInfoW
    read_fn.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, ctypes.c_void_p]
    read_fn.restype = wintypes.BOOL
    query_fn = api.VerQueryValueW
    query_fn.argtypes = [ctypes.c_void_p, wintypes.LPCWSTR, ctypes.POINTER(ctypes.c_void_p), ctypes.POINTER(wintypes.UINT)]
    query_fn.restype = wintypes.BOOL
    handle = wintypes.DWORD()
    size = size_fn(str(path), ctypes.byref(handle))
    if not 52 <= size <= 4 * 1024 * 1024:
        raise ValueError('CHROMIUM_VERSION_RESOURCE_INVALID')
    buf = ctypes.create_string_buffer(size)
    pointer, length = ctypes.c_void_p(), wintypes.UINT()
    if not read_fn(str(path), 0, size, buf) or not query_fn(buf, '\\', ctypes.byref(pointer), ctypes.byref(length)):
        raise ValueError('CHROMIUM_VERSION_RESOURCE_INVALID')
    if not pointer.value or length.value < 52 or not ctypes.addressof(buf) <= pointer.value <= ctypes.addressof(buf) + size - 52:
        raise ValueError('CHROMIUM_VERSION_RESOURCE_INVALID')
    fixed = (wintypes.DWORD * 13).from_address(pointer.value)
    if fixed[0] != 0xFEEF04BD:
        raise ValueError('CHROMIUM_VERSION_RESOURCE_INVALID')
    ms, ls = fixed[2], fixed[3]
    return ms >> 16, ms & 65535, ls >> 16, ls & 65535


def stage_chromium_notice(directory, source, *, validate_only=False):
    """Verify pinned notice and staged exe version; never overwrite an existing notice."""
    root, source = Path(directory), Path(source)
    _plain(root, True)
    _plain(source, True)
    executable = root / 'chrome.exe'
    _plain(executable)
    if windows_file_version(executable) != VERSION:
        raise ValueError('CHROMIUM_NOTICE_VERSION_MISMATCH')
    raw = _read_notice(source / 'chromium.LICENSE')
    if hashlib.sha256(raw).hexdigest() != NOTICE_SHA256:
        raise ValueError('CHROMIUM_NOTICE_HASH_MISMATCH')
    matches = [p for p in root.iterdir() if p.name.casefold() == 'license']
    if matches:
        if len(matches) != 1 or _read_notice(matches[0]) != raw:
            raise ValueError('CHROMIUM_NOTICE_EXISTING_CONFLICT')
        copied = False
    elif validate_only:
        copied = False
    else:
        with (root / 'LICENSE').open('xb') as stream:
            stream.write(raw)
        copied = True
    return {'copied': copied, 'version': '.'.join(map(str, VERSION)), 'sha256': NOTICE_SHA256,
            'rights_status': 'UNASSESSED'}

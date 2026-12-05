"""Shared report path checks and bounded, identity-checked local file reads."""
from contextlib import contextmanager
import hashlib
import os
from pathlib import Path
import stat

from .scope import ScopeError


MAX_REPORT_BYTES = 128 * 1024 * 1024


def _check_drive(path):
    if os.name == 'nt':
        import ctypes
        if (not path.drive or path.drive.startswith('\\\\')
                or ctypes.windll.kernel32.GetDriveTypeW(path.anchor) not in (2, 3, 6)):
            raise ScopeError('OUTPUT_PARENT_INVALID')


def local_directory(value, *, allow_relative=False):
    """Preserve relative CLI paths, but reject ambiguous and remote Windows paths."""
    try:
        if value is None or value == '':
            raise ValueError
        path = Path(value)
        if not path.is_absolute():
            if not allow_relative or path.drive or path.root:
                raise ValueError
            path = path.absolute()
        _check_drive(path)
        path = path.resolve(strict=True)
        _check_drive(path)
        if not path.is_dir():
            raise ValueError
        return path
    except (OSError, RuntimeError, TypeError, ValueError):
        raise ScopeError('OUTPUT_PARENT_INVALID') from None


def plain(path, *, directory=False):
    info = path.lstat()
    expected = stat.S_ISDIR if directory else stat.S_ISREG
    if not expected(info.st_mode) or getattr(info, 'st_file_attributes', 0) & 0x400:
        raise ValueError('REPORT_PATH_INVALID')
    return info


def _identity(info, *, cross_api=False):
    identity = (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns)
    # Windows lstat and fstat may report different ctime semantics for the
    # same file. Keep ctime checks within each API and on POSIX; compare
    # file ID, size and mtime across the Windows path/handle boundary.
    if cross_api and os.name == 'nt':
        return identity
    return (*identity, info.st_ctime_ns)


@contextmanager
def checked_file(path, limit):
    """Check opened file identity and size; not an authenticity guarantee."""
    before = plain(path)
    if not 0 < before.st_size <= limit:
        raise ValueError('REPORT_FILE_SIZE')
    flags = os.O_RDONLY | getattr(os, 'O_BINARY', 0) | getattr(os, 'O_NOFOLLOW', 0) | getattr(os, 'O_NONBLOCK', 0)
    fd = os.open(path, flags)
    with os.fdopen(fd, 'rb') as source:
        opened = os.fstat(source.fileno())
        if (not stat.S_ISREG(opened.st_mode)
                or getattr(opened, 'st_file_attributes', 0) & 0x400
                or _identity(opened, cross_api=True) != _identity(before, cross_api=True)):
            raise ValueError('REPORT_FILE_CHANGED')
        yield source, opened.st_size
        if (_identity(os.fstat(source.fileno())) != _identity(opened)
                or _identity(plain(path)) != _identity(before)):
            raise ValueError('REPORT_FILE_CHANGED')


def read_report_bytes(path, limit):
    with checked_file(path, limit) as (source, size):
        raw = source.read(limit + 1)
        if len(raw) != size:
            raise ValueError('REPORT_FILE_CHANGED')
    return raw


def report_digest(path):
    digest = hashlib.sha256()
    total = 0
    with checked_file(path, MAX_REPORT_BYTES) as (source, size):
        while chunk := source.read(1024 * 1024):
            total += len(chunk)
            if total > size:
                raise ValueError('REPORT_FILE_CHANGED')
            digest.update(chunk)
        if total != size:
            raise ValueError('REPORT_FILE_CHANGED')
    return digest.hexdigest()

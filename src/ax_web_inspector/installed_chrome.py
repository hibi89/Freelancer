"""Read-only resolution of a separately installed, signed Google Chrome.

Never install a browser, open a personal profile or use an environment/PATH
override in the installed-Chrome build. This preflight is not a claim of
patch, compatibility, OS egress or redistribution-rights acceptance.
"""
import ctypes
import os
from pathlib import Path
import re
import stat
import subprocess
import sys

from .scope import ScopeError

INSTALLED = 'INSTALLED_CHROME'
LEGACY = 'DEVELOPMENT_CHROMIUM'
_VERSION = re.compile(r'\d{1,5}(?:\.\d{1,5}){3}\Z')


def browser_supply():
    try:
        from . import build_profile
    except ImportError:
        if getattr(sys, 'frozen', False):
            raise ScopeError('BUILD_PROFILE_MISSING') from None
        return LEGACY
    supply = getattr(build_profile, 'BROWSER_SUPPLY', LEGACY)
    if supply not in (INSTALLED, LEGACY):
        raise ScopeError('BROWSER_SUPPLY_INVALID')
    return supply


def _known_install_roots():
    if sys.platform != 'win32':
        raise ScopeError('CHROME_WINDOWS_REQUIRED')
    # Windows known folders, not PATH, AX_CHROMIUM or caller-controlled
    # ProgramFiles environment strings. Include standard per-user installs.
    roots = []
    for csidl in (0x0026, 0x002a, 0x001c):
        buf = ctypes.create_unicode_buffer(32768)
        if ctypes.windll.shell32.SHGetFolderPathW(None, csidl, None, 0, buf) == 0 and buf.value:
            root = Path(buf.value)
            if root.is_absolute() and root.drive and not str(root).startswith('\\\\') and root not in roots:
                roots.append(root)
    if not roots:
        raise ScopeError('CHROME_INSTALL_UNVERIFIED')
    return roots


def _plain_file(path):
    # Reject reparse points in the file or its ancestors, and never resolve
    # an untrusted junction into an alternative executable.
    for parent in reversed(path.parents):
        info = parent.lstat()
        if not stat.S_ISDIR(info.st_mode) or getattr(info, 'st_file_attributes', 0) & 0x400:
            raise ScopeError('CHROME_INSTALL_UNVERIFIED')
    info = path.lstat()
    if not stat.S_ISREG(info.st_mode) or getattr(info, 'st_file_attributes', 0) & 0x400 or not info.st_size:
        raise ScopeError('CHROME_INSTALL_UNVERIFIED')
    return (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns)


_SIGNATURE_SCRIPT = r"""
$ErrorActionPreference = 'Stop'
$p = $env:AXWI_SIGNATURE_TARGET
$s = Microsoft.PowerShell.Security\Get-AuthenticodeSignature -LiteralPath $p
if ($s.Status -ne 'Valid' -or $null -eq $s.SignerCertificate) { exit 2 }
if ($s.SignerCertificate.GetNameInfo([System.Security.Cryptography.X509Certificates.X509NameType]::SimpleName, $false) -cne 'Google LLC') { exit 2 }
$v = (Microsoft.PowerShell.Management\Get-Item -LiteralPath $p).VersionInfo.ProductVersion
if ($v -notmatch '^\d{1,5}(\.\d{1,5}){3}$') { exit 2 }
[Console]::WriteLine($v)
"""


def _signed_version(path):
    before = _plain_file(path)
    buf = ctypes.create_unicode_buffer(32768)
    size = ctypes.windll.kernel32.GetSystemDirectoryW(buf, len(buf))
    if not 0 < size < len(buf):
        raise ScopeError('CHROME_INSTALL_UNVERIFIED')
    system = Path(buf.value)
    powershell = system / 'WindowsPowerShell' / 'v1.0' / 'powershell.exe'
    _plain_file(powershell)
    env = os.environ.copy()
    env['AXWI_SIGNATURE_TARGET'] = str(path)
    env['PSModulePath'] = str(powershell.parent / 'Modules')
    # Do not bypass execution policy or alter certificate trust. The fixed
    # script reads the literal filename via a private child environment.
    result = subprocess.run(
        [str(powershell), '-NoLogo', '-NoProfile', '-NonInteractive', '-Command', _SIGNATURE_SCRIPT],
        env=env, cwd=str(system), stdin=subprocess.DEVNULL, capture_output=True,
        encoding='ascii', errors='strict', timeout=25, check=False,
        creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
    version = result.stdout.strip()
    if result.returncode or not _VERSION.fullmatch(version) or _plain_file(path) != before:
        raise ScopeError('CHROME_INSTALL_UNVERIFIED')
    return version


def locate_installed_chrome():
    for root in _known_install_roots():
        exe = root / 'Google' / 'Chrome' / 'Application' / 'chrome.exe'
        try:
            exe.lstat()
        except FileNotFoundError:
            continue
        except OSError:
            raise ScopeError('CHROME_INSTALL_UNVERIFIED') from None
        try:
            _plain_file(exe)
            version = _signed_version(exe)
            if not _VERSION.fullmatch(version):
                raise ScopeError('CHROME_INSTALL_UNVERIFIED')
            dll = exe.parent / version / 'chrome.dll'
            _plain_file(dll)
            if _signed_version(dll) != version:
                raise ScopeError('CHROME_INSTALL_UNVERIFIED')
        except (OSError, ValueError, subprocess.SubprocessError):
            raise ScopeError('CHROME_INSTALL_UNVERIFIED') from None
        return exe
    raise ScopeError('CHROME_INSTALL_REQUIRED')

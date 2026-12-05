"""Local Chromium resolution before any approved-site transport begins."""
import importlib.util
import importlib.metadata
import platform
import re
import ssl
import os
from pathlib import Path
import shutil
import sys

from .scope import ScopeError
from .installed_chrome import INSTALLED, browser_supply, locate_installed_chrome


REMEDIES = {
    'CHROME_INSTALL_REQUIRED': '정식 Google Chrome을 공식 설치 경로에 설치한 뒤 다시 실행하십시오. 프로그램은 브라우저를 자동 설치하지 않습니다.',
    'CHROME_INSTALL_UNVERIFIED': '설치된 Chrome의 서명·버전 또는 경로를 확인하지 못했습니다. 공식 Chrome 설치 상태와 시스템 정책을 확인하십시오.',
    'CHROME_WINDOWS_REQUIRED': '이 배포 후보는 Windows용입니다.',
    'BROWSER_SUPPLY_INVALID': '배포 파일의 브라우저 공급 설정이 올바르지 않습니다.',
    'BROWSER_CLEANUP_DELAYED': '브라우저 정리가 지연되었습니다. 실행이 안전하게 종료될 때까지 새 진단을 시작하지 마십시오.',
    'BROWSER_CLEANUP_FAILED': '브라우저 정리를 완료하지 못했습니다. 오류를 기록하고 런타임 상태를 확인하십시오.',
    'BROWSER_PROCESS_OWNERSHIP_FAILED': '브라우저 프로세스를 실행 전용 작업에 연결하지 못했습니다. 실행 환경을 확인하십시오.',
    'BROWSER_PROFILE_CLEANUP_FAILED': '실행 전용 Chromium 임시 폴더를 정리하지 못했습니다. 오류를 기록하고 실행 환경을 확인하십시오.',
    'BROWSER_PAGE_TIMEOUT': '페이지 준비 시간이 초과되었습니다. 브라우저 런타임과 실행 환경을 확인하십시오.',
    'BROWSER_ROUTE_TIMEOUT': '요청 차단 경계 준비 시간이 초과되었습니다. 보안 정책을 우회하지 마십시오.',
    'BROWSER_START_TIMEOUT': 'Chromium 시작이 제한 시간 내 완료되지 않았습니다. 완전한 동봉 폴더와 시스템 로그를 확인하십시오. 보안 정책을 우회하지 마십시오.',
    'SCOPE_PREVIEW_REQUIRED': '정규화된 검사 범위를 다시 확인한 뒤 검사 권한과 약관에 동의하십시오.',
    'FINDING_NOT_FOUND': '현재 불러온 결과에서 해당 근거를 확인할 수 없습니다.',
    'BROWSER_CONTEXT_TIMEOUT': 'Chromium 초기 컨텍스트 준비 시간이 초과됐습니다.',
    'PLAYWRIGHT_MISSING': '공식 설치 안내에 따라 Playwright 런타임을 준비하십시오.',
    'WEB_UI_START_FAILED': '로컬 실행 창을 시작하지 못했습니다. 전체 배포 폴더와 로컬 런타임을 확인하십시오.',
    'CHROMIUM_PATH_INVALID': 'AX_CHROMIUM 설정 또는 설치된 Chromium 파일을 확인하십시오.',
    'CHROMIUM_RUNTIME_MISSING': 'Chromium 런타임을 설치하거나 완전한 배포 폴더를 복원하십시오.',
    'PLAYWRIGHT_RUNTIME_UNAVAILABLE': 'Playwright 드라이버와 설치 파일을 확인하십시오.',
    'LIGHTHOUSE_RUNTIME_MISSING': 'Node와 Lighthouse 런타임을 설치하거나 완전한 배포 폴더를 복원하십시오.',
    'LIGHTHOUSE_VERSION_UNSUPPORTED': '지원되는 Lighthouse 13.7.0 런타임을 복원하십시오.',
    'LIGHTHOUSE_NODE_UNSUPPORTED': 'Node 22.19 이상 지원 버전을 확인하십시오.',
    'LIGHTHOUSE_DEPENDENCIES_UNAVAILABLE': 'Lighthouse 및 Puppeteer 의존성이 포함된 완전한 배포 폴더를 복원하십시오.',
    'LIGHTHOUSE_PREFLIGHT_TIMEOUT': '로컬 런타임 초기화가 지연되었습니다. 설치 상태를 확인한 뒤 다시 실행하십시오.',
}


def explicit_chromium():
    if browser_supply() == INSTALLED:
        return locate_installed_chrome()
    # Preserve the user's explicit override. Otherwise prefer the shipped
    # runtime over a system executable in a frozen distribution.
    value = os.environ.get('AX_CHROMIUM')
    if value:
        return Path(value)
    if getattr(sys, 'frozen', False):
        bundled = Path(sys.executable).resolve().parent / 'runtime' / 'chromium' / 'chrome.exe'
        if bundled.is_file():
            return bundled
    value = shutil.which('chromium')
    return Path(value) if value else None


def locate_chromium():
    if importlib.util.find_spec('playwright') is None:
        raise ScopeError('PLAYWRIGHT_MISSING')
    candidate = explicit_chromium()
    if candidate is not None:
        if not candidate.is_file():
            raise ScopeError('CHROMIUM_PATH_INVALID')
        return str(candidate.resolve())
    # The driver only resolves its installed executable; no download or
    # website navigation is performed. A missing file is not a ready runtime.
    from playwright.sync_api import sync_playwright, Error
    try:
        with sync_playwright() as pw:
            candidate = Path(pw.chromium.executable_path)
    except (Error, OSError, ValueError):
        raise ScopeError('PLAYWRIGHT_RUNTIME_UNAVAILABLE') from None
    if not candidate.is_file():
        raise ScopeError('CHROMIUM_RUNTIME_MISSING')
    return str(candidate.resolve())


def runtime_information(browser_version=None):
    """Read the current Python runtime and already-open UI browser, not audit readiness."""
    def label(value):
        if isinstance(value, str) and re.fullmatch(r'[A-Za-z0-9 ._+\-]{1,100}', value):
            return value
        return None

    try:
        playwright_version = importlib.metadata.version('playwright')
    except (importlib.metadata.PackageNotFoundError, OSError, ValueError):
        playwright_version = None
    return {'python': label(platform.python_version()), 'openssl': label(ssl.OPENSSL_VERSION),
            'playwright': label(playwright_version), 'ui_browser': label(browser_version),
            'diagnostic_runtime': 'NOT_VERIFIED', 'release_approved': False}

"""Explicit local GUI actions; never open a path automatically."""
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess


SAVED = frozenset(('PARTIAL_SYNTHETIC_REPORT_SAVED', 'PARTIAL_SYNTHETIC_BROWSER_REPORT_SAVED', 'PARTIAL_HTTP_REPORT_SAVED', 'PARTIAL_BROWSER_REPORT_SAVED'))
FILES = frozenset(('index.html', 'result.json', 'report.pdf'))
MAX_REPORT_BYTES = 128 * 1024 * 1024
HELP = ('AX Web Inspector · 로컬 진단 안내\n\n'
        '1. STANDARD는 접속·링크·리소스 오류, DELUXE는 SEO·모바일·접근성·성능·구조, PREMIUM은 전체 및 통합 점수 후보를 제공합니다. 현재 배포판에 허용된 메뉴만 표시합니다.\n\n'
        '2. 합성 검증은 외부 요청이 없습니다. HTTP 부분 진단은 정적 응답 검사, 브라우저 부분 진단은 Chromium 기반 검사입니다. DELUXE/PREMIUM 브라우저 진단에는 로컬 Lighthouse 런타임이 필요합니다.\n\n'
        '3. 실제 사이트는 검사 권한과 약관을 확인하고 승인 URL·자원을 입력하십시오. 같은 출처 및 표시된 상한을 준수합니다. 범위를 바꾸면 다시 승인해야 합니다. 로그인·폼 제출·보안 정책 우회는 지원하지 않습니다.\n\n'
        '4. 로컬 저장 폴더를 선택하고 실행합니다. 실행 중 설정은 잠기며 취소는 현재 작업 정리 후 처리됩니다. 파일이 생성되기 전에 취소하면 결과는 저장되지 않습니다.\n\n'
        '5. 저장 완료 후 보고서 폴더에서 index.html, report.pdf, result.json을 확인하십시오. 무결성 확인이 실패하면 자동 열기는 제한됩니다. 기존 결과 폴더를 덮어쓰지 않습니다.\n\n'
        '6. NOT_RUN과 ERROR는 통과가 아닙니다. 점수 INCOMPLETE는 미산정 상태이며 실제 사용자의 성능·검색 순위·전체 WCAG 준수를 보장하지 않습니다.\n\n'
        '7. 실행 오류의 해결 안내를 확인하십시오. 런타임 누락 시 완전한 배포 폴더를 복원하고 관리자의 보안 정책을 우회하지 마십시오.\n\n'
        '현재 개발 검증용 부분 진단이며 상용 출시 승인이 아닙니다.')


def _plain(path, *, directory=False):
    info = path.lstat()
    expected = stat.S_ISDIR if directory else stat.S_ISREG
    if not expected(info.st_mode) or getattr(info, 'st_file_attributes', 0) & 0x400:
        raise ValueError('REPORT_PATH_INVALID')
    return info


def _report_digest(path):
    info = _plain(path)
    if not 0 < info.st_size <= MAX_REPORT_BYTES:
        raise ValueError('REPORT_FILE_SIZE')
    digest = hashlib.sha256()
    total = 0
    with path.open('rb') as source:
        while chunk := source.read(1024 * 1024):
            total += len(chunk)
            if total > MAX_REPORT_BYTES:
                raise ValueError('REPORT_FILE_SIZE')
            digest.update(chunk)
    if total != info.st_size:
        raise ValueError('REPORT_FILE_CHANGED')
    return digest.hexdigest()


def report_folder(folder, parent, status):
    """Return a completed local run directory only after checking actual hashes."""
    if status not in SAVED or not folder or not parent:
        return None
    try:
        root = Path(parent).resolve(strict=True)
        original = Path(folder)
        _plain(original, directory=True)
        run = original.resolve(strict=True)
        if run.parent != root or not re.fullmatch(r'axwi-[0-9a-f]{32}', run.name):
            return None
        manifest = run / 'manifest.json'
        if _plain(manifest).st_size > 16384:
            return None
        data = json.loads(manifest.read_text(encoding='utf-8'))
        if not isinstance(data, dict) or data.get('status') != status or data.get('sale_approved') is not False:
            return None
        files = data.get('files')
        if not isinstance(files, dict) or set(files) != FILES:
            return None
        for name, digest in files.items():
            if not isinstance(digest, str) or not re.fullmatch(r'[0-9a-f]{64}', digest) or _report_digest(run / name) != digest:
                return None
        return run
    except (OSError, ValueError, RuntimeError, RecursionError):
        return None


def open_report_folder(folder):
    """Use the OS file manager; no shell or automatic browser navigation."""
    if os.name == 'nt':
        os.startfile(str(folder))
    else:
        launcher = shutil.which('xdg-open')
        if not launcher:
            raise OSError('FILE_MANAGER_UNAVAILABLE')
        subprocess.Popen([launcher, str(folder)], stdin=subprocess.DEVNULL,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def status_text(status, verified_folder=False, diagnosis=None):
    if status in SAVED:
        if diagnosis and diagnosis['state'] in ('FAILED_NO_RESPONSE', 'INCOMPLETE', 'CANCELLED'):
            reasons = ', '.join(diagnosis['reasons'][:3])
            return diagnosis['label'] + (' · '+reasons if reasons else '') + (' · 실패/부분 보고서 파일 저장' if verified_folder else ' · 파일 무결성 확인 실패')
        return '부분 진단 보고서 저장 완료' if verified_folder else '보고서 저장 응답 수신 · 파일 무결성 확인 실패'
    if status == 'CANCELLED':
        return '진단 취소 완료 · 결과 미저장'
    if status == 'CANCELLED_AFTER_EXPORT':
        return '보고서 생성 후 취소 · 자동 열기 제한'
    return '진단 중단 · ' + (status if isinstance(status,str) and re.fullmatch(r'[A-Z_]{1,64}',status) else 'EXECUTION_FAILED')

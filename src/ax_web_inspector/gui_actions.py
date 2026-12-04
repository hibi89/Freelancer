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
HELP = ('1. 패키지와 진단 모드를 선택합니다. 합성 모드는 외부 사이트에 요청하지 않습니다.\n\n'
        '2. 실제 사이트는 검사 권한과 서비스 약관을 확인하고 승인 URL 및 자원을 입력합니다. 범위를 바꾸면 다시 승인해야 합니다.\n\n'
        '3. 로컬 저장 폴더를 선택하고 진단을 시작합니다. 취소는 현재 작업 종료 후 처리됩니다.\n\n'
        '4. 저장된 결과의 HTML·PDF·JSON을 보고서 폴더에서 확인합니다. NOT_RUN과 ERROR는 통과가 아닙니다.\n\n'
        '개발 검증용 부분 진단이며 전체 접근성·실사용자 성능·판매 가능성을 보증하지 않습니다.')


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


def status_text(status, verified_folder=False):
    if status in SAVED:
        return '부분 진단 보고서 저장 완료' if verified_folder else '보고서 저장 응답 수신 · 파일 무결성 확인 실패'
    if status == 'CANCELLED':
        return '진단 취소 완료 · 결과 미저장'
    if status == 'CANCELLED_AFTER_EXPORT':
        return '보고서 생성 후 취소 · 자동 열기 제한'
    return '진단 중단 · ' + (status if isinstance(status,str) and re.fullmatch(r'[A-Z_]{1,64}',status) else 'EXECUTION_FAILED')

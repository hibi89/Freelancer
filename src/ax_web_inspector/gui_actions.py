"""Explicit local GUI actions; never open a path automatically."""
import json
import os
from pathlib import Path
import re
import shutil
import subprocess


SAVED = frozenset(('PARTIAL_SYNTHETIC_REPORT_SAVED', 'PARTIAL_HTTP_REPORT_SAVED', 'PARTIAL_BROWSER_REPORT_SAVED'))
FILES = frozenset(('index.html', 'result.json', 'report.pdf'))
HELP = ('1. 패키지와 진단 모드를 선택합니다. 합성 모드는 외부 사이트에 요청하지 않습니다.\n\n'
        '2. 실제 사이트는 검사 권한과 서비스 약관을 확인하고 승인 URL 및 자원을 입력합니다. 범위를 바꾸면 다시 승인해야 합니다.\n\n'
        '3. 로컬 저장 폴더를 선택하고 진단을 시작합니다. 취소는 현재 작업 종료 후 처리됩니다.\n\n'
        '4. 저장된 결과의 HTML·PDF·JSON을 보고서 폴더에서 확인합니다. NOT_RUN과 ERROR는 통과가 아닙니다.\n\n'
        '개발 검증용 부분 진단이며 전체 접근성·실사용자 성능·판매 가능성을 보증하지 않습니다.')


def report_folder(folder, parent, status):
    """Return a completed local run directory only, or None."""
    if status not in SAVED or not folder or not parent:
        return None
    try:
        root = Path(parent).resolve(strict=True)
        run = Path(folder).resolve(strict=True)
        if not run.is_dir() or run.parent != root or not re.fullmatch(r'axwi-[0-9a-f]{32}', run.name):
            return None
        manifest = run / 'manifest.json'
        if manifest.is_symlink() or not manifest.is_file() or manifest.stat().st_size > 16384:
            return None
        data = json.loads(manifest.read_text(encoding='utf-8'))
        if not isinstance(data, dict) or data.get('status') != status or data.get('sale_approved') is not False:
            return None
        files = data.get('files')
        if not isinstance(files, dict) or set(files) != FILES:
            return None
        for name, digest in files.items():
            path = run / name
            if not isinstance(digest, str) or not re.fullmatch(r'[0-9a-f]{64}', digest) or path.is_symlink() or not path.is_file():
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

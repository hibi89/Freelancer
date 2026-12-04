"""Native settings controls and safe, localized execution guidance."""
from tkinter import ttk

MODES = (
    ('SYNTHETIC_ONLY', '합성 검증', '외부 사이트에 요청하지 않는 개발 검증'),
    ('SCOPED_HTTP_PARTIAL', 'HTTP 부분 진단', '승인된 주소의 정적 응답 검사'),
    ('SCOPED_BROWSER_PARTIAL', '브라우저 부분 진단', '승인 범위에서 Chromium 및 해당 성능 검사'),
)

GUIDANCE = {
    'OUTPUT_PARENT_INVALID': '존재하는 로컬 저장 폴더를 선택하십시오.',
    'FOLDER_DIALOG_UNAVAILABLE': '저장 폴더 선택 창을 열 수 없습니다. 시스템의 GUI 상태를 확인하십시오.',
    'FILTER_INVALID': '필터 조건 또는 페이지가 유효하지 않습니다. 필터를 초기화한 뒤 다시 조회하십시오.',
    'NO_RESULT': '진단을 실행하거나 저장된 검사 기록을 불러오십시오.',
    'RUN_BUSY': '현재 진단이 종료된 뒤 다시 시도하십시오.',
    'INVALID_REQUEST': '지원되지 않는 실행 요청입니다.',
    'REPORT_NOT_VERIFIED': '보고서 파일 또는 검사 기록의 무결성·패키지 확인에 실패했습니다. 원본은 변경하지 않았습니다.',
    'APPROVAL_REQUIRED': '대상 검사 권한과 서비스 약관을 모두 확인하십시오.',
    'INVALID_URL': 'http:// 또는 https://로 시작하는 공개 사이트 주소를 입력하십시오.',
    'INVALID_ORIGIN': '허용되는 공개 사이트 출처를 확인하십시오.',
    'PAGE_SCOPE_DENIED': '추가 페이지는 최초 주소와 같은 출처여야 합니다.',
    'RESOURCE_SCOPE_DENIED': '추가 자원은 승인된 동일 출처 범위만 입력하십시오.',
    'ACTION_OR_QUERY_DENIED': '동작 실행 또는 쿼리가 포함된 주소는 검사할 수 없습니다.',
    'LIMIT_DENIED': '승인 페이지 수와 자원 수의 상한을 확인하십시오.',
    'PACKAGE_NOT_IN_BUILD_PROFILE': '현재 배포판에서 허용하는 패키지를 선택하십시오.',
    'BUILD_PROFILE_MISSING': '완전한 배포 폴더를 복원하십시오.',
    'BUILD_PROFILE_INVALID': '배포판 구성 오류입니다. 배포 담당자에게 문의하십시오.',
    'MODE_DENIED': '지원되는 진단 모드를 다시 선택하십시오.',
    'BROWSER_ADMIN_POLICY_BLOCKED': '관리자 보안 정책으로 브라우저 검사가 중단되었습니다. 정책을 우회하지 마십시오.',
    'DNS_ADDRESS_DENIED': '대상이 허용되는 공개 주소 범위인지 확인하십시오.',
    'ROBOTS_DENIED': '대상 사이트의 robots 정책이 허용하는 범위만 검사하십시오.',
    'CANCELLED': '작업이 취소되었습니다. 다시 검사하려면 승인 범위를 확인하십시오.',
    'CANCELLED_AFTER_EXPORT': '취소 전에 생성된 파일은 자동으로 열지 않습니다.',
    'WORKER_START_FAILED': '작업을 시작하지 못했습니다. 프로그램과 시스템 상태를 확인하십시오.',
}


def guidance_for(code, remedies=None):
    """Do not interpolate raw exception messages or user-supplied paths."""
    return (remedies or {}).get(code) or GUIDANCE.get(code) or '진단 결과의 미측정·오류 및 제한 사항을 확인하십시오.'


def mount_modes(parent, variable):
    box = ttk.Frame(parent)
    box.pack(fill='x', pady=(4, 8))
    buttons = []
    for code, title, explanation in MODES:
        button = ttk.Radiobutton(box, text=title, value=code, variable=variable)
        button.pack(anchor='w', pady=(2, 0))
        ttk.Label(box, text=explanation, style='AX.Subtitle.TLabel', wraplength=400).pack(anchor='w', padx=24)
        buttons.append(button)
    return tuple(buttons)


def run_context(package, mode):
    """Snapshot the selected package/mode, never the URL or consent data."""
    label = next((title for code, title, _ in MODES if code == mode), '지원되지 않는 모드')
    safe_package = package if package in ('STANDARD', 'DELUXE', 'PREMIUM') else '미지원 패키지'
    return f'{safe_package} · {label}'


class SettingsLock:
    """Disable editable widgets during a run; restore only prior states."""
    EDITABLE = (ttk.Entry, ttk.Combobox, ttk.Checkbutton, ttk.Radiobutton, ttk.Button)

    def __init__(self, parent):
        self.parent = parent
        self.snapshot = None

    def _widgets(self, parent):
        for child in parent.winfo_children():
            if isinstance(child, self.EDITABLE):
                yield child
            yield from self._widgets(child)

    def set_busy(self, busy):
        if busy:
            if self.snapshot is not None:
                return
            self.snapshot = [(widget, widget.instate(['disabled'])) for widget in self._widgets(self.parent)]
            for widget, _ in self.snapshot:
                widget.state(['disabled'])
        elif self.snapshot is not None:
            for widget, disabled in self.snapshot:
                if widget.winfo_exists():
                    widget.state(['disabled' if disabled else '!disabled'])
            self.snapshot = None

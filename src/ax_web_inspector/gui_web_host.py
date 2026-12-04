"""Offline reference UI host; the existing engine owns all site transport."""
import argparse
from pathlib import Path
import queue
import re
import threading
import time

from .gui import _run_worker, preflight
from .gui_web_summary import dashboard_summary
from .gui_web_history import list_reports, verified_report
from .report import MODES as REPORT_MODES
from .gui_actions import report_folder, open_report_folder, status_text
from .orchestrator_profile import allowed_packages, require_package
from .scope import ScanPlan, ScopeError

MODES = ('SYNTHETIC_ONLY', 'SCOPED_HTTP_PARTIAL', 'SCOPED_BROWSER_PARTIAL')
FIELDS = {'package', 'mode', 'url', 'pages', 'resources', 'approved', 'terms'}


def parse_start(data):
    if not isinstance(data, dict) or set(data) != FIELDS:
        raise ScopeError('INVALID_REQUEST')
    if any(type(data[k]) is not str or len(data[k]) > 16384 for k in ('package', 'mode', 'url', 'pages', 'resources')):
        raise ScopeError('INVALID_REQUEST')
    if any(type(data[k]) is not bool for k in ('approved', 'terms')):
        raise ScopeError('INVALID_REQUEST')
    package = require_package(data['package'])
    mode = data['mode']
    if mode not in MODES:
        raise ScopeError('MODE_DENIED')
    plan = None if mode == MODES[0] else ScanPlan(data['url'], data['approved'], data['terms'], tuple(data['pages'].split()), resources=tuple(data['resources'].split()))
    return package, mode, plan


class Session:
    def __init__(self, output):
        self.output = Path(output).resolve(strict=True)
        if not self.output.is_dir():
            raise ScopeError('OUTPUT_PARENT_INVALID')
        self.events = queue.Queue()
        self.progress = queue.Queue()
        self.stage = '준비'
        self.started = None
        self.cancelled = threading.Event()
        self.worker = None
        self.folder = None
        self.status = 'IDLE'
        self.summary = None
        self.count = 0
        self.history = None
        self.history_error = False
        self.loaded_history = False

    def refresh_history(self):
        try:
            self.history = list_reports(self.output)
            self.history_error = False
        except (OSError, RuntimeError, ValueError):
            self.history = {'records': [], 'limited': False}
            self.history_error = True

    def poll(self):
        while True:
            try:
                self.stage = self.progress.get_nowait()
            except queue.Empty:
                break
        if self.worker is not None:
            try:
                message = self.events.get_nowait()
            except queue.Empty:
                return self.snapshot()
            self.worker.join()
            self.worker = None
            self.status = message['status']
            self.folder = report_folder(message['folder'], self.output, self.status)
            result = message['result']
            if result is not None:
                self.count += 1
                self.summary = dashboard_summary(result)
            self.refresh_history()
        return self.snapshot()

    def snapshot(self):
        return {'busy': self.worker is not None, 'status': self.status, 'stage': self.stage if self.worker else '', 'elapsed': int(time.monotonic() - self.started) if self.worker and self.started is not None else 0, 'message': '취소 처리 중' if self.worker and self.cancelled.is_set() else '진단 및 보고서 생성 중' if self.worker else '실행 대기' if self.status == 'IDLE' else status_text(self.status, bool(self.folder)), 'summary': self.summary, 'count': self.count, 'report_ready': self.folder is not None, 'history': self.history, 'history_error': self.history_error, 'loaded_history': self.loaded_history}

    def command(self, action, data=None):
        if action == 'state' and data is None:
            if self.history is None and self.worker is None:
                self.refresh_history()
            return {'packages': list(allowed_packages()), **self.poll()}
        if action in ('refresh_history', 'load_history'):
            if self.worker is not None:
                raise ScopeError('RUN_BUSY')
            if action == 'refresh_history' and data is None:
                self.refresh_history()
                return self.snapshot()
            if action == 'load_history':
                folder, result = verified_report(self.output, data)
                self.summary = dashboard_summary(result)
                self.folder = folder
                self.status = REPORT_MODES[result['mode']][0]
                self.loaded_history = True
                return self.snapshot()
            raise ScopeError('INVALID_REQUEST')
        if action == 'cancel' and data is None:
            if self.worker is not None:
                self.cancelled.set()
            return self.snapshot()
        if action == 'open_report' and data is None:
            if self.worker is None and self.folder is not None:
                self.folder = report_folder(self.folder, self.output, self.status)
                if self.folder is not None:
                    open_report_folder(self.folder)
                    return self.snapshot()
            raise ScopeError('REPORT_NOT_VERIFIED')
        if action != 'start':
            raise ScopeError('INVALID_REQUEST')
        if self.worker is not None:
            raise ScopeError('RUN_BUSY')
        package, mode, plan = parse_start(data)
        self.cancelled.clear()
        self.folder = None
        self.summary = None
        self.status = 'RUNNING'
        self.loaded_history = False
        self.stage = '준비'
        self.started = time.monotonic()
        self.progress = queue.Queue()
        self.worker = threading.Thread(target=_run_worker, args=(self.events, self.cancelled, package, self.output, plan, mode, self.progress.put), daemon=False)
        try:
            self.worker.start()
        except (RuntimeError, OSError):
            self.worker = None
            self.status = 'WORKER_START_FAILED'
            raise ScopeError(self.status) from None
        return self.snapshot()

    def close(self):
        if self.worker is not None:
            self.cancelled.set()
            self.worker.join()
            self.worker = None


def attach(page, session):
    def dispatch(source, action, data=None):
        if source['page'] != page or source['frame'] != page.main_frame or page.url != 'about:blank':
            return {'error': 'INVALID_SOURCE'}
        try:
            return session.command(action, data)
        except ScopeError as exc:
            code = str(exc)
            return {'error': code if re.fullmatch('[A-Z_]{1,64}', code) else 'EXECUTION_FAILED'}
        except Exception:
            return {'error': 'EXECUTION_FAILED'}
    page.expose_binding('axHost', dispatch)


def main(argv=None):
    parser = argparse.ArgumentParser(description='AX Web Inspector local web UI development host')
    parser.add_argument('--output', required=True, help='Existing local output folder')
    args = parser.parse_args(argv)
    session = Session(args.output)
    from playwright.sync_api import Error, sync_playwright
    try:
        html = (Path(__file__).parent / 'gui_web' / 'index.html').read_text(encoding='utf-8')
        with sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path=preflight(), headless=False)
            try:
                context = browser.new_context(offline=True, service_workers='block', accept_downloads=False)
                context.route('**/*', lambda route: route.abort())
                page = context.new_page()
                context.on('page', lambda other: other.close() if other != page else None)
                attach(page, session)
                page.set_content(html, wait_until='load')
                while not page.is_closed() and browser.is_connected():
                    try:
                        page.wait_for_timeout(100)
                    except Error:
                        if not page.is_closed() and browser.is_connected():
                            raise
                        break
            finally:
                session.close()
                browser.close()
    finally:
        session.close()
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

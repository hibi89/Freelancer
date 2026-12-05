"""Offline reference UI host; the existing engine owns all site transport."""
import argparse
import asyncio
import json
from pathlib import Path
import queue
import re
import threading
import time

from .gui import _run_worker, preflight
from .browser_lifetime import finish_cleanup, managed_playwright
from .gui_web_summary import dashboard_summary
from .gui_web_evidence import evidence_rows, finding_detail
from urllib.parse import urlsplit
from .gui_web_asset import read_web_html
from .gui_web_finish import filter_findings, choose_output, _local_directory
from .gui_controls import guidance_for
from .gui_runtime import REMEDIES, runtime_information
from .gui_web_history import list_reports, verified_report
from .report import MODES as REPORT_MODES
from .gui_actions import report_folder, open_report_folder, status_text
from .orchestrator_profile import allowed_packages, require_package
from .scope import ScanPlan, ScopeError

MODES = ('SYNTHETIC_ONLY', 'SCOPED_HTTP_PARTIAL', 'SCOPED_BROWSER_PARTIAL', 'SYNTHETIC_BROWSER_FIXTURE')
FIELDS = {'package', 'mode', 'url', 'pages', 'resources', 'approved', 'terms'}


def parse_start(data, *, preview=False):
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
    plan = None if mode in ('SYNTHETIC_ONLY', 'SYNTHETIC_BROWSER_FIXTURE') else ScanPlan(data['url'], True if preview else data['approved'], True if preview else data['terms'], tuple(data['pages'].split()), resources=tuple(data['resources'].split()))
    return package, mode, plan


class Session:
    def __init__(self, output):
        self.output = _local_directory(Path(output).absolute())
        self.events = queue.Queue()
        self.progress = queue.Queue()
        self.stage = '준비'
        self.started = None
        self.cancelled = threading.Event()
        self.worker = None
        self.folder = None
        self.status = 'IDLE'
        self.summary = None
        self.findings = []
        self.result = None
        self.previewed = None
        self.count = 0
        self.history = None
        self.history_error = False
        self.loaded_history = False
        self.runtime = runtime_information()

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
                self.result = result
                self.findings = evidence_rows(result)
            self.refresh_history()
        return self.snapshot()

    def snapshot(self):
        return {'busy': self.worker is not None, 'status': self.status, 'stage': self.stage if self.worker else '', 'elapsed': int(time.monotonic() - self.started) if self.worker and self.started is not None else 0, 'message': '취소 처리 중' if self.worker and self.cancelled.is_set() else '진단 및 보고서 생성 중' if self.worker else '실행 대기' if self.status == 'IDLE' else status_text(self.status, bool(self.folder), self.summary.get('diagnosis') if self.summary else None), 'summary': self.summary, 'count': self.count, 'report_ready': self.folder is not None, 'runtime': dict(self.runtime), 'history': self.history, 'history_error': self.history_error, 'loaded_history': self.loaded_history, 'output': str(self.output), 'guidance': guidance_for(self.status, REMEDIES) if self.status not in ('IDLE', 'RUNNING') else ''}

    def command(self, action, data=None):
        if action == 'state' and data is None:
            if self.history is None and self.worker is None:
                self.refresh_history()
            return {'packages': list(allowed_packages()), **self.poll()}
        if action == 'preview_scope':
            if self.worker is not None:
                raise ScopeError('RUN_BUSY')
            self.previewed = None
            package, mode, plan = parse_start(data, preview=True)
            if plan is None:
                raise ScopeError('MODE_DENIED')
            self.previewed = (package, mode, plan)
            origin = urlsplit(plan.start)
            return {'scope_preview': {'package':package, 'mode':mode,
                'origin':origin.scheme+'://'+origin.netloc,
                'pages':list(plan.pages), 'resources':list(plan.resources),
                'max_requests':plan.max_requests, 'max_bytes':plan.max_bytes,
                'total_seconds':plan.total_seconds, 'request_seconds':plan.request_seconds,
                'min_interval_seconds':1}}
        if action == 'finding_detail':
            if self.worker is not None or self.result is None:
                raise ScopeError('RUN_BUSY' if self.worker is not None else 'NO_RESULT')
            return {'detail': finding_detail(self.result,data)}
        if action == 'filter_findings':
            if self.worker is not None or self.summary is None:
                raise ScopeError('RUN_BUSY' if self.worker is not None else 'NO_RESULT')
            return {'filter': filter_findings(self.findings, data)}
        if action == 'choose_output' and data is None:
            if self.worker is not None:
                raise ScopeError('RUN_BUSY')
            chosen = choose_output(self.output)
            if chosen is not None and chosen != self.output:
                self.output = chosen
                self.folder = None
                self.summary = None
                self.findings = []
                self.result = None
                self.previewed = None
                self.loaded_history = False
                self.status = 'IDLE'
                self.refresh_history()
            return self.snapshot()
        if action in ('refresh_history', 'load_history'):
            if self.worker is not None:
                raise ScopeError('RUN_BUSY')
            if action == 'refresh_history' and data is None:
                self.refresh_history()
                return self.snapshot()
            if action == 'load_history':
                folder, result = verified_report(self.output, data)
                self.summary = dashboard_summary(result)
                self.result = result
                self.findings = evidence_rows(result)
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
                try:
                    folder, result = verified_report(self.output, self.folder.name)
                    if REPORT_MODES[result['mode']][0] != self.status or self.summary is None or result['package'] != self.summary['package']:
                        raise ScopeError('REPORT_NOT_VERIFIED')
                except ScopeError:
                    self.folder = None
                    raise
                open_report_folder(folder)
                return self.snapshot()
            raise ScopeError('REPORT_NOT_VERIFIED')
        if action != 'start':
            raise ScopeError('INVALID_REQUEST')
        if self.worker is not None:
            raise ScopeError('RUN_BUSY')
        package, mode, plan = parse_start(data)
        if plan is not None and self.previewed != (package, mode, plan):
            raise ScopeError('SCOPE_PREVIEW_REQUIRED')
        self.previewed = None
        self.output = _local_directory(self.output)
        self.cancelled.clear()
        self.folder = None
        self.summary = None
        self.findings = []
        self.result = None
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
            code = code if re.fullmatch('[A-Z_]{1,64}', code) else 'EXECUTION_FAILED'
            return {'error': code, 'guidance': guidance_for(code, REMEDIES)}
        except Exception:
            return {'error': 'EXECUTION_FAILED'}
    return page.expose_binding('axHost', dispatch)


async def show_window(executable, html, session):
    try:
        async with managed_playwright(disposable_label='로컬 UI Chromium') as pw:
            browser = await pw.launch(executable_path=executable, headless=False, chromium_sandbox=True)
            context = None
            try:
                session.runtime = runtime_information(browser.version)
                context = await browser.new_context(offline=True, service_workers='block', accept_downloads=False)
                await context.route('**/*', lambda route: route.abort())
                page = await context.new_page()
                closed = asyncio.Event()
                page.on('close', lambda _: closed.set())
                browser.on('disconnected', lambda _: closed.set())
                if pw.driver is not None:
                    pw.driver.add_done_callback(lambda _: closed.set())

                async def close_popup(other):
                    if other != page:
                        await other.close()

                context.on('page', close_popup)
                await attach(page, session)
                await page.set_content(html, wait_until='load')
                if not page.is_closed() and browser.is_connected():
                    await closed.wait()
            finally:
                session.cancelled.set()
                try:
                    if context is not None and browser.is_connected():
                        await pw.cleanup(context.close(), '로컬 UI 컨텍스트')
                finally:
                    if pw.job is None:
                        await pw.close_browser(browser, '로컬 UI Chromium')
    finally:
        # The worker owns its scan processes and finishes their cleanup before
        # the app exits. Window teardown does not wait for the worker first.
        await finish_cleanup(asyncio.to_thread(session.close))


def startup_failure(code, *, notify=False):
    message = guidance_for(code, REMEDIES)
    print(json.dumps({'status': code, 'guidance': message, 'sale_approved': False}, ensure_ascii=True))
    # The default Windows desktop entry point has no persistent console.
    # Never silently fall back or ask for permission to bypass security.
    if notify:
        import os
        if os.name == 'nt':
            root = None
            try:
                import tkinter as tk
                from tkinter import messagebox
                root = tk.Tk()
                root.withdraw()
                messagebox.showerror('AX Web Inspector — 시작 실패', code+'\n'+message, parent=root)
            except Exception:
                pass  # Safe console JSON remains available.
            finally:
                if root is not None:
                    root.destroy()
    return 2


def main(argv=None):
    parser = argparse.ArgumentParser(
        description='AX Web Inspector local web UI development host',
        epilog='Launcher alternatives: --native-ui, --scan, --self-test, --self-test-full.')
    try:
        packages = allowed_packages()
    except ScopeError as exc:
        parser.error(str(exc))
    parser.epilog += ' Allowed packages: {' + ','.join(packages) + '}.'
    parser.add_argument('--output', help='Existing local output folder; otherwise choose one in the native dialog')
    args = parser.parse_args(argv)
    session = None
    try:
        html = read_web_html()
        executable = preflight()
        output = args.output if args.output is not None else choose_output(Path.home())
        if output is None:
            return 0
        session = Session(output)
        asyncio.run(show_window(executable, html, session))
        return 0
    except ScopeError as exc:
        code = str(exc)
        code = code if re.fullmatch('[A-Z_]{1,64}', code) else 'EXECUTION_FAILED'
        return startup_failure(code, notify=args.output is None)
    except Exception:
        return startup_failure('WEB_UI_START_FAILED', notify=args.output is None)
    finally:
        if session is not None:
            session.close()


if __name__ == '__main__':
    raise SystemExit(main())

"""Local development inspection UI. Full customer scanning remains locked."""
import argparse
import json
import os
from pathlib import Path
import queue
import re
import threading
import time

from .browser import FixtureResource
from .orchestrator import PACKAGES, inspect_fixture
from .report import export_report, validate_result
from .scope import ScanPlan, ScopeError
from .static_scan import inspect_browser, inspect_http, inspect_synthetic_browser
from .orchestrator_profile import allowed_packages, require_package
from .gui_actions import HELP, report_folder, open_report_folder
from .gui_runtime import REMEDIES, locate_chromium
from .gui_controls import SettingsLock, mount_modes, run_context, guidance_for


def preflight():
    return locate_chromium()


def run_demo(package, output, cancelled=lambda:False, *, progress=lambda _:None):
    if package not in PACKAGES:
        raise ScopeError('PACKAGE_DENIED')
    require_package(package)
    progress('런타임 사전 점검')
    exe=preflight()
    plan=ScanPlan('https://fixture.test/',True,True)
    fixture=b'<html><head><title>AX synthetic fixture</title></head><body><h1>Fixture</h1><div style="width:700px">overflow</div><img src="data:image/png;base64,AAAA"><script>throw new Error("fixture")</script></body></html>'
    progress('합성 Chromium 진단')
    result=inspect_fixture(package,plan,{plan.start:FixtureResource(fixture)},executable_path=exe,cancelled=cancelled)
    if cancelled():
        return {'status':'CANCELLED','result':None,'folder':None}
    progress('HTML / PDF / JSON 생성')
    result=validate_result(result)
    folder,manifest=export_report(result,output,executable_path=exe)
    if cancelled():
        return {'status':'CANCELLED_AFTER_EXPORT','result':None,'folder':str(folder)}
    return {'status':manifest['status'],'result':result,'folder':str(folder)}


def run_full_demo(package, output, *, progress=lambda _:None):
    """Exercise the frozen Chromium/Lighthouse/report path on memory-only HTML."""
    require_package(package)
    if not Path(output).is_dir():
        raise ScopeError('OUTPUT_PARENT_INVALID')
    progress('동봉 런타임 사전 점검')
    exe=preflight()
    if package in ('DELUXE', 'PREMIUM'):
        from .checks.performance_runner import preflight_lighthouse
        preflight_lighthouse()
    progress('외부 요청 없는 합성 Chromium 진단')
    result=inspect_synthetic_browser(package, executable_path=exe, progress=progress)
    progress('HTML / PDF / JSON 생성')
    result=validate_result(result)
    folder,manifest=export_report(result,output,executable_path=exe)
    return {'status':manifest['status'],'result':result,'folder':str(folder),'manifest':manifest}


def run_http_partial(package, output, plan, cancelled=lambda:False):
    return _run_scoped(package, output, plan, cancelled, browser=False)


def _run_scoped(package, output, plan, cancelled, *, browser, progress=lambda _:None):
    require_package(package)
    if cancelled():
        return {'status':'CANCELLED','result':None,'folder':None}
    progress('런타임 사전 점검')
    exe=preflight()
    if browser and package in ('DELUXE', 'PREMIUM'):
        from .checks.performance_runner import preflight_lighthouse
        preflight_lighthouse()
        if cancelled():
            return {'status':'CANCELLED','result':None,'folder':None}
    progress('승인 범위 Chromium 진단' if browser else '승인 범위 HTTP 진단')
    if browser:
        result = inspect_browser(package, plan, executable_path=exe, cancelled=cancelled, progress=progress)
    else:
        result = inspect_http(package, plan, cancelled=cancelled, progress=progress)
    if result['coverage']['cancelled'] or cancelled():
        return {'status':'CANCELLED','result':None,'folder':None}
    progress('HTML / PDF / JSON 생성')
    result=validate_result(result)
    folder,manifest=export_report(result,output,executable_path=exe)
    if cancelled():
        return {'status':'CANCELLED_AFTER_EXPORT','result':None,'folder':str(folder)}
    return {'status':manifest['status'],'result':result,'folder':str(folder)}


def _run_worker(events, cancelled, package, output, plan, mode, progress=lambda _:None):
    """Worker holds only data and synchronization objects, never Tk widgets."""
    try:
        if plan:
            result = _run_scoped(package, output, plan, cancelled.is_set, browser=mode == 'SCOPED_BROWSER_PARTIAL', progress=progress)
        else:
            result = run_demo(package, output, cancelled.is_set, progress=progress)
    except ScopeError as exc:
        reason = str(exc)
        status = reason if re.fullmatch(r'[A-Z_]{1,64}', reason) else 'EXECUTION_FAILED'
        result = {'status':status,'result':None,'folder':None}
    except Exception:
        result = {'status':'EXECUTION_FAILED','result':None,'folder':None}
    events.put(result)


class InspectorApp:
    def __init__(self, root):
        import tkinter as tk
        from tkinter import ttk, filedialog, messagebox
        from .gui_results import ResultDashboard
        from .gui_packages import mount_package_cards
        self.root=root
        self.filedialog=filedialog
        self.messagebox=messagebox
        self.report_parent=None
        self.saved_folder=None
        self.saved_status=None
        self.help_window=None
        self.events=queue.Queue()
        self.progress_events=queue.Queue()
        self.started=None
        self.stage='준비'
        self.cancelled=threading.Event()
        self.worker=None
        self.closed=False
        root.title('AX Web Inspector — 개발 검증')
        root.geometry('1240x780')
        root.minsize(650,480)
        from .gui_style import configure_style, scrollable_settings, bind_settings_focus
        from .gui_shell import reserve_footer, mount_tabs, adaptive_wrap, mount_workspace, mount_navigation
        configure_style(root)
        panel=ttk.Frame(root,padding=12)
        panel.pack(fill='both',expand=True)
        ttk.Label(panel,text='AX Web Inspector',style='AX.Title.TLabel').pack(anchor='w')
        ttk.Label(panel,text='웹사이트 진단 · 개발 검증용 / 판매 보류',style='AX.Subtitle.TLabel').pack(anchor='w',pady=(2,8))
        workspace,self.sidebar=mount_workspace(panel)
        self.tabs=ttk.Notebook(workspace)
        self.settings_tab=ttk.Frame(self.tabs)
        self.results_tab=ttk.Frame(self.tabs,padding=8)
        self.tabs.add(self.settings_tab,text='  01  진단 설정  ')
        self.tabs.add(self.results_tab,text='  02  진단 결과  ')
        footer=reserve_footer(workspace)
        self.settings_canvas,settings=scrollable_settings(self.settings_tab)
        self.package=tk.StringVar(value=allowed_packages()[-1])
        ttk.Label(settings,text='패키지',style='AX.Section.TLabel').pack(anchor='w')
        self.package_cards=mount_package_cards(settings,self.package,allowed_packages())
        self.package_hint=tk.StringVar()
        ttk.Label(settings,textvariable=self.package_hint,wraplength=560).pack(anchor='w',pady=(4,0))
        self.mode=tk.StringVar(value='SYNTHETIC_ONLY')
        self.url=tk.StringVar(value='')
        self.additional_pages=tk.StringVar(value='')
        self.additional_resources=tk.StringVar(value='')
        self.scope_preview=tk.StringVar(value='URL을 입력하면 검사 범위가 표시됩니다.')
        self.approved=tk.BooleanVar(value=False)
        self.terms_checked=tk.BooleanVar(value=False)
        ttk.Label(settings,text='진단 모드',style='AX.Section.TLabel').pack(anchor='w',pady=(8,0))
        self.mode_buttons=mount_modes(settings,self.mode)
        ttk.Label(settings,text='진단 URL (명시적 허가가 있는 공개 사이트만)').pack(anchor='w')
        ttk.Entry(settings,textvariable=self.url).pack(fill='x')
        ttk.Label(settings,text='추가 허가 URL (같은 출처, 공백으로 구분, 총 10페이지 이하)').pack(anchor='w')
        ttk.Entry(settings,textvariable=self.additional_pages).pack(fill='x')
        ttk.Label(settings,textvariable=self.scope_preview,wraplength=780).pack(anchor='w',pady=4)
        ttk.Label(settings,text='추가 허가 자원 URL (같은 출처, 공백 구분, 최대 40개)').pack(anchor='w')
        ttk.Entry(settings,textvariable=self.additional_resources).pack(fill='x',pady=(0,6))
        for field in (self.url,self.additional_pages,self.additional_resources,self.mode,self.package):
            field.trace_add('write',self.scope_changed)
        ttk.Checkbutton(settings,text='대상 URL 검사 권한 확인',variable=self.approved).pack(anchor='w')
        ttk.Checkbutton(settings,text='서비스 약관 및 읽기 전용 범위 확인',variable=self.terms_checked).pack(anchor='w')
        self.output=tk.StringVar(value='')
        line=ttk.Frame(settings);line.pack(fill='x',pady=8)
        ttk.Entry(line,textvariable=self.output).pack(side='left',fill='x',expand=True)
        ttk.Button(line,text='저장 폴더',command=self.choose).pack(side='left',padx=4)
        bind_settings_focus(self.settings_canvas,settings)
        self.settings_lock=SettingsLock(settings)
        line=ttk.Frame(footer);line.pack(fill='x')
        self.start_button=ttk.Button(line,text='개발 진단 실행',command=self.start,style='AX.Primary.TButton');self.start_button.pack(side='left')
        self.cancel_button=ttk.Button(line,text='취소 요청',command=self.cancel,state='disabled');self.cancel_button.pack(side='left',padx=8)
        self.open_button=ttk.Button(line,text='보고서 폴더 열기',command=self.open_saved,state='disabled');self.open_button.pack(side='left',padx=4)
        ttk.Button(line,text='도움말',command=self.show_help).pack(side='right')
        self.status=tk.StringVar(value='준비')
        status_label=ttk.Label(footer,textvariable=self.status,wraplength=600)
        status_label.pack(fill='x',pady=(6,2))
        adaptive_wrap(status_label,footer)
        self.runtime_hint=tk.StringVar(value='실행 전에 로컬 Chromium 설치 여부를 확인합니다. 자동 설치하지 않습니다.')
        hint_label=ttk.Label(footer,textvariable=self.runtime_hint,wraplength=600)
        hint_label.pack(fill='x',pady=(0,4))
        adaptive_wrap(hint_label,footer)
        self.progress_text=tk.StringVar(value='실행 전')
        ttk.Label(footer,textvariable=self.progress_text).pack(anchor='w',pady=(0,5))
        self.activity=ttk.Progressbar(footer,mode='indeterminate',length=120)
        self.activity.pack(fill='x',pady=(0,4))
        mount_tabs(self.tabs)
        self.navigation=mount_navigation(self.sidebar,self.tabs,self.settings_tab,self.results_tab)
        self.dashboard=ResultDashboard(self.results_tab)
        self.dashboard.pack(fill='both',expand=True)
        self.rows=self.dashboard.rows
        root.protocol('WM_DELETE_WINDOW',self.close)
        self.scope_changed()

    def scope_changed(self,*_):
        # Consent belongs to the exact current input, not a previous URL.
        self.approved.set(False);self.terms_checked.set(False)
        self.package_hint.set({'STANDARD':'접속 · 링크 · 리소스 오류', 'DELUXE':'SEO · 모바일 · 접근성 · 성능 · 구조', 'PREMIUM':'전체 진단 · 통합 점수 후보 · 개선 우선순위'}.get(self.package.get(),'지원되지 않는 패키지'))
        if self.mode.get()=='SYNTHETIC_ONLY':
            self.scope_preview.set('합성 개발 검증: 외부 HTTP 요청 없음');return
        try:
            plan=ScanPlan(self.url.get(),True,True,tuple(self.additional_pages.get().split()),resources=tuple(self.additional_resources.get().split()))
        except ScopeError as exc:
            self.scope_preview.set('범위 확인 필요: '+str(exc));return
        from urllib.parse import urlsplit
        self.scope_preview.set(f'허용 출처: {urlsplit(plan.start).netloc} · {len(plan.pages)}페이지 / {len(plan.resources)}자원 · 요청 간격 1초 이상 · 최대 {plan.max_requests}회 / {plan.total_seconds}초 / {plan.max_bytes//1048576}MiB')

    def choose(self):
        path=self.filedialog.askdirectory()
        if path:self.output.set(path)

    def show_help(self):
        from .gui_help import show_guide
        self.help_window=show_guide(self.root,self.help_window,HELP)

    def open_saved(self):
        folder=report_folder(self.saved_folder,self.report_parent,self.saved_status)
        if folder is None:
            self.open_button.config(state="disabled")
            self.messagebox.showerror("보고서", "저장된 보고서 폴더를 확인할 수 없습니다.", parent=self.root)
            return
        try:
            open_report_folder(folder)
        except OSError:
            self.messagebox.showerror("보고서", "파일 관리자를 열 수 없습니다.", parent=self.root)

    def start_failure(self, code, display=None):
        self.status.set(display or code)
        self.runtime_hint.set(guidance_for(code, REMEDIES))

    def start(self):
        if self.worker is not None:return
        package,output=self.package.get(),self.output.get()
        if not output or not Path(output).is_dir():
            self.start_failure('OUTPUT_PARENT_INVALID','저장 폴더를 선택하십시오');return
        try:
            require_package(package)
        except ScopeError as exc:
            self.start_failure(str(exc));return
        mode=self.mode.get()
        plan=None
        if mode in ('SCOPED_HTTP_PARTIAL', 'SCOPED_BROWSER_PARTIAL'):
            try:
                plan=ScanPlan(self.url.get(),self.approved.get(),self.terms_checked.get(),tuple(self.additional_pages.get().split()),resources=tuple(self.additional_resources.get().split()))
            except ScopeError as exc:
                self.start_failure(str(exc));return
        elif mode!='SYNTHETIC_ONLY':
            self.start_failure('MODE_DENIED');return
        if plan is not None:
            self.approved.set(False);self.terms_checked.set(False)
        try:
            report_parent=Path(output).resolve(strict=True)
        except (OSError, RuntimeError):
            self.start_failure('OUTPUT_PARENT_INVALID');return
        self.cancelled.clear()
        self.report_parent=report_parent
        self.saved_folder=None
        self.saved_status=None
        self.open_button.config(state="disabled")
        self.dashboard.set_result(None)
        self.tabs.select(self.results_tab)
        self.started=time.monotonic()
        self.stage='준비'
        self.active_context=run_context(package,mode)
        self.progress_text.set(f'{self.active_context} | 준비 · 0초')
        self.settings_lock.set_busy(True)
        self.start_button.config(state='disabled');self.cancel_button.config(state='normal')
        self.runtime_hint.set('로컬 런타임 사전 점검 및 진단을 수행합니다.')
        self.status.set('개발 진단 및 보고서 생성 중')
        self.activity.start(80)
        self.worker=threading.Thread(target=_run_worker,args=(self.events,self.cancelled,package,output,plan,mode,self.progress_events.put),daemon=False)
        try:
            self.worker.start()
        except (RuntimeError, OSError):
            self.worker=None
            self.activity.stop()
            self.started=None
            self.settings_lock.set_busy(False)
            self.start_button.config(state='normal');self.cancel_button.config(state='disabled')
            self.progress_text.set('실행 시작 실패')
            self.start_failure('WORKER_START_FAILED');return
        self.root.after(100,self.poll)

    def cancel(self):
        if self.worker is None:return
        self.cancelled.set();self.cancel_button.config(state='disabled');self.status.set('취소 요청됨 — 현재 작업 종료 후 처리')

    def poll(self):
        while True:
            try:self.stage=self.progress_events.get_nowait()
            except queue.Empty:break
        elapsed=max(0,int(time.monotonic()-self.started)) if self.started is not None else 0
        stage='취소 처리 중' if self.cancelled.is_set() else self.stage
        self.progress_text.set(f'{self.active_context} | {stage} · 경과 {elapsed}초')
        try:message=self.events.get_nowait()
        except queue.Empty:
            self.root.after(100,self.poll);return
        # The result is queued as the worker's final operation. Join before
        # releasing or destroying any GUI state.
        if self.worker is not None:
            self.worker.join()
            self.worker=None
        self.activity.stop()
        self.settings_lock.set_busy(False)
        if self.closed:
            self.root.destroy();return
        result=message['result']
        self.dashboard.set_result(result)
        self.saved_status=message["status"]
        self.saved_folder=report_folder(message["folder"],self.report_parent,self.saved_status)
        self.open_button.config(state="normal" if self.saved_folder else "disabled")
        self.progress_text.set(f'{self.active_context} | 실행 종료 · 경과 {elapsed}초')
        self.started=None
        from .gui_actions import status_text
        self.status.set(status_text(message['status'], bool(self.saved_folder)))
        self.runtime_hint.set(guidance_for(message['status'], REMEDIES))
        self.start_button.config(state='normal');self.cancel_button.config(state='disabled')

    def close(self):
        if self.worker is not None:
            self.closed=True;self.cancel();return
        self.root.destroy()


def main(argv=None):
    parser=argparse.ArgumentParser(description='AX Web Inspector synthetic development runner')
    tests=parser.add_mutually_exclusive_group()
    tests.add_argument('--self-test',action='store_true')
    tests.add_argument('--self-test-full',action='store_true',
                       help='Run bundled Chromium and Lighthouse on in-memory HTML; no site requests')
    parser.add_argument('--package',choices=allowed_packages(),default=allowed_packages()[-1])
    parser.add_argument('--output')
    args=parser.parse_args(argv)
    if args.self_test_full:
        if not args.output:parser.error('--output is required')
        try:
            result=run_full_demo(args.package,args.output)
        except ScopeError as exc:
            print(json.dumps({'status':str(exc),'sale_approved':False},ensure_ascii=False));return 2
        except Exception:
            print(json.dumps({'status':'EXECUTION_FAILED','sale_approved':False},ensure_ascii=False));return 2
        scan=result['result']
        runs=scan.get('lighthouse_runs',[])
        from .checks.performance_status import complete_lab_runs, metric_coverage
        from .score_policy import LAB_TARGETS
        measured=complete_lab_runs(runs, scan['page_count']) if args.package in ('DELUXE','PREMIUM') else True
        report=result['manifest']
        status=result['status']
        payload={'status':status,'package':args.package,'mode':'SYNTHETIC_BROWSER_FIXTURE',
                 'browser_failures':scan['coverage']['failures'],'lighthouse_runs':[
                     {'status':run['status'],'reason':run['reason'],
                      'version':run['evidence']['version'] if run['evidence'] else None,
                      'chromium_version':run['evidence']['chromium_version'] if run['evidence'] else None,
                      'measured_metrics':len(metric_coverage(run)),
                      'missing_metrics':[key for key in LAB_TARGETS if key not in metric_coverage(run)],
                      'blocked_requests':run['blocked_requests'],
                      'network_errors':run['network_errors'],
                      'http_errors':run['http_errors']} for run in runs],
                 'report_files':report['files'],'folder':result['folder'],'sale_approved':False}
        print(json.dumps(payload,ensure_ascii=False))
        succeeded=(status=='PARTIAL_SYNTHETIC_BROWSER_REPORT_SAVED' and
                   not scan['coverage']['failures'] and not scan['coverage']['cancelled'] and
                   scan['coverage']['received']==1 and measured)
        return 0 if succeeded else 2
    if args.self_test:
        if not args.output:parser.error('--output is required')
        try:result=run_demo(args.package,args.output)
        except Exception:
            print(json.dumps({'status':'EXECUTION_FAILED','sale_approved':False}));return 2
        print(json.dumps({'status':result['status'],'folder':result['folder'],'sale_approved':False},ensure_ascii=False))
        return 0 if result['status']=='PARTIAL_SYNTHETIC_REPORT_SAVED' else 2
    import tkinter as tk
    root=tk.Tk();InspectorApp(root);root.mainloop();return 0


if __name__=='__main__':
    raise SystemExit(main())

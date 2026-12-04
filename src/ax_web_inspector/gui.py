"""Local development inspection UI. Full customer scanning remains locked."""
import argparse
import importlib.util
import json
import os
from pathlib import Path
import queue
import re
import shutil
import threading
import sys

from .browser import FixtureResource
from .orchestrator import PACKAGES, inspect_fixture
from .report import export_report
from .scope import ScanPlan, ScopeError
from .static_scan import inspect_browser, inspect_http
from .orchestrator_profile import allowed_packages, require_package


def preflight():
    if importlib.util.find_spec('playwright') is None:
        raise ScopeError('PLAYWRIGHT_MISSING')
    executable = os.environ.get('AX_CHROMIUM') or shutil.which('chromium')
    if not executable and getattr(sys, 'frozen', False):
        bundled = Path(sys.executable).resolve().parent / 'runtime' / 'chromium' / 'chrome.exe'
        if bundled.is_file():
            executable = str(bundled)
    if executable and not Path(executable).is_file():
        raise ScopeError('CHROMIUM_PATH_INVALID')
    # No downloads or installations. Bundled Playwright Chromium may be used.
    return executable


def run_demo(package, output, cancelled=lambda:False):
    if package not in PACKAGES:
        raise ScopeError('PACKAGE_DENIED')
    require_package(package)
    exe=preflight()
    plan=ScanPlan('https://fixture.test/',True,True)
    fixture=b'<html><head><title>AX synthetic fixture</title></head><body><h1>Fixture</h1><div style="width:700px">overflow</div><img src="data:image/png;base64,AAAA"><script>throw new Error("fixture")</script></body></html>'
    result=inspect_fixture(package,plan,{plan.start:FixtureResource(fixture)},executable_path=exe,cancelled=cancelled)
    if cancelled():
        return {'status':'CANCELLED','result':None,'folder':None}
    folder,manifest=export_report(result,output,executable_path=exe)
    if cancelled():
        return {'status':'CANCELLED_AFTER_EXPORT','result':None,'folder':str(folder)}
    return {'status':manifest['status'],'result':result,'folder':str(folder)}


def run_http_partial(package, output, plan, cancelled=lambda:False):
    return _run_scoped(package, output, plan, cancelled, browser=False)


def _run_scoped(package, output, plan, cancelled, *, browser):
    require_package(package)
    if cancelled():
        return {'status':'CANCELLED','result':None,'folder':None}
    exe=preflight()
    if browser:
        result = inspect_browser(package, plan, executable_path=exe, cancelled=cancelled)
    else:
        result = inspect_http(package, plan, cancelled=cancelled)
    if result['coverage']['cancelled'] or cancelled():
        return {'status':'CANCELLED','result':None,'folder':None}
    folder,manifest=export_report(result,output,executable_path=exe)
    if cancelled():
        return {'status':'CANCELLED_AFTER_EXPORT','result':None,'folder':str(folder)}
    return {'status':manifest['status'],'result':result,'folder':str(folder)}


def _run_worker(events, cancelled, package, output, plan, mode):
    """Worker holds only data and synchronization objects, never Tk widgets."""
    try:
        if plan:
            result = _run_scoped(package, output, plan, cancelled.is_set, browser=mode == 'SCOPED_BROWSER_PARTIAL')
        else:
            result = run_demo(package, output, cancelled.is_set)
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
        from tkinter import ttk, filedialog
        self.root=root
        self.filedialog=filedialog
        self.events=queue.Queue()
        self.cancelled=threading.Event()
        self.worker=None
        self.closed=False
        root.title('AX Web Inspector — 개발 검증')
        root.geometry('850x780')
        panel=ttk.Frame(root,padding=16)
        panel.pack(fill='both',expand=True)
        ttk.Label(panel,text='AX Web Inspector',font=('TkDefaultFont',18,'bold')).pack(anchor='w')
        ttk.Label(panel,text='개발 검증용 · 전체 웹 진단 및 판매 기능 보류').pack(anchor='w',pady=(4,12))
        self.package=tk.StringVar(value=allowed_packages()[-1])
        ttk.Combobox(panel,textvariable=self.package,values=allowed_packages(),state='readonly').pack(anchor='w')
        self.mode=tk.StringVar(value='SYNTHETIC_ONLY')
        self.url=tk.StringVar(value='')
        self.additional_pages=tk.StringVar(value='')
        self.additional_resources=tk.StringVar(value='')
        self.scope_preview=tk.StringVar(value='URL을 입력하면 검사 범위가 표시됩니다.')
        self.approved=tk.BooleanVar(value=False)
        self.terms_checked=tk.BooleanVar(value=False)
        ttk.Combobox(panel,textvariable=self.mode,values=['SYNTHETIC_ONLY','SCOPED_HTTP_PARTIAL','SCOPED_BROWSER_PARTIAL'],state='readonly').pack(anchor='w',pady=4)
        ttk.Label(panel,text='진단 URL (명시적 허가가 있는 공개 사이트만)').pack(anchor='w')
        ttk.Entry(panel,textvariable=self.url).pack(fill='x')
        ttk.Label(panel,text='추가 허가 URL (같은 출처, 공백으로 구분, 총 10페이지 이하)').pack(anchor='w')
        ttk.Entry(panel,textvariable=self.additional_pages).pack(fill='x')
        ttk.Label(panel,textvariable=self.scope_preview,wraplength=780).pack(anchor='w',pady=4)
        ttk.Label(panel,text='추가 허가 자원 URL (같은 출처, 공백 구분, 최대 40개)').pack(anchor='w')
        ttk.Entry(panel,textvariable=self.additional_resources).pack(fill='x')
        for field in (self.url,self.additional_pages,self.additional_resources,self.mode,self.package):
            field.trace_add('write',self.scope_changed)
        ttk.Checkbutton(panel,text='대상 URL 검사 권한 확인',variable=self.approved).pack(anchor='w')
        ttk.Checkbutton(panel,text='서비스 약관 및 읽기 전용 범위 확인',variable=self.terms_checked).pack(anchor='w')
        self.output=tk.StringVar(value='')
        line=ttk.Frame(panel);line.pack(fill='x',pady=8)
        ttk.Entry(line,textvariable=self.output).pack(side='left',fill='x',expand=True)
        ttk.Button(line,text='저장 폴더',command=self.choose).pack(side='left',padx=4)
        line=ttk.Frame(panel);line.pack(fill='x')
        self.start_button=ttk.Button(line,text='개발 진단 실행',command=self.start);self.start_button.pack(side='left')
        self.cancel_button=ttk.Button(line,text='취소 요청',command=self.cancel,state='disabled');self.cancel_button.pack(side='left',padx=8)
        self.status=tk.StringVar(value='준비')
        ttk.Label(panel,textvariable=self.status).pack(anchor='w',pady=10)
        self.rows=ttk.Treeview(panel,columns=('req','rule','outcome','count'),show='headings')
        for col,title,width in [('req','REQ',70),('rule','검사 규칙',360),('outcome','결과',100),('count','건수',60)]:
            self.rows.heading(col,text=title);self.rows.column(col,width=width)
        self.rows.pack(fill='both',expand=True)
        root.protocol('WM_DELETE_WINDOW',self.close)

    def scope_changed(self,*_):
        # Consent belongs to the exact current input, not a previous URL.
        self.approved.set(False);self.terms_checked.set(False)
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

    def start(self):
        if self.worker and self.worker.is_alive():return
        package,output=self.package.get(),self.output.get()
        if not output or not Path(output).is_dir():
            self.status.set('저장 폴더를 선택하십시오');return
        try:
            require_package(package)
        except ScopeError as exc:
            self.status.set(str(exc));return
        mode=self.mode.get()
        plan=None
        if mode in ('SCOPED_HTTP_PARTIAL', 'SCOPED_BROWSER_PARTIAL'):
            try:
                plan=ScanPlan(self.url.get(),self.approved.get(),self.terms_checked.get(),tuple(self.additional_pages.get().split()),resources=tuple(self.additional_resources.get().split()))
            except ScopeError as exc:
                self.status.set(str(exc));return
        elif mode!='SYNTHETIC_ONLY':
            self.status.set('MODE_DENIED');return
        if plan is not None:
            self.approved.set(False);self.terms_checked.set(False)
        self.cancelled.clear()
        self.rows.delete(*self.rows.get_children())
        self.start_button.config(state='disabled');self.cancel_button.config(state='normal')
        self.status.set('개발 진단 및 보고서 생성 중')
        self.worker=threading.Thread(target=_run_worker,args=(self.events,self.cancelled,package,output,plan,mode),daemon=False);self.worker.start()
        self.root.after(100,self.poll)

    def cancel(self):
        self.cancelled.set();self.status.set('취소 요청됨 — 현재 브라우저 작업 종료 후 처리')

    def poll(self):
        try:message=self.events.get_nowait()
        except queue.Empty:
            self.root.after(100,self.poll);return
        # The result is queued as the worker's final operation. Join before
        # releasing or destroying any GUI state.
        if self.worker is not None:
            self.worker.join()
            self.worker=None
        if self.closed:
            self.root.destroy();return
        result=message['result']
        if result:
            for f in result['findings']:
                self.rows.insert('', 'end',values=(f['req'],f['rule'],f['outcome'],f['count']))
        self.status.set(message['status']+(' | '+message['folder'] if message['folder'] else ''))
        self.start_button.config(state='normal');self.cancel_button.config(state='disabled')

    def close(self):
        if self.worker and self.worker.is_alive():
            self.closed=True;self.cancel();return
        self.root.destroy()


def main(argv=None):
    parser=argparse.ArgumentParser(description='AX Web Inspector synthetic development runner')
    parser.add_argument('--self-test',action='store_true')
    parser.add_argument('--package',choices=allowed_packages(),default=allowed_packages()[-1])
    parser.add_argument('--output')
    args=parser.parse_args(argv)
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

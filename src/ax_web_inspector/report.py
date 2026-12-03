"""Local synthetic-report export. Never accepts raw page HTML as report markup."""
import hashlib
import html
import json
from pathlib import Path
import re
from uuid import uuid4

from .scope import ScopeError
from .orchestrator import PACKAGES

OUTCOMES = {'PASS','FAIL','WARN','NOT_RUN','ERROR'}
SEVERITIES = {'HIGH','MEDIUM','INFO'}


def validate_result(result):
    if result.get('schema_version') != 1 or result.get('mode') != 'SYNTHETIC_ONLY' or result.get('package') not in PACKAGES or result.get('status') != 'PARTIAL' or result.get('score') is not None:
        raise ScopeError('RESULT_NOT_SUPPORTED')
    count = result.get('page_count')
    if type(count) is not int or not 1 <= count <= 10:
        raise ScopeError('RESULT_PAGE_COUNT')
    rows = result.get('findings')
    if not isinstance(rows,list) or len(rows)>5000:
        raise ScopeError('RESULT_FINDINGS')
    clean = []
    for row in rows:
        if not isinstance(row,dict) or set(row)!={'req','rule','page','outcome','severity','count','viewport'}:
            raise ScopeError('RESULT_ROW')
        if (row['req'] not in PACKAGES[result['package']] or not isinstance(row['rule'],str) or not re.fullmatch(r'[a-z0-9_]{1,64}',row['rule']) or row['outcome'] not in OUTCOMES or row['severity'] not in SEVERITIES or type(row['page']) is not int or not -1 <= row['page'] < count or type(row['count']) is not int or not 0 <= row['count'] <= 10000000 or row['viewport'] not in ('','1280x720','390x844')):
            raise ScopeError('RESULT_ROW')
        clean.append(dict(row))
    edges=[]
    for edge in result.get('edges',[]):
        if not isinstance(edge,(tuple,list)) or len(edge)!=2 or any(type(x) is not int or not 0 <= x < count for x in edge):
            raise ScopeError('RESULT_EDGE')
        edges.append(list(edge))
    return {'schema_version':1,'mode':'SYNTHETIC_ONLY','package':result['package'],'status':'PARTIAL','score':None,'page_count':count,'findings':clean,'edges':edges,'limitations':['합성 검증 전용','실사이트 브라우저 격리 미검증','Lighthouse 미실행','전체 접근성 및 고객 구매 권한 미검증']}


def render_html(result):
    r=validate_result(result)
    e=lambda x:html.escape(str(x),quote=True)
    rows=''.join('<tr>'+''.join('<td>'+e(f[k])+'</td>' for k in ('req','rule','page','viewport','outcome','severity','count'))+'</tr>' for f in r['findings'])
    edges=', '.join(e(a)+' → '+e(b) for a,b in r['edges']) or '없음 또는 미측정'
    counts=' · '.join(e(k)+': '+str(sum(f['outcome']==k for f in r['findings'])) for k in ('PASS','FAIL','WARN','NOT_RUN','ERROR'))
    limitations=''.join('<li>'+e(x)+'</li>' for x in r['limitations'])
    return '<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta http-equiv="Content-Security-Policy" content="default-src \'none\'; style-src \'unsafe-inline\'"><title>AX Web Inspector</title><style>@page{size:A4;margin:14mm}body{font:13px sans-serif;color:#192536;margin:24px}h1{font-size:24px}table{border-collapse:collapse;width:100%;table-layout:fixed}th,td{border:1px solid #b9c6d3;padding:6px;overflow-wrap:anywhere}th{background:#edf2f7}tr{break-inside:avoid}thead{display:table-header-group}.warning{padding:10px;border:1px solid #b55;color:#922}</style></head><body><h1>AX Web Inspector</h1><p class="warning">합성 검증 전용 — 실제 고객 사이트 진단 보고서가 아닙니다. 종합 점수: INCOMPLETE</p><h2>'+e(r['package'])+'</h2><p>'+counts+'</p><p>페이지 수: '+str(r['page_count'])+' / 상태: PARTIAL</p><h2>검사 결과</h2><table><thead><tr><th>REQ</th><th>검사 규칙</th><th>페이지 ID(0부터)</th><th>화면</th><th>결과</th><th>중요도</th><th>건수</th></tr></thead><tbody>'+rows+'</tbody></table><h2>관찰된 링크 관계(0부터)</h2><p>'+edges+'</p><h2>제한</h2><ul>'+limitations+'</ul></body></html>'


def _pdf(markup, path, executable_path):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        options={'headless':True}
        if executable_path:
            options['executable_path']=executable_path
        browser=pw.chromium.launch(**options)
        try:
            context=browser.new_context(offline=True,service_workers='block',java_script_enabled=False,accept_downloads=False)
            try:
                context.route('**/*',lambda route:route.abort())
                page=context.new_page()
                page.set_content(markup,wait_until='load',timeout=10000)
                page.pdf(path=str(path),format='A4',print_background=True,prefer_css_page_size=True)
            finally:
                context.close()
        finally:
            browser.close()
    with path.open('rb') as f:
        if f.read(5)!=b'%PDF-':
            raise ScopeError('PDF_INVALID')


def export_report(result, parent, *, executable_path=None):
    r=validate_result(result)
    markup=render_html(r)
    root=Path(parent).resolve(strict=True)
    if not root.is_dir():
        raise ScopeError('OUTPUT_PARENT_INVALID')
    run=root/('axwi-'+uuid4().hex)
    run.mkdir(exist_ok=False)
    files={}
    try:
        for name,data in [('index.html',markup.encode('utf-8')),('result.json',json.dumps(r,ensure_ascii=False,indent=2).encode('utf-8'))]:
            with (run/name).open('xb') as f:
                f.write(data)
        _pdf(markup,run/'report.pdf',executable_path)
        for name in ('index.html','result.json','report.pdf'):
            files[name]=hashlib.sha256((run/name).read_bytes()).hexdigest()
        manifest={'status':'PARTIAL_SYNTHETIC_REPORT_SAVED','files':files,'sale_approved':False}
    except Exception:
        manifest={'status':'REPORT_EXPORT_FAILED','files':{},'sale_approved':False}
    with (run/'manifest.json').open('x',encoding='utf-8') as f:
        json.dump(manifest,f,ensure_ascii=False,indent=2)
    return run,manifest

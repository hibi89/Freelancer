"""Local partial-report export. Never accepts raw page HTML as report markup."""
import hashlib
import html
import json
import os
from pathlib import Path
import re
from uuid import uuid4

from .scope import ScopeError
from .report_paths import local_directory
from .orchestrator import PACKAGES
from .orchestrator_profile import require_package
from .orchestrator_priority import improvement_plan
from .orchestrator_score import attach_score
from .checks.performance_report import clean_imported_evidence, clean_lab_runs
from .checks.performance_status import metric_coverage
from .checks.lab_findings import reconcile_lab_findings
from .score_policy import LAB_TARGETS
from .report_evidence import clean_evidence
from .report_context import clean_context, context_html
from .report_layout import render_layout
from .report_trace import check_trace
from .link_evidence import clean_links, link_html
from .ui_evidence import clean_ui_evidence, ui_evidence_html
from .site_evidence import clean_seo, seo_html, paths_html
from .report_contract import clean_edges, score_slots_html, report_manifest

OUTCOMES = {'PASS','FAIL','WARN','NOT_RUN','ERROR'}
SEVERITIES = {'HIGH','MEDIUM','INFO'}
MODES = {
    'SYNTHETIC_ONLY': ('PARTIAL_SYNTHETIC_REPORT_SAVED', '합성 검증 전용',
                       '합성 검증 전용 — 실제 고객 사이트 진단 보고서가 아닙니다.'),
    'SYNTHETIC_BROWSER_FIXTURE': ('PARTIAL_SYNTHETIC_BROWSER_REPORT_SAVED',
                                  '메모리 합성 응답으로 Chromium 및 Lighthouse 실행; 외부 사이트에 접속하지 않았습니다.',
                                  '오프라인 합성 Chromium/Lighthouse 검증 — 실제 고객 사이트 진단 보고서가 아닙니다.'),
    'SCOPED_HTTP_PARTIAL': ('PARTIAL_HTTP_REPORT_SAVED', '승인된 HTTP 정적 검사만 수행; 브라우저 동작 미측정',
                            'HTTP 정적 부분 진단 — 브라우저·성능·전체 접근성 미검증.'),
    'SCOPED_BROWSER_PARTIAL': ('PARTIAL_BROWSER_REPORT_SAVED', '승인된 응답으로 Chromium 동작 관측. 범위 밖 요청과 하위 자원 리디렉션은 차단.',
                               '승인 범위 Chromium 부분 진단'),
}


def validate_result(result):
    if result.get('schema_version') != 1 or result.get('mode') not in MODES or result.get('package') not in PACKAGES or result.get('status') != 'PARTIAL' or result.get('score') is not None:
        raise ScopeError('RESULT_NOT_SUPPORTED')
    require_package(result['package'])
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
    try:
        edges=clean_edges(result.get('edges', []), count, result['package'])
    except ValueError as exc:
        raise ScopeError(str(exc)) from None
    mode=result['mode']
    limitations = [MODES[mode][1], '전체 접근성 및 고객 구매 권한 미검증']
    if result['package'] in ('DELUXE', 'PREMIUM'):
        limitations.append('겹침·잘림·대비는 제한된 DOM 표본의 후보 검사이며 복잡한 배경, 화면 가림, 전체 WCAG 적합성을 판단하지 않습니다.')
    if mode == 'SYNTHETIC_BROWSER_FIXTURE':
        limitations.append('메모리 합성 응답만 사용; 실제 도메인·사이트에 요청하지 않았습니다.')
    elif mode == 'SCOPED_BROWSER_PARTIAL':
        limitations.append('Chromium 프로세스 단위 네트워크 제어 적용. OS 수준 격리 미검증.')
    else:
        limitations.extend(['실사이트 브라우저 격리 미검증', 'Lighthouse 미실행'])
    clean_result={'schema_version':1,'mode':mode,'package':result['package'],'status':'PARTIAL','score':None,'page_count':count,'findings':clean,'edges':edges,'limitations':limitations}
    if mode != 'SYNTHETIC_ONLY':
        c=result.get('coverage')
        if not isinstance(c,dict) or set(c)!={'requested','received','cancelled','failures'} or type(c['requested']) is not int or c['requested']!=count or type(c['received']) is not int or not 0<=c['received']<=count or type(c['cancelled']) is not bool or not isinstance(c['failures'],list) or len(c['failures'])>count:
            raise ScopeError('RESULT_COVERAGE')
        failures=[]
        for f in c['failures']:
            if not isinstance(f,dict) or set(f)!={'page','reason'} or type(f['page']) is not int or not 0<=f['page']<count or not isinstance(f['reason'],str) or not re.fullmatch(r'[A-Z_]{1,64}',f['reason']):
                raise ScopeError('RESULT_FAILURE')
            failures.append(dict(f))
        clean_result['coverage']={'requested':count,'received':c['received'],'cancelled':c['cancelled'],'failures':failures}
    if 'http_evidence' in result:
        if mode in ('SYNTHETIC_ONLY', 'SYNTHETIC_BROWSER_FIXTURE'):
            raise ScopeError('EVIDENCE_MODE_DENIED')
        clean_result['http_evidence']=clean_evidence(result['http_evidence'],count,clean_result['coverage']['received'])
    if 'link_evidence' in result:
        if result['package'] not in ('STANDARD', 'PREMIUM'):
            raise ScopeError('LINK_EVIDENCE_PACKAGE_DENIED')
        try:
            links = clean_links(result['link_evidence'], count, clean_result.get('http_evidence'))
        except ValueError as exc:
            raise ScopeError(str(exc)) from None
        if result['package'] == 'PREMIUM' and {(x['source'], x['target']) for x in links} != {tuple(x) for x in edges}:
            raise ScopeError('LINK_EVIDENCE_GRAPH_CONFLICT')
        clean_result['link_evidence'] = links
    if 'ui_evidence' in result:
        if result['package'] not in ('DELUXE', 'PREMIUM'):
            raise ScopeError('UI_EVIDENCE_PACKAGE_DENIED')
        try:
            clean_result['ui_evidence'] = clean_ui_evidence(result['ui_evidence'], count, clean)
        except ValueError as exc:
            raise ScopeError(str(exc)) from None
    if 'seo_evidence' in result:
        if result['package'] not in ('DELUXE', 'PREMIUM'):
            raise ScopeError('SEO_EVIDENCE_PACKAGE_DENIED')
        try:
            clean_result['seo_evidence'] = clean_seo(result['seo_evidence'], count, clean)
        except ValueError as exc:
            raise ScopeError(str(exc)) from None
    if 'scan_context' in result:
        if mode == 'SYNTHETIC_BROWSER_FIXTURE': raise ScopeError('SCAN_CONTEXT_INVALID')
        clean_result['scan_context'] = clean_context(result['scan_context'], count, mode)
    if 'imported_lighthouse' in result:
        if mode!='SCOPED_HTTP_PARTIAL' or result['package'] not in ('DELUXE','PREMIUM'):
            raise ScopeError('LIGHTHOUSE_PACKAGE_DENIED')
        clean_result['imported_lighthouse']=clean_imported_evidence(result['imported_lighthouse'],count)
    if mode in ('SCOPED_BROWSER_PARTIAL', 'SYNTHETIC_BROWSER_FIXTURE') and result['package'] in ('DELUXE', 'PREMIUM'):
        clean_result['lighthouse_runs'] = clean_lab_runs(result.get('lighthouse_runs'), count)
        clean = reconcile_lab_findings(clean, clean_result['lighthouse_runs'])
        clean_result['findings'] = clean
    elif 'lighthouse_runs' in result:
        raise ScopeError('LIGHTHOUSE_PACKAGE_DENIED')
    if result['package'] == 'PREMIUM':
        clean_result['improvement_plan'] = improvement_plan(clean)
        attach_score(clean_result)
    # Recompute references from validated data, never accept supplied trace fields.
    clean_result['check_trace'] = check_trace(clean_result)
    return clean_result


def _lighthouse_html(lr, e):
    metric_rows=''.join('<tr><td>'+e(m['id'])+'</td><td>'+e(m['value'] if m['value'] is not None else '미측정')+'</td><td>'+e(m['unit'])+'</td><td>'+e(m['status'])+'</td></tr>' for m in lr['metrics'])
    audit_rows=''.join('<li>'+e(a['id'])+': '+e(a['status'])+'</li>' for a in lr['accessibility'])
    conditions = '페이지 ID '+e(lr['page'])+' · 버전 '+e(lr['version'])+' · '+e(lr['observed_at'])+' · '+e(lr['form_factor'])+' / '+e(lr['throttling_method'])
    if lr['source'] == 'SCOPED_CHROMIUM_LAB':
        conditions += ' · Chromium '+e(lr['chromium_version'])+' · '+e('×'.join(map(str, lr['viewport'])))+' / DPR '+e(lr['device_scale_factor'])
    return '<p>'+conditions+'</p><table><thead><tr><th>지표</th><th>값</th><th>단위</th><th>상태</th></tr></thead><tbody>'+metric_rows+'</tbody></table><ul>'+audit_rows+'</ul>'


def render_html(result):
    from .diagnosis_status import diagnosis_status
    r=validate_result(result)
    e=lambda x:html.escape(str(x),quote=True)
    warning=MODES[r['mode']][2]
    provenance=''
    if 'http_evidence' in r:
        ev=r['http_evidence']
        evidence_rows=''.join('<tr><td>'+e(p['page'])+'</td><td>'+e(p['url_sha256'])+'</td><td>'+e(p['status'] if p['status'] is not None else '미측정')+'</td><td>'+e(p['final_page'] if p['final_page'] is not None else '미측정')+'</td><td>'+e(p['observed_at'] or '미측정')+'</td></tr>' for p in ev['pages'])
        provenance='<h2>HTTP 실행 근거</h2><p>실행 ID: '+e(ev['run_id'])+' · '+e(ev['engine'])+'</p><p>시작: '+e(ev['started_at'])+' / 종료: '+e(ev['finished_at'])+'</p><p>페이지 ID는 승인 입력 순서(0부터)입니다. URL 원문 대신 SHA-256 식별값을 기록합니다. 이 값은 익명성 또는 외부 검증을 보장하지 않습니다.</p><table><thead><tr><th>페이지</th><th>URL 식별값</th><th>HTTP 상태</th><th>최종 페이지 ID</th><th>관측 시각</th></tr></thead><tbody>'+evidence_rows+'</tbody></table>'
    elif r['mode']=='SYNTHETIC_BROWSER_FIXTURE':
        provenance='<p>메모리 합성 자료 · 실제 사이트 HTTP 근거는 기록하지 않습니다.</p>'
    elif r['mode']!='SYNTHETIC_ONLY':
        provenance='<p>실행 근거 메타데이터 미제공 (이전 형식).</p>'
    if any(f['rule'].startswith('approved_resource_') for f in r['findings']):
        provenance += '<p>approved_resource_N은 승인 자원 입력 순서(0부터)입니다. GET/HEAD 관측 및 HTTP 상태, 정책 차단, 연결 실패를 구분하며 원문 주소는 저장하지 않습니다. 반복 렌더링이나 캐시 응답 재사용은 별도 네트워크 전송 횟수를 뜻하지 않습니다.</p>'
    if 'scan_context' in r:
        provenance += context_html(r['scan_context'])
    if 'link_evidence' in r:
        provenance += link_html(r['link_evidence'])
    if 'ui_evidence' in r:
        provenance += ui_evidence_html(r['ui_evidence'])
    if 'seo_evidence' in r:
        provenance += seo_html(r['seo_evidence'])
    if r['package'] in ('DELUXE', 'PREMIUM'):
        provenance += paths_html(r['edges'], r['page_count'])
    performance=''
    if 'imported_lighthouse' in r:
        performance='<h2>Lighthouse 가져온 자료 — 출처 미검증</h2><p>종합 점수와 개선 우선순위 산정에서 제외했습니다.</p>'+_lighthouse_html(r['imported_lighthouse'], e)
    if 'lighthouse_runs' in r:
        description = ('메모리 합성 응답을 사용한 모바일 시뮬레이션입니다. 실제 사이트 요청과 원본 네트워크 지연은 없습니다.'
                       if r['mode'] == 'SYNTHETIC_BROWSER_FIXTURE' else
                       '승인된 응답을 재사용한 모바일 시뮬레이션입니다. 원본 네트워크 지연과 실사용자 지표는 측정 범위 밖입니다.')
        performance = '<h2>Lighthouse 로컬 실험실 측정</h2><p>'+e(description)+'</p>'
        for run in r['lighthouse_runs']:
            measured = metric_coverage(run)
            complete = len(measured) == len(LAB_TARGETS) and not any(run[k] for k in ('blocked_requests','network_errors','http_errors'))
            label = 'FULL_METRICS' if complete else 'PARTIAL_METRICS' if measured else run['status']
            performance += '<h3>페이지 '+e(run['page'])+' · '+e(label)+'</h3><p>성능 지표 측정 '+e(len(measured))+' / '+e(len(LAB_TARGETS))+' · 미측정: '+e(', '.join(key for key in LAB_TARGETS if key not in measured) or '없음')+' · 측정 완료는 성능 품질 통과를 뜻하지 않습니다.</p>'
            if run['evidence'] is None:
                performance += '<p>'+e(run['reason'])+'</p><p>정책 차단 · 자원 연결 오류 · 자원 HTTP 오류: 미관측 (0건으로 판정하지 않음)</p>'
            else:
                performance += ('<p>정책 차단 '+e(run['blocked_requests'])+' · 자원 연결 오류 '
                                +e(run['network_errors'])+' · 자원 HTTP 오류 '+e(run['http_errors'])+'</p>'
                                + ('<p>자원 제한 있음: 아래 접근성 값은 원시 측정 상태이며 최종 판정은 검사 결과 표를 확인하십시오.</p>' if any(run[k] for k in ('blocked_requests','network_errors','http_errors')) else '')
                                +_lighthouse_html(run['evidence'], e))
    priorities=''
    if 'improvement_plan' in r:
        plan=r['improvement_plan']
        items=''.join('<li><b>'+e(x['severity'])+' · '+e(x['rule'])+'</b> — '+e(x['advice'])+' (페이지 ID: '+e(', '.join(map(str,x['pages'])) or '미지정')+'; 관측 행 '+e(x['evidence_rows'])+'개)</li>' for x in plan['priorities'])
        priorities='<h2>개선 우선순위 (PREMIUM)</h2><p>중복 관측을 묶은 개선 후보이며 결함 총수나 전문가 평가가 아닙니다. 미측정·오류 행: '+e(plan['unmeasured_rows'])+'</p><ol>'+(items or '<li>관측된 개선 후보 없음; 전체 검사 완료를 의미하지 않습니다.</li>')+'</ol>'
    if 'score_readiness' in r:
        readiness = r['score_readiness']
        domain_rows = ''.join('<tr><td>'+e(d['req'])+'</td><td>'+e(d['weight'])+'</td><td>'+e(d['measured'])+' / '+e(d['expected'])+'</td><td>'+e(d['passed'])+'</td><td>'+e(d['score'] if d['score'] is not None else '미산정')+'</td></tr>' for d in readiness['domains'])
        score = readiness['score']
        headline = '관측 범위 점수 후보: '+str(score)+' / 100' if score is not None else 'INCOMPLETE — 필수 점수 근거 미충족'
        rules = ''.join('<li>'+e(req)+': '+e(', '.join(rule+' ('+(vp or '페이지')+')' for rule,vp in slots))+'</li>' for req,slots in readiness['catalog'].items())
        priorities += ('<h2>PREMIUM 관측 범위 점수</h2><p><b>'+e(headline)+'</b></p><p>정책: '+e(readiness['policy'])+' · 내부 가중치: 7개 분야 동일 가중치 승인. 최종 고객용 점수 정책 미승인. 각 분야 PASS 슬롯 / 예정 슬롯 × 100의 평균. WARN/FAIL은 0점, 누락·충돌은 미산정. 산정 분모 가중치 합: '+e(readiness['weight_denominator'])+' · 출시 검증 전 후보 점수.</p>'
                       '<p>미산정 사유: '+e(', '.join(readiness['reasons']) or '없음')+'</p>'
                       '<table><thead><tr><th>분야</th><th>가중치</th><th>측정 / 예정</th><th>PASS</th><th>후보 점수</th></tr></thead><tbody>'
                       +domain_rows+'</tbody></table><p>평가 대상 규칙:</p><ul>'+rules+'</ul><p>개발 기준 lab 상한: '+e(', '.join(k+': '+str(v['maximum'])+' '+v['unit'] for k,v in readiness['lab_targets'].items()))+'</p><p>승인된 응답 재사용 조건의 제한된 관측이며 전체 사이트·실사용자 네트워크 성능·전체 접근성·제품 완성률을 뜻하지 않습니다. 나머지 관측 항목은 상세 결과 및 개선 후보로 별도 표시합니다. 합성·정적·취소·근거 미충족 실행에는 점수를 표시하지 않습니다.</p>')
        priorities += score_slots_html(readiness)
    coverage=''
    if 'coverage' in r:
        c=r['coverage']
        label = '합성 응답' if r['mode'] == 'SYNTHETIC_BROWSER_FIXTURE' else 'HTTP 응답'
        coverage='<p><b>'+e(diagnosis_status(r)['label'])+'</b> · 파일 저장과 진단 판정은 별개입니다.</p><p>'+e(label)+': '+e(c['received'])+' / '+e(c['requested'])+' · 취소: '+e(c['cancelled'])+'</p><ul>'+''.join('<li>페이지 '+e(f['page'])+': '+e(f['reason'])+'</li>' for f in c['failures'])+'</ul>'
    return render_layout(r, warning, coverage=coverage, provenance=provenance, priorities=priorities, performance=performance)


async def _render_pdf(markup, path, executable_path):
    from .browser_lifetime import managed_playwright
    async with managed_playwright() as pw:
        options={'headless':True,'chromium_sandbox':True}
        if executable_path:
            options['executable_path']=executable_path
        browser=await pw.launch(**options)
        try:
            context=await browser.new_context(offline=True,service_workers='block',java_script_enabled=False,accept_downloads=False)
            try:
                await context.route('**/*',lambda route:route.abort())
                page=await context.new_page()
                await page.set_content(markup,wait_until='load',timeout=10000)
                await page.pdf(path=str(path),format='A4',print_background=True,prefer_css_page_size=True,tagged=True,outline=True)
            finally:
                await pw.cleanup(context.close(), 'PDF Chromium 컨텍스트')
        finally:
            await pw.close_browser(browser, 'PDF Chromium')


def _pdf(markup, path, executable_path):
    import asyncio
    asyncio.run(_render_pdf(markup, path, executable_path))
    with path.open('rb') as f:
        if f.read(5)!=b'%PDF-':
            raise ScopeError('PDF_INVALID')


class _ExportCancelled(Exception):
    pass


def export_report(result, parent, *, executable_path=None, cancelled=lambda: False):
    root=local_directory(parent, allow_relative=True)
    r=validate_result(result)
    if cancelled():
        return None, report_manifest(r, 'CANCELLED', {})
    markup=render_html(r)
    if cancelled():
        return None, report_manifest(r, 'CANCELLED', {})
    run=root/('axwi-'+uuid4().hex)
    run.mkdir(exist_ok=False)
    files={}
    names=('index.html','result.json','report.pdf')
    staged=run/'.staging'
    staged.mkdir(exist_ok=False)

    def check_cancel():
        if cancelled():
            raise _ExportCancelled()

    try:
        for name,data in [('index.html',markup.encode('utf-8')),('result.json',json.dumps(r,ensure_ascii=False,indent=2,allow_nan=False).encode('utf-8'))]:
            check_cancel()
            with (staged/name).open('xb') as f:
                f.write(data);f.flush();os.fsync(f.fileno())
        check_cancel()
        _pdf(markup,staged/'report.pdf',executable_path)
        check_cancel()
        for name in names:
            check_cancel()
            files[name]=hashlib.sha256((staged/name).read_bytes()).hexdigest()
        for name in names:
            check_cancel()
            os.replace(staged/name,run/name)
        check_cancel()
        manifest=report_manifest(r, MODES[r['mode']][0], files)
    except Exception as exc:
        # Only the newly allocated run's known filenames may be removed.
        for name in names:
            (run/name).unlink(missing_ok=True)
        status='CANCELLED' if isinstance(exc, _ExportCancelled) else 'REPORT_EXPORT_FAILED'
        manifest=report_manifest(r, status, {})
    finally:
        for name in names:
            (staged/name).unlink(missing_ok=True)
        staged.rmdir()
    with (run/'manifest.tmp').open('x',encoding='utf-8') as f:
        json.dump(manifest,f,ensure_ascii=False,indent=2);f.flush();os.fsync(f.fileno())
    os.replace(run/'manifest.tmp',run/'manifest.json')
    return run,manifest

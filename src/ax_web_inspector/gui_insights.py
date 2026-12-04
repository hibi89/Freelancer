"""Read-only, scrollable diagnostic detail for a validated result."""
import tkinter as tk
from tkinter import ttk
from .gui_visuals import mount_metric_chart, mount_domain_chart
from .gui_style import BG, FIELD, TEXT

LABELS = {'R04':'접속·링크','R05':'리소스·JS','R06':'SEO','R07':'모바일·UI',
          'R08':'접근성','R09':'성능','R10':'사이트 구조'}
METRIC_LABELS = {'largest-contentful-paint':'LCP','first-contentful-paint':'FCP',
                 'total-blocking-time':'TBT','speed-index':'Speed Index','cumulative-layout-shift':'CLS'}


def insight_sections(result):
    """Expose measured values and missing evidence without inventing results."""
    if not result or result.get('package') not in ('DELUXE','PREMIUM'):
        return []
    sections = []
    lines = ['승인 응답 재사용 로컬 실험실 측정입니다. 실제 네트워크 지연·실사용자 지표가 아닙니다.']
    if result.get('mode','').startswith('SYNTHETIC'):
        lines.append('합성 검증 전용 — 고객 사이트 진단 결과가 아닙니다.')
    runs = result.get('lighthouse_runs') or []
    if not runs:
        lines.append('로컬 Lighthouse 미측정. 가져온 자료는 고객 점수에서 제외합니다.')
    for run in runs:
        lines.append(f"\n페이지 {run['page']} · {run['status']}")
        evidence = run.get('evidence')
        if not evidence:
            lines.append('사유: '+str(run.get('reason') or '미기록'))
            continue
        lines.append(f"Lighthouse {evidence.get('version','미기록')} / Chromium {evidence.get('chromium_version','미기록')}")
        lines.append(f"차단 {run['blocked_requests']} · 네트워크 오류 {run['network_errors']} · HTTP 오류 {run['http_errors']}")
        for metric in evidence['metrics']:
            value = metric['value']
            display = f'{value:g} {metric["unit"]}' if metric['status']=='MEASURED' and type(value) in (int,float) else '미측정'
            lines.append(f"{METRIC_LABELS.get(metric['id'],metric['id'])}: {display} ({metric['status']})")
    sections.append(('성능 측정','\n'.join(lines)))
    if result['package'] == 'PREMIUM':
        score = result.get('score_readiness') or {}
        lines = ['관측 범위 점수는 개발 후보이며 제품 완성률이나 판매 승인과 별개입니다.']
        value = score.get('score')
        if result.get('mode')=='SCOPED_BROWSER_PARTIAL' and score.get('status')=='MEASURED_CANDIDATE' and type(value) in (int,float) and 0 <= value <= 100:
            lines.append(f'관측 범위 점수 후보: {value:.2f}/100')
        else:
            lines.append('종합 점수 INCOMPLETE')
        lines.extend('미산정 사유: '+reason for reason in score.get('reasons', []))
        for domain in score.get('domains', []):
            lines.append(f"{LABELS.get(domain['req'],domain['req'])}: 측정 {domain['measured']}/{domain['expected']} · PASS {domain['passed']} · 가중치 {domain['weight']}")
        missing = [slot for slot in score.get('slots', []) if slot['reason'] != 'OBSERVED']
        if missing:
            lines.append(f'\n미산정 필수 검사 {len(missing)}건 (페이지 ID, 화면, 규칙, 사유)')
            for slot in missing:
                lines.append(f"{slot['req']} / {slot['page']} / {slot['viewport'] or '공통'} / {slot['rule']} / {slot['reason']}")
        sections.append(('분야별 점수 근거','\n'.join(lines)))
        plan = result.get('improvement_plan') or {}
        lines = ['관측 근거에 따른 개선 후보입니다. 순서는 고유 결함 수나 전문가 평가가 아닙니다.']
        if result.get('mode','').startswith('SYNTHETIC'):
            lines.append('합성 검증 전용 — 실제 고객 문제로 해석하지 마십시오.')
        for i, item in enumerate(plan.get('priorities', []), 1):
            pages = ', '.join(map(str,item['pages'])) or '미지정'
            lines.append(f"\n{i}. {LABELS.get(item['req'],item['req'])} · {item['severity']} · {item['rule']}\n페이지 {pages} / 관측 근거 {item['evidence_rows']}개\n{item['advice']}")
        if not plan.get('priorities'):
            lines.append('관측된 개선 후보 없음. 전체 검사 완료를 의미하지 않습니다.')
        sections.append(('개선 우선순위','\n'.join(lines)))
    return sections


def open_insights(parent, result):
    sections = insight_sections(result)
    if not sections:
        return None
    window = tk.Toplevel(parent)
    window.configure(background=BG)
    window.title('AX Web Inspector — 상세 진단')
    window.geometry('700x480')
    window.minsize(440,300)
    window.transient(parent.winfo_toplevel())
    ttk.Button(window,text='닫기',command=window.destroy).pack(side='bottom',anchor='e',padx=12,pady=8)
    tabs = ttk.Notebook(window)
    tabs.pack(fill='both',expand=True,padx=12,pady=(12,0))
    for title, content in sections:
        tab=ttk.Frame(tabs); tabs.add(tab,text=title)
        if title == '성능 측정':
            mount_metric_chart(tab, result)
        elif title == '분야별 점수 근거':
            mount_domain_chart(tab, result)
        scroll=ttk.Scrollbar(tab); scroll.pack(side='right',fill='y')
        body=tk.Text(tab,wrap='word',height=10,padx=10,pady=10,yscrollcommand=scroll.set,
                     background=FIELD,foreground=TEXT,insertbackground=TEXT,relief='flat')
        body.pack(side='left',fill='both',expand=True)
        scroll.configure(command=body.yview)
        body.insert('1.0',content); body.configure(state='disabled')
    window.bind('<Escape>',lambda _:window.destroy())
    return window

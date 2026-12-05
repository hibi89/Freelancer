"""Read-only, report-local evidence references. Never accepts a path or raw URL."""
from .scope import ScopeError
from .orchestrator_priority import ADVICE
from .site_evidence import seo_evidence_id, seo_detail
from .ui_evidence import ui_evidence_id, element_detail


def evidence_rows(result):
    rows = result['findings']
    traces = result.get('check_trace')
    if not isinstance(traces,list) or len(traces) != len(rows):
        return rows
    return [{**row, 'check_id': trace['check_id']} for row, trace in zip(rows,traces)]


def finding_detail(result, check_id):
    if type(check_id) is not str or len(check_id) != 19:
        raise ScopeError('FINDING_NOT_FOUND')
    traces = result.get('check_trace', [])
    for index, trace in enumerate(traces):
        if trace['check_id'] == check_id:
            break
    else:
        raise ScopeError('FINDING_NOT_FOUND')
    row = result['findings'][index]
    ids = set(trace['evidence_ids'])
    details = []
    for item in result.get('http_evidence',{}).get('pages',[]):
        key = f"http.page.{item['page']}"
        if key in ids:
            details.append({'id':key,'text':f"HTTP {item['status']} · 최종 페이지 ID {item['final_page']} · 주소 식별 해시 {item['url_sha256']}"})
    for item in result.get('seo_evidence',[]):
        key = seo_evidence_id(item)
        if key in ids:
            details.append({'id':key,'text':seo_detail(item)})
    for item in result.get('ui_evidence',[]):
        key = ui_evidence_id(item)
        if key in ids:
            details.append({'id':key,'text':element_detail(item)})
    for run in result.get('lighthouse_runs',[]):
        key = f"lighthouse.page.{run['page']}"
        if key in ids and run['status'] == 'MEASURED':
            lab = run['evidence']
            lines = [f"{m['id']}: {m['value'] if m['status']=='MEASURED' else '미측정'} {m['unit']}" for m in lab['metrics']]
            if row['req']=='R08':
                lines = [f"{a['id']}: {a['status']}" for a in lab['accessibility'] if 'lighthouse_'+a['id'].replace('-','_')==row['rule']]
            details.append({'id':key,'text':' · '.join(lines)})
    return {'check_id':check_id,'row':row,'observed_at':trace['observed_at'],
            'rule_version':trace['rule_version'],'evidence_ids':trace['evidence_ids'],'details':details,
            'advice':ADVICE.get(row['rule'],'동일 승인 범위와 검사 조건으로 근거를 확인하십시오.'),
            'note':'보고서 내 관측 식별값이며 외부 검증 또는 작성자 진위 보증이 아닙니다.'}

"""Bounded DOM candidate references, without site-provided selector text."""
from html import escape

RULES = {
    'overlapping_control_candidates': ('R07', 'overlapping_controls', 'control', 'overlapping_indices'),
    'clipped_control_candidates': ('R07', 'clipped_controls', 'control', 'clipped_indices'),
    'solid_background_contrast_candidates': ('R08', 'low_contrast', 'text', 'contrast_details'),
}
SELECTORS = {'control': 'button,a[href],input:not([type=hidden]),select,textarea',
             'text': 'p,span,a,button,label,h1,h2,h3,h4,h5,h6,li,td,th,div'}
VIEWPORTS = ('1280x720', '390x844')


def clean_elements(rule, items):
    if not isinstance(items, list) or not 1 <= len(items) <= 200:
        raise ValueError('UI_EVIDENCE_INVALID')
    seen, result = set(), []
    for item in items:
        contrast = rule == 'solid_background_contrast_candidates'
        keys = {'index', 'ratio', 'threshold'} if contrast else {'index'}
        if not isinstance(item, dict) or set(item) != keys:
            raise ValueError('UI_EVIDENCE_INVALID')
        index = item['index']
        if type(index) is not int or not 0 <= index < 200 or index in seen:
            raise ValueError('UI_EVIDENCE_INVALID')
        if contrast:
            ratio, threshold = item['ratio'], item['threshold']
            if type(ratio) not in (int, float) or type(threshold) not in (int, float) or threshold not in (3, 4.5) or not 1 <= ratio < threshold:
                raise ValueError('UI_EVIDENCE_INVALID')
        seen.add(index)
        result.append(dict(item))
    return sorted(result, key=lambda item: item['index'])


def capture_ui_evidence(observations, findings):
    """Export references only for existing WARN observations with matching counts."""
    counts = {(r['page'], r['viewport'], r['rule']): r['count'] for r in findings
              if r['rule'] in RULES and r['outcome'] == 'WARN'}
    result = []
    for obs in observations:
        if obs.outcome not in ('OBSERVED_FIXTURE', 'OBSERVED_SCOPED'):
            continue
        viewport = 'x'.join(map(str, obs.viewport))
        data = obs.dom.get('ui_extra')
        if not isinstance(data, dict):
            continue
        for rule, (_, aggregate, _, field) in RULES.items():
            count = counts.get((obs.page_index, viewport, rule))
            if type(count) is not int or count != data.get(aggregate):
                continue
            try:
                elements = clean_elements(rule, data.get(field))
            except ValueError:
                continue
            if len(elements) == count:
                result.append({'page': obs.page_index, 'viewport': viewport, 'rule': rule, 'elements': elements})
    return result


def clean_ui_evidence(rows, page_count, findings):
    if not isinstance(rows, list) or len(rows) > page_count * len(VIEWPORTS) * len(RULES):
        raise ValueError('UI_EVIDENCE_INVALID')
    counts = {(r['page'], r['viewport'], r['rule'], r['req'], r['count']) for r in findings if r['outcome'] == 'WARN'}
    seen, clean = set(), []
    for row in rows:
        if not isinstance(row, dict) or set(row) != {'page', 'viewport', 'rule', 'elements'}:
            raise ValueError('UI_EVIDENCE_INVALID')
        page, vp, rule = row['page'], row['viewport'], row['rule']
        if type(page) is not int or not 0 <= page < page_count or vp not in VIEWPORTS or not isinstance(rule, str) or rule not in RULES:
            raise ValueError('UI_EVIDENCE_INVALID')
        key = (page, vp, rule)
        elements = clean_elements(rule, row['elements'])
        if key in seen or (*key, RULES[rule][0], len(elements)) not in counts:
            raise ValueError('UI_EVIDENCE_CONFLICT')
        seen.add(key)
        clean.append({'page': page, 'viewport': vp, 'rule': rule, 'elements': elements})
    return clean


def ui_evidence_id(row):
    return f"ui.page.{row['page']}.{row['viewport']}.{row['rule']}"


def element_detail(row):
    selector = SELECTORS[RULES[row['rule']][2]]
    values = []
    for element in row['elements']:
        label = str(element['index'])
        if 'ratio' in element:
            label += f" (대비 {element['ratio']:.2f}:1 / 기준 {element['threshold']:g}:1)"
        values.append(label)
    return f"고정 검색 조건: {selector} / DOM 순번(0부터): " + ', '.join(values)


def ui_evidence_html(rows):
    # Keep each row short enough for normal A4 pagination.
    chunks = ({**r, 'elements': r['elements'][i:i+8]} for r in rows for i in range(0, len(r['elements']), 8))
    body = ''.join('<tr>' + ''.join('<td>' + escape(str(v), quote=True) + '</td>' for v in
                   (r['page'], r['viewport'], ui_evidence_id(r), element_detail(r))) + '</tr>' for r in chunks)
    return ('<h2>UI·접근성 요소별 후보 근거</h2><p>동일 페이지와 화면 크기에서 개발자 도구의 document.querySelectorAll(고정 검색 조건)[순번]으로 확인하십시오. DOM 변경 시 순번은 달라질 수 있습니다. 원문 요소 속성·본문은 기록하지 않으며 전문가 접근성 판정이 아닙니다.</p>'
            '<table><thead><tr><th>페이지 ID</th><th>화면</th><th>근거 ID</th><th>요소 재현 정보</th></tr></thead><tbody>'
            + (body or '<tr><td colspan="4">개별 근거 미기록 또는 후보 없음</td></tr>') + '</tbody></table>')

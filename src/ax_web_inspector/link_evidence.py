"""Per-edge link observations, with only approved page IDs and HTTP status."""
from html import escape


def classify(status):
    if status is None:
        return 'NOT_RUN'
    if status in (404, 410):
        return 'FAIL'
    if 200 <= status < 300:
        return 'PASS'
    return 'WARN'


def capture_links(edges, plan, responses):
    rows = []
    for source, target in sorted(set(edges)):
        response = responses.get(plan.pages[target])
        status = None if response is None else response.status
        rows.append({'source': source, 'target': target, 'status': status})
    return rows


def clean_links(rows, count, http_evidence=None):
    if not isinstance(rows, list) or len(rows) > count * count:
        raise ValueError('LINK_EVIDENCE_INVALID')
    statuses = None if http_evidence is None else {p['page']: p['status'] for p in http_evidence['pages']}
    seen, result = set(), []
    for row in rows:
        if not isinstance(row, dict) or set(row) != {'source', 'target', 'status'}:
            raise ValueError('LINK_EVIDENCE_INVALID')
        source, target, status = row['source'], row['target'], row['status']
        if any(type(i) is not int or not 0 <= i < count for i in (source, target)):
            raise ValueError('LINK_EVIDENCE_INVALID')
        if status is not None and (type(status) is not int or not 100 <= status <= 599):
            raise ValueError('LINK_EVIDENCE_INVALID')
        if (source, target) in seen or (statuses is not None and statuses.get(target) != status):
            raise ValueError('LINK_EVIDENCE_CONFLICT')
        seen.add((source, target))
        result.append(dict(row))
    return sorted(result, key=lambda row: (row['source'], row['target']))


def link_html(rows):
    body = ''.join('<tr>' + ''.join('<td>' + escape(str(v), quote=True) + '</td>' for v in
                   (r['source'], r['target'], r['status'] if r['status'] is not None else '미측정', classify(r['status']))) + '</tr>' for r in rows)
    return ('<h2>승인 내부 링크별 관측</h2><p>대상 페이지의 수신 HTTP 상태입니다. 원문 URL은 저장하지 않으며, 링크 클릭 또는 전체 사이트 검증을 뜻하지 않습니다.</p>'
            '<table><thead><tr><th>출발 페이지 ID</th><th>대상 페이지 ID</th><th>HTTP 상태</th><th>결과</th></tr></thead><tbody>'
            + (body or '<tr><td colspan="4">관측된 승인 링크 없음</td></tr>') + '</tbody></table>')


def link_detail(rows, source, outcome):
    matches = [r for r in rows if r['source'] == source and classify(r['status']) == outcome]
    return ' · '.join(f"대상 {r['target']} / HTTP {r['status'] if r['status'] is not None else '미측정'}" for r in matches)

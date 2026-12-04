"""Privacy-bounded SEO measurements and paths derived from approved graph edges."""
from collections import deque
from html import escape

RULES = {
    'missing_title': ('title', '유효 제목 존재 여부', 1, lambda v: v == 0),
    'missing_description': ('description', '유효 설명 존재 여부', 1, lambda v: v == 0),
    'h1_count_not_one': ('h1', 'H1 개수', 10_000_000, lambda v: v != 1),
    'canonical_count_not_one': ('canonical', 'canonical 선언 개수', 10_000_000, lambda v: v != 1),
    'duplicate_robots_meta': ('robots', 'robots 선언 개수', 10_000_000, lambda v: v > 1),
}
VIEWPORTS = ('1280x720', '390x844')


def capture_seo(page, viewport, values):
    prefix = 'rendered_' if viewport else ''
    return [{'page': page, 'viewport': viewport, 'rule': prefix + rule, 'value': values[field]}
            for rule, (field, _, maximum, _) in RULES.items()
            if type(values.get(field)) is int and 0 <= values[field] <= maximum]


def clean_seo(rows, page_count, findings):
    if not isinstance(rows, list) or len(rows) > page_count * 3 * len(RULES):
        raise ValueError('SEO_EVIDENCE_INVALID')
    observations = {}
    for r in findings:
        if r['req'] == 'R06':
            observations.setdefault((r['page'], r['viewport'], r['rule']), set()).add((r['outcome'], r['count']))
    seen, clean = set(), []
    for row in rows:
        if not isinstance(row, dict) or set(row) != {'page', 'viewport', 'rule', 'value'}:
            raise ValueError('SEO_EVIDENCE_INVALID')
        page, vp, rule, value = (row[k] for k in ('page', 'viewport', 'rule', 'value'))
        if type(page) is not int or not 0 <= page < page_count or vp not in ('', *VIEWPORTS) or not isinstance(rule, str):
            raise ValueError('SEO_EVIDENCE_INVALID')
        prefix = 'rendered_' if vp else ''
        key = rule.removeprefix(prefix) if rule.startswith(prefix) else ''
        if key not in RULES:
            raise ValueError('SEO_EVIDENCE_INVALID')
        _, _, maximum, is_bad = RULES[key]
        if type(value) is not int or not 0 <= value <= maximum:
            raise ValueError('SEO_EVIDENCE_INVALID')
        identity = (page, vp, rule)
        bad = is_bad(value)
        if identity in seen or observations.get(identity) != {('WARN' if bad else 'PASS', int(bad))}:
            raise ValueError('SEO_EVIDENCE_CONFLICT')
        seen.add(identity)
        clean.append(dict(row))
    return sorted(clean, key=lambda r: (r['page'], r['viewport'], r['rule']))


def seo_evidence_id(row):
    return f"seo.page.{row['page']}.{row['viewport'] or 'static'}.{row['rule']}"


def seo_detail(row):
    _, label, maximum, _ = RULES[row['rule'].removeprefix('rendered_')]
    value = row['value']
    return f"{label}: {('있음' if value else '없음') if maximum == 1 else value} (원문 미저장)"


def seo_html(rows):
    body = ''.join('<tr>' + ''.join('<td>' + escape(str(v), quote=True) + '</td>' for v in
                   (r['page'], r['viewport'] or '정적 HTML', seo_evidence_id(r), seo_detail(r))) + '</tr>' for r in rows)
    return ('<h2>SEO 관측 수치</h2><p>정적 HTML과 렌더링 관측을 분리합니다. 제목·설명 원문이나 검색엔진 색인 여부는 기록하지 않습니다.</p>'
            '<table><thead><tr><th>페이지 ID</th><th>관측 조건</th><th>근거 ID</th><th>측정값</th></tr></thead><tbody>'
            + (body or '<tr><td colspan="4">측정값 미기록</td></tr>') + '</tbody></table>')


def observed_paths(edges, count):
    """Shortest paths in the observed graph, not a claim of actual crawl reachability."""
    neighbors = [set() for _ in range(count)]
    incoming = [set() for _ in range(count)]
    for source, target in edges:
        if source != target:
            neighbors[source].add(target)
            incoming[target].add(source)
    paths = {0: [0]}
    queue = deque([0])
    while queue:
        source = queue.popleft()
        for target in sorted(neighbors[source]):
            if target not in paths:
                paths[target] = paths[source] + [target]
                queue.append(target)
    return [{'page': i, 'incoming': sorted(incoming[i]), 'outgoing': sorted(neighbors[i]),
             'path': paths.get(i)} for i in range(count)]


def path_detail(row):
    path = ' → '.join(map(str, row['path'])) if row['path'] is not None else '관측 경로 없음 (미확정)'
    return f"유입 ID: {', '.join(map(str, row['incoming'])) or '관측 없음'} / 유출 ID: {', '.join(map(str, row['outgoing'])) or '관측 없음'} / 시작점부터: {path}"


def paths_html(edges, count):
    body = ''.join('<tr><td>' + str(r['page']) + '</td><td>' + escape(path_detail(r), quote=True) + '</td></tr>'
                   for r in observed_paths(edges, count))
    return ('<h2>관측된 내부 링크 경로</h2><p>승인 범위에서 추출된 링크 관계만 사용한 최단 경로입니다. 실제 클릭 성공, 전체 사이트의 탐색 가능성, 고아 페이지 확정을 의미하지 않습니다.</p>'
            '<table><thead><tr><th>페이지 ID</th><th>관측 경로</th></tr></thead><tbody>' + body + '</tbody></table>')

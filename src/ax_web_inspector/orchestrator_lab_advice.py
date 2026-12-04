"""Performance recommendations from scoped lab evidence, not quality guarantees."""
from .score_policy import LAB_TARGETS, lab_score_rows

ADVICE = {
    'largest-contentful-paint': '주요 콘텐츠의 이미지 크기, 렌더링 차단 자원 및 로딩 우선순위를 점검하십시오.',
    'first-contentful-paint': '초기 CSS 및 글꼴 로딩과 렌더링 차단 자원을 점검하십시오.',
    'total-blocking-time': '긴 메인 스레드 작업과 자바스크립트 실행량을 점검하십시오.',
    'speed-index': '초기 화면의 단계별 렌더링과 주요 자원 로딩 순서를 점검하십시오.',
    'cumulative-layout-shift': '이미지·동적 콘텐츠의 공간 예약 및 레이아웃 이동을 점검하십시오.',
}


def lab_priorities(result):
    """One candidate per exceeded metric, with page-level measured evidence."""
    if result.get('package') != 'PREMIUM' or result.get('mode') != 'SCOPED_BROWSER_PARTIAL':
        return []
    coverage = result.get('coverage') or {}
    if coverage.get('cancelled') is not False:
        return []
    count = result['page_count']
    runs = result.get('lighthouse_runs') or []
    failures = {f['page'] for f in coverage.get('failures', [])}
    groups = {}
    for row in lab_score_rows(runs, count):
        if row['outcome'] != 'FAIL' or row['page'] in failures:
            continue
        metric = row['rule'][4:]
        page = row['page']
        run = next(r for r in runs if r.get('page') == page)
        measured = next(m for m in run['evidence']['metrics'] if m['id'] == metric)
        groups.setdefault(metric, []).append({'page': page, 'value': measured['value']})
    output = []
    for metric, values in groups.items():
        unit, target = LAB_TARGETS[metric]
        summary = ', '.join(f"페이지 {v['page']}: {v['value']:.3g}" for v in values)
        output.append({'req': 'R09', 'rule': 'lab_target_' + metric.replace('-', '_'),
                       'severity': 'MEDIUM', 'pages': [v['page'] for v in values], 'viewports': [],
                       'evidence_rows': len(values), 'confirmed_failure': False,
                       'source': 'SCOPED_CHROMIUM_LAB', 'metric_id': metric, 'unit': unit,
                       'target': target, 'observations': values,
                       'advice': f'개발 기준 {target:g} {unit} 초과 ({summary} {unit}). {ADVICE[metric]} 승인 응답 재사용 lab 관측이며 실사용자 성능 판정이 아닙니다.'})
    return output


def merge_lab_priorities(plan, result):
    """Recompute additions without modifying the caller's plan or findings."""
    items = [item for item in plan['priorities'] if not item['rule'].startswith('lab_target_')]
    items.extend(lab_priorities(result))
    rank = {'HIGH': 0, 'MEDIUM': 1, 'INFO': 2}
    items.sort(key=lambda r: (rank[r['severity']], not r['confirmed_failure'], -len(r['pages']), r['req'], r['rule']))
    return {**plan, 'priorities': items}

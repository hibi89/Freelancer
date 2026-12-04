"""Small bounded report contracts; operate only on validated result data."""
from html import escape


def clean_edges(value, count, package):
    if not isinstance(value, (list, tuple)) or len(value) > count * count:
        raise ValueError('RESULT_EDGE')
    if package == 'STANDARD' and value:
        raise ValueError('RESULT_EDGE_PACKAGE_DENIED')
    seen, result = set(), []
    for edge in value:
        if not isinstance(edge, (tuple, list)) or len(edge) != 2 or any(type(x) is not int or not 0 <= x < count for x in edge):
            raise ValueError('RESULT_EDGE')
        key = tuple(edge)
        if key in seen:
            raise ValueError('RESULT_EDGE_DUPLICATE')
        seen.add(key)
        result.append(list(edge))
    return result


def score_slots_html(readiness):
    missing = [slot for slot in readiness.get('slots', []) if slot['reason'] != 'OBSERVED']
    body = ''.join('<tr>' + ''.join('<td>' + escape(str(v), quote=True) + '</td>' for v in
                   (r['req'], r['page'], r['viewport'] or '공통', r['rule'], r['reason'])) + '</tr>' for r in missing)
    return ('<h3>필수 점수 검사 미산정 상세</h3><p>미산정 ' + str(len(missing)) + '건. 전체 점수는 별도 근거 관문도 충족해야 합니다.</p>'
            '<table><thead><tr><th>분야</th><th>페이지 ID</th><th>화면</th><th>규칙</th><th>사유</th></tr></thead><tbody>'
            + (body or '<tr><td colspan="5">미산정 슬롯 없음</td></tr>') + '</tbody></table>')


def report_manifest(result, status, files):
    """Only existing validated provenance and output digests; no source URLs."""
    return {'manifest_version': 1, 'result_schema_version': result['schema_version'],
            'package': result['package'], 'mode': result['mode'],
            'run_id': result.get('http_evidence', {}).get('run_id'),
            'rule_version': result.get('scan_context', {}).get('rule_version'),
            'status': status, 'files': dict(files), 'sale_approved': False}

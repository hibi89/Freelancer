"""Independent diagnosis state; report storage success is a separate fact."""


def diagnosis_status(result):
    coverage = result.get('coverage') if isinstance(result, dict) else None
    if not isinstance(coverage, dict):
        return {'state': 'UNASSESSED', 'label': '관측 범위 미확인', 'received': None, 'requested': None, 'reasons': []}
    received, requested = coverage['received'], coverage['requested']
    reasons = [f['reason'] for f in coverage['failures']]
    if coverage['cancelled']:
        state, label = 'CANCELLED', '진단 취소'
    elif received == 0:
        state, label = 'FAILED_NO_RESPONSE', '진단 실패 · 응답 관측 0건'
    elif reasons or received < requested:
        state, label = 'INCOMPLETE', '진단 불완전 · 일부 단계 또는 응답 실패'
    else:
        state, label = 'OBSERVED_PARTIAL', '승인 범위 응답 관측 · 전체 진단 아님'
    return {'state': state, 'label': label, 'received': received, 'requested': requested, 'reasons': reasons}

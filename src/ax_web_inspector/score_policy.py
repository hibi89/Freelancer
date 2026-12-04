"""Proposed premium score contract; no approved customer score is issued."""
from fractions import Fraction

VIEWPORTS = ('1280x720', '390x844')
# Equal domain weights are a proposal, not an owner-approved policy.
PROPOSAL = {
    'R04': (('http_status|http_missing|http_server_error|http_unconfirmed', ''),),
    'R05': (('javascript_exception', 'both'), ('console_error', 'both'), ('broken_image_candidate', 'both')),
    'R06': (('rendered_missing_title', 'both'), ('rendered_missing_description', 'both'), ('rendered_h1_count_not_one', 'both')),
    'R07': (('horizontal_overflow', 'both'), ('small_control_candidates', 'both')),
    'R08': (('missing_image_alt', 'both'), ('unnamed_field_candidates', 'both'), ('unnamed_button_candidates', 'both'), ('missing_document_language', 'both')),
    'R10': (('rendered_links_unmeasured', 'both'),),
}
# Performance has no approved quality thresholds, and replayed resources do
# not measure real network latency. It must not be graded as a PASS for running.
DOMAINS = ('R04', 'R05', 'R06', 'R07', 'R08', 'R09', 'R10')


def evaluate_slots(rows, page_count, *, policy, weights):
    """Evaluate explicitly supplied slots and weights, never infer missing PASS.

    A WARN is not a PASS; conflicting observations are unmeasured. The caller
    must validate rows and policy and decide whether this is an approved score.
    """
    if type(page_count) is not int or not 1 <= page_count <= 10:
        raise ValueError('SCORE_PAGE_COUNT')
    if set(policy) != set(weights) or any(type(w) is not int or not 1 <= w <= 1000 for w in weights.values()):
        raise ValueError('SCORE_POLICY_WEIGHT')
    index = {}
    for row in rows:
        key = (row['req'], row['rule'], row['page'], row['viewport'])
        index.setdefault(key, set()).add(row['outcome'])
    domains = []
    numerator = Fraction(0)
    denominator = sum(weights.values())
    for req, rules in policy.items():
        expected = measured = passed = 0
        for page in range(page_count):
            for alternatives, viewport in rules:
                for vp in VIEWPORTS if viewport == 'both' else (viewport,):
                    expected += 1
                    outcomes = set().union(*(index.get((req, rule, page, vp), set()) for rule in alternatives.split('|')))
                    if len(outcomes) != 1 or not outcomes <= {'PASS', 'FAIL', 'WARN'}:
                        continue
                    measured += 1
                    passed += outcomes == {'PASS'}
        # Empty domains intentionally block the total (no score policy yet).
        complete = expected > 0 and measured == expected
        domains.append({'req': req, 'weight': weights[req], 'expected': expected,
                        'measured': measured, 'passed': passed, 'complete': complete})
        if complete:
            numerator += Fraction(weights[req] * passed, expected)
    complete = bool(domains) and all(d['complete'] for d in domains)
    return {'domains': domains, 'weight_denominator': denominator,
            'score': round(float(100 * numerator / denominator), 2) if complete else None}


def score_readiness(rows, page_count):
    # R09 stays empty until an explicit quality policy is approved. No score
    # from this candidate is exposed, even if future slots become complete.
    policy = {req: PROPOSAL.get(req, ()) for req in DOMAINS}
    result = evaluate_slots(rows, page_count, policy=policy, weights=dict.fromkeys(DOMAINS, 1))
    return {'policy': 'PROPOSED_EQUAL_DOMAIN_V1', 'policy_approved': False,
            'status': 'INCOMPLETE', 'score': None, 'domains': result['domains'],
            'weight_denominator': result['weight_denominator']}

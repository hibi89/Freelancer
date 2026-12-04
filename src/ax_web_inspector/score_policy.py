"""Proposed premium score contract; no approved customer score is issued."""
from fractions import Fraction
import math
from .score_evidence import slot_state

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
# Candidate lab targets only; not real-user or network-latency grades.
LAB_TARGETS = {
    'largest-contentful-paint': ('ms', 2500),
    'first-contentful-paint': ('ms', 1800),
    'total-blocking-time': ('ms', 200),
    'speed-index': ('ms', 3400),
    'cumulative-layout-shift': ('unitless', 0.1),
}
PROPOSAL['R09'] = tuple(('lab_' + key, '') for key in LAB_TARGETS)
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
    slots = []
    numerator = Fraction(0)
    denominator = sum(weights.values())
    for req, rules in policy.items():
        expected = measured = passed = 0
        for page in range(page_count):
            for alternatives, viewport in rules:
                for vp in VIEWPORTS if viewport == 'both' else (viewport,):
                    expected += 1
                    outcomes = set().union(*(index.get((req, rule, page, vp), set()) for rule in alternatives.split('|')))
                    outcome, reason = slot_state(outcomes)
                    slots.append({'req': req, 'page': page, 'viewport': vp, 'rule': alternatives,
                                  'outcome': outcome, 'reason': reason})
                    if reason != 'OBSERVED':
                        continue
                    measured += 1
                    passed += outcome == 'PASS'
        # Empty domains intentionally block the total (no score policy yet).
        complete = expected > 0 and measured == expected
        domains.append({'req': req, 'weight': weights[req], 'expected': expected,
                        'measured': measured, 'passed': passed, 'complete': complete})
        if complete:
            numerator += Fraction(weights[req] * passed, expected)
    complete = bool(domains) and all(d['complete'] for d in domains)
    return {'domains': domains, 'slots': slots, 'weight_denominator': denominator,
            'score': round(float(100 * numerator / denominator), 2) if complete else None}


def lab_score_rows(runs, page_count):
    """Derive proposal slots only from clean scoped lab results, not imports."""
    by_page = {}
    for run in runs or ():
        page = run.get('page')
        if type(page) is int and 0 <= page < page_count:
            by_page.setdefault(page, []).append(run)
    for page in range(page_count):
        candidates = by_page.get(page, [])
        run = candidates[0] if len(candidates) == 1 else {}
        evidence = run.get('evidence') or {}
        eligible = (run.get('status') == 'MEASURED'
                    and evidence.get('source') == 'SCOPED_CHROMIUM_LAB'
                    and all(type(run.get(k)) is int and run[k] == 0 for k in
                            ('blocked_requests', 'network_errors', 'http_errors')))
        for key, (unit, maximum) in LAB_TARGETS.items():
            matches = [m for m in evidence.get('metrics', []) if m.get('id') == key] if eligible else []
            outcome = 'NOT_RUN'
            if len(matches) == 1:
                metric = matches[0]
                value = metric.get('value')
                if (metric.get('status') == 'MEASURED' and metric.get('unit') == unit
                        and type(value) in (int, float) and 0 <= value <= 1e7 and math.isfinite(value)):
                    outcome = 'PASS' if value <= maximum else 'FAIL'
            yield {'req': 'R09', 'rule': 'lab_' + key, 'page': page,
                   'viewport': '', 'outcome': outcome}


def score_readiness(rows, page_count, *, lighthouse_runs=None):
    # Never accept externally provided lab score slots or publish a candidate
    # numeric score before approval. Measurements are replayed-resource lab data.
    policy = {req: PROPOSAL.get(req, ()) for req in DOMAINS}
    inputs = [row for row in rows if row['req'] != 'R09']
    inputs.extend(lab_score_rows(lighthouse_runs, page_count))
    result = evaluate_slots(inputs, page_count, policy=policy, weights=dict.fromkeys(DOMAINS, 1))
    return {'policy': 'PROPOSED_EQUAL_DOMAIN_V1', 'policy_approved': False,
            'status': 'INCOMPLETE', 'score': None, 'domains': result['domains'],
            'weight_denominator': result['weight_denominator'],
            'lab_targets': {key: {'unit': unit, 'maximum': maximum}
                            for key, (unit, maximum) in LAB_TARGETS.items()}}

"""R12: bounded PREMIUM score, independent of release and development completion."""
from fractions import Fraction
from .orchestrator_priority import improvement_plan
from .orchestrator_lab_advice import merge_lab_priorities
from .score_evidence import source_conflicts
from .score_policy import DOMAINS, LAB_TARGETS, PROPOSAL, VIEWPORTS, evaluate_slots, lab_score_rows

POLICY_ID = 'EQUAL_DOMAIN_V2'
CATALOG = {req: tuple(PROPOSAL[req]) for req in DOMAINS}
CATALOG['R04'] += (('score_approved_links', ''),)
CATALOG['R05'] += (('score_resource_health', 'both'),)
CATALOG['R06'] += (('rendered_canonical_count_not_one', 'both'), ('rendered_duplicate_robots_meta', 'both'))
CATALOG['R10'] += (('score_scope_structure', ''),)
DERIVED = {'score_approved_links', 'score_resource_health', 'score_scope_structure'}


def _worst(outcomes):
    if any(x not in ('PASS', 'WARN', 'FAIL') for x in outcomes):
        return 'NOT_RUN'
    return 'FAIL' if 'FAIL' in outcomes else 'WARN' if 'WARN' in outcomes else 'PASS'


def _derived(rows, edges, count):
    def make(req, rule, page, viewport, outcome):
        return dict(req=req, rule=rule, page=page, viewport=viewport, outcome=outcome)
    for page in range(count):
        current = [r for r in rows if r['page'] == page]
        links_known = all({r['outcome'] for r in current if r['req'] == 'R10'
                           and r['rule'] == 'rendered_links_unmeasured' and r['viewport'] == vp} == {'PASS'}
                          for vp in VIEWPORTS)
        link_rows = [r['outcome'] for r in current if r['req'] == 'R04' and r['rule'].startswith('link_http_')]
        has_edges = any(edge[0] == page for edge in edges)
        link_health = _worst(link_rows) if links_known and (bool(link_rows) == has_edges) else 'NOT_RUN'
        yield make('R04', 'score_approved_links', page, '', link_health)
        inbound = {r['outcome'] for r in current if r['req'] == 'R10' and r['rule'] in
                   ('scope_inbound_observed', 'scope_no_inbound_candidate', 'scope_inbound_unmeasured')}
        structure = ('PASS' if page == 0 else next(iter(inbound)) if len(inbound) == 1 else 'NOT_RUN')
        yield make('R10', 'score_scope_structure', page, '', structure if links_known else 'NOT_RUN')
        for vp in VIEWPORTS:
            relevant = [r for r in current if r['req'] == 'R05' and r['viewport'] == vp]
            observed = all(len({r['outcome'] for r in relevant if r['rule'] == rule}) == 1
                           and all(r['outcome'] in ('PASS', 'WARN', 'FAIL') for r in relevant if r['rule'] == rule)
                           for rule in ('javascript_exception', 'console_error', 'broken_image_candidate'))
            resource_rows = [r['outcome'] for r in relevant if r['rule'].startswith(('browser_resource_', 'approved_resource_', 'resource_evidence_', 'browser_requests_blocked', 'network_not_measured'))]
            yield make('R05', 'score_resource_health', page, vp, _worst(resource_rows) if observed else 'NOT_RUN')


def score_result(result):
    """Recompute from the internal/validated result, ignoring supplied scores.

    Equal domain weights are owner-approved; this is a development implementation
    of the limited rule catalog, not a full-site grade or a release approval.
    """
    count = result['page_count']
    rows = [r for r in result['findings'] if r['req'] != 'R09' and r['rule'] not in DERIVED]
    inputs = rows + list(_derived(rows, result.get('edges', []), count))
    inputs.extend(lab_score_rows(result.get('lighthouse_runs'), count))
    computed = evaluate_slots(inputs, count, policy=CATALOG, weights=dict.fromkeys(DOMAINS, 1))
    coverage = result.get('coverage') or {}
    evidence = result.get('http_evidence') or {}
    context = result.get('scan_context') or {}
    reasons = []
    if result.get('mode') != 'SCOPED_BROWSER_PARTIAL':
        reasons.append('SCOPED_BROWSER_REQUIRED')
    if (coverage.get('requested') != count or coverage.get('received') != count
            or coverage.get('cancelled') is not False or coverage.get('failures') != []):
        reasons.append('COVERAGE_INCOMPLETE')
    pages = evidence.get('pages', [])
    if (len(pages) != count or any(p.get('page') != i or p.get('observed_at') is None or p.get('status') is None
                                  for i, p in enumerate(pages)) or not context.get('playwright')):
        reasons.append('PROVENANCE_INCOMPLETE')
    elif result.get('mode') == 'SCOPED_BROWSER_PARTIAL':
        reasons.extend(source_conflicts(rows, result.get('edges', []), pages, result.get('link_evidence')))
    if any(r['rule'] in ('observation_incomplete', 'browser_requests_blocked', 'resource_evidence_limit',
                         'resource_evidence_unavailable', 'network_not_measured') and r['outcome'] in ('NOT_RUN', 'ERROR') for r in rows):
        reasons.append('BROWSER_COVERAGE_INCOMPLETE')
    if computed['score'] is None:
        reasons.append('REQUIRED_SCORE_SLOT_UNMEASURED')
    eligible = not reasons
    domains = [{**d, 'score': round(float(Fraction(100*d['passed'], d['expected'])), 2) if eligible else None}
               for d in computed['domains']]
    return {'policy': POLICY_ID, 'weights_approved': True, 'policy_approved': False,
            'status': 'MEASURED_CANDIDATE' if eligible else 'INCOMPLETE',
            'score': computed['score'] if eligible else None, 'domains': domains,
            'reasons': reasons, 'slots': computed['slots'], 'weight_denominator': computed['weight_denominator'],
            'sale_approved': False, 'catalog': {k: [list(slot) for slot in v] for k, v in CATALOG.items()},
            'lab_targets': {k: {'unit': u, 'maximum': m} for k, (u, m) in LAB_TARGETS.items()}}


def attach_score(result):
    """Keep CLI, report and priority status in agreement on the same result."""
    if result['package'] == 'PREMIUM':
        result['score_readiness'] = score_result(result)
        plan = merge_lab_priorities(improvement_plan(result['findings']), result)
        plan['score_status'] = result['score_readiness']['status']
        result['improvement_plan'] = plan
    return result

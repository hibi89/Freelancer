"""Cross-check score inputs against independently retained HTTP evidence."""
from .checks.behavior import http_finding

HTTP_RULES = frozenset(('http_status', 'http_missing', 'http_server_error', 'http_unconfirmed'))


def _key(row):
    return (row['page'], row['rule'], row['outcome'], row['viewport'])


def _expected(page, status, *, link=False):
    row = http_finding(page, status)
    return (page, ('link_' if link else '') + row.rule, row.outcome, row.viewport)


def source_conflicts(rows, edges, pages, links):
    """Return fixed reason codes; never infer a successful observation.

    Call after the normal coverage/provenance checks. Legacy results without
    per-edge evidence cannot score nonempty graphs. No raw URL is required.
    """
    reasons = []
    status = {p['page']: p['status'] for p in pages}
    actual = {_key(r) for r in rows if r['req'] == 'R04' and r['rule'] in HTTP_RULES}
    expected = {_expected(page, value) for page, value in status.items()}
    if actual != expected:
        reasons.append('SCORE_HTTP_EVIDENCE_CONFLICT')
    graph = {tuple(edge) for edge in edges}
    actual_links = {_key(r) for r in rows if r['req'] == 'R04' and r['rule'].startswith('link_http_')}
    if links is None:
        if graph or actual_links:
            reasons.append('SCORE_LINK_EVIDENCE_MISSING')
        return reasons
    pairs = {(r['source'], r['target']) for r in links}
    if (pairs != graph or len(links) != len(pairs)
            or any(r['target'] not in status or r['status'] != status[r['target']] for r in links)
            or actual_links != {_expected(r['source'], r['status'], link=True) for r in links}):
        reasons.append('SCORE_LINK_EVIDENCE_CONFLICT')
    return reasons


def slot_state(outcomes):
    if not outcomes:
        return 'NOT_RUN', 'MISSING'
    if len(outcomes) != 1:
        return 'NOT_RUN', 'CONFLICT'
    outcome = next(iter(outcomes))
    if outcome not in ('PASS', 'FAIL', 'WARN'):
        return 'NOT_RUN', 'UNMEASURED'
    return outcome, 'OBSERVED'

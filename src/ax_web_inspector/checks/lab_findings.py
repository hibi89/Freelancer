"""Single projection of local lab evidence into report finding rows."""
from dataclasses import asdict
from .behavior import Finding
from .performance_status import metric_coverage
from ..score_policy import LAB_TARGETS


def lab_findings(runs):
    for run in runs:
        page = run['page']
        if run['status'] != 'MEASURED':
            yield Finding('R09', 'lighthouse_lab', page, run['status'], 'INFO')
            continue
        evidence = run['evidence']
        measured = metric_coverage(run)
        incomplete = any(run[k] for k in ('blocked_requests', 'network_errors', 'http_errors'))
        complete = len(measured) == len(LAB_TARGETS) and not incomplete
        yield Finding('R09', 'lighthouse_lab', page, 'PASS' if complete else 'NOT_RUN', 'INFO', len(measured))
        for audit in evidence['accessibility']:
            outcome = audit['status']
            if incomplete:
                # A resource-limited page is not evidence of accessibility success.
                outcome = {'PASS': 'NOT_RUN', 'FAIL': 'WARN'}.get(outcome, outcome)
            yield Finding('R08', 'lighthouse_' + audit['id'].replace('-', '_'), page, outcome,
                          'MEDIUM' if outcome in ('WARN', 'FAIL') else 'INFO', int(outcome in ('WARN', 'FAIL')))


def reconcile_lab_findings(rows, runs):
    """Derive local lab rows only from already sanitized runs; preserve other checks."""
    result = [r for r in rows if not (r['req'] == 'R09' or
              (r['req'] == 'R08' and r['rule'].startswith('lighthouse_')))]
    result.extend(asdict(row) for row in lab_findings(runs))
    order = {'HIGH': 0, 'MEDIUM': 1, 'INFO': 2}
    return sorted(result, key=lambda f: (order[f['severity']], f['page'], f['req'], f['rule'],
                                        f['viewport'], f['outcome'], f['count']))

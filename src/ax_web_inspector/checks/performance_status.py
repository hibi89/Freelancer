"""Coverage of the five required lab metrics; not a site quality grade."""
from ..score_policy import LAB_TARGETS
from .performance_diagnostics import audit_failure_suffix


def metric_coverage(run):
    """Return measured IDs only for a structurally consistent local lab run."""
    evidence = run.get('evidence')
    if run.get('status') != 'MEASURED' or not isinstance(evidence, dict):
        return ()
    if evidence.get('source') != 'SCOPED_CHROMIUM_LAB':
        return ()
    metrics = evidence.get('metrics')
    if not isinstance(metrics, list):
        return ()
    measured = []
    for key, (unit, _) in LAB_TARGETS.items():
        matches = [m for m in metrics if isinstance(m, dict) and m.get('id') == key]
        if len(matches) == 1 and matches[0].get('unit') == unit and matches[0].get('status') == 'MEASURED':
            value = matches[0].get('value')
            if type(value) in (int, float) and 0 <= value <= (1e7 if unit == 'ms' else 100):
                measured.append(key)
    return tuple(measured)


def complete_lab_runs(runs, count):
    """A full self-test requires every page and all metrics, without route errors."""
    if type(count) is not int or count < 1 or not isinstance(runs, list) or len(runs) != count:
        return False
    for page, run in enumerate(runs):
        if (not isinstance(run, dict) or type(run.get('page')) is not int or run['page'] != page
                or len(metric_coverage(run)) != len(LAB_TARGETS)
                or any(type(run.get(k)) is not int or run[k] != 0 for k in
                       ('blocked_requests', 'network_errors', 'http_errors'))):
            return False
    return True


def unavailable_reason(audits):
    """Classify all-missing metrics without retaining raw audit messages or URLs."""
    kinds = set()
    for key, (unit, _) in LAB_TARGETS.items():
        audit = audits.get(key)
        if not isinstance(audit, dict):
            kinds.add('MISSING')
        elif audit.get('errorMessage'):
            kinds.add('AUDIT_ERROR')
        elif audit.get('scoreDisplayMode') != 'numeric' or audit.get('numericUnit') not in (
                ('ms', 'millisecond') if unit == 'ms' else (unit,)):
            kinds.add('FORMAT')
        else:
            kinds.add('VALUE')
    if kinds == {'AUDIT_ERROR'}:
        return 'LIGHTHOUSE_METRICS_UNAVAILABLE_' + audit_failure_suffix([audits[key] for key in LAB_TARGETS])
    if len(kinds) == 1:
        return 'LIGHTHOUSE_METRICS_UNAVAILABLE_' + next(iter(kinds))
    return 'LIGHTHOUSE_METRICS_UNAVAILABLE'

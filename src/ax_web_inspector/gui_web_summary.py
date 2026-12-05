"""Read-only dashboard projection of already validated scan results."""
from collections import Counter
from .diagnosis_status import diagnosis_status
from .gui_web_evidence import evidence_rows

METRICS = ('largest-contentful-paint', 'first-contentful-paint', 'total-blocking-time', 'speed-index', 'cumulative-layout-shift')
DOMAINS = ('R04', 'R05', 'R06', 'R07', 'R08', 'R09', 'R10')


def dashboard_summary(result):
    rows = result['findings']
    readiness = result.get('score_readiness') or {}
    eligible = (result['package'] == 'PREMIUM' and result['mode'] == 'SCOPED_BROWSER_PARTIAL'
                and readiness.get('status') == 'MEASURED_CANDIDATE')
    domains = {d['req']: d for d in readiness.get('domains', [])} if result['package'] == 'PREMIUM' else {}
    runs = result.get('lighthouse_runs') or [] if result['package'] != 'STANDARD' else []
    first = next((r for r in runs if r['page'] == 0), None)
    evidence = first.get('evidence') if first and first['status'] == 'MEASURED' else None
    values = {m['id']: m for m in evidence['metrics'] if m['status'] == 'MEASURED'} if evidence else {}
    metrics = [{'id': key, 'value': values[key]['value'] if key in values else None,
                'unit': 'unitless' if key == METRICS[-1] else 'ms'} for key in METRICS]
    measured = sum(m['status'] == 'MEASURED' for r in runs if r['status'] == 'MEASURED'
                   for m in r['evidence']['metrics'])
    audits = Counter(a['status'] for r in runs if r['status'] == 'MEASURED'
                     for a in r['evidence']['accessibility'])
    priorities = (result.get('improvement_plan') or {}).get('priorities', []) if result['package'] == 'PREMIUM' else []
    return {'diagnosis': diagnosis_status(result), 'package': result['package'], 'mode': result['mode'], 'page_count': result['page_count'],
            'counts': dict(Counter(r['outcome'] for r in rows)), 'findings': evidence_rows(result)[:100], 'total_findings': len(rows),
            'score': readiness.get('score') if eligible else None,
            'score_status': ('MEASURED_CANDIDATE' if eligible else 'INCOMPLETE') if result['package'] == 'PREMIUM' else 'NOT_APPLICABLE',
            'score_reasons': readiness.get('reasons', []) if result['package'] == 'PREMIUM' else [],
            'domains': [{'req': key, 'score': domains[key]['score'] if eligible else None,
                         'measured': domains[key]['measured'], 'expected': domains[key]['expected']} for key in DOMAINS if key in domains],
            'metrics': metrics, 'lab_measured': measured, 'lab_expected': len(runs)*len(METRICS),
            'lab_status': first['status'] if first else 'NOT_RUN', 'lab_reason': first.get('reason') if first else None,
            'lab_version': evidence['version'] if evidence else None,
            'audit_counts': dict(audits), 'priorities': priorities[:30], 'total_priorities': len(priorities)}

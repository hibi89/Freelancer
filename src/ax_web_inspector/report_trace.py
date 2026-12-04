"""Deterministic check references derived only from validated report data."""
import hashlib
import json

_HTTP_RULES = frozenset(('http_status', 'http_missing', 'http_server_error',
                         'http_unconfirmed', 'approved_redirect'))


def check_trace(result):
    """Index the sanitized findings; do not infer missing observation times.

    A check ID identifies a row within this result, not an external attestation.
    Only direct HTTP and measured local Lighthouse rows can link a timestamp.
    The scan finish time is a run-level boundary, not a per-check timestamp.
    """
    http = {p['page']: p for p in result.get('http_evidence', {}).get('pages', [])}
    lab = {p['page']: p for p in result.get('lighthouse_runs', [])}
    version = result.get('scan_context', {}).get('rule_version')
    traces = []
    for index, row in enumerate(result['findings']):
        payload = json.dumps(row, sort_keys=True, separators=(',', ':'), ensure_ascii=True)
        digest = hashlib.sha256(payload.encode('ascii')).hexdigest()
        page, rule, req = row['page'], row['rule'], row['req']
        observed_at = None
        evidence_ids = []
        if req == 'R04' and rule in _HTTP_RULES and not row['viewport']:
            response = http.get(page)
            if response and response['status'] is not None and row['outcome'] not in ('NOT_RUN', 'ERROR'):
                evidence_ids.append(f'http.page.{page}')
                observed_at = response['observed_at']
        elif (req == 'R09' and rule == 'lighthouse_lab') or (req == 'R08' and rule.startswith('lighthouse_')):
            run = lab.get(page)
            if run and run['status'] == 'MEASURED' and row['outcome'] not in ('NOT_RUN', 'ERROR'):
                evidence = run['evidence']
                if req == 'R09' or any('lighthouse_' + a['id'].replace('-', '_') == rule for a in evidence['accessibility']):
                    evidence_ids.append(f'lighthouse.page.{page}')
                    observed_at = evidence['observed_at']
        traces.append({'check_id': f'C{index+1:05d}-{digest[:12]}', 'row_sha256': digest,
                       'rule_version': version, 'evidence_ids': evidence_ids,
                       'observed_at': observed_at})
    return traces

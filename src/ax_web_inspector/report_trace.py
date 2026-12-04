"""Deterministic check references derived only from validated report data."""
import hashlib
import json
from .ui_evidence import RULES, ui_evidence_id
from .site_evidence import seo_evidence_id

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
    ui = {(r['page'], r['viewport'], r['rule']): r for r in result.get('ui_evidence', [])}
    seo = {(r['page'], r['viewport'], r['rule']): r for r in result.get('seo_evidence', [])}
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
        elif req == 'R06' and row['outcome'] in ('PASS', 'WARN'):
            detail = seo.get((page, row['viewport'], rule))
            if detail:
                evidence_ids.append(seo_evidence_id(detail))
        elif rule in RULES and req == RULES[rule][0] and row['outcome'] == 'WARN':
            detail = ui.get((page, row['viewport'], rule))
            if detail and len(detail['elements']) == row['count']:
                evidence_ids.append(ui_evidence_id(detail))
        traces.append({'check_id': f'C{index+1:05d}-{digest[:12]}', 'row_sha256': digest,
                       'rule_version': version, 'evidence_ids': evidence_ids,
                       'observed_at': observed_at})
    return traces

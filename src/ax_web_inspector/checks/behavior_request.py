"""Bounded approved-resource observations; no URL or response text is exported."""
from collections import Counter
from .behavior import Finding


class ResourceEvidence:
    LIMIT = 120

    def __init__(self, resources):
        self._ids = {url: index for index, url in enumerate(resources)}
        self._events = []
        self._omitted = 0

    def record(self, target, method, kind, status=None):
        if target not in self._ids or method not in ('GET', 'HEAD'):
            return
        if kind == 'http':
            if type(status) is not int or not 200 <= status <= 599:
                return
        elif kind not in ('blocked', 'network_error') or status is not None:
            return
        if len(self._events) >= self.LIMIT:
            self._omitted = min(self._omitted + 1, 10_000_000)
            return
        self._events.append((self._ids[target], method, kind, status))

    def snapshot(self):
        return {'events': tuple(self._events), 'omitted': self._omitted}


def request_findings(observation):
    if observation.outcome != 'OBSERVED_SCOPED':
        return []
    data = observation.dom.get('resource_evidence')
    page = observation.page_index
    viewport = 'x'.join(map(str, observation.viewport))
    if data is None:
        return [Finding('R05', 'resource_evidence_unavailable', page, 'NOT_RUN', 'INFO', viewport=viewport)]
    findings = []
    for (index, method, kind, status), count in Counter(data['events']).items():
        rule = f'approved_resource_{index}_{method.lower()}_{kind}'
        if kind == 'http':
            rule += f'_{status}'
            outcome = 'PASS' if 200 <= status < 300 else 'FAIL' if status in (404, 410) else 'WARN'
        else:
            outcome = 'NOT_RUN' if kind == 'blocked' else 'WARN'
        severity = 'MEDIUM' if outcome in ('WARN', 'FAIL') else 'INFO'
        findings.append(Finding('R05', rule, page, outcome, severity, count, viewport))
    if data['omitted']:
        findings.append(Finding('R05', 'resource_evidence_limit', page, 'NOT_RUN', 'INFO', data['omitted'], viewport))
    return findings

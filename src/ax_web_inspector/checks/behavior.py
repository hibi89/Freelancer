"""Evidence-only findings for scoped HTTP and actual browser observations."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Finding:
    req: str
    rule: str
    page: int
    outcome: str
    severity: str
    count: int = 0
    viewport: str = ""


def http_finding(page, status):
    if status is None:
        return Finding("R04", "http_status", page, "NOT_RUN", "INFO")
    if status in (404, 410):
        return Finding("R04", "http_missing", page, "FAIL", "HIGH", 1)
    if status >= 500:
        return Finding("R04", "http_server_error", page, "WARN", "HIGH", 1)
    if 200 <= status < 300:
        return Finding("R04", "http_status", page, "PASS", "INFO")
    return Finding("R04", "http_unconfirmed", page, "WARN", "MEDIUM", 1)


def behavior(observation):
    p = observation.page_index
    vp = "x".join(map(str, observation.viewport))
    if observation.outcome != "OBSERVED_FIXTURE":
        return [Finding("R05", "browser_observation", p, "NOT_RUN", "INFO", viewport=vp)]
    rules = [("javascript_exception", observation.page_errors, "HIGH"),
             ("console_error", observation.console_errors, "MEDIUM"),
             ("broken_image_candidate", observation.dom.get("broken_images"), "MEDIUM")]
    result = []
    for rule, count, severity in rules:
        if count is None:
            result.append(Finding("R05", rule, p, "NOT_RUN", "INFO", viewport=vp))
        else:
            result.append(Finding("R05", rule, p, "WARN" if count else "PASS", severity if count else "INFO", count, vp))
    # Offline/blocked requests cannot establish a real site's network health.
    result.append(Finding("R05", "network_not_measured", p, "NOT_RUN", "INFO", observation.blocked_requests, vp))
    return result

"""Measured viewport rules; not a full accessibility or design audit."""
from .behavior import Finding


def ui_findings(observation):
    p = observation.page_index
    vp = "x".join(map(str, observation.viewport))
    result = []
    for req, rule, field in [("R07", "horizontal_overflow", "horizontal_overflow_px"), ("R08", "missing_image_alt", "missing_alt")]:
        value = observation.dom.get(field) if observation.outcome == "OBSERVED_FIXTURE" else None
        result.append(Finding(req, rule, p, "NOT_RUN" if value is None else "WARN" if value else "PASS", "MEDIUM" if value else "INFO", value or 0, vp))
    return result

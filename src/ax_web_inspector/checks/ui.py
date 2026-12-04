"""Measured viewport rules; not a full accessibility or design audit."""
from .behavior import Finding
from .ui_extra import extra_ui_findings


def ui_findings(observation):
    p = observation.page_index
    vp = "x".join(map(str, observation.viewport))
    result = []
    for req, rule, field in [("R07", "horizontal_overflow", "horizontal_overflow_px"), ("R08", "missing_image_alt", "missing_alt"), ("R07", "small_control_candidates", "small_control_candidates"), ("R08", "unnamed_field_candidates", "unnamed_field_candidates"), ("R08", "unnamed_button_candidates", "unnamed_button_candidates"), ("R08", "missing_document_language", "missing_document_language")]:
        value = observation.dom.get(field) if observation.outcome in ("OBSERVED_FIXTURE", "OBSERVED_SCOPED") else None
        result.append(Finding(req, rule, p, "NOT_RUN" if value is None else "WARN" if value else "PASS", "MEDIUM" if value else "INFO", value or 0, vp))
    result.extend(extra_ui_findings(observation))
    return result

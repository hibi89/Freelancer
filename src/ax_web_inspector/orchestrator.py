"""Internal synthetic execution path. No customer/live scan or entitlement claim."""
from dataclasses import asdict
from .browser import observe_fixture
from .scope import Response, ScopeError
from .orchestrator_profile import require_package
from .orchestrator_priority import improvement_plan
from .checks.behavior import Finding, behavior, http_finding
from .checks.seo import analyze_documents, link_findings
from .checks.ui import ui_findings

PACKAGES = {"STANDARD": {"R04", "R05"}, "DELUXE": {"R06", "R07", "R08", "R09", "R10"}, "PREMIUM": {"R04", "R05", "R06", "R07", "R08", "R09", "R10", "R12"}}


def summarize(package, plan, responses, observations):
    if package not in PACKAGES:
        raise ScopeError("PACKAGE_DENIED")
    require_package(package)
    rows = []
    seo, edges = analyze_documents(plan, responses)
    if package in ("STANDARD", "PREMIUM"):
        rows.extend(http_finding(i, None if url not in responses else responses[url].status) for i, url in enumerate(plan.pages))
        rows.extend(link_findings(edges, plan, responses))
        for obs in observations:
            rows.extend(behavior(obs))
    if package in ("DELUXE", "PREMIUM"):
        rows.extend(seo)
        for obs in observations:
            rows.extend(ui_findings(obs))
        rows.extend(Finding("R09", "lighthouse_unavailable", i, "NOT_RUN", "INFO") for i in range(len(plan.pages)))
    expected = {(i, vp) for i in range(len(plan.pages)) for vp in ((1280,720),(390,844))}
    seen = {(o.page_index, o.viewport) for o in observations if o.outcome == "OBSERVED_FIXTURE"}
    if seen != expected:
        for req in sorted(PACKAGES[package] & {"R05", "R07", "R08"}):
            rows.append(Finding(req, "observation_incomplete", -1, "NOT_RUN", "INFO"))
    order = {"HIGH": 0, "MEDIUM": 1, "INFO": 2}
    # Keep all per-viewport evidence; identical rows are deduplicated only.
    rows = sorted(set(rows), key=lambda f:(order[f.severity], f.page, f.req, f.rule, f.viewport, f.outcome, f.count))
    result = {"schema_version":1, "mode":"SYNTHETIC_ONLY", "package":package, "status":"PARTIAL", "score":None, "page_count":len(plan.pages), "findings":[asdict(f) for f in rows], "edges":edges if package != "STANDARD" else [], "limitations":["LIVE_BROWSER_HOLD", "FIXTURE_STATUS_NOT_LIVE", "FULL_ACCESSIBILITY_NOT_RUN", "LIGHTHOUSE_NOT_RUN", "ENTITLEMENT_NOT_IMPLEMENTED"]}
    if package == "PREMIUM":
        result["improvement_plan"] = improvement_plan(result["findings"])
    return result


def inspect_fixture(package, plan, resources, *, executable_path=None, cancelled=lambda:False):
    if package not in PACKAGES:
        raise ScopeError("PACKAGE_DENIED")
    require_package(package)
    observations = observe_fixture(plan, resources, executable_path=executable_path, cancelled=cancelled)
    responses = {url:Response(r.status,r.body,None,r.content_type) for url,r in resources.items()}
    return summarize(package, plan, responses, observations)

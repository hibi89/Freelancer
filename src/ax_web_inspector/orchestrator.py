"""Package dispatch for fixture, HTTP, and scoped Chromium observations."""
from dataclasses import asdict
from .browser import observe_fixture
from .scope import Response, ScopeError
from .orchestrator_profile import require_package
from .orchestrator_priority import improvement_plan
from .orchestrator_score import attach_score
from .checks.behavior import Finding, behavior, http_finding
from .checks.seo import analyze_documents, link_findings
from .checks.seo_rendered import analyze_rendered
from .checks.ui import ui_findings
from .checks.performance_status import metric_coverage
from .score_policy import LAB_TARGETS
from .checks.structure import graph_findings, sitemap_findings
from .link_evidence import capture_links
from .ui_evidence import capture_ui_evidence

PACKAGES = {"STANDARD": {"R04", "R05"}, "DELUXE": {"R06", "R07", "R08", "R09", "R10"}, "PREMIUM": {"R04", "R05", "R06", "R07", "R08", "R09", "R10", "R12"}}


def summarize(package, plan, responses, observations, *, lighthouse=None):
    if package not in PACKAGES:
        raise ScopeError("PACKAGE_DENIED")
    require_package(package)
    rows = []
    seo_evidence = [] if package in ('DELUXE', 'PREMIUM') else None
    seo, edges = analyze_documents(plan, responses, evidence=seo_evidence)
    rendered, rendered_edges = analyze_rendered(observations, evidence=seo_evidence)
    edges = sorted(set(edges) | set(rendered_edges))
    if package in ("STANDARD", "PREMIUM"):
        rows.extend(http_finding(i, None if url not in responses else responses[url].status) for i, url in enumerate(plan.pages))
        rows.extend(link_findings(edges, plan, responses))
        for i, url in enumerate(plan.pages):
            if url in responses and responses[url].final_url and responses[url].final_url != url:
                rows.append(Finding("R04", "approved_redirect", i, "WARN", "INFO", 1))
        for obs in observations:
            rows.extend(behavior(obs))
    if package in ("DELUXE", "PREMIUM"):
        rows.extend(seo)
        rows.extend(rendered)
        rows.extend(graph_findings(plan, edges, seo + rendered))
        rows.extend(sitemap_findings(plan, responses))
        for obs in observations:
            rows.extend(ui_findings(obs))
        if lighthouse is None:
            rows.extend(Finding("R09", "lighthouse_unavailable", i, "NOT_RUN", "INFO") for i in range(len(plan.pages)))
        else:
            rows.extend(_lighthouse_findings(lighthouse))
    expected = {(i, vp) for i in range(len(plan.pages)) for vp in ((1280,720),(390,844))}
    seen = {(o.page_index, o.viewport) for o in observations if o.outcome in ("OBSERVED_FIXTURE", "OBSERVED_SCOPED")}
    if seen != expected:
        for req in sorted(PACKAGES[package] & {"R05", "R07", "R08"}):
            rows.append(Finding(req, "observation_incomplete", -1, "NOT_RUN", "INFO"))
    order = {"HIGH": 0, "MEDIUM": 1, "INFO": 2}
    # Keep all per-viewport evidence; identical rows are deduplicated only.
    rows = sorted(set(rows), key=lambda f:(order[f.severity], f.page, f.req, f.rule, f.viewport, f.outcome, f.count))
    result = {"schema_version":1, "mode":"SYNTHETIC_ONLY", "package":package, "status":"PARTIAL", "score":None, "page_count":len(plan.pages), "findings":[asdict(f) for f in rows], "edges":edges if package != "STANDARD" else [], "limitations":["LIVE_BROWSER_HOLD", "FIXTURE_STATUS_NOT_LIVE", "FULL_ACCESSIBILITY_NOT_RUN", "LIGHTHOUSE_NOT_RUN", "ENTITLEMENT_NOT_IMPLEMENTED"]}
    if package in ("STANDARD", "PREMIUM"):
        result["link_evidence"] = capture_links(edges, plan, responses)
    if package in ("DELUXE", "PREMIUM"):
        result["ui_evidence"] = capture_ui_evidence(observations, result["findings"])
        result["seo_evidence"] = seo_evidence
    if package == "PREMIUM":
        result["improvement_plan"] = improvement_plan(result["findings"])
    return attach_score(result)


def _lighthouse_findings(runs):
    for run in runs:
        page = run["page"]
        if run["status"] != "MEASURED":
            yield Finding("R09", "lighthouse_lab", page, run["status"], "INFO")
            continue
        evidence = run["evidence"]
        measured = metric_coverage(run)
        complete = len(measured) == len(LAB_TARGETS) and not any(run[k] for k in
                    ("blocked_requests", "network_errors", "http_errors"))
        yield Finding("R09", "lighthouse_lab", page, "PASS" if complete else "NOT_RUN", "INFO",
                      len(measured))
        incomplete = run["blocked_requests"] or run["network_errors"] or run["http_errors"]
        for audit in evidence["accessibility"]:
            outcome = "WARN" if incomplete and audit["status"] == "FAIL" else audit["status"]
            yield Finding("R08", "lighthouse_" + audit["id"].replace("-", "_"), page, outcome,
                          "MEDIUM" if outcome in ("WARN", "FAIL") else "INFO", int(outcome in ("WARN", "FAIL")))


def inspect_fixture(package, plan, resources, *, executable_path=None, cancelled=lambda:False):
    if package not in PACKAGES:
        raise ScopeError("PACKAGE_DENIED")
    require_package(package)
    observations = observe_fixture(plan, resources, executable_path=executable_path, cancelled=cancelled)
    responses = {url:Response(r.status,r.body,None,r.content_type) for url,r in resources.items()}
    return summarize(package, plan, responses, observations)

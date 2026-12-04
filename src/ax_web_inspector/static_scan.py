"""Authorized read-only HTTP inspection. Never executes downloaded HTML.

This is a development-only partial path; browser/Lighthouse/entitlement HOLD.
"""
from .scope import ScanPlan, ScopeError, ScopedTransport
from .orchestrator import PACKAGES, summarize
from .orchestrator_profile import require_package, allowed_packages
from .report_evidence import start_evidence, record_response, utc_now
from .checks.behavior_resources import inspect_resources
from .orchestrator_priority import improvement_plan


def inspect_http(package, plan, *, cancelled=lambda: False, lighthouse_path=None):
    if package not in PACKAGES or type(plan) is not ScanPlan:
        raise ScopeError('PACKAGE_OR_PLAN_DENIED')
    require_package(package)
    imported = None
    if lighthouse_path is not None:
        if package not in ('DELUXE','PREMIUM'):
            raise ScopeError('LIGHTHOUSE_PACKAGE_DENIED')
        from .checks.performance import load_lighthouse
        try:
            imported = load_lighthouse(lighthouse_path, plan)
        except OSError:
            raise ScopeError('LIGHTHOUSE_FILE_UNREADABLE') from None
    transport = ScopedTransport(plan, cancelled=cancelled)
    evidence = start_evidence(plan)
    responses = {}
    failures = []
    for index, url in enumerate(plan.pages):
        if cancelled():
            break
        try:
            # No discovery or implicit requests to non-approved pages.
            response = transport.fetch(url)
            record_response(evidence, plan, index, response)
            responses[url] = response
        except ScopeError as exc:
            failures.append({'page': index, 'reason': str(exc)})
            # Safety/budget/robots failures end the run rather than retrying.
            break
    result = summarize(package, plan, responses, [])
    if package in ('STANDARD','PREMIUM'):
        for index,url in enumerate(plan.pages):
            response = responses.get(url)
            if response and response.final_url and response.final_url != url:
                result['findings'].append({'req':'R04','rule':'approved_redirect','page':index,'outcome':'WARN','severity':'INFO','count':1,'viewport':''})
    if package in ('STANDARD','PREMIUM') and plan.resources and not failures and not cancelled():
        result['findings'].extend(inspect_resources(plan,responses,transport,cancelled))
    if package == 'PREMIUM':
        result['improvement_plan'] = improvement_plan(result['findings'])
    result.update(mode='SCOPED_HTTP_PARTIAL', status='PARTIAL', score=None,
                  limitations=['LIVE_BROWSER_HOLD','HTTP_ONLY_NO_JS','FULL_ACCESSIBILITY_NOT_RUN','LIGHTHOUSE_NOT_RUN','ENTITLEMENT_NOT_IMPLEMENTED'],
                  coverage={'requested':len(plan.pages),'received':len(responses),'cancelled':bool(cancelled()),'failures':failures})
    evidence['finished_at']=utc_now()
    result['http_evidence']=evidence
    if imported is not None:
        result['imported_lighthouse']=imported
    # The report deliberately contains page indices, not raw URLs or bodies.
    return result


def main(argv=None):
    import argparse
    import json
    parser = argparse.ArgumentParser(description='AX Web Inspector development-only scoped HTTP partial inspection')
    parser.add_argument('--url', required=True)
    parser.add_argument('--page', action='append', default=[])
    parser.add_argument('--resource', action='append', default=[], help='Explicitly approved same-origin static resource URL')
    parser.add_argument('--package', choices=allowed_packages(), required=True)
    parser.add_argument('--authorized', action='store_true')
    parser.add_argument('--terms-checked', action='store_true')
    parser.add_argument('--lighthouse-json', help='Optional unverified local LHR for the starting URL')
    parser.add_argument('--output', help='Existing local output directory for partial HTML/PDF reports')
    parser.add_argument('--development-partial', action='store_true', required=True)
    args = parser.parse_args(argv)
    try:
        plan = ScanPlan(args.url,args.authorized,args.terms_checked,tuple(args.page),resources=tuple(args.resource))
        result = inspect_http(args.package,plan,lighthouse_path=args.lighthouse_json)
    except ScopeError as exc:
        print(json.dumps({'status':'REJECTED','reason':str(exc),'sale_approved':False}))
        return 2
    if args.output:
        from .report import export_report
        from .gui import preflight
        try:
            folder, manifest=export_report(result,args.output,executable_path=preflight())
            print(json.dumps({'status':manifest['status'],'folder':str(folder),'sale_approved':False},ensure_ascii=False))
        except (OSError,ScopeError):
            print(json.dumps({'status':'REPORT_EXPORT_FAILED','sale_approved':False}))
    else:
        print(json.dumps(result,ensure_ascii=False))
    return 2  # partial is never a full successful product scan


if __name__ == '__main__':
    raise SystemExit(main())

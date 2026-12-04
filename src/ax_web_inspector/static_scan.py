"""Development inspection entry point for approved HTTP and Chromium scans."""
from .scope import ScanPlan, ScopeError, ScopedTransport
from .orchestrator import PACKAGES, summarize
from .orchestrator_profile import require_package, allowed_packages
from .report_evidence import start_evidence, record_response, utc_now
from .report_context import capture_context
from .checks.behavior_resources import inspect_resources
from .orchestrator_priority import improvement_plan


def inspect_http(package, plan, *, cancelled=lambda: False, lighthouse_path=None, progress=lambda _: None):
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
    context = capture_context(plan, "SCOPED_HTTP_PARTIAL")
    responses = {}
    failures = []
    for index, url in enumerate(plan.pages):
        if cancelled():
            break
        progress(f'HTTP 페이지 {index + 1}/{len(plan.pages)} 검사 중')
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
    if package in ('STANDARD','PREMIUM') and plan.resources and not failures and not cancelled():
        progress('승인 자원 검사 중')
        result['findings'].extend(inspect_resources(plan,responses,transport,cancelled))
    if package == 'PREMIUM':
        result['improvement_plan'] = improvement_plan(result['findings'])
    result.update(mode='SCOPED_HTTP_PARTIAL', status='PARTIAL', score=None,
                  limitations=['LIVE_BROWSER_HOLD','HTTP_ONLY_NO_JS','FULL_ACCESSIBILITY_NOT_RUN','LIGHTHOUSE_NOT_RUN','ENTITLEMENT_NOT_IMPLEMENTED'],
                  coverage={'requested':len(plan.pages),'received':len(responses),'cancelled':bool(cancelled()),'failures':failures})
    evidence['finished_at']=utc_now()
    result['http_evidence']=evidence
    result['scan_context']=context
    if imported is not None:
        result['imported_lighthouse']=imported
    # The report deliberately contains page indices, not raw URLs or bodies.
    return result


def inspect_browser(package, plan, *, executable_path=None, cancelled=lambda: False, progress=lambda _: None):
    if package not in PACKAGES or type(plan) is not ScanPlan:
        raise ScopeError('PACKAGE_OR_PLAN_DENIED')
    require_package(package)
    from .browser_live import run_browser
    from .checks.performance_runner import unmeasured

    evidence = start_evidence(plan)
    context = capture_context(plan, "SCOPED_BROWSER_PARTIAL")
    transport = ScopedTransport(plan, cancelled=cancelled)
    performance = package in ('DELUXE', 'PREMIUM')
    observations, responses, failures, audits = run_browser(
        transport, executable_path=executable_path, lighthouse=performance,
        record=lambda index, response: record_response(evidence, plan, index, response), progress=progress)
    was_cancelled = bool(cancelled()) or any(f['reason'] == 'CANCELLED' for f in failures)
    failures = [f for f in failures if f['reason'] != 'CANCELLED']
    if performance and not audits:
        reason = 'CANCELLED' if was_cancelled else 'BROWSER_INSPECTION_INCOMPLETE'
        audits = [unmeasured(index, 'NOT_RUN', reason) for index in range(len(plan.pages))]
    result = summarize(package, plan, responses, observations, lighthouse=audits if performance else None)
    result.update(mode='SCOPED_BROWSER_PARTIAL',
                  coverage={'requested': len(plan.pages), 'received': len(responses),
                            'cancelled': was_cancelled, 'failures': failures},
                  limitations=['APPROVED_SCOPED_RESPONSES', 'FULL_ACCESSIBILITY_NOT_RUN',
                               'ENTITLEMENT_NOT_IMPLEMENTED'])
    evidence['finished_at'] = utc_now()
    result['http_evidence'] = evidence
    result['scan_context'] = context
    if performance:
        result['lighthouse_runs'] = audits
    return result


def main(argv=None):
    import argparse
    import json
    from pathlib import Path
    parser = argparse.ArgumentParser(description='AX Web Inspector development-only scoped partial inspection')
    parser.add_argument('--url', required=True)
    parser.add_argument('--page', action='append', default=[])
    parser.add_argument('--resource', action='append', default=[], help='Explicitly approved same-origin static resource URL')
    parser.add_argument('--package', choices=allowed_packages(), required=True)
    parser.add_argument('--authorized', action='store_true')
    parser.add_argument('--terms-checked', action='store_true')
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--browser', action='store_true', help='Use scoped Chromium; run Lighthouse for DELUXE/PREMIUM')
    mode.add_argument('--lighthouse-json', help='Optional unverified local LHR for the starting URL in HTTP mode')
    parser.add_argument('--output', help='Existing local output directory for partial HTML/PDF reports')
    parser.add_argument('--development-partial', action='store_true', required=True)
    args = parser.parse_args(argv)
    try:
        plan = ScanPlan(args.url,args.authorized,args.terms_checked,tuple(args.page),resources=tuple(args.resource))
        executable = None
        if args.output and not Path(args.output).is_dir():
            raise ScopeError('OUTPUT_PARENT_INVALID')
        if args.browser or args.output:
            from .gui import preflight
            executable = preflight()
        if args.browser:
            if args.package in ('DELUXE', 'PREMIUM'):
                from .checks.performance_runner import preflight_lighthouse
                preflight_lighthouse()
            result = inspect_browser(args.package, plan, executable_path=executable)
        else:
            result = inspect_http(args.package, plan, lighthouse_path=args.lighthouse_json)
    except KeyboardInterrupt:
        print(json.dumps({'status':'CANCELLED','sale_approved':False}))
        return 130
    except ScopeError as exc:
        print(json.dumps({'status':'REJECTED','reason':str(exc),'sale_approved':False}))
        return 2
    if args.output:
        from .report import export_report
        try:
            folder, manifest=export_report(result,args.output,executable_path=executable)
            print(json.dumps({'status':manifest['status'],'folder':str(folder),'sale_approved':False},ensure_ascii=False))
        except (OSError,ScopeError):
            print(json.dumps({'status':'REPORT_EXPORT_FAILED','sale_approved':False}))
    else:
        print(json.dumps(result,ensure_ascii=False))
    return 2  # partial is never a full successful product scan


if __name__ == '__main__':
    raise SystemExit(main())

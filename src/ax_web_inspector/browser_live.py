"""Observe explicitly scoped remote pages in a fresh, guarded Chromium."""
import asyncio
from contextlib import suppress

from .browser import DOM_SCRIPT, Observation
from .checks.ui_extra import UI_EXTRA_SCRIPT
from .checks.seo_rendered import RENDERED_SEO_SCRIPT, sanitize_rendered_dom
from .browser_scope import BrowserResponses, DenyProxy, PageRoutes
from .scope import ScopeError, normalize_url


VIEWPORTS = ((1280, 720), (390, 844))
CONTEXT_OPTIONS = {"accept_downloads": False, "service_workers": "block"}


async def within_stage(operation, transport, timeout_code):
    if transport.cancelled():
        operation.close()
        raise ScopeError("CANCELLED")
    try:
        seconds = transport.budget.remaining()
    except ScopeError:
        operation.close()
        raise
    deadline = asyncio.get_running_loop().time() + seconds
    task = asyncio.create_task(operation)
    try:
        while not task.done():
            if transport.cancelled():
                raise ScopeError("CANCELLED")
            remaining = deadline - asyncio.get_running_loop().time()
            if remaining <= 0:
                raise ScopeError(timeout_code)
            await asyncio.wait((task,), timeout=min(.05, remaining))
        if transport.cancelled():
            raise ScopeError("CANCELLED")
        return task.result()
    finally:
        if not task.done():
            task.cancel()
            with suppress(asyncio.CancelledError):
                await task
        elif not task.cancelled():
            task.exception()


async def _observe(page, routes, index, viewport):
    from playwright.async_api import Error

    page_errors = 0
    console_errors = 0

    def page_error(_):
        nonlocal page_errors
        page_errors += 1

    def console(message):
        nonlocal console_errors
        if message.type == "error" and not message.text.startswith((
            "Failed to load resource", "Refused to", "Connecting to ",
            "Framing ", "WebSocket connection to ", "Access to ",
        )):
            console_errors += 1

    page.on("pageerror", page_error)
    page.on("console", console)
    for _ in range(5):
        routes.document_requested = False
        routes.redirect = None
        try:
            await page.goto(routes.target, wait_until="load", timeout=0)
        except Error as exc:
            if routes.redirect and not routes.error:
                routes.target = routes.redirect
                continue
            if "ERR_BLOCKED_BY_ADMINISTRATOR" in str(exc):
                raise ScopeError("BROWSER_ADMIN_POLICY_BLOCKED") from None
            raise ScopeError(routes.error or "BROWSER_NAVIGATION_FAILED") from None
        if routes.error or routes.network.failure or routes.response is None:
            raise ScopeError(routes.error or routes.network.failure or "BROWSER_RESPONSE_MISSING")
        if normalize_url(page.url) != routes.target:
            raise ScopeError("BROWSER_LOCATION_CHANGED")
        dom = await page.evaluate(DOM_SCRIPT)
        try:
            dom['ui_extra'] = await page.evaluate(UI_EXTRA_SCRIPT)
        except Error:
            dom['ui_extra'] = None
        try:
            raw = await page.evaluate(RENDERED_SEO_SCRIPT)
            dom["rendered_seo"] = sanitize_rendered_dom(routes.network.plan, raw)
        except Error:
            dom["rendered_seo"] = None
        if routes.error or routes.network.failure:
            raise ScopeError(routes.error or routes.network.failure)
        if normalize_url(page.url) != routes.target:
            raise ScopeError("BROWSER_LOCATION_CHANGED")
        dom['resource_evidence'] = routes.resource_evidence.snapshot()
        return Observation(index, viewport, routes.response.status, page_errors, console_errors,
                           routes.network_error, routes.blocked, tuple(routes.http_errors), dom,
                           "OBSERVED_SCOPED")
    raise ScopeError("REDIRECT_LIMIT")


async def _inspect(pw, proxy, network, executable, observations, responses, failures, record, progress=lambda _: None):
    from playwright.async_api import Error

    transport = network.transport
    browser = await within_stage(pw.chromium.launch(**proxy.launch_options(executable)),
                                 transport, "BROWSER_START_TIMEOUT")
    try:
        probe = await browser.new_context(**CONTEXT_OPTIONS)
        try:
            await within_stage(proxy.verify(probe, timeout=2500), transport, "BROWSER_PROXY_UNVERIFIED")
        finally:
            await probe.close()
        for index, target in enumerate(network.plan.pages):
            for viewport in VIEWPORTS:
                if transport.cancelled():
                    failures.append({"page": index, "reason": "CANCELLED"})
                    return
                width, height = viewport
                progress(f'Chromium 페이지 {index + 1}/{len(network.plan.pages)} · {width}x{height} 검사 중')
                context = await browser.new_context(**CONTEXT_OPTIONS, viewport={"width": width, "height": height})
                try:
                    page = await context.new_page()
                    routes = PageRoutes(network, page, target)
                    await routes.install(context)
                    try:
                        row = await within_stage(_observe(page, routes, index, viewport),
                                                 transport, "BROWSER_TIMEOUT")
                        observations.append(row)
                    except (ScopeError, Error) as exc:
                        reason = str(exc) if isinstance(exc, ScopeError) else "BROWSER_OBSERVATION_FAILED"
                        failures.append({"page": index, "reason": reason})
                        return
                    finally:
                        await routes.retire(context)
                        if routes.response is not None and target not in responses:
                            responses[target] = routes.response
                            record(index, routes.response)
                finally:
                    await context.close()
    finally:
        await browser.close()


async def _run(transport, executable, lighthouse, record, progress=lambda _: None):
    observations, responses, failures, audits = [], {}, [], []
    if transport.cancelled():
        return observations, responses, [{"page": 0, "reason": "CANCELLED"}], audits
    try:
        from playwright.async_api import async_playwright, Error
    except ImportError:
        return observations, responses, [{"page": 0, "reason": "PLAYWRIGHT_MISSING"}], audits
    network = BrowserResponses(transport)
    try:
        async with async_playwright() as pw, DenyProxy().listening() as proxy:
            await _inspect(pw, proxy, network, executable, observations, responses, failures, record, progress)
            if lighthouse and not failures and not transport.cancelled():
                from .checks.performance_runner import audit_pages
                audits = await audit_pages(proxy, network, executable, responses, progress=progress)
    except (ScopeError, Error, OSError) as exc:
        if not failures:
            failures.append({"page": 0, "reason": str(exc) if isinstance(exc, ScopeError) else "BROWSER_START_FAILED"})
    return observations, responses, failures, audits


def run_browser(transport, *, executable_path, lighthouse, record, progress=lambda _: None):
    return asyncio.run(_run(transport, executable_path, lighthouse, record, progress))

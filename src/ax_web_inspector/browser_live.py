"""Observe explicitly scoped remote pages in a fresh, guarded Chromium."""
import asyncio
import time
from contextlib import suppress

from .browser import DOM_SCRIPT, Observation
from .browser_lifetime import managed_playwright
from .checks.ui_extra import UI_EXTRA_SCRIPT
from .checks.seo_rendered import RENDERED_SEO_SCRIPT, sanitize_rendered_dom
from .browser_scope import BrowserResponses, DenyProxy, PageRoutes
from .scope import ScopeError, normalize_url
from .checks.structure import is_sitemap_response


VIEWPORTS = ((1280, 720), (390, 844))
CONTEXT_OPTIONS = {"accept_downloads": False, "service_workers": "block"}


async def within_stage(operation, transport, timeout_code, *, startup_limit=None):
    if transport.cancelled():
        operation.close()
        raise ScopeError("CANCELLED")
    try:
        seconds = transport.budget.remaining()
        if startup_limit is not None:
            seconds = min(startup_limit, transport.plan.total_seconds - (time.monotonic() - transport.budget.started))
            if seconds <= 0:
                raise ScopeError('TIME_LIMIT')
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


STARTUP_LIMIT = 60

async def startup_stage(operation, transport, code, label, progress):
    from playwright.async_api import TimeoutError as PlaywrightTimeoutError
    started = time.monotonic()
    progress(f'{label} 시작')
    try:
        result = await within_stage(operation, transport, code, startup_limit=STARTUP_LIMIT)
    except PlaywrightTimeoutError:
        progress(f'{label} 실패 · {time.monotonic()-started:.3f}초')
        raise ScopeError(code) from None
    except BaseException:
        progress(f'{label} 실패/취소 · {time.monotonic()-started:.3f}초')
        raise
    progress(f'{label} 완료 · {time.monotonic()-started:.3f}초')
    return result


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


async def cleanup_stage(operation, progress, label, *, grace=3, completion_limit=30):
    """Warn on slow cleanup, fail if completion exceeds its allowance, never abandon ownership."""
    started = asyncio.get_running_loop().time()
    task = asyncio.create_task(operation)
    interrupted = False
    try:
        await asyncio.wait((task,), timeout=grace)
    except asyncio.CancelledError:
        interrupted = True
    if not task.done():
        progress(f'{label} 정리 지연 · 안전 종료 대기')
    while not task.done():
        try:
            await asyncio.shield(task)
        except asyncio.CancelledError:
            if not task.cancelled():
                interrupted = True
        except Exception:
            break
    if interrupted:
        if not task.cancelled():
            task.exception()
        raise asyncio.CancelledError
    result = task.result()
    elapsed = asyncio.get_running_loop().time() - started
    if elapsed > completion_limit:
        raise ScopeError('BROWSER_CLEANUP_DELAYED')
    if elapsed > grace:
        progress(f'{label} 정리 완료 · {elapsed:.3f}초')
    return result


async def _inspect(pw, proxy, network, executable, observations, responses, failures, record, progress=lambda _: None,
                   *, owner=None):
    from playwright.async_api import Error

    transport = network.transport
    launch = pw.chromium.launch if owner is None else owner.launch
    browser = await startup_stage(launch(**proxy.launch_options(executable), timeout=STARTUP_LIMIT*1000),
                                  transport, "BROWSER_START_TIMEOUT", "Chromium 프로세스", progress)
    try:
        probe = await startup_stage(browser.new_context(**CONTEXT_OPTIONS), transport,
                                    "BROWSER_CONTEXT_TIMEOUT", "Chromium 초기 컨텍스트", progress)
        try:
            start = time.monotonic()
            progress('Chromium 프록시 확인 시작')
            await within_stage(proxy.verify(probe, timeout=2500), transport, "BROWSER_PROXY_UNVERIFIED")
            progress(f'Chromium 프록시 확인 완료 · {time.monotonic()-start:.3f}초')
        finally:
            if owner is None:
                await cleanup_stage(probe.close(), progress, 'Chromium 초기 컨텍스트')
            else:
                await owner.cleanup(probe.close(), 'Chromium 초기 컨텍스트')
        for index, target in enumerate(network.plan.pages):
            for viewport in VIEWPORTS:
                if transport.cancelled():
                    failures.append({"page": index, "reason": "CANCELLED"})
                    return
                width, height = viewport
                progress(f'Chromium 페이지 {index + 1}/{len(network.plan.pages)} · {width}x{height} 검사 중')
                routes = None
                try:
                    context = await within_stage(browser.new_context(**CONTEXT_OPTIONS, viewport={"width": width, "height": height}),
                                                 transport, "BROWSER_CONTEXT_TIMEOUT")
                    try:
                        page = await within_stage(context.new_page(), transport, "BROWSER_PAGE_TIMEOUT")
                        routes = PageRoutes(network, page, target)
                        try:
                            await within_stage(routes.install(context), transport, "BROWSER_ROUTE_TIMEOUT")
                            row = await within_stage(_observe(page, routes, index, viewport),
                                                     transport, "BROWSER_TIMEOUT")
                            observations.append(row)
                        finally:
                            await cleanup_stage(routes.retire(context), progress, 'Chromium 요청 경계')
                            if routes.response is not None and target not in responses:
                                responses[target] = routes.response
                                record(index, routes.response)
                    finally:
                        if owner is None:
                            await cleanup_stage(context.close(), progress, 'Chromium 페이지 컨텍스트')
                        else:
                            await owner.cleanup(context.close(), 'Chromium 페이지 컨텍스트')
                except (ScopeError, Error) as exc:
                    reason = str(exc) if isinstance(exc, ScopeError) else "BROWSER_OBSERVATION_FAILED"
                    if (reason == "BROWSER_DOCUMENT_UNSUPPORTED" and routes is not None and not network.failure
                            and routes.target == target and is_sitemap_response(target, routes.response)):
                        # The response was already authorized and fetched by PageRoutes.
                        # Never render XML or follow its links. Structure parser consumes bytes.
                        progress(f'페이지 {index + 1} · 사이트맵 데이터만 관측')
                        break
                    failures.append({"page": index, "reason": reason})
                    return
    finally:
        if owner is None:
            await cleanup_stage(browser.close(), progress, 'Chromium 프로세스')
        else:
            await owner.close_browser(browser, 'Chromium 프로세스')


async def _run(transport, executable, lighthouse, record, progress=lambda _: None):
    observations, responses, failures, audits = [], {}, [], []
    if transport.cancelled():
        return observations, responses, [{"page": 0, "reason": "CANCELLED"}], audits
    try:
        from playwright.async_api import Error
    except ImportError:
        return observations, responses, [{"page": 0, "reason": "PLAYWRIGHT_MISSING"}], audits
    network = BrowserResponses(transport)
    try:
        start = time.monotonic()
        progress('Playwright 드라이버 시작')
        async with DenyProxy().listening() as proxy:
            async with managed_playwright(progress=progress) as pw:
                progress(f'Playwright 드라이버 및 로컬 프록시 준비 · {time.monotonic()-start:.3f}초')
                await _inspect(pw, proxy, network, executable, observations, responses, failures, record, progress,
                               owner=pw if pw.job is not None else None)
            if lighthouse and not failures and not transport.cancelled():
                from .checks.performance_runner import audit_pages
                audits = await audit_pages(proxy, network, executable, responses, progress=progress)
    except (ScopeError, Error, OSError) as exc:
        reason = str(exc) if isinstance(exc, ScopeError) else "BROWSER_START_FAILED"
        if not failures:
            failures.append({"page": 0, "reason": reason})
        elif reason in ('BROWSER_CLEANUP_DELAYED', 'BROWSER_CLEANUP_FAILED', 'BROWSER_PROFILE_CLEANUP_FAILED'):
            # Keep the original page failure; report coverage permits at most
            # one failure row per requested page. Cleanup delay is in progress.
            progress('Chromium 추가 정리 지연 · 최초 실패 사유 보존')
    return observations, responses, failures, audits


def run_browser(transport, *, executable_path, lighthouse, record, progress=lambda _: None):
    return asyncio.run(_run(transport, executable_path, lighthouse, record, progress))

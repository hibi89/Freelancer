"""Real Chromium observation pipeline; live egress remains fail-closed.

Only synthetic, developer-controlled fixture pages are accepted here. This
module does not establish an OS-level browser network sandbox.
"""
from dataclasses import dataclass
from typing import Mapping
from urllib.parse import urlsplit
from .scope import ScanPlan, ScopeError, normalize_url
from .checks.ui_extra import UI_EXTRA_SCRIPT


class BrowserHold(RuntimeError):
    pass


@dataclass(frozen=True)
class FixtureResource:
    body: bytes
    content_type: str = "text/html; charset=utf-8"
    status: int = 200


@dataclass(frozen=True)
class Observation:
    page_index: int
    viewport: tuple[int, int]
    status: int | None
    page_errors: int
    console_errors: int
    failed_requests: int
    blocked_requests: int
    http_errors: tuple[int, ...]
    dom: dict
    outcome: str


# Fixed script, no interpolation of page-derived strings or raw console logs.
DOM_SCRIPT = """() => {
  const q = (s) => Array.from(document.querySelectorAll(s));
  const root = document.documentElement;
  const images = q('img');
  const visible = e => { const r=e.getBoundingClientRect(); const s=getComputedStyle(e); return r.width>0 && r.height>0 && s.visibility!=='hidden' && s.display!=='none'; };
  const controls = q('button,a[href],input:not([type=hidden]),select,textarea').filter(visible);
  const named = e => Boolean((e.getAttribute('aria-label')||'').trim() || (e.getAttribute('aria-labelledby')||'').split(/\\s+/).some(id=>id&&document.getElementById(id)?.textContent.trim()) || (e.labels && Array.from(e.labels).some(l=>l.textContent.trim())) || (e.textContent||'').trim() || (e.getAttribute('title')||'').trim() || (e.matches('input[type=button],input[type=submit],input[type=reset]')&&(e.value||'').trim()));
  const fields = q('input:not([type=hidden]):not([type=button]):not([type=submit]):not([type=reset]),select,textarea').filter(visible);
  const buttons = q('button').filter(visible);
  return {
    title_present: document.title.trim().length > 0,
    description_present: q('meta[name="description"]').some(e => (e.content || '').trim()),
    h1_count: q('h1').length,
    canonical_count: q('link[rel="canonical"]').length,
    robots_count: q('meta[name="robots"]').length,
    link_count: q('a[href]').length,
    image_count: images.length,
    loaded_images: images.filter(e => e.complete && e.naturalWidth > 0).length,
    broken_images: images.filter(e => e.complete && e.naturalWidth === 0).length,
    missing_alt: images.filter(e => !e.hasAttribute('alt')).length,
    small_control_candidates: controls.filter(e=>{const r=e.getBoundingClientRect();return r.width<24 || r.height<24;}).length,
    unnamed_field_candidates: fields.filter(e=>!named(e)).length,
    unnamed_button_candidates: buttons.filter(e=>!named(e)).length,
    missing_document_language: document.documentElement.lang.trim()?0:1,
    horizontal_overflow_px: Math.max(0, root.scrollWidth - root.clientWidth)
  };
}"""


def observe_fixture(plan: ScanPlan, resources: Mapping[str, FixtureResource], *, executable_path=None, cancelled=lambda: False):
    """Exercise the actual observation pipeline without real-site access.

    Only in-memory synthetic HTML is rendered on about:blank. Network
    requests are aborted. HTTP navigation/status and live transport are HOLD.
    """
    if urlsplit(plan.start).hostname is None or not urlsplit(plan.start).hostname.endswith('.test'):
        raise BrowserHold('LIVE_BROWSER_EGRESS_NOT_VERIFIED')
    if len(resources) > 100 or not resources:
        raise ScopeError('FIXTURE_LIMIT')
    approved_origin = (urlsplit(plan.start).scheme, urlsplit(plan.start).netloc)
    fixture = {}
    size = 0
    for url, resource in resources.items():
        target = normalize_url(url)
        parts = urlsplit(target)
        if (parts.scheme, parts.netloc) != approved_origin or target != url:
            raise ScopeError('FIXTURE_ORIGIN_DENIED')
        if not isinstance(resource, FixtureResource) or not isinstance(resource.body, bytes) or not 200 <= resource.status <= 599:
            raise ScopeError('FIXTURE_INVALID')
        size += len(resource.body)
        if size > min(plan.max_bytes, 2 * 1024 * 1024):
            raise ScopeError('FIXTURE_BYTE_LIMIT')
        fixture[target] = resource
    if set(fixture) != set(plan.pages):
        raise ScopeError('FIXTURE_PAGE_SET_MISMATCH')
    if any(r.status != 200 or not r.content_type.startswith('text/html') for r in fixture.values()):
        raise ScopeError('FIXTURE_HTML_ONLY')
    import asyncio
    return asyncio.run(_observe_fixture(plan, fixture, executable_path, cancelled))


async def _observe_fixture(plan, fixture, executable_path, cancelled):
    from .browser_lifetime import managed_playwright

    try:
        from playwright.async_api import TimeoutError as PlaywrightTimeout, Error as PlaywrightError
    except ImportError:
        raise BrowserHold('PLAYWRIGHT_MISSING') from None
    observations = []
    async with managed_playwright() as pw:
        options = {'headless': True, 'chromium_sandbox': True}
        if executable_path:
            options['executable_path'] = executable_path
        browser = await pw.launch(**options)
        try:
            for i, target in enumerate(plan.pages):
                plan.authorize(target)
                for width, height in ((1280, 720), (390, 844)):
                    if cancelled():
                        return tuple(observations)
                    context = await browser.new_context(offline=True, service_workers='block', accept_downloads=False,
                                                        viewport={'width': width, 'height': height})
                    counts = {'page_errors': 0, 'console_errors': 0, 'failed_requests': 0, 'blocked_requests': 0}
                    http_errors = []
                    def bump(key):
                        counts[key] += 1
                    async def route_request(route):
                        bump('blocked_requests')
                        await route.abort()
                    try:
                        await context.route('**/*', route_request)
                        page = await context.new_page()
                        page.on('pageerror', lambda _: bump('page_errors'))
                        page.on('console', lambda msg: bump('console_errors') if msg.type == 'error' else None)
                        page.on('requestfailed', lambda _: bump('failed_requests'))
                        page.on('response', lambda r: http_errors.append(r.status) if r.status >= 400 else None)
                        try:
                            await page.set_content(fixture[target].body.decode('utf-8'), wait_until='load', timeout=plan.request_seconds * 1000)
                            dom = await page.evaluate(DOM_SCRIPT)
                            try:
                                dom['ui_extra'] = await page.evaluate(UI_EXTRA_SCRIPT)
                            except PlaywrightError:
                                dom['ui_extra'] = None
                            observations.append(Observation(i, (width, height), None, **counts, http_errors=tuple(http_errors), dom=dom, outcome='OBSERVED_FIXTURE'))
                        except PlaywrightTimeout:
                            observations.append(Observation(i, (width, height), None, **counts, http_errors=tuple(http_errors), dom={}, outcome='TIMEOUT'))
                    finally:
                        await pw.cleanup(context.close(), '합성 Chromium 컨텍스트')
        finally:
            await pw.close_browser(browser, '합성 Chromium')
    return tuple(observations)

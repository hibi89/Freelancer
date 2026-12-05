"""Run the pinned Lighthouse locally in a Chromium page owned by the guard."""
import asyncio
from contextlib import suppress
from dataclasses import replace
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time

from ..browser_live import CONTEXT_OPTIONS, within_stage
from ..browser_lifetime import CLOSE_SECONDS, finish_cleanup, managed_playwright
from ..browser_scope import PageRoutes
from ..scope import ScopeError
from .runtime_probe import probe_runtime
from .performance_diagnostics import NODE_AUDIT_DIAGNOSTICS
from .performance import ACCESSIBILITY, LAB_HEIGHT, LAB_SCALE, LAB_WIDTH, LIGHTHOUSE_VERSION, METRICS, _parse


_OUTPUT_LIMIT = 64 * 1024
_EMPTY_DOCUMENT = b'<!DOCTYPE html><html xmlns="http://www.w3.org/1999/xhtml"><head><title></title></head><body></body></html>'
_NODE_RUNNER = NODE_AUDIT_DIAGNOSTICS + r"""
import {createRequire} from 'node:module';
import {join} from 'node:path';
import {pathToFileURL} from 'node:url';
import {readFileSync} from 'node:fs';

const [major, minor] = process.versions.node.split('.').map(Number);
if (major < 22 || (major === 22 && minor < 19)) process.exit(21);
const {endpoint, url, ids, screen} = JSON.parse(readFileSync(0, 'utf8'));
const require = createRequire(join(process.cwd(), 'package.json'));
const entry = require.resolve('lighthouse');
const {default: lighthouse} = await import(pathToFileURL(entry).href);
const {default: puppeteer} = createRequire(entry)('puppeteer-core');
const browser = await puppeteer.connect({browserWSEndpoint: endpoint, defaultViewport: null});
try {
  const pages = await browser.pages();
  if (pages.length !== 1 || pages[0].url() !== new URL(url).href) process.exitCode = 22;
  else {
    const {lhr} = await lighthouse(url, {logLevel: 'silent'}, {
      extends: 'lighthouse:default',
      settings: {
        onlyAudits: ids,
        formFactor: 'mobile', throttlingMethod: 'simulate',
        screenEmulation: {...screen, mobile: true, disabled: false},
        disableStorageReset: true, skipAboutBlank: true,
      },
    }, pages[0]);
    const {width, height, deviceScaleFactor} = lhr.configSettings.screenEmulation;
    const safe = {
      lighthouseVersion: lhr.lighthouseVersion, fetchTime: lhr.fetchTime,
      requestedUrl: lhr.requestedUrl, finalDisplayedUrl: lhr.finalDisplayedUrl,
      runtimeError: Boolean(lhr.runtimeError),
      chromiumVersion: (await browser.version()).split('/').at(-1),
      configSettings: {
        formFactor: lhr.configSettings.formFactor,
        throttlingMethod: lhr.configSettings.throttlingMethod,
        screenEmulation: {width, height, deviceScaleFactor},
      },
      audits: {},
    };
    for (const id of ids) {
      const audit = lhr.audits[id];
      if (audit) safe.audits[id] = {
        numericValue: audit.numericValue, numericUnit: audit.numericUnit,
        score: audit.score, scoreDisplayMode: audit.scoreDisplayMode,
        errorMessage: Boolean(audit.errorMessage),
        auditFailureKind: auditFailureKind(audit.errorMessage),
      };
    }
    process.stdout.write(JSON.stringify(safe));
  }
} finally {
  await browser.disconnect();
}
"""

def _runtime():
    root = os.environ.get("AX_LIGHTHOUSE_ROOT")
    node = shutil.which("node")
    if getattr(sys, "frozen", False):
        runtime = Path(sys.executable).resolve().parent / "runtime"
        bundled_node = runtime / "node" / "node.exe"
        bundled_root = runtime / "lighthouse"
        if not root and (bundled_root / "node_modules" / "lighthouse" / "package.json").is_file():
            root = str(bundled_root)
        if bundled_node.is_file():
            node = str(bundled_node)
    if not root or not node:
        raise ScopeError("LIGHTHOUSE_RUNTIME_MISSING")
    root = Path(root).resolve()
    manifest = root / "node_modules" / "lighthouse" / "package.json"
    try:
        with manifest.open(encoding="utf-8") as source:
            package = json.loads(source.read(_OUTPUT_LIMIT))
    except (OSError, ValueError):
        raise ScopeError("LIGHTHOUSE_RUNTIME_MISSING") from None
    if not isinstance(package, dict) or package.get("version") != LIGHTHOUSE_VERSION:
        raise ScopeError("LIGHTHOUSE_VERSION_UNSUPPORTED")
    return node, root


def preflight_lighthouse():
    """Check the selected local runtime before any approved-site request."""
    probe_runtime(*_runtime())


async def _retire_node(process):
    with suppress(ProcessLookupError):
        process.kill()
    # Read the pipe to EOF even when the output limit triggered cancellation.
    # wait() alone can wait for a full pipe to drain on Windows.
    async with asyncio.timeout(CLOSE_SECONDS):
        while await process.stdout.read(8192):
            pass
        await process.wait()


async def _node(runtime, endpoint, target, *, job=None):
    node, root = runtime
    environment = {name: value for name, value in os.environ.items() if name.upper() not in
                   {"NODE_OPTIONS", "NODE_PATH", "NODE_USE_ENV_PROXY"}}
    process = await asyncio.create_subprocess_exec(
        node, "--input-type=module", "--eval", _NODE_RUNNER, cwd=root, env=environment,
        stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.DEVNULL,
        **({"creationflags": subprocess.CREATE_NO_WINDOW} if os.name == "nt" else {}))
    try:
        if job is not None:
            try:
                # The runner reads its input before connecting or doing work.
                job.attach(process)
            except (OSError, AttributeError):
                raise ScopeError('LIGHTHOUSE_PROCESS_OWNERSHIP_FAILED') from None
        payload = {"url": target, "endpoint": endpoint, "ids": [*METRICS, *ACCESSIBILITY],
                   "screen": {"width": LAB_WIDTH, "height": LAB_HEIGHT, "deviceScaleFactor": LAB_SCALE}}
        process.stdin.write(json.dumps(payload).encode("utf-8"))
        try:
            await process.stdin.drain()
        except (BrokenPipeError, ConnectionResetError):
            pass
        process.stdin.close()
        try:
            await process.stdout.readexactly(_OUTPUT_LIMIT + 1)
        except asyncio.IncompleteReadError as exc:
            raw = exc.partial
        else:
            raise ScopeError("LIGHTHOUSE_OUTPUT_LIMIT")
        code = await process.wait()
        if code == 21:
            raise ScopeError("LIGHTHOUSE_NODE_UNSUPPORTED")
        if code != 0:
            raise ScopeError("LIGHTHOUSE_RUN_FAILED")
        return raw
    finally:
        if process.returncode is None:
            try:
                await finish_cleanup(_retire_node(process))
            except (OSError, TimeoutError):
                raise ScopeError('LIGHTHOUSE_CLEANUP_FAILED') from None


def _debug_endpoint(profile):
    try:
        with (Path(profile) / "DevToolsActivePort").open(encoding="ascii") as endpoint:
            port, path = endpoint.read(256).splitlines()
        if not re.fullmatch(r"[0-9]{1,5}", port) or not 1 <= int(port) <= 65535:
            raise ValueError
        if not re.fullmatch(r"/devtools/browser/[0-9a-f-]{36}", path):
            raise ValueError
    except (OSError, ValueError):
        raise ScopeError("LIGHTHOUSE_DEBUG_ENDPOINT_UNAVAILABLE") from None
    return f"ws://127.0.0.1:{port}{path}"


async def _browser_profile(browser):
    session = await browser.new_browser_cdp_session()
    try:
        args = (await session.send("Browser.getBrowserCommandLine"))["arguments"]
    finally:
        await session.detach()
    profiles = [arg.split("=", 1)[1] for arg in args if arg.startswith("--user-data-dir=")]
    if len(profiles) != 1:
        raise ScopeError("LIGHTHOUSE_DEBUG_ENDPOINT_UNAVAILABLE")
    return Path(profiles[0])


AUDIT_CLOSE_LIMIT = 30


async def _close_audit_resource(operation, label, progress):
    from playwright.async_api import Error

    started = time.monotonic()
    progress(f'Lighthouse {label} 정리 시작')
    try:
        await asyncio.wait_for(operation, timeout=AUDIT_CLOSE_LIMIT)
    except TimeoutError:
        progress(f'Lighthouse {label} 정리 시간 초과')
        raise ScopeError('LIGHTHOUSE_CLEANUP_DELAYED') from None
    except (OSError, Error):
        progress(f'Lighthouse {label} 정리 실패')
        raise ScopeError('LIGHTHOUSE_CLEANUP_FAILED') from None
    progress(f'Lighthouse {label} 정리 완료 · {time.monotonic()-started:.3f}초')


async def _prepare_audit_page(page, network, target, response):
    """Commit an empty document under the target policy before tracing starts."""
    from playwright.async_api import Error

    # A first navigation from about:blank can change renderers mid-trace and
    # lose navigationStart (upstream Lighthouse #15382). Keep the real body
    # for the measured navigation and preserve the target's response headers.
    seed = PageRoutes(network, page, target, replace(response, body=_EMPTY_DOCUMENT))

    async def only_seed_document(route):
        if route.request.resource_type == 'document':
            await seed.route(route)
        else:
            await route.abort()

    # The context already has its deny proxy, offline routing and WebSocket
    # guard. This temporary page route never fetches from the transport.
    await page.route('**/*', only_seed_document)
    try:
        try:
            committed = await page.goto(target, wait_until='load')
        except Error:
            raise ScopeError(seed.error or network.failure or 'LIGHTHOUSE_RENDERER_PREPARATION_FAILED') from None
        if seed.error or network.failure or not seed.response or committed is None or committed.status != response.status:
            raise ScopeError(seed.error or network.failure or 'LIGHTHOUSE_RENDERER_PREPARATION_FAILED')
    finally:
        await page.unroute_all(behavior='wait')


async def _run_audit(browser, endpoint, proxy, network, runtime, index, response,
                     *, owner=None, progress=lambda _: None):
    from playwright.async_api import Error

    context = await browser.new_context(**CONTEXT_OPTIONS, no_viewport=True)
    try:
        await proxy.verify(context, timeout=2500)
        page = context.pages[0]
        target = response.final_url
        routes = PageRoutes(network, page, target, response)
        try:
            await routes.install(context)
            await _prepare_audit_page(page, network, target, response)
            started = time.monotonic()
            raw = await _node(runtime, endpoint, target, job=owner.job if owner is not None else None)
            progress(f'Lighthouse 측정 및 Node 종료 완료 · {time.monotonic()-started:.3f}초')
            if routes.error or network.failure or routes.response is None:
                raise ScopeError(routes.error or network.failure or "LIGHTHOUSE_DOCUMENT_NOT_OBSERVED")
            data = _parse(raw, target, index, automated=True)
            return {"page": index, "status": "MEASURED", "reason": None, "evidence": data,
                    "blocked_requests": routes.blocked, "network_errors": routes.network_error,
                    "http_errors": len(routes.http_errors)}
        finally:
            await routes.retire(context)
            # Discard the audited document before disconnecting the browser.
            with suppress(Error):
                await page.goto("about:blank", wait_until="commit", timeout=2000)
    finally:
        if owner is None:
            await _close_audit_resource(context.close(), '컨텍스트', progress)
        else:
            await owner.cleanup(context.close(), 'Lighthouse 컨텍스트')


async def _audit_page(proxy, network, executable, runtime, index, response, *, progress=lambda _: None):
    profile = None
    transport = network.transport
    try:
        async with managed_playwright(prefix='LIGHTHOUSE', progress=progress,
                                      disposable_label='Lighthouse 브라우저') as pw:
            options = proxy.launch_options(executable or pw.chromium.executable_path)
            options["args"].extend(("--enable-automation", "--remote-debugging-address=127.0.0.1", "--remote-debugging-port=0"))
            browser = await within_stage(pw.launch(**options), transport, "LIGHTHOUSE_START_TIMEOUT")
            try:
                profile = await within_stage(_browser_profile(browser), transport, "LIGHTHOUSE_START_TIMEOUT")
                if pw.scratch is not None and profile.resolve().parent != pw.scratch:
                    raise ScopeError("LIGHTHOUSE_DEBUG_ENDPOINT_UNAVAILABLE")
                endpoint = _debug_endpoint(profile)
                return await within_stage(_run_audit(browser, endpoint, proxy, network, runtime, index, response,
                                                     owner=pw if pw.job is not None else None, progress=progress),
                                          transport, "LIGHTHOUSE_TIMEOUT")
            finally:
                if pw.job is None:
                    await _close_audit_resource(browser.close(), '브라우저', progress)
    finally:
        if os.name != 'nt' and profile is not None and profile.exists():
            raise ScopeError("LIGHTHOUSE_PROFILE_CLEANUP_FAILED")


def unmeasured(index, status, reason):
    return {"page": index, "status": status, "reason": reason, "evidence": None,
            "blocked_requests": None, "network_errors": None, "http_errors": None}


async def audit_pages(proxy, network, executable, responses, *, progress=lambda _: None):
    from playwright.async_api import Error

    try:
        runtime = _runtime()
    except ScopeError as exc:
        return [unmeasured(index, "NOT_RUN", str(exc)) for index in range(len(network.plan.pages))]
    result = []
    cleanup_failure = None
    for index, url in enumerate(network.plan.pages):
        response = responses.get(url)
        if network.transport.cancelled() or network.failure:
            reason = "CANCELLED" if network.transport.cancelled() else network.failure
            result.append(unmeasured(index, "NOT_RUN", reason))
        elif cleanup_failure:
            result.append(unmeasured(index, "NOT_RUN", "LIGHTHOUSE_PREVIOUS_CLEANUP_FAILED"))
        elif response is None or not 200 <= response.status < 300:
            result.append(unmeasured(index, "NOT_RUN", "LIGHTHOUSE_PAGE_UNAVAILABLE"))
        elif response.content_type.split(";", 1)[0].strip().lower() not in ("text/html", "application/xhtml+xml"):
            result.append(unmeasured(index, "NOT_RUN", "LIGHTHOUSE_NON_HTML_DOCUMENT"))
        else:
            progress(f'Lighthouse 페이지 {index + 1}/{len(network.plan.pages)} 측정 중')
            try:
                row = await _audit_page(proxy, network, executable, runtime, index, response, progress=progress)
            except (OSError, Error, ScopeError) as exc:
                reason = str(exc) if isinstance(exc, ScopeError) else "LIGHTHOUSE_RUN_FAILED"
                row = unmeasured(index, "NOT_RUN" if reason == "CANCELLED" else "ERROR", reason)
                if reason in ("LIGHTHOUSE_CLEANUP_DELAYED", "LIGHTHOUSE_CLEANUP_FAILED", "LIGHTHOUSE_PROFILE_CLEANUP_FAILED",
                              "BROWSER_PROCESS_OWNERSHIP_FAILED", "LIGHTHOUSE_PROCESS_OWNERSHIP_FAILED"):
                    cleanup_failure = reason
                    progress('Lighthouse 정리 실패 · 후속 측정 중단')
            result.append(row)
    return result

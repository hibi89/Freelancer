"""Browser request boundary shared by Playwright and Lighthouse."""
import asyncio
from contextlib import asynccontextmanager, suppress

from .scope import REDIRECTS, ScopeError, normalize_url
from .browser_worker import finish_thread
from .checks.behavior_request import ResourceEvidence


_POLICY = ("sandbox allow-scripts allow-same-origin; object-src 'none'; "
           "frame-src 'none'; worker-src 'none'; form-action 'none'; connect-src 'self'")
_BROWSER_RESOURCE_TYPES = {"stylesheet", "image", "media", "font", "script", "xhr", "fetch"}
_BLOCKED = {"INVALID_URL", "INVALID_ORIGIN", "HOST_DENIED", "PORT_DENIED", "IP_DENIED",
            "PATH_DENIED", "ACTION_OR_QUERY_DENIED", "ORIGIN_DENIED", "PAGE_NOT_APPROVED",
            "METHOD_DENIED", "ROBOTS_DENIED"}


class DenyProxy:
    """A loopback proxy that cannot forward traffic or resolve hostnames."""

    @asynccontextmanager
    async def listening(self):
        self.observed = set()
        self.connections = set()
        server = await asyncio.start_server(self.reject, "127.0.0.1", 0, limit=8192)
        async with server:
            self.authority = f"127.0.0.1:{server.sockets[0].getsockname()[1]}"
            try:
                yield self
            finally:
                server.close()
                for writer in tuple(self.connections):
                    writer.close()

    async def reject(self, reader, writer):
        self.connections.add(writer)
        try:
            header = await asyncio.wait_for(reader.readuntil(b"\r\n\r\n"), 1)
            line = header.split(b"\r\n", 1)[0]
            http_probe = f"GET http://{self.authority}/axwi-proxy-check HTTP/1.1".encode()
            tls_probe = f"CONNECT {self.authority} HTTP/1.1".encode()
            status = b"502 Bad Gateway"
            if line == http_probe:
                self.observed.add("http")
                status = b"200 OK"
            elif line == tls_probe:
                self.observed.add("https")
            writer.write(b"HTTP/1.1 " + status + b"\r\nContent-Type: text/html\r\nContent-Length: 0\r\n"
                         b"Cache-Control: no-store\r\nConnection: close\r\n\r\n")
            await writer.drain()
        except (OSError, TimeoutError, asyncio.IncompleteReadError, asyncio.LimitOverrunError):
            pass
        finally:
            writer.close()
            with suppress(OSError):
                await writer.wait_closed()
            self.connections.discard(writer)

    def launch_options(self, executable_path):
        options = {
            "headless": True,
            "chromium_sandbox": True,
            "ignore_default_args": [
                "--disable-client-side-phishing-detection",
                "--disable-popup-blocking",
                "--safebrowsing-disable-auto-update",
            ],
            "args": [
                f"--proxy-server=http://{self.authority}",
                "--proxy-bypass-list=<-loopback>",
                "--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1",
                "--force-webrtc-ip-handling-policy=disable_non_proxied_udp",
                "--disable-quic",
            ],
        }
        if executable_path:
            options["executable_path"] = executable_path
        return options

    async def verify(self, context, *, timeout):
        # Verify the effective browser proxy before installing routes or loading
        # untrusted content. Both probes can only target this local listener.
        from playwright.async_api import Error

        self.observed.clear()
        page = context.pages[0] if context.pages else await context.new_page()
        try:
            response = await page.goto(f"http://{self.authority}/axwi-proxy-check",
                                       wait_until="domcontentloaded", timeout=timeout)
            if response is None or response.status != 200 or "http" not in self.observed:
                raise ScopeError("BROWSER_PROXY_UNVERIFIED")
            await page.evaluate("""url => fetch(url, {mode: 'no-cors', signal: AbortSignal.timeout(3000)})
                                   .catch(() => {})""", f"https://{self.authority}/axwi-proxy-check")
            if "https" not in self.observed:
                raise ScopeError("BROWSER_PROXY_UNVERIFIED")
            await page.goto("about:blank", wait_until="commit", timeout=timeout)
        except Error as exc:
            reason = "BROWSER_ADMIN_POLICY_BLOCKED" if "ERR_BLOCKED_BY_ADMINISTRATOR" in str(exc) else "BROWSER_PROXY_UNVERIFIED"
            raise ScopeError(reason) from None


class BrowserResponses:
    """Serialize the existing transport and reuse exact approved responses."""

    def __init__(self, transport):
        self.transport = transport
        self.plan = transport.plan
        self.lock = asyncio.Lock()
        self.cache = {}
        self.failure = None

    async def get(self, url, method, *, resource, active):
        async with self.lock:
            if not active() or self.transport.cancelled():
                raise ScopeError("CANCELLED")
            if self.failure:
                raise ScopeError(self.failure)
            self.transport.budget.remaining()
            target = self.plan.authorize(url, method, resource=resource)
            key = (target, method)
            if key not in self.cache:
                response = await finish_thread(
                    self.transport.fetch_hop, target, method, resource=resource)
                if not active() or self.transport.cancelled():
                    raise ScopeError("CANCELLED")
                self.transport.budget.remaining()
                self.cache[key] = response
            return self.cache[key]


class PageRoutes:
    def __init__(self, network, page, target, response=None):
        self.network = network
        self.page = page
        self.target = target
        self.replay = response
        self.response = None
        self.redirect = None
        self.error = None
        self.active = True
        self.document_requested = False
        self.blocked = 0
        self.network_error = 0
        self.http_errors = []
        self.resource_evidence = ResourceEvidence(network.plan.resources)

    async def install(self, context):
        if not hasattr(context, "route_web_socket"):
            raise ScopeError("PLAYWRIGHT_WEBSOCKET_ROUTING_REQUIRED")
        await context.route_web_socket("**/*", self.reject_websocket)
        await context.route("**/*", self.route)
        await context.set_offline(True)

    async def reject_websocket(self, socket):
        self.blocked += 1
        await socket.close(code=1008, reason="Scope denied")

    async def route(self, route):
        from playwright.async_api import Error

        request = route.request
        main = False
        target = None
        try:
            if not self.active or self.network.transport.cancelled():
                await route.abort()
                return
            target = normalize_url(request.url)
            if request.method not in ("GET", "HEAD"):
                raise ScopeError("METHOD_DENIED")
            if request.resource_type == "document":
                if (not request.is_navigation_request() or request.frame != self.page.main_frame
                        or self.document_requested or target != self.target or request.method != "GET"):
                    raise ScopeError("PAGE_NOT_APPROVED")
                main = self.document_requested = True
            elif request.resource_type not in _BROWSER_RESOURCE_TYPES:
                raise ScopeError("PAGE_NOT_APPROVED")
            response = self.replay if main and self.replay is not None else await self.network.get(
                target, request.method, resource=not main, active=lambda: self.active)
            if not self.active or self.network.transport.cancelled():
                raise ScopeError("CANCELLED")
            self.network.transport.budget.remaining()
            if response.status in REDIRECTS:
                destination = self.network.transport.redirect_target(response, request.method, resource=not main)
                if main:
                    self.redirect = destination
                else:
                    # Playwright routes only the first hop of a browser redirect.
                    # Do not emit a Location or replay a resource under a different URL.
                    self.blocked += 1
                    self.resource_evidence.record(target, request.method, 'blocked')
                await route.abort("aborted")
                return
            if main:
                self.response = response
                if response.content_type.split(";", 1)[0].strip().lower() not in ("text/html", "application/xhtml+xml"):
                    raise ScopeError("BROWSER_DOCUMENT_UNSUPPORTED")
            elif response.status >= 400:
                self.http_errors.append(response.status)
            if not 200 <= response.status <= 599:
                raise ScopeError("BROWSER_STATUS_UNSUPPORTED")
            await route.fulfill(status=response.status, body=response.body, headers=_headers(response))
            if not main:
                self.resource_evidence.record(target, request.method, 'http', response.status)
        except ScopeError as exc:
            reason = str(exc)
            if main:
                self.error = reason
            if reason in _BLOCKED:
                self.blocked += 1
                if not main:
                    self.resource_evidence.record(target, request.method, 'blocked')
            elif reason == "NETWORK_FAILED" and not main:
                self.network_error += 1
                self.resource_evidence.record(target, request.method, 'network_error')
            elif reason not in ("BROWSER_DOCUMENT_UNSUPPORTED", "BROWSER_STATUS_UNSUPPORTED", "CANCELLED"):
                self.network.failure = reason
            with suppress(Error):
                await route.abort()
        except Error:
            if self.active:
                self.error = "BROWSER_ROUTE_FAILED"
                self.network.failure = self.error
            with suppress(Error):
                await route.abort()

    async def retire(self, context):
        self.active = False
        await context.unroute_all(behavior="wait")


def _headers(response):
    headers = {"content-type": response.content_type or "application/octet-stream",
               "cache-control": "no-store", "x-dns-prefetch-control": "off"}
    if any(char in headers["content-type"] for char in "\r\n\0"):
        raise ScopeError("BROWSER_HEADER_INVALID")
    for name, value in response.render_headers:
        if "\r" in value or "\n" in value or "\0" in value:
            raise ScopeError("BROWSER_HEADER_INVALID")
        headers[name] = f"{headers[name]}, {value}" if name in headers else value
    csp = "content-security-policy"
    headers[csp] = f"{headers[csp]}, {_POLICY}" if csp in headers else _POLICY
    return headers

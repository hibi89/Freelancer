"""Read-only, explicitly authorized HTTP transport. Not a browser sandbox."""
from dataclasses import dataclass, field, replace
import http.client
import io
import ipaddress
import re
import queue
import threading
import socket
import ssl
import time
from urllib.parse import urljoin, urlsplit, urlunsplit, unquote



class ScopeError(ValueError):
    """Safe reason code, never includes request content or credentials."""


AGENT = "AXWebInspector"
DENIED_SEGMENT = re.compile(r"(?:^|[/._-])(?:logout|signout|delete|remove|checkout|purchase|unsubscribe|reset|login|signin|register|payment)(?:$|[/._-])", re.I)
REDIRECTS = (301, 302, 303, 307, 308)
# Only headers needed by the renderer. Never forward cookies, authentication,
# transport upgrades, hints, reporting endpoints, refresh, or disposition.
RENDER_HEADERS = {
    "content-security-policy", "content-security-policy-report-only",
    "x-content-type-options", "x-frame-options", "referrer-policy",
    "permissions-policy", "cross-origin-opener-policy",
    "cross-origin-embedder-policy", "cross-origin-resource-policy",
}


def normalize_url(value):
    if not isinstance(value, str) or len(value) > 2048 or re.search(r"[\x00-\x20\x7f\\]", value):
        raise ScopeError("INVALID_URL")
    try:
        u = urlsplit(value)
        if u.scheme not in ("http", "https") or not u.hostname or u.username is not None or u.password is not None:
            raise ScopeError("INVALID_ORIGIN")
        host = u.hostname.encode("idna").decode("ascii").lower()
        port = u.port if u.port is not None else (443 if u.scheme == "https" else 80)
        if port != (443 if u.scheme == "https" else 80):
            raise ScopeError("PORT_DENIED")
        try:
            ipaddress.ip_address(host)
        except ValueError:
            if not re.fullmatch(r"(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z][a-z0-9-]{0,62}", host):
                raise ScopeError("HOST_DENIED")
        else:
            if not public_ip(host):
                raise ScopeError("IP_DENIED")
        path = u.path or "/"
        decoded = unquote(path, errors="strict")
        if re.search(r"%(?![0-9a-fA-F]{2})", path) or re.search(r"[\x00-\x20\x7f\\%]", decoded) or re.search(r"%(?:2f|5c|2e|25)", path, re.I) or any(p in (".", "..") for p in decoded.split("/")):
            raise ScopeError("PATH_DENIED")
        if DENIED_SEGMENT.search(decoded) or u.query:
            raise ScopeError("ACTION_OR_QUERY_DENIED")
        authority = f"[{host}]" if ":" in host else host
        return urlunsplit((u.scheme, authority, path, "", ""))
    except (UnicodeError, ValueError) as exc:
        if isinstance(exc, ScopeError):
            raise
        raise ScopeError("INVALID_URL") from None


def public_ip(value):
    try:
        ip = ipaddress.ip_address(value)
    except ValueError:
        return False
    if isinstance(ip, ipaddress.IPv6Address) and (ip.ipv4_mapped or ip.sixtofour or ip.teredo or ip.scope_id or ip in ipaddress.ip_network("64:ff9b::/96") or ip in ipaddress.ip_network("64:ff9b:1::/48")):
        return False
    return ip.is_global and not (ip.is_multicast or ip.is_reserved or ip.is_loopback or ip.is_link_local)


@dataclass(frozen=True)
class ScanPlan:
    start: str
    approved: bool
    terms_checked: bool
    pages: tuple = ()
    max_pages: int = 10
    max_requests: int = 120
    max_bytes: int = 16 * 1024 * 1024
    total_seconds: int = 600
    request_seconds: int = 30
    resources: tuple = ()

    def __post_init__(self):
        if self.approved is not True or self.terms_checked is not True:
            raise ScopeError("APPROVAL_REQUIRED")
        for value, maximum in ((self.max_pages, 10), (self.max_requests, 120), (self.max_bytes, 16 * 1024 * 1024), (self.total_seconds, 600), (self.request_seconds, 30)):
            if type(value) is not int or not 1 <= value <= maximum:
                raise ScopeError("LIMIT_DENIED")
        start = normalize_url(self.start)
        pages = tuple(dict.fromkeys((start, *(normalize_url(x) for x in self.pages))))
        if len(pages) > self.max_pages or any(urlsplit(x).netloc != urlsplit(start).netloc or urlsplit(x).scheme != urlsplit(start).scheme for x in pages):
            raise ScopeError("PAGE_SCOPE_DENIED")
        resources = tuple(dict.fromkeys(normalize_url(x) for x in self.resources))
        if len(resources) > 40 or set(resources) & set(pages) or any((urlsplit(x).scheme, urlsplit(x).netloc) != (urlsplit(start).scheme, urlsplit(start).netloc) for x in resources):
            raise ScopeError("RESOURCE_SCOPE_DENIED")
        object.__setattr__(self, "resources", resources)
        object.__setattr__(self, "start", start)
        object.__setattr__(self, "pages", pages)

    def authorize(self, url, method="GET", *, robots=False, resource=False):
        if method not in ("GET", "HEAD"):
            raise ScopeError("METHOD_DENIED")
        target = normalize_url(url)
        a, b = urlsplit(target), urlsplit(self.start)
        if (a.scheme, a.netloc) != (b.scheme, b.netloc):
            raise ScopeError("ORIGIN_DENIED")
        allowed = self.resources if resource else self.pages
        if target not in allowed and not (robots and not resource and a.path == "/robots.txt"):
            raise ScopeError("PAGE_NOT_APPROVED")
        return target


@dataclass
class Budget:
    plan: ScanPlan
    started: float = field(default_factory=time.monotonic)
    requests: int = 0
    received: int = 0

    def remaining(self):
        left = self.plan.total_seconds - (time.monotonic() - self.started)
        if left <= 0:
            raise ScopeError("TIME_LIMIT")
        return min(left, self.plan.request_seconds)

    def reserve(self):
        if self.requests >= self.plan.max_requests or self.received >= self.plan.max_bytes:
            raise ScopeError("BUDGET_LIMIT")
        self.requests += 1
        return self.remaining()


def resolve_public(host, port, timeout=30, *, cancelled=lambda: False):
    if cancelled():
        raise ScopeError("CANCELLED")
    results = queue.Queue(maxsize=1)
    def lookup():
        try:
            results.put(socket.getaddrinfo(host, port, type=socket.SOCK_STREAM))
        except OSError:
            results.put(None)
    threading.Thread(target=lookup, daemon=True).start()
    deadline = time.monotonic() + timeout
    while True:
        if cancelled():
            raise ScopeError("CANCELLED")
        left = deadline - time.monotonic()
        if left <= 0:
            raise ScopeError("DNS_TIMEOUT")
        try:
            records = results.get(timeout=min(.05, left))
            break
        except queue.Empty:
            continue
    if cancelled():
        raise ScopeError("CANCELLED")
    if records is None:
        raise ScopeError("DNS_FAILED")
    addresses = tuple(dict.fromkeys(r[4][0] for r in records))
    if not addresses or any(not public_ip(ip) for ip in addresses):
        raise ScopeError("DNS_ADDRESS_DENIED")
    return addresses


class PinnedConnection(http.client.HTTPConnection):
    def __init__(self, host, port, address, timeout, secure):
        super().__init__(host, port, timeout=timeout)
        self.address = address
        self.secure = secure
        self.active_socket = None
        self.guard = lambda: None

    def connect(self):
        # Numeric socket address, no second DNS lookup or environment proxy.
        if not public_ip(self.address):
            raise ScopeError("PEER_DENIED")
        ip = ipaddress.ip_address(self.address)
        sock = socket.socket(socket.AF_INET6 if ip.version == 6 else socket.AF_INET, socket.SOCK_STREAM)
        try:
            self.active_socket = sock
            self.guard()
            sock.settimeout(self.timeout)
            sock.connect((str(ip), self.port))
            if ipaddress.ip_address(sock.getpeername()[0]) != ip:
                raise ScopeError("PEER_MISMATCH")
            if self.secure:
                sock = ssl.create_default_context().wrap_socket(sock, server_hostname=self.host, do_handshake_on_connect=False)
                self.active_socket = sock
                sock.do_handshake()
            self.guard()
            self.sock = sock
        except BaseException:
            sock.close()
            raise

    def response_class(self, sock, **kwargs):
        response = http.client.HTTPResponse(sock, **kwargs)
        # A short read timeout lets us check cancellation even on Windows,
        # where shutdown from another thread may leave a pending read blocked.
        sock.settimeout(min(self.timeout, .1))
        response.fp = io.BufferedReader(_GuardedReader(sock, response.fp, self.guard))
        return response


class _GuardedReader(io.RawIOBase):
    def __init__(self, sock, original_file, guard):
        self.sock = sock
        self.original_file = original_file
        self.guard = guard

    def readable(self):
        return True

    def readinto(self, buffer):
        while True:
            self.guard()
            try:
                return self.sock.recv_into(buffer)
            except TimeoutError:
                continue

    def close(self):
        try:
            self.original_file.close()
        finally:
            super().close()


@dataclass(frozen=True)
class Response:
    status: int
    body: bytes
    location: str | None
    content_type: str
    final_url: str | None = None
    render_headers: tuple[tuple[str, str], ...] = ()


class ConservativeRobots:
    """Fail closed for ambiguous robots syntax; intentionally conservative.

    All matching user-agent groups' disallow rules apply. Allow rules cannot
    override a denial until full RFC matching is implemented and verified.
    """
    def __init__(self, body):
        self.denials = []
        agents, directives = [], []
        def finish():
            if not agents or not any(a == "*" or a in AGENT.lower() for a in agents):
                return
            for key, value in directives:
                if key in ("crawl-delay", "request-rate", "visit-time"):
                    raise ScopeError("ROBOTS_RATE_POLICY_UNSUPPORTED")
                if key == "disallow" and value:
                    if not value.startswith("/") or any(c in value for c in "*%$") or not value.isascii():
                        raise ScopeError("ROBOTS_PATTERN_UNSUPPORTED")
                    self.denials.append(value)
        try:
            lines = body.decode("utf-8-sig", errors="strict").splitlines()
        except UnicodeError:
            raise ScopeError("ROBOTS_UNREADABLE") from None
        for line in lines:
            line = line.partition("#")[0].strip()
            if not line:
                continue
            if ":" not in line:
                raise ScopeError("ROBOTS_UNREADABLE")
            key, value = (part.strip() for part in line.split(":", 1))
            key = key.lower()
            if key == "user-agent":
                if directives:
                    finish()
                    agents, directives = [], []
                value = value.lower()
                if not re.fullmatch(r"[a-z0-9_-]+|\*", value):
                    raise ScopeError("ROBOTS_AGENT_UNSUPPORTED")
                agents.append(value)
            elif key in ("allow", "disallow", "crawl-delay", "request-rate", "visit-time"):
                if not agents:
                    raise ScopeError("ROBOTS_GROUP_UNCONFIRMED")
                directives.append((key, value))
        finish()

    def can_fetch(self, agent, target):
        path = unquote(urlsplit(target).path, errors="strict")
        return not any(path.startswith(rule) for rule in self.denials)


class ScopedTransport:
    """No automatic redirect, no credentials, no browser egress claim."""

    def __init__(self, plan, *, cancelled=lambda: False):
        self.plan = plan
        self.cancelled = cancelled
        self.budget = Budget(plan)
        self._robots = None
        self._last_request = None

    def _check_cancelled(self):
        if self.cancelled():
            raise ScopeError("CANCELLED")

    def _request(self, url, method="GET", *, robots=False, resource=False):
        self._check_cancelled()
        target = self.plan.authorize(url, method, robots=robots, resource=resource)
        if self._last_request is not None:
            delay = 1.0 - (time.monotonic() - self._last_request)
            if delay > 0:
                if delay >= self.budget.remaining():
                    raise ScopeError("TIME_LIMIT")
                end = time.monotonic() + delay
                while time.monotonic() < end:
                    self._check_cancelled()
                    time.sleep(max(0, min(.05, end - time.monotonic())))
        self._check_cancelled()
        deadline = time.monotonic() + self.budget.reserve()
        self._last_request = time.monotonic()
        u = urlsplit(target)
        port = 443 if u.scheme == "https" else 80
        addresses = resolve_public(u.hostname, port, max(0.001, deadline - time.monotonic()), cancelled=self.cancelled)
        self._check_cancelled()
        remaining = min(self.budget.remaining(), deadline - time.monotonic())
        if remaining <= 0:
            raise ScopeError("TIME_LIMIT")
        conn = PinnedConnection(u.hostname, port, addresses[0], remaining, u.scheme == "https")
        stop = threading.Event()
        interrupted = threading.Event()
        def guard():
            self._check_cancelled()
            if interrupted.is_set() or time.monotonic() >= deadline:
                raise ScopeError("TIME_LIMIT")
        conn.guard = guard
        def watch():
            while not stop.is_set():
                if self.cancelled() or time.monotonic() >= deadline:
                    interrupted.set()
                    sock = conn.active_socket
                    if sock is not None:
                        try:
                            sock.shutdown(socket.SHUT_RDWR)
                        except OSError:
                            pass
                    return
                stop.wait(.05)
        response = None
        watcher = threading.Thread(target=watch, daemon=True)
        watcher.start()
        try:
            guard()
            conn.request(method, u.path, headers={"User-Agent": AGENT, "Accept-Encoding": "identity", "Connection": "close"})
            response = conn.getresponse()
            if response.getheader("Content-Encoding", "identity").lower() not in ("", "identity"):
                raise ScopeError("ENCODING_DENIED")
            body = bytearray()
            while method != "HEAD":
                remaining = self.plan.max_bytes - self.budget.received
                self.budget.remaining()
                guard()
                chunk = response.read1(min(65536, remaining + 1))
                guard()
                self.budget.received += len(chunk)
                if len(chunk) > remaining:
                    raise ScopeError("BYTE_LIMIT")
                if not chunk:
                    break
                body.extend(chunk)
            if method != "HEAD" and response.length not in (None, 0):
                raise ScopeError("TRUNCATED_RESPONSE")
            self.budget.remaining()
            guard()
            headers = tuple((name.lower(), value) for name, value in response.getheaders()
                            if name.lower() in RENDER_HEADERS)
            return Response(response.status, bytes(body), response.getheader("Location"),
                            response.getheader("Content-Type", ""), render_headers=headers)
        except (OSError, http.client.HTTPException):
            self._check_cancelled()
            raise ScopeError("TIME_LIMIT" if interrupted.is_set() or time.monotonic() >= deadline else "NETWORK_FAILED") from None
        finally:
            stop.set()
            watcher.join()
            if response is not None:
                response.close()
            conn.close()
            # Measure the next permitted request from retirement, not DNS start.
            self._last_request = time.monotonic()

    def _robots_policy(self):
        if self._robots is None:
            url = urljoin(self.plan.start, "/robots.txt")
            r = self._request(url, robots=True)
            if r.status in (404, 410):
                self._robots = ConservativeRobots(b"")
            elif r.status == 200 and len(r.body) <= 512 * 1024:
                self._robots = ConservativeRobots(r.body)
            else:
                raise ScopeError("ROBOTS_UNCONFIRMED")
        return self._robots

    def fetch(self, url, method="GET"):
        return self._fetch(url, method, resource=False)

    def fetch_resource(self, url):
        return self._fetch(url, "GET", resource=True)

    def fetch_hop(self, url, method="GET", *, resource=False):
        """One authorized response; a caller must explicitly handle redirects."""
        self._check_cancelled()
        target = self.plan.authorize(url, method, resource=resource)
        if not self._robots_policy().can_fetch(AGENT, target):
            raise ScopeError("ROBOTS_DENIED")
        response = self._request(target, method, resource=True) if resource else self._request(target, method)
        return replace(response, final_url=target)

    def redirect_target(self, response, method="GET", *, resource=False):
        if not response.location:
            raise ScopeError("REDIRECT_MISSING")
        return self.plan.authorize(urljoin(response.final_url, response.location), method, resource=resource)

    def _fetch(self, url, method, *, resource):
        target = url
        for _ in range(5):
            response = self.fetch_hop(target, method, resource=resource)
            if response.status not in REDIRECTS:
                return response
            target = self.redirect_target(response, method, resource=resource)
        raise ScopeError("REDIRECT_LIMIT")

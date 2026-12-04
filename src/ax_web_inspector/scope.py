"""Read-only, explicitly authorized HTTP transport. Not a browser sandbox."""
from dataclasses import dataclass, field, replace
import http.client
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
        object.__setattr__(self, "start", start)
        object.__setattr__(self, "pages", pages)

    def authorize(self, url, method="GET", *, robots=False):
        if method not in ("GET", "HEAD"):
            raise ScopeError("METHOD_DENIED")
        target = normalize_url(url)
        a, b = urlsplit(target), urlsplit(self.start)
        if (a.scheme, a.netloc) != (b.scheme, b.netloc):
            raise ScopeError("ORIGIN_DENIED")
        if target not in self.pages and not (robots and a.path == "/robots.txt"):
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


def resolve_public(host, port, timeout=30):
    results = queue.Queue(maxsize=1)
    def lookup():
        try:
            results.put(socket.getaddrinfo(host, port, type=socket.SOCK_STREAM))
        except OSError:
            results.put(None)
    threading.Thread(target=lookup, daemon=True).start()
    try:
        records = results.get(timeout=timeout)
    except queue.Empty:
        raise ScopeError("DNS_TIMEOUT") from None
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

    def connect(self):
        # Numeric socket address, no second DNS lookup or environment proxy.
        if not public_ip(self.address):
            raise ScopeError("PEER_DENIED")
        ip = ipaddress.ip_address(self.address)
        sock = socket.socket(socket.AF_INET6 if ip.version == 6 else socket.AF_INET, socket.SOCK_STREAM)
        try:
            self.active_socket = sock
            sock.settimeout(self.timeout)
            sock.connect((str(ip), self.port))
            if ipaddress.ip_address(sock.getpeername()[0]) != ip:
                raise ScopeError("PEER_MISMATCH")
            if self.secure:
                sock = ssl.create_default_context().wrap_socket(sock, server_hostname=self.host, do_handshake_on_connect=False)
                self.active_socket = sock
                sock.do_handshake()
            self.sock = sock
        except BaseException:
            sock.close()
            raise


@dataclass(frozen=True)
class Response:
    status: int
    body: bytes
    location: str | None
    content_type: str
    final_url: str | None = None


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

    def __init__(self, plan):
        self.plan = plan
        self.budget = Budget(plan)
        self._robots = None
        self._last_request = None

    def _request(self, url, method="GET", *, robots=False):
        target = self.plan.authorize(url, method, robots=robots)
        if self._last_request is not None:
            delay = 1.0 - (time.monotonic() - self._last_request)
            if delay > 0:
                if delay >= self.budget.remaining():
                    raise ScopeError("TIME_LIMIT")
                time.sleep(delay)
        deadline = time.monotonic() + self.budget.reserve()
        self._last_request = time.monotonic()
        u = urlsplit(target)
        port = 443 if u.scheme == "https" else 80
        addresses = resolve_public(u.hostname, port, max(0.001, deadline - time.monotonic()))
        remaining = min(self.budget.remaining(), deadline - time.monotonic())
        if remaining <= 0:
            raise ScopeError("TIME_LIMIT")
        conn = PinnedConnection(u.hostname, port, addresses[0], remaining, u.scheme == "https")
        expired = threading.Event()
        def abort():
            expired.set()
            if conn.active_socket is not None:
                try:
                    conn.active_socket.shutdown(socket.SHUT_RDWR)
                except OSError:
                    pass
        timer = threading.Timer(remaining, abort)
        timer.daemon = True
        response = None
        timer.start()
        try:
            conn.request(method, u.path, headers={"User-Agent": AGENT, "Accept-Encoding": "identity", "Connection": "close"})
            response = conn.getresponse()
            if response.getheader("Content-Encoding", "identity").lower() not in ("", "identity"):
                raise ScopeError("ENCODING_DENIED")
            body = bytearray()
            while method != "HEAD":
                remaining = self.plan.max_bytes - self.budget.received
                if conn.sock is not None:
                    conn.sock.settimeout(max(0.001, min(self.budget.remaining(), deadline - time.monotonic())))
                else:
                    self.budget.remaining()
                if expired.is_set() or time.monotonic() >= deadline:
                    raise ScopeError("TIME_LIMIT")
                chunk = response.read1(min(65536, remaining + 1))
                self.budget.received += len(chunk)
                if len(chunk) > remaining:
                    raise ScopeError("BYTE_LIMIT")
                if not chunk:
                    break
                body.extend(chunk)
            if method != "HEAD" and response.length not in (None, 0):
                raise ScopeError("TRUNCATED_RESPONSE")
            self.budget.remaining()
            if expired.is_set() or time.monotonic() >= deadline:
                raise ScopeError("TIME_LIMIT")
            return Response(response.status, bytes(body), response.getheader("Location"), response.getheader("Content-Type", ""))
        except (OSError, http.client.HTTPException):
            raise ScopeError("TIME_LIMIT" if expired.is_set() else "NETWORK_FAILED") from None
        finally:
            timer.cancel()
            if response is not None:
                response.close()
            conn.close()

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
        target = self.plan.authorize(url, method)
        robots = self._robots_policy()
        for _ in range(5):
            if not robots.can_fetch(AGENT, target):
                raise ScopeError("ROBOTS_DENIED")
            response = self._request(target, method)
            if response.status not in (301, 302, 303, 307, 308):
                return replace(response, final_url=target)
            if not response.location:
                raise ScopeError("REDIRECT_MISSING")
            target = self.plan.authorize(urljoin(target, response.location), method)
        raise ScopeError("REDIRECT_LIMIT")

"""Static document and authorized-link graph analysis without execution."""
from html.parser import HTMLParser
from urllib.parse import urljoin, urlsplit
from .behavior import Finding, http_finding
from ..scope import ScopeError, normalize_url
from ..site_evidence import capture_seo


class Document(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.in_title = False
        self.title = []
        self.h1 = 0
        self.descriptions = []
        self.canonical = 0
        self.robots = 0
        self.links = []
        self.base_present = False

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "title":
            self.in_title = True
        elif tag == "h1":
            self.h1 += 1
        elif tag == "meta":
            name = (a.get("name") or "").lower()
            if name == "description":
                self.descriptions.append((a.get("content") or "").strip())
            elif name == "robots":
                self.robots += 1
        elif tag == "link" and "canonical" in (a.get("rel") or "").lower().split():
            self.canonical += 1
        elif tag == "base":
            self.base_present = True
        elif tag == "a" and a.get("href") is not None:
            self.links.append(a["href"])

    def handle_endtag(self, tag):
        if tag == "title":
            self.in_title = False

    def handle_data(self, data):
        if self.in_title:
            self.title.append(data)


def analyze_documents(plan, responses, *, evidence=None):
    """Responses are already fetched or synthetic; never follows links."""
    nodes = {url: i for i, url in enumerate(plan.pages)}
    findings, edges, title_pages, description_pages = [], set(), {}, {}
    for url, i in nodes.items():
        response = responses.get(url)
        if response is None or not 200 <= response.status < 300 or response.location or (response.final_url is not None and response.final_url != url) or not response.content_type.lower().startswith("text/html") or len(response.body) > 2*1024*1024:
            findings.append(Finding("R06", "html_unavailable", i, "NOT_RUN", "INFO"))
            findings.append(Finding("R10", "graph_unavailable", i, "NOT_RUN", "INFO"))
            continue
        try:
            doc = Document()
            doc.feed(response.body.decode("utf-8", errors="strict"))
            doc.close()
        except (UnicodeError, ValueError):
            findings.append(Finding("R06", "html_decode_failed", i, "NOT_RUN", "INFO"))
            findings.append(Finding("R10", "graph_unavailable", i, "NOT_RUN", "INFO"))
            continue
        title = " ".join("".join(doc.title).split())
        description = " ".join(doc.descriptions[0].split()) if doc.descriptions else ""
        if evidence is not None:
            evidence.extend(capture_seo(i, '', dict(title=int(bool(title)), description=int(bool(description)),
                                                    h1=doc.h1, canonical=doc.canonical, robots=doc.robots)))
        for rule, bad in [("missing_title", not title), ("missing_description", not description), ("h1_count_not_one", doc.h1 != 1), ("canonical_count_not_one", doc.canonical != 1), ("duplicate_robots_meta", doc.robots > 1)]:
            findings.append(Finding("R06", rule, i, "WARN" if bad else "PASS", "MEDIUM" if bad else "INFO", int(bad)))
        if title:
            title_pages.setdefault(title, []).append(i)
        if description:
            description_pages.setdefault(description, []).append(i)
        skipped = 0
        if doc.base_present:
            findings.append(Finding("R10", "base_url_unresolved", i, "NOT_RUN", "INFO"))
            continue
        for href in doc.links:
            try:
                linked = normalize_url(urljoin(url, href))
                plan.authorize(linked)
            except (ValueError, ScopeError):
                skipped += 1
                continue
            edges.add((i, nodes[linked]))
        findings.append(Finding("R10", "links_outside_approved_scope", i, "NOT_RUN" if skipped else "PASS", "INFO", skipped))
    for rule, groups in [("duplicate_title", title_pages), ("duplicate_description", description_pages)]:
        for indices in groups.values():
            if len(indices) > 1:
                findings.extend(Finding("R06", rule, i, "WARN", "MEDIUM", len(indices)) for i in indices)
    # No claim about orphan pages or a complete site map.
    return findings, sorted(edges)


def link_findings(edges, plan, responses):
    result = []
    for source, target in edges:
        response = responses.get(plan.pages[target])
        status = None if response is None else response.status
        f = http_finding(source, status)
        result.append(Finding("R04", "link_" + f.rule, source, f.outcome, f.severity, f.count))
    return result

"""Scope-limited structure observations from already received responses only."""
from urllib.parse import urlsplit
from xml.etree import ElementTree
from .behavior import Finding
from ..scope import ScopeError

NS = '{http://www.sitemaps.org/schemas/sitemap/0.9}'
XML_LIMIT = 512 * 1024
ENTRY_LIMIT = 1000


def is_sitemap_response(url, response):
    """Only explicitly approved sitemap-shaped XML is data, never executable HTML."""
    return (response is not None and 200 <= response.status < 300
            and not response.location and response.final_url in (None, url)
            and 'sitemap' in urlsplit(url).path.rsplit('/', 1)[-1].lower()
            and urlsplit(url).path.lower().endswith('.xml')
            and response.content_type.split(';', 1)[0].strip().lower() in ('application/xml', 'text/xml'))


def sitemap_findings(plan, responses):
    rows = []
    candidates = [i for i, url in enumerate(plan.pages)
                  if 'sitemap' in urlsplit(url).path.rsplit('/', 1)[-1].lower()
                  and urlsplit(url).path.lower().endswith('.xml')]
    if not candidates:
        return [Finding('R10', 'sitemap_not_approved', -1, 'NOT_RUN', 'INFO')]
    for i in candidates:
        url = plan.pages[i]
        response = responses.get(url)
        if (response is None or not 200 <= response.status < 300 or response.location
                or response.final_url not in (None, url) or len(response.body) > XML_LIMIT):
            rows.append(Finding('R10', 'sitemap_unavailable', i, 'NOT_RUN', 'INFO'))
            continue
        try:
            text = response.body.decode('utf-8-sig', errors='strict')
            # Reject declarations/entities rather than resolve or expand them.
            if '<!' in text:
                raise ValueError('declaration unsupported')
            root = ElementTree.fromstring(text)
            if root.tag not in (NS+'urlset', NS+'sitemapindex'):
                raise ValueError('unsupported root')
        except (UnicodeError, ValueError, ElementTree.ParseError):
            rows.append(Finding('R10', 'sitemap_parse_unavailable', i, 'NOT_RUN', 'INFO'))
            continue
        index = root.tag == NS+'sitemapindex'
        entries = root.findall(NS+('sitemap' if index else 'url'))
        if len(entries) > ENTRY_LIMIT:
            rows.append(Finding('R10', 'sitemap_entry_limit', i, 'NOT_RUN', 'INFO', len(entries)-ENTRY_LIMIT))
        if index:
            rows.append(Finding('R10', 'sitemap_index_not_followed', i, 'NOT_RUN', 'INFO', len(entries)))
            continue
        targets = set()
        skipped = 0
        for entry in entries[:ENTRY_LIMIT]:
            loc = entry.findtext(NS+'loc')
            try:
                if not loc or len(loc) > 2048:
                    raise ValueError('invalid loc')
                target = plan.authorize(loc.strip())
                targets.add(plan.pages.index(target))
            except (ValueError, ScopeError):
                skipped += 1
        rows.extend(Finding('R10', 'sitemap_lists_approved_page', target, 'PASS', 'INFO', 1) for target in sorted(targets))
        rows.append(Finding('R10', 'sitemap_entries_outside_scope', i, 'NOT_RUN' if skipped else 'PASS', 'INFO', skipped))
    return rows


def graph_findings(plan, edges, observed_rows):
    # A source is observed only if static or rendered link extraction ran.
    observed = {r.page for r in observed_rows if r.rule in ('links_outside_approved_scope', 'rendered_links_unmeasured') and r.outcome == 'PASS'}
    incoming = {target for source, target in edges if source != target}
    complete = observed == set(range(len(plan.pages)))
    rows = []
    for target in range(1, len(plan.pages)):
        if target in incoming:
            rows.append(Finding('R10', 'scope_inbound_observed', target, 'PASS', 'INFO', 1))
        elif complete:
            rows.append(Finding('R10', 'scope_no_inbound_candidate', target, 'WARN', 'MEDIUM', 1))
        else:
            rows.append(Finding('R10', 'scope_inbound_unmeasured', target, 'NOT_RUN', 'INFO'))
    return rows

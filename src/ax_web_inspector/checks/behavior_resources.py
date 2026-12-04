"""Read-only static resource observations; no remote script or CSS execution."""
from collections import Counter
from dataclasses import asdict
from html.parser import HTMLParser
from urllib.parse import urljoin
from ..scope import normalize_url, ScopeError
from .behavior import Finding


class ResourceParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.references = []
        self.base = False

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == 'base':
            self.base = True
        if tag in ('img', 'script') and a.get('src'):
            self.references.append(a['src'])
        elif tag == 'link' and 'stylesheet' in (a.get('rel') or '').lower().split() and a.get('href'):
            self.references.append(a['href'])


def inspect_resources(plan, responses, transport, cancelled):
    """Fetch only exact approved references, sharing the page transport budget.

    No inferred resource approval. One request per approved distinct reference
    (excluding redirects); stop further resource I/O on first policy/error.
    """
    cache, rows = {}, []
    halted = False
    for index, url in enumerate(plan.pages):
        response = responses.get(url)
        if response is None or response.status != 200 or response.location or (response.final_url is not None and response.final_url != url) or not response.content_type.lower().startswith('text/html') or len(response.body) > 2*1024*1024:
            rows.append(Finding('R05','resource_document_unavailable',index,'NOT_RUN','INFO'))
            continue
        try:
            parser = ResourceParser()
            parser.feed(response.body.decode('utf-8', errors='strict')); parser.close()
        except (UnicodeError, ValueError):
            rows.append(Finding('R05','resource_document_unavailable',index,'NOT_RUN','INFO'));continue
        if parser.base:
            rows.append(Finding('R05','resource_base_unresolved',index,'NOT_RUN','INFO'));continue
        counts = Counter()
        targets = set()
        for raw in parser.references:
            try:
                target = plan.authorize(normalize_url(urljoin(url,raw)),resource=True)
            except (ScopeError,ValueError):
                counts['resource_unapproved'] += 1;continue
            targets.add(target)
        for target in sorted(targets):
            if target not in cache:
                if halted or cancelled():
                    counts['resource_unmeasured']+=1;continue
                try:
                    fetched=transport.fetch_resource(target)
                    status=fetched.status
                    cache[target]='resource_http_ok' if 200<=status<300 else 'resource_http_missing' if status in (404,410) else 'resource_http_unconfirmed'
                except ScopeError:
                    halted=True;cache[target]='resource_request_stopped'
            counts[cache[target]]+=1
        rules={'resource_http_ok':('PASS','INFO'),'resource_http_missing':('FAIL','HIGH'),'resource_http_unconfirmed':('WARN','MEDIUM'),'resource_unapproved':('NOT_RUN','INFO'),'resource_unmeasured':('NOT_RUN','INFO'),'resource_request_stopped':('NOT_RUN','INFO')}
        for rule,n in sorted(counts.items()):
            outcome,severity=rules[rule]
            rows.append(Finding('R05',rule,index,outcome,severity,n))
        if not parser.references:
            rows.append(Finding('R05','resource_no_static_reference',index,'NOT_RUN','INFO'))
    return [asdict(row) for row in rows]

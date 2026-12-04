"""Bounded rendered DOM observations; never fetch or persist raw link URLs."""
from .behavior import Finding
from ..site_evidence import capture_seo

LINK_LIMIT = 1000
MAX_COUNT = 10_000_000

RENDERED_SEO_SCRIPT = """() => {
  const meta = Array.from(document.querySelectorAll('meta[name]'));
  const named = name => meta.filter(e => (e.getAttribute('name') || '').trim().toLowerCase() === name);
  const descriptions = named('description');
  const canonical = Array.from(document.querySelectorAll('link[rel]')).filter(e => (e.getAttribute('rel') || '').toLowerCase().split(/\\s+/).includes('canonical'));
  const links = document.querySelectorAll('a[href]');
  return {
    title: Number(Boolean(document.title.trim())),
    description: Number(descriptions.some(e => (e.getAttribute('content') || '').trim())),
    h1: document.querySelectorAll('h1').length,
    canonical: canonical.length,
    robots: named('robots').length,
    link_count: links.length,
    links: Array.from({length: Math.min(links.length, 1000)}, (_, i) => {
      const url = links[i].href;
      return typeof url === 'string' && url.length <= 2048 ? url : null;
    })
  };
}"""


def sanitize_rendered_dom(plan, raw):
    """Discard all page text and URLs; retain counts and approved page IDs."""
    if not isinstance(raw, dict):
        return None
    keys = ('title', 'description', 'h1', 'canonical', 'robots', 'link_count')
    if any(type(raw.get(k)) is not int or not 0 <= raw[k] <= MAX_COUNT for k in keys):
        return None
    if raw['title'] > 1 or raw['description'] > 1:
        return None
    links = raw.get('links')
    if not isinstance(links, list) or len(links) != min(raw['link_count'], LINK_LIMIT):
        return None
    nodes = {url: i for i, url in enumerate(plan.pages)}
    targets = set()
    unmeasured = raw['link_count'] - len(links)
    for url in links:
        if not isinstance(url, str) or len(url) > 2048:
            unmeasured += 1
            continue
        try:
            target = plan.authorize(url)
            targets.add(nodes[target])
        except (ValueError, KeyError):
            unmeasured += 1
    return {**{k: raw[k] for k in keys}, 'targets': sorted(targets), 'unmeasured': unmeasured}


def analyze_rendered(observations, *, evidence=None):
    """Separate rendered rules from static HTML rules and merge observed edges."""
    rows, edges = [], set()
    for obs in observations:
        if obs.outcome != 'OBSERVED_SCOPED':
            continue
        page = obs.page_index
        vp = 'x'.join(map(str, obs.viewport))
        data = obs.dom.get('rendered_seo')
        if data is None or obs.status is None or not 200 <= obs.status < 300:
            rows.extend(Finding(req, 'rendered_dom_unavailable', page, 'NOT_RUN', 'INFO', viewport=vp) for req in ('R06', 'R10'))
            continue
        if evidence is not None:
            evidence.extend(capture_seo(page, vp, data))
        for rule, bad in (
            ('rendered_missing_title', not data['title']),
            ('rendered_missing_description', not data['description']),
            ('rendered_h1_count_not_one', data['h1'] != 1),
            ('rendered_canonical_count_not_one', data['canonical'] != 1),
            ('rendered_duplicate_robots_meta', data['robots'] > 1),
        ):
            # Missing script/style resources can affect the rendered document.
            outcome = 'WARN' if bad else 'PASS'
            severity = 'MEDIUM' if bad else 'INFO'
            rows.append(Finding('R06', rule, page, outcome, severity, int(bad), vp))
        edges.update((page, target) for target in data['targets'])
        count = data['unmeasured']
        rows.append(Finding('R10', 'rendered_links_unmeasured', page, 'NOT_RUN' if count else 'PASS', 'INFO', count, vp))
    return rows, sorted(edges)

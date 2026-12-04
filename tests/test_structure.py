import unittest
from types import SimpleNamespace
from ax_web_inspector.scope import ScanPlan
from ax_web_inspector.checks.behavior import Finding
from ax_web_inspector.checks.structure import graph_findings, sitemap_findings, NS


class StructureTests(unittest.TestCase):
    def setUp(self):
        self.plan = ScanPlan('https://fixture.test/', True, True, ('https://fixture.test/about', 'https://fixture.test/sitemap.xml'))

    def response(self, body):
        return SimpleNamespace(status=200, location=None, final_url=None, body=body)

    def test_sitemap_scope_and_redaction(self):
        xml = b'<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"><url><loc>https://fixture.test/about</loc></url><url><loc>https://other.test/private</loc></url><url><loc>https://fixture.test/?secret=123</loc></url></urlset>'
        rows = sitemap_findings(self.plan, {self.plan.pages[2]:self.response(xml)})
        self.assertTrue(any(r.rule=='sitemap_lists_approved_page' and r.page==1 for r in rows))
        self.assertTrue(any(r.rule=='sitemap_entries_outside_scope' and r.count==2 and r.outcome=='NOT_RUN' for r in rows))
        self.assertNotIn('private', repr(rows));self.assertNotIn('fixture.test', repr(rows))

    def test_sitemap_rejects_entities_and_does_not_follow_index(self):
        malicious = b'<!DOCTYPE urlset [<!ENTITY x SYSTEM "file:///secret">]><urlset>&x;</urlset>'
        rows=sitemap_findings(self.plan,{self.plan.pages[2]:self.response(malicious)})
        self.assertEqual(rows[0].rule,'sitemap_parse_unavailable')
        xml=b'<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"><sitemap><loc>https://fixture.test/other.xml</loc></sitemap></sitemapindex>'
        rows=sitemap_findings(self.plan,{self.plan.pages[2]:self.response(xml)})
        self.assertEqual(rows[0].rule,'sitemap_index_not_followed')
        self.assertEqual(rows[0].outcome,'NOT_RUN')

    def test_inbound_candidate_and_incomplete(self):
        observed=[Finding('R10','links_outside_approved_scope',i,'PASS','INFO') for i in range(3)]
        rows=graph_findings(self.plan,[(0,1),(2,2)],observed)
        self.assertEqual([(r.page,r.outcome) for r in rows],[(1,'PASS'),(2,'WARN')])
        observed[2]=Finding('R10','rendered_links_unmeasured',2,'NOT_RUN','INFO',1)
        rows=graph_findings(self.plan,[(0,1)],observed)
        self.assertEqual([(r.page,r.outcome) for r in rows],[(1,'PASS'),(2,'NOT_RUN')])

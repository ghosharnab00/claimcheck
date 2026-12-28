import json, os, re, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from claimcheck import pipeline, lint, registry, winloss, audit, guide

BASE = os.path.join(os.path.dirname(__file__), "..", "sample")

class T(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cfg = json.load(open(os.path.join(BASE, "config.json")))
        cls.rep = pipeline.run(cls.cfg, BASE)

    def test_no_lint_violations(self):
        self.assertEqual(self.rep["lint"], [])

    def test_gate_withholds_weak_facts(self):
        html = open(os.path.join(BASE, "out", "linear-comparison.html")).read()
        self.assertNotIn("$10 per user", html)           # single-source claim must not reach the shareable doc
        self.assertEqual(self.rep["competitors"]["linear"]["withheld_from_comparison"], 3)

    def test_stale_line_flagged(self):
        a = self.rep["competitors"]["jira"]["audit"]
        self.assertEqual(a.get("UPDATE"), 1); self.assertEqual(a.get("HIDE"), 1); self.assertEqual(a.get("KEEP"), 1)

    def test_private_names_never_in_output(self):
        for f in os.listdir(os.path.join(BASE, "out")):
            if f.endswith(".html"):
                t = open(os.path.join(BASE, "out", f)).read()
                for n in ("Northwind Labs", "Contoso Robotics", "Litware Systems"):
                    self.assertNotIn(n, t)

    def test_em_dash_rule(self):
        self.assertTrue(lint.lint("a \u2014 b"))
        self.assertFalse(lint.lint("a, b"))

    def test_drop_sentences(self):
        t, gone = lint.drop_sentences("Fast setup. Includes a free trial for teams.", ["free trial"])
        self.assertEqual(t, "Fast setup."); self.assertEqual(len(gone), 1)

    def test_discovery_finds_new_names(self):
        reg = {"a": {"name": "Alpha", "aliases": []}}
        found = registry.discover("We lost to Beta Corp last week and chose Gamma over Alpha.", reg)
        self.assertIn("Beta Corp", found)

    def test_theme_tagging(self):
        self.assertIn("usage_reporting", winloss.tag("No usage reports in the portal"))

    def test_unreviewed_lines_are_visible(self):
        out = audit.apply([{"id": "x", "text": "t"}], [])
        self.assertEqual(out[0]["verdict"], "NOT_REVIEWED")

    def test_inconsistency_check(self):
        cards = {"a": {"lines": [{"id": "1", "text": "100+ integrations"}]}, "b": {"lines": [{"id": "2", "text": "200+ connectors"}]}}
        self.assertEqual(len(audit.inconsistencies(cards)), 1)

class EdgeCheck(unittest.TestCase):
    def page(self, edge):
        return {"name": "X", "features": [{"feature": "F", "own": "We do A and B", "theirs": "They do A. B is in beta", "edge": edge}]}

    def test_verified_fragment_passes(self):
        self.assertEqual(guide.check_edges(self.page({"who": "own", "text": "t", "because_them": "B is in beta"})), [])

    def test_unbacked_advantage_fails(self):
        self.assertTrue(guide.check_edges(self.page({"who": "own", "text": "They lack B"})))

    def test_made_up_fragment_fails(self):
        self.assertTrue(guide.check_edges(self.page({"who": "own", "text": "t", "because_them": "B is missing entirely"})))


if __name__ == "__main__":
    unittest.main()

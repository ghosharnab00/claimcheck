import json, os, shutil, sys, tempfile, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from claimcheck import pipeline, watch

PAGE = "<html><body>" + "<p>Filler paragraph about the product and its plans for testing.</p>" * 8 + "<p>Free plan: 10 users</p><p>Copyright 2026</p></body></html>"

class WatchLoop(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.page = os.path.join(self.d, "page.html")
        open(self.page, "w").write(PAGE)
        self.url = "file://" + self.page
        facts = {"competitors": {"x": {"id": "x", "name": "X", "angle": "", "facts": [
            {"id": "x.1", "topic": "Free plan", "ahead": "z", "competitor_text": "Up to 10 users", "competitor_sources": [{"label": "p", "url": self.url, "quote": "Free plan: 10 users"}],
             "own_text": "No cap", "own_sources": [], "confidence": 95, "confidence_note": ""}]}}}
        gp = {"x": {"own": "Us", "name": "X", "as_of_label": "t", "title": "T", "short_answer": "s", "disclosure": "d", "table_intro": "i", "own_block": {"name": "Us"}, "their_block": {"name": "X"}, "features": [{"feature": "Free plan", "own": "No cap", "theirs": "10 users", "sources": [self.url], "edge": {"who": "own", "text": "t", "because_them": "10 users"}}]}}
        card = {"x": {"lines": [{"id": "L1", "section": "Gap", "text": "X free plan is 10 users"}]}}
        aud = {"x": {"lines": [{"id": "L1", "verdict": "KEEP", "why": "ok", "replacement": "", "fact_ids": ["x.1"]}]}}
        for n, o in (("facts", facts), ("gp", gp), ("card", card), ("aud", aud), ("deals", []), ("reg", {"x": {"name": "X", "aliases": []}})):
            json.dump(o, open(os.path.join(self.d, n + ".json"), "w"))
        self.cfg = {"own": "Us", "as_of": "t", "competitors": ["x"], "gate": 90,
                    "paths": {"facts": "facts.json", "deals": "deals.json", "registry": "reg.json", "card_current": "card.json", "card_audit": "aud.json", "guide_pages": "gp.json", "out": "out"},
                    "watch": {"cache": "cache", "store": "watch"}, "lint": {"banned": [], "private": []}}

    def tearDown(self):
        shutil.rmtree(self.d)

    def run_once(self):
        return pipeline.run(json.loads(json.dumps(self.cfg)), self.d)

    def test_full_loop(self):
        r = self.run_once()
        self.assertEqual(r["watch"]["counts"], {"NEW": 1})                 # first run only sets the baseline
        self.assertEqual(r["watch"]["waiting"], 0)
        r = self.run_once()
        self.assertEqual(r["watch"]["counts"], {"SAME": 1})
        open(self.page, "w").write(PAGE.replace("10 users", "2 users"))     # the vendor changes the page
        r = self.run_once()
        self.assertEqual(r["watch"]["counts"], {"CHANGED": 1})
        self.assertEqual(r["watch"]["waiting"], 3)                          # fact, comparison row, old card line
        md = open(os.path.join(self.d, "out", "recheck.md")).read()
        self.assertIn("Saved quote no longer on page", md)
        self.assertIn("Added: Free plan: 2 users", md)
        self.assertIn("Removed: Free plan: 10 users", md)
        st = watch.load_state(os.path.join(self.d, "watch"))
        self.assertEqual(sorted(i["kind"] for i in st["items"].values()), ["fact", "line", "row"])
        r = self.run_once()                                                 # next run: page is SAME again, claims stay held
        self.assertEqual(r["watch"]["waiting"], 3)
        self.assertEqual(r["competitors"]["x"]["gated_facts"], 0)           # fact dropped below the gate
        gone = watch.confirm(os.path.join(self.d, "watch"), "all")
        self.assertEqual(len(gone), 3)
        r = self.run_once()
        self.assertEqual(r["watch"]["waiting"], 0)
        self.assertEqual(r["competitors"]["x"]["gated_facts"], 1)

    def test_cosmetic_change_is_ignored(self):
        self.run_once()
        open(self.page, "w").write(PAGE.replace("Copyright 2026", "Copyright 2027"))
        r = self.run_once()
        self.assertEqual(r["watch"]["counts"], {"SAME": 1})
        self.assertEqual(r["watch"]["waiting"], 0)

    def test_unreadable_page_is_not_treated_as_changed(self):
        self.run_once()
        os.remove(self.page)
        r = self.run_once()
        self.assertEqual(r["watch"]["counts"], {"UNREADABLE": 1})
        self.assertEqual(r["watch"]["waiting"], 0)

if __name__ == "__main__":
    unittest.main()

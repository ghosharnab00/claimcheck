"""Turn the scored sample claims (real vendor facts, quotes machine-checked) into engine-format facts.
The 'own product' side is a FICTIONAL product called Acme PM, written for this demo."""
import json, os
here = os.path.dirname(os.path.abspath(__file__))
sc = json.load(open(os.path.join(here, "source", "scored.json")))["claims"]
OWN = {  # fictional product statements, per claim id
 "C01": ("Acme PM's free plan has no user cap.", "z"), "C02": ("Acme PM includes automation runs per workspace, not per user.", "p"),
 "C03": ("Acme PM includes 500 automation runs per month on the free plan.", "z"), "C04": ("Acme PM's free plan supports teams of up to 25.", "z"),
 "C05": ("Acme PM's free plan has no item cap.", "z"), "C06": ("Acme PM has an intake queue with routing rules.", "p"),
 "C07": ("Acme PM's free plan allows 5 teams.", "z"), "C08": ("Acme PM's paid plan costs the same per user.", "p"),
 "C09": ("Acme PM's paid plan costs less per user.", "z"), "C10": ("Acme PM includes AI assistance in every plan.", "z"),
 "C11": ("Acme PM publishes its API limits.", "c")}
TOPIC = {"C01": "Free plan user limit", "C02": "Automation allowance on Standard", "C03": "Automation allowance on the free plan", "C04": "Free plan size",
 "C05": "Free plan item cap", "C06": "Intake inbox", "C07": "Free plan team limit", "C08": "Entry paid price", "C09": "Entry paid price", "C10": "AI request pricing", "C11": "API limits"}
CONF = {"VERIFIED_2SRC": 95, "CONFLICT": 95, "SINGLE_SRC": 70, "UNPROVEN": 50}
comps = {}
for c in sc:
    cid = c["tool"].lower()
    comp = comps.setdefault(cid, {"id": cid, "name": c["tool"], "angle": "", "facts": []})
    text = c.get("fix") if c["verdict"] == "CONFLICT" else c["claim"]
    srcs = [{"label": e["label"], "url": e["url"], "quote": e["quote"]} for e in c["evidence"] if e["role"] in ("supports", "contradicts")]
    own, ahead = OWN[c["id"]]
    comp["facts"].append({"id": f"{cid}.{c['id']}", "topic": TOPIC[c["id"]], "ahead": ahead, "competitor_text": text, "competitor_sources": srcs,
        "competitor_corrected": c["verdict"] == "CONFLICT", "own_text": own, "own_sources": [],
        "confidence": CONF[c["verdict"]], "confidence_note": f"Sample verdict {c['verdict']}; quotes machine-checked on {c.get('checked_on', '2026-12-27')}"})
json.dump({"competitors": comps}, open(os.path.join(here, "facts.json"), "w"), indent=1)
print({k: len(v["facts"]) for k, v in comps.items()})

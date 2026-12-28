"""Sample 'guide style' page: fictional product (Acme PM) against Jira. Competitor facts are real and quote-checked."""
import json, os
here = os.path.dirname(os.path.abspath(__file__))
F = {f["id"]: f for f in json.load(open(os.path.join(here, "facts.json")))["competitors"]["jira"]["facts"]}
def srcs(fid): return [s["url"] for s in F[fid]["competitor_sources"]][:3]
rows = [
 {"feature": "Free plan size", "own": "No user cap on the free plan", "theirs": "Free forever for 10 users", "sources": srcs("jira.C01"),
  "edge": {"who": "own", "text": "Both have a free plan. Jira's stops at 10 users. Acme PM's has no user cap.", "because_them": "10 users"}},
 {"feature": "Automation on the free plan", "own": "500 automation runs a month", "theirs": "150 automation steps per subscription per month", "sources": srcs("jira.C03"),
  "edge": {"who": "both", "text": "Both include automation. Jira counts steps and Acme PM counts runs, so compare them with care."}},
 {"feature": "Automation on the standard plan", "own": "Allowance is shared across the workspace", "theirs": "400 automation steps per user per month", "sources": srcs("jira.C02"),
  "edge": {"who": "both", "text": "Jira's allowance grows with each user. Acme PM's is shared across the workspace."}},
]
page = {"own": "Acme PM", "name": "Jira", "as_of_label": "December 2026", "title": "Acme PM vs Jira",
 "short_answer": "Acme PM suits small teams that want a free plan with no user cap. Jira suits teams that already run on Atlassian.",
 "disclosure": "Sample output. Acme PM is a fictional product. Statements about Jira come from its public pages, checked 27 December 2026.",
 "table_intro": "Every competitor statement links to the page it came from.", "features": rows, "not_compared": ["Entry paid price (one source only, so it stays out)"],
 "own_block": {"name": "Acme PM", "tagline": "", "intro": "", "built_for": "Small teams that want to start free.", "pros": ["No user cap on the free plan.", "Automation is shared across the workspace."], "cons": ["Fewer third-party add-ons.", "No audit log on the free plan."], "pricing": "", "g2": ""},
 "their_block": {"name": "Jira", "tagline": "", "intro": "", "built_for": "Teams already on Atlassian tools.", "pros": ["Free plan for up to 10 users.", "Automation allowance grows with each paid user."], "cons": ["The free plan stops at 10 users.", "Automation moved from rule runs to steps, so older guides are out of date."], "pricing": "", "g2": ""},
 "questions": ["Which limits apply to our team size today, and what happens when we pass them?", "How is automation counted, and who sees the usage?", "What does the free plan leave out?", "Which numbers on this page would change our decision?"],
 "choose_intro": "Start with your real limits, then check each vendor against them.",
 "choose_rows": [["What to check", "Ask the vendor", "Red flag"], ["Free plan", "What stops working at our size?", "A limit that is not on the pricing page."], ["Usage counting", "In what unit is it counted?", "Two plans counted in different units."]],
 "vendor_pages": sorted({u for f in F.values() for s in f["competitor_sources"] for u in [s["url"]] if f["confidence"] >= 90})}
json.dump({"jira": page}, open(os.path.join(here, "guide-pages.json"), "w"), indent=1)

"""Pipeline: facts + deals + current card -> audited battlecard and shareable comparison per competitor."""
import json, os, sys
from . import winloss, audit, render, registry, lint, net, guide, design

def _load(p, default=None):
    return json.load(open(p)) if p and os.path.exists(p) else default

def run(cfg, base="."):
    P = {k: os.path.join(base, v) for k, v in cfg["paths"].items()}
    facts = _load(P["facts"])["competitors"]
    deals = _load(P["deals"], [])
    reg = _load(P["registry"], {})
    cards = _load(P.get("card_current"), {})
    verdicts = _load(P.get("card_audit"), {})
    extras = _load(P.get("extras"), {})
    out = P["out"]; os.makedirs(out, exist_ok=True)
    gate = cfg.get("gate", 90)
    private = list(cfg["lint"].get("private", []))
    private += [d["private"]["name"] for d in deals if d.get("private", {}).get("name") not in (None, "unnamed")]
    cfg["lint"]["private"] = private
    redactions = []
    pats = cfg.get("own_text_drop_sentences", [])
    for cid in cfg["competitors"]:
        for f in facts[cid]["facts"]:
            for key in ("own_text",):
                new, gone = lint.drop_sentences(f.get(key), pats)
                if gone:
                    f[key] = new
                    redactions.append({"fact": f["id"], "removed": gone})
    # Shareable pages must never link to internal files. Keep only own sources on public hosts.
    hosts = cfg.get("own_public_hosts")
    internal_only = []
    if hosts:
        from urllib.parse import urlparse
        ok = lambda u: any(urlparse(u).netloc.lower().endswith(h) for h in hosts)
        for cid in cfg["competitors"]:
            for f in facts[cid]["facts"]:
                pub = [x for x in f.get("own_sources", []) if ok(x["url"])]
                if f.get("own_text") and not pub:
                    internal_only.append(f["id"])
                f["own_sources"] = pub
    report = {"competitors": {}, "lint": [], "redactions": redactions, "own_claims_without_public_page": internal_only, "inconsistencies": audit.inconsistencies(cards), "coverage": registry.coverage(reg, deals, facts, cards)}
    if cfg.get("snapshot"):
        urls = sorted({s["url"] for cid in cfg["competitors"] for f in facts[cid]["facts"]
                       if (f.get("confidence") or 0) >= gate for s in f["competitor_sources"]})
        report["snapshot"] = net.snapshot(urls, os.path.join(base, cfg["snapshot"]["cache"]), os.path.join(base, cfg["snapshot"]["store"]))
    gpages = _load(P.get("guide_pages"), {}) if cfg["paths"].get("guide_pages") else {}
    dcfg = cfg.get("design")
    theme = design.theme_from({"theme": {**cfg.get("theme", {}), "footer": cfg.get("theme", {}).get("footer", "")}}, base) if dcfg else None
    for cid in cfg["competitors"]:
        comp = facts[cid]
        lines = cards.get(cid, {}).get("lines", [])
        merged = audit.apply(lines, verdicts.get(cid, {}).get("lines", [])) if lines else []
        ctx = {"comp": comp, "own": cfg["own"], "as_of": cfg["as_of"], "gate": gate, "winloss": winloss.summarize(deals, cid),
               "banner": cfg.get("banner"), "rank": winloss.rank, "audit": merged, "do_not_say": extras.get(cid, {}).get("do_not_say"),
               "questions": extras.get(cid, {}).get("questions"), "show_competitor_ahead": cfg.get("show_competitor_ahead", False)}
        if dcfg and cid in gpages:
            os.makedirs(os.path.join(out, "design"), exist_ok=True)
            lead, watch = design.pick_lead_watch(ctx, gpages[cid], dcfg.get("feature_themes", {}))
            cta = tuple(dcfg["cta"]) if dcfg.get("cta") else None
            for kind, content in (("battlecard", design.battlecard_html(theme, ctx, gpages[cid], lead, watch)), ("comparison", design.comparison_html(theme, gpages[cid], cta))):
                hp = os.path.join(out, "design", f"{cid}-{kind}.html")
                open(hp, "w").write(content)
                for v in lint.lint(content, cfg["lint"]["banned"], cfg["lint"].get("private", [])) if kind == "comparison" else []:
                    report["lint"].append((f"design/{cid}-{kind}", *v))
                if dcfg.get("pdf", True):
                    design.to_pdf(hp, hp[:-5] + ".pdf")
        bc = render.battlecard(ctx)
        cmp_html, withheld = render.comparison(ctx)
        for name, content in ((f"{cid}-battlecard.html", bc), (f"{cid}-comparison.html", cmp_html)):
            v = lint.lint(content, cfg["lint"]["banned"], cfg["lint"].get("private", []))
            report["lint"] += [(name, *x) for x in v]
            open(os.path.join(out, name), "w").write(content)
        report["competitors"][cid] = {
            "gated_facts": len([f for f in comp["facts"] if (f.get("confidence") or 0) >= gate]),
            "total_facts": len(comp["facts"]), "withheld_from_comparison": withheld,
            "audit": {v: sum(1 for a in merged if a["verdict"] == v) for v in {a["verdict"] for a in merged}},
            "deals": {k: len(ctx["winloss"][k]) for k in ("won", "lost", "open")}}
    if cfg["paths"].get("guide_pages"):
        pages = _load(P["guide_pages"], {})
        for cid, page in pages.items():
            if cid not in cfg["competitors"]:
                continue
            problems = guide.check_edges(page)
            if problems:
                raise SystemExit("Edge check failed:\n  " + "\n  ".join(problems))
            content = render.guide_comparison(page)
            v = lint.lint(content, cfg["lint"]["banned"], cfg["lint"].get("private", []))
            name = f"{cid}-guide-comparison.html"
            report["lint"] += [(name, *x) for x in v]
            open(os.path.join(out, name), "w").write(content)
            report.setdefault("guide_pages", {})[cid] = {"features": len(page["features"]), "not_compared": page.get("not_compared", []),
                "cells_with_source_link": sum(1 for r in page["features"] if r.get("sources"))}
    json.dump(report, open(os.path.join(out, "report.json"), "w"), indent=1, default=str)
    open(os.path.join(out, "00-summary.md"), "w").write(summary(report, cfg))
    return report

def summary(rep, cfg):
    L = [f"# Claimcheck run summary ({cfg['as_of']})", ""]
    L.append("## Coverage: who shows up in deals versus what we hold")
    L.append("| Competitor | Lost to | Won against | Open | Checked facts | Card | Priority |")
    L.append("|---|---|---|---|---|---|---|")
    for c in rep["coverage"]:
        n = c["lost"] + c["won"] + c["open"]
        if n == 0:
            continue
        pri = "Build checked facts" if c["checked_facts"] == 0 else ("Write a card" if not c["has_card"] else "Maintain")
        L.append(f"| {c['name']} | {c['lost']} | {c['won']} | {c['open']} | {c['checked_facts']} | {'yes' if c['has_card'] else 'no'} | {pri} |")
    L += ["", "## Card audit"]
    for cid, r in rep["competitors"].items():
        L.append(f"- {cid}: {r['gated_facts']} of {r['total_facts']} facts pass the gate; card lines {r['audit'] or 'none (new card)'}; {r['withheld_from_comparison']} rows withheld from the shareable comparison")
    L += ["", "## Inconsistencies inside the existing card sheet"]
    L += [f"- {i['topic']}: {', '.join(i['values'])} ({'; '.join(i['where'])})" for i in rep["inconsistencies"]] or ["- none"]
    L += ["", "## Our own statements with no public page to link (fix before sharing outside)"]
    L += [f"- {x}" for x in rep.get("own_claims_without_public_page", [])] or ["- none"]
    L += ["", "## House-rule redactions on our own wording"]
    L += [f"- {r['fact']}: removed \"{r['removed'][0][:90]}\"" for r in rep["redactions"]] or ["- none"]
    snap = rep.get("snapshot", {})
    if snap:
        from collections import Counter
        L += ["", "## Source pages", f"- {dict(Counter(snap.values()))} (CHANGED means a source page moved since the last run: recheck its facts)"]
    L += ["", f"## Output lint: {len(rep['lint'])} violation(s)"]
    L += [f"- {x[0]}: {x[1]} {x[2]}" for x in rep["lint"]]
    return "\n".join(L) + "\n"


if __name__ == "__main__":
    cfgp = sys.argv[1]
    r = run(json.load(open(cfgp)), os.path.dirname(os.path.abspath(cfgp)))
    print(json.dumps(r["competitors"], indent=1))
    print("lint violations:", len(r["lint"]))
    for x in r["lint"]:
        print("  ", x)

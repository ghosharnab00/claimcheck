"""Pipeline: facts + deals + current card -> audited battlecard and shareable comparison per competitor."""
import datetime, json, os, sys
from . import winloss, audit, render, registry, lint, net, guide, design, watch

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
    gpages = _load(P.get("guide_pages"), {}) if cfg["paths"].get("guide_pages") else {}
    wcfg = cfg.get("watch")
    if wcfg:
        store = os.path.join(base, wcfg["store"])
        today = cfg.get("today") or datetime.date.today().isoformat()
        deps, quotes = watch.build_deps(cfg["competitors"], facts, gpages, cards, verdicts, gate)
        state = watch.load_state(store)
        if wcfg.get("fetch", True):
            rep = watch.check(list(deps), os.path.join(base, wcfg["cache"]), store, quotes, wcfg.get("ignore"), today)
            newly = watch.update_state(state, rep, deps, today)
            report["watch"] = {"counts": {st: sum(1 for r in rep.values() if r["status"] == st) for st in {r["status"] for r in rep.values()}}, "newly_flagged": newly}
            watch.save_state(state, store)
            n_changed, n_wait = watch.write_report(os.path.join(out, "recheck.md"), rep, state, newly, today)
            report["watch"]["changed_pages"], report["watch"]["waiting"] = n_changed, n_wait
        fset, rset, lset = watch.flagged(state)
        for cid in cfg["competitors"]:
            for f in facts[cid]["facts"]:
                if f["id"] in fset:
                    f["confidence"] = min(f.get("confidence") or 0, gate - 1)
                    f["confidence_note"] = "A source page changed. Recheck before use."
                    f["needs_recheck"] = True
            for r in (gpages.get(cid) or {}).get("features", []):
                if (cid, r["feature"]) in rset:
                    r["needs_recheck"] = True
            for l in cards.get(cid, {}).get("lines", []):
                if (cid, l["id"]) in lset:
                    l["needs_recheck"] = True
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
            lead, watch_for = design.pick_lead_watch(ctx, gpages[cid], dcfg.get("feature_themes", {}))
            cta = tuple(dcfg["cta"]) if dcfg.get("cta") else None
            for kind, content in (("battlecard", design.battlecard_html(theme, ctx, gpages[cid], lead, watch_for)), ("comparison", design.comparison_html(theme, gpages[cid], cta))):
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


def init_project(dest):
    """Copy the sample into a new folder to start a project of your own. Keep that folder private."""
    import shutil
    src = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "sample")
    if os.path.exists(dest):
        raise SystemExit(f"{dest} already exists. Pick a new folder.")
    shutil.copytree(src, dest, ignore=shutil.ignore_patterns("out", "cache", "__pycache__", "source", "make_*.py", "guide-pages.json"))
    print(f"Created {dest}. Next:")
    print("  1. Edit config.json (own name, competitors, lint rules). Replace facts.json, deals.json, card_current.json with yours.")
    print(f"  2. Run: PYTHONPATH={os.path.dirname(src)} python3 -m claimcheck {os.path.join(dest, 'config.json')}")
    print("  3. Keep this folder out of any public repo: it will hold your real deals and cards.")
    return 0

def main(argv):
    cmd = "run"
    if argv and not argv[0].endswith(".json"):
        cmd, argv = argv[0], argv[1:]
    if cmd == "init":
        return init_project(argv[0] if argv else "my-claimcheck")
    if not argv:
        raise SystemExit("usage: python3 -m claimcheck [run|refresh|confirm|status] config.json [selector]  |  python3 -m claimcheck init NEW_FOLDER")
    cfgp = argv[0]
    base = os.path.dirname(os.path.abspath(cfgp))
    cfg = json.load(open(cfgp))
    if cmd == "confirm":
        gone = watch.confirm(os.path.join(base, cfg["watch"]["store"]), argv[1] if len(argv) > 1 else "all")
        print(f"Confirmed {len(gone)} item(s)." + ("" if gone else " Nothing matched."))
        for k in gone:
            print("  ", k)
        print("Run again to rebuild the pages with these claims restored.")
        return 0
    if cmd == "status":
        st = watch.load_state(os.path.join(base, cfg["watch"]["store"]))
        print(f"{len(st['items'])} claim(s) waiting for confirmation")
        for k, it in st["items"].items():
            print(f"  {k}  since {it['since']}")
        return 0
    r = run(cfg, base)
    print(json.dumps(r["competitors"], indent=1))
    print("lint violations:", len(r["lint"]))
    for x in r["lint"]:
        print("  ", x)
    if "watch" in r:
        w = r["watch"]
        print(f"pages: {w['counts']}  changed this run: {w.get('changed_pages', 0)}  waiting for confirmation: {w.get('waiting', 0)}")
        if cmd == "refresh" and w.get("waiting"):
            return 3
    return 0

if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

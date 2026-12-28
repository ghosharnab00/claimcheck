"""Keep the pages current. Each run re-reads every source page behind a claim and compares it with the last saved copy.
A page that changed puts every claim that rests on it into 'needs recheck'. Those claims stay off the shareable page
until a person confirms them. Nothing is rewritten for you: a quiet page change should never silently change what buyers see."""
import concurrent.futures as cf, datetime, hashlib, json, os, re
from . import net

DEFAULT_IGNORE = [r"\u00a9|copyright", r"cookie", r"last updated|updated on|updated:", r"\b\d+ (minutes?|hours?|days?) ago\b", r"^\W*$", r"^[\d\s.,%$:/+-]+$", r"data-component"]

def _key(url):
    return hashlib.md5(url.encode()).hexdigest()

def _lines(text, ignore):
    pats = [re.compile(p, re.I) for p in ignore]
    out = []
    for ln in text.split("\n"):
        ln = re.sub(r"\s+", " ", ln).strip()
        if len(ln) < 3 or any(p.search(ln) for p in pats):
            continue
        out.append(ln)
    return out

def _fp(text, ignore):
    return hashlib.sha256("\n".join(_lines(text, ignore)).encode()).hexdigest()

def _fetch_fresh(url, cache):
    p = net._path(cache, url)
    if os.path.exists(p):
        os.remove(p)
    return net.text(url, cache)

def check(urls, cache, store_dir, quotes=None, ignore=None, today=None, workers=8):
    """Fetch each page fresh and compare with the saved copy.
    Returns {url: {status, added, removed, quote_missing}} with status NEW, SAME, COSMETIC, CHANGED or UNREADABLE."""
    os.makedirs(store_dir, exist_ok=True)
    today = today or datetime.date.today().isoformat()
    ignore = DEFAULT_IGNORE + list(ignore or [])
    idx_path = os.path.join(store_dir, "index.json")
    idx = json.load(open(idx_path)) if os.path.exists(idx_path) else {}
    quotes = quotes or {}
    urls = sorted(set(urls))
    with cf.ThreadPoolExecutor(workers) as ex:
        texts = dict(zip(urls, ex.map(lambda u: _fetch_fresh(u, cache), urls)))
    report = {}
    for u in urls:
        t = texts[u]
        old_t = os.path.join(store_dir, _key(u) + ".txt")
        r = {"status": "", "added": [], "removed": [], "quote_missing": []}
        if len(t) < 200:
            r["status"] = "UNREADABLE"
            report[u] = r
            continue
        h = _fp(t, ignore)
        acked = (idx.get(u) or {}).get("ack_missing", [])
        r["quote_missing"] = [q for q in quotes.get(u, []) if net.norm(q) not in net.norm(t) and q not in acked]
        all_missing = [q for q in quotes.get(u, []) if net.norm(q) not in net.norm(t)]
        if u not in idx:
            r["status"] = "NEW"
        elif idx[u]["hash"] == h:
            r["status"] = "SAME"
        else:
            # A change must hold on a second fetch. Pages that render differently each time are not real changes.
            t2 = _fetch_fresh(u, cache)
            h2 = _fp(t2, ignore) if len(t2) >= 200 else None
            if h2 == idx[u]["hash"]:
                r["status"], t, h = "SAME", t2, h2
            elif h2 != h:
                r["status"] = "UNSTABLE"
                r["note"] = "The page reads differently on each fetch, so no change was recorded."
                report[u] = r
                continue
        if not r["status"]:
            before = _lines(open(old_t).read(), ignore) if os.path.exists(old_t) else None
            after = _lines(t, ignore)
            if before is None:
                r["status"] = "CHANGED"
                r["note"] = "No earlier copy saved, so the change cannot be shown."
            else:
                b, a = set(before), set(after)
                r["added"] = [x for x in after if x not in b][:8]
                r["removed"] = [x for x in before if x not in a][:8]
                r["status"] = "CHANGED" if (r["added"] or r["removed"]) else "COSMETIC"
        if r["quote_missing"] and r["status"] in ("SAME", "COSMETIC"):
            r["status"] = "CHANGED"
            r["note"] = "A saved quote is no longer on the page."
        open(old_t, "w").write(t)
        idx[u] = {"hash": h, "date": today, "missing": all_missing, "ack_missing": (idx.get(u) or {}).get("ack_missing", [])}
        report[u] = r
    json.dump(idx, open(idx_path, "w"), indent=1)
    return report

def build_deps(cfg_competitors, facts, gpages, cards, verdicts, gate):
    """url -> list of dependants. Dependants: fact, comparison row, old-card line."""
    deps, quotes = {}, {}
    def add(u, d):
        deps.setdefault(u, []).append(d)
    for cid in cfg_competitors:
        fact_urls = {}
        for f in facts[cid]["facts"]:
            urls = [s["url"] for s in f.get("competitor_sources", [])]
            fact_urls[f["id"]] = urls
            for s in f.get("competitor_sources", []):
                if s.get("quote"):
                    quotes.setdefault(s["url"], []).append(s["quote"])
            if (f.get("confidence") or 0) >= gate:
                for u in urls:
                    add(u, {"kind": "fact", "competitor": cid, "id": f["id"], "label": f["topic"]})
        for r in (gpages.get(cid) or {}).get("features", []):
            for u in r.get("sources", []):
                add(u, {"kind": "row", "competitor": cid, "id": r["feature"], "label": r["feature"]})
        for u in (gpages.get(cid) or {}).get("vendor_pages", []):
            deps.setdefault(u, [])
        for v in (verdicts.get(cid) or {}).get("lines", []):
            for fid in v.get("fact_ids", []):
                for u in fact_urls.get(fid, []):
                    text = next((l["text"] for l in (cards.get(cid) or {}).get("lines", []) if l["id"] == v["id"]), v["id"])
                    add(u, {"kind": "line", "competitor": cid, "id": v["id"], "label": text[:90]})
    return deps, quotes

def state_path(store_dir):
    return os.path.join(store_dir, "recheck.json")

def load_state(store_dir):
    p = state_path(store_dir)
    return json.load(open(p)) if os.path.exists(p) else {"items": {}}

def update_state(state, report, deps, today=None):
    """Add dependants of changed pages to the recheck list. Returns the list of newly added item keys."""
    today = today or datetime.date.today().isoformat()
    added = []
    for u, r in report.items():
        if r["status"] != "CHANGED":
            continue
        for d in deps.get(u, []):
            key = f"{d['kind']}:{d['competitor']}:{d['id']}"
            it = state["items"].setdefault(key, {**d, "since": today, "pages": []})
            if u not in it["pages"]:
                it["pages"].append(u)
            if "new" not in it:
                it["new"] = True
                added.append(key)
    return added

def save_state(state, store_dir):
    for it in state["items"].values():
        it.pop("new", None)
    json.dump(state, open(state_path(store_dir), "w"), indent=1)

def confirm(store_dir, selector):
    """Clear items. selector: 'all', a competitor id, or a substring of the item key."""
    state = load_state(store_dir)
    gone = [k for k in state["items"] if selector == "all" or k.split(":")[1] == selector or selector in k]
    idx_path = os.path.join(store_dir, "index.json")
    idx = json.load(open(idx_path)) if os.path.exists(idx_path) else {}
    for k in gone:
        for u in state["items"][k]["pages"]:
            if u in idx:  # accept the page as it is now, including quotes that no longer appear
                idx[u]["ack_missing"] = sorted(set(idx[u].get("ack_missing", [])) | set(idx[u].get("missing", [])))
        del state["items"][k]
    json.dump(idx, open(idx_path, "w"), indent=1)
    save_state(state, store_dir)
    return gone

def flagged(state):
    """Sets used when rendering: fact ids, (competitor, feature) pairs, (competitor, line id) pairs."""
    f, r, l = set(), set(), set()
    for it in state["items"].values():
        if it["kind"] == "fact":
            f.add(it["id"])
        elif it["kind"] == "row":
            r.add((it["competitor"], it["id"]))
        elif it["kind"] == "line":
            l.add((it["competitor"], it["id"]))
    return f, r, l

def write_report(path, report, state, newly, today):
    changed = {u: r for u, r in report.items() if r["status"] == "CHANGED"}
    L = [f"# Recheck list, {today}", ""]
    c = {}
    for r in report.values():
        c[r["status"]] = c.get(r["status"], 0) + 1
    L.append("Pages: " + ", ".join(f"{k} {v}" for k, v in sorted(c.items())))
    L.append(f"Claims waiting for a person to confirm: {len(state['items'])}")
    L.append("")
    if changed:
        L.append("## Pages that changed this run")
        for u, r in changed.items():
            L.append(f"- {u}")
            if r.get("note"):
                L.append(f"  - {r['note']}")
            for q in r["quote_missing"]:
                L.append(f"  - Saved quote no longer on page: \"{q}\"")
            for x in r["removed"][:4]:
                L.append(f"  - Removed: {x[:160]}")
            for x in r["added"][:4]:
                L.append(f"  - Added: {x[:160]}")
        L.append("")
    for st, title in (("UNREADABLE", "Pages that could not be read (not treated as changed)"), ("UNSTABLE", "Pages that read differently on each fetch (not treated as changed)")):
        bad = [u for u, r in report.items() if r["status"] == st]
        if bad:
            L.append("## " + title)
            L += [f"- {u}" for u in bad]
            L.append("")
    L.append("## Waiting for confirmation (kept off the shareable pages)")
    if not state["items"]:
        L.append("- nothing")
    by = {}
    for k, it in state["items"].items():
        by.setdefault(it["competitor"], []).append((k, it))
    for comp, items in sorted(by.items()):
        L.append(f"### {comp}")
        for k, it in items:
            tag = {"fact": "fact", "row": "comparison row", "line": "old card line"}[it["kind"]]
            L.append(f"- [{tag}] {it['label']} (since {it['since']}, {len(it['pages'])} page(s) changed)  key: `{k}`")
    L += ["", "When you have checked a claim: `python3 -m claimcheck confirm config.json <key, competitor id or all>`"]
    open(path, "w").write("\n".join(L) + "\n")
    return len(changed), len(state["items"])

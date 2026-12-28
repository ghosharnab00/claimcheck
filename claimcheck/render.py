"""HTML builders: internal battlecard and shareable comparison doc. No red anywhere (house rule)."""
import html

E = lambda s: html.escape(str(s if s is not None else ""))
CSS = """body{font:15px/1.55 system-ui,-apple-system,sans-serif;max-width:980px;margin:28px auto;padding:0 18px;color:#1d2433}
h1{font-size:25px;margin:0 0 4px}h2{font-size:18px;margin:28px 0 8px;border-bottom:1px solid #dde2ea;padding-bottom:4px}h3{font-size:15px;margin:16px 0 4px}
.sub{color:#5b6472;margin-bottom:14px}.note{background:#f3f6fb;border-left:4px solid #3b5bdb;padding:9px 13px;margin:12px 0;font-size:14px}
table{border-collapse:collapse;width:100%;margin:8px 0}th,td{border-bottom:1px solid #e3e7ee;padding:7px 8px;text-align:left;vertical-align:top;font-size:14px}th{background:#f7f8fa}
.chip{display:inline-block;padding:1px 8px;border-radius:10px;font-size:12px;font-weight:600;white-space:nowrap}
.keep{background:#e4f3ea;color:#1b6b3a}.update{background:#fff1d0;color:#7a5200}.hide{background:#e8ebf0;color:#4a5361}.new{background:#e3ecff;color:#2b4bb8}
.src{font-size:12px;color:#5b6472}.src a{color:#2b4bb8}ul{padding-left:20px;margin:4px 0}li{margin-bottom:4px}.small{font-size:12px;color:#6b7482}"""

AHEAD = {"z": ("go further", "new"), "p": ("both cover this", "keep"), "c": ("competitor goes further", "hide")}

def _srcs(lst):
    return " ".join(f'<a href="{E(s["url"])}">{E(s["label"])}</a>' for s in (lst or [])[:4])

def _page(title, body):
    return f"<!doctype html><meta charset=utf-8><title>{E(title)}</title><style>{CSS}</style>{body}"

def battlecard(ctx):
    c, own, d = ctx["comp"], ctx["own"], ctx["as_of"]
    gate = ctx["gate"]
    good = [f for f in c["facts"] if (f.get("confidence") or 0) >= gate]
    weak = [f for f in c["facts"] if (f.get("confidence") or 0) < gate]
    wl = ctx["winloss"]
    h = [f"<h1>{E(c['name'])} battlecard</h1><div class=sub>Internal. {E(own)} sales and marketing only. Facts checked {E(d)}. Deal evidence is anonymised.</div>"]
    if ctx.get("banner"):
        h.append(f"<div class=note>{E(ctx['banner'])}</div>")
    if c.get("angle"):
        h.append(f"<div class=note><b>Angle:</b> {E(c['angle'])}</div>")
    n_l, n_w, n_o = len(wl["lost"]), len(wl["won"]), len(wl["open"])
    h.append(f"<h2>Deal record</h2><p>{n_w} won against, {n_l} lost to, {n_o} open deals where it is named.</p>")
    for label, items in (("Why we win", wl["theme_won"]), ("Why we lose", wl["theme_lost"])):
        if items:
            h.append(f"<h3>{label}</h3><table><tr><th style='width:22%'>Theme</th><th>What buyers said (anonymised)</th><th style='width:8%'>Deals</th></tr>")
            shown = set()
            for t, rs in ctx["rank"](items):
                n = len({x[0] for x in rs})
                fresh = [x for x in rs if x[2] not in shown][:2]
                shown.update(x[2] for x in fresh)
                ex = "<br>".join(E(x[2]) for x in fresh) or "<span class=small>Same reasons as above.</span>"
                h.append(f"<tr><td>{E(t.replace('_', ' '))}</td><td>{ex}</td><td>{n}</td></tr>")
            h.append("</table>")
    if wl.get("pains"):
        h.append("<h3>What current buyers say about them</h3><ul>" + "".join(f"<li>{E(x[2])} <span class=small>({E(x[1])})</span></li>" for x in wl["pains"]) + "</ul>")
    if wl.get("liked"):
        h.append("<h3>What buyers still liked about us in lost deals</h3><ul>" + "".join(f"<li>{E(x[2])} <span class=small>({E(x[1])})</span></li>" for x in wl["liked"]) + "</ul>")
    h.append(f"<h2>Verified talking points</h2><div class=small>Competitor facts here passed the rule: confidence {gate} or more, two different pages.</div><table><tr><th style='width:20%'>Topic</th><th>{E(c['name'])}</th><th>{E(own)}</th><th style='width:12%'>Edge</th></tr>")
    for f in good:
        lab, cls = AHEAD.get(f.get("ahead"), ("", "hide"))
        h.append(f"<tr><td>{E(f['topic'])}</td><td>{E(f['competitor_text'])}<div class=src>{_srcs(f['competitor_sources'])} [{f['confidence']}]</div></td><td>{E(f['own_text']) or '<span class=small>No approved wording yet</span>'}</td><td><span class='chip {cls}'>{E(lab)}</span></td></tr>")
    h.append("</table>")
    if ctx.get("audit"):
        h.append("<h2>Existing card: keep, fix or pull</h2><table><tr><th style='width:12%'>Verdict</th><th style='width:34%'>Current line</th><th>What the checked facts say</th></tr>")
        for a in ctx["audit"]:
            cls = {"KEEP": "keep", "UPDATE": "update", "HIDE": "hide"}.get(a["verdict"], "hide")
            rep = f"<div><b>Use instead:</b> {E(a['replacement'])}</div>" if a.get("replacement") else ""
            h.append(f"<tr><td><span class='chip {cls}'>{E(a['verdict'])}</span></td><td>{E(a['text'])}<div class=small>{E(a.get('section',''))}</div></td><td>{E(a.get('why',''))}{rep}</td></tr>")
        h.append("</table>")
    if weak:
        h.append("<h2>Not yet proven: do not use outside the team</h2><ul>")
        for f in weak:
            h.append(f"<li><b>{E(f['topic'])}</b> (confidence {f.get('confidence')}): {E(f['competitor_text'])}<div class=small>{E(f.get('confidence_note',''))}</div></li>")
        h.append("</ul>")
    if ctx.get("do_not_say"):
        h.append("<h2>Do not say</h2><ul>" + "".join(f"<li>{E(x)}</li>" for x in ctx["do_not_say"]) + "</ul>")
    if ctx.get("questions"):
        h.append("<h2>Questions to ask the buyer</h2><ul>" + "".join(f"<li>{E(x)}</li>" for x in ctx["questions"]) + "</ul>")
    return _page(f"{c['name']} battlecard", "".join(h))

def comparison(ctx):
    c, own, d, gate = ctx["comp"], ctx["own"], ctx["as_of"], ctx["gate"]
    rows, withheld = [], 0
    for f in c["facts"]:
        if (f.get("confidence") or 0) < gate:
            withheld += 1
            continue
        if not (f.get("own_text") or "").strip():
            withheld += 1
            continue
        if f.get("ahead") == "c" and not ctx.get("show_competitor_ahead"):
            withheld += 1
            continue
        rows.append(f)
    h = [f"<h1>{E(own)} and {E(c['name'])}: detailed comparison</h1><div class=sub>Based on public documentation, checked {E(d)}.</div>"]
    if ctx.get("banner"):
        h.append(f"<div class=note>{E(ctx['banner'])}</div>")
    h.append(f"<div class=note>Every statement about {E(c['name'])} comes from its own public pages, linked beside it. Products change, so check the linked page before relying on a detail.</div>")
    h.append(f"<table><tr><th style='width:18%'>Area</th><th>{E(c['name'])}</th><th>{E(own)}</th></tr>")
    for f in rows:
        lab, cls = AHEAD.get(f.get("ahead"), ("", "hide"))
        h.append(f"<tr><td><b>{E(f['topic'])}</b><div><span class='chip {cls}'>{E(lab)}</span></div></td><td>{E(f['competitor_text'])}<div class=src>{_srcs(f['competitor_sources'])}</div></td><td>{E(f['own_text'])}<div class=src>{_srcs(f['own_sources'])}</div></td></tr>")
    h.append("</table>")
    return _page(f"{own} and {c['name']}", "".join(h)), withheld


def guide_comparison(page):
    """Comparison page in the house style learned from the team's own buyer's guides: short answer, one feature list,
    plain yes/no wording, pros and cons, questions to ask vendors, a how-to-choose table, a disclosure line."""
    own, comp, d = page["own"], page["name"], page["as_of_label"]
    h = [f"<h1>{E(page['title'])}</h1><div class=sub>Checked in {E(d)}. {E(page.get('read_time', ''))}</div>"]
    heading = page.get("short_answer_heading") or ("Which is the better fit, " + own + " or " + comp + "?")
    h.append(f"<h2>{E(heading)}</h2><p>{E(page['short_answer'])}</p><p class=small>{E(page['disclosure'])}</p>")
    h.append(f"<h2>How do {E(own)} and {E(comp)} compare?</h2><p>{E(page['table_intro'])}</p>")
    h.append(f"<table><tr><th style='width:14%'>Feature</th><th style='width:27%'>{E(own)}</th><th style='width:27%'>{E(comp)}</th><th>How they differ</th></tr>")
    EDGE = {"own": (f"{own} goes further", "new"), "both": ("Both cover this", "keep"), "them": ("Different strengths", "hide")}
    for r in page["features"]:
        if r.get("needs_recheck"):
            continue
        def cell(t):
            lines = [x for x in (t or "").split("\n") if x.strip()]
            return "<br>".join(E(x) for x in lines)
        src = ""
        if r.get("sources"):
            src = "<div class=src>" + " ".join(f'<a href="{E(u)}">source {i + 1}</a>' for i, u in enumerate(r["sources"][:3])) + "</div>"
        ed = r.get("edge") or {}
        lab, cls = EDGE.get(ed.get("who"), ("", "hide"))
        diff = f"<span class='chip {cls}'>{E(lab)}</span><div>{E(ed.get('text', ''))}</div>" if ed else ""
        h.append(f"<tr><td><b>{E(r['feature'])}</b></td><td>{cell(r['own'])}</td><td>{cell(r['theirs'])}{src}</td><td>{diff}</td></tr>")
    h.append("</table>")
    if page.get("not_compared"):
        h.append(f"<p class=small>Not compared yet: {E(', '.join(page['not_compared']))}.</p>")
    for blk in (page["own_block"], page["their_block"]):
        h.append(f"<h2>{E(blk['name'])}{(': ' + E(blk['tagline'])) if blk.get('tagline') else ''}</h2>")
        if blk.get("intro"):
            h.append(f"<p>{E(blk['intro'])}</p>")
        if blk.get("built_for"):
            h.append(f"<p><b>Built for:</b> {E(blk['built_for'])}</p>")
        if blk.get("pros"):
            h.append("<p><b>Pros</b></p><ul>" + "".join(f"<li>{E(x)}</li>" for x in blk["pros"]) + "</ul>")
        if blk.get("cons"):
            h.append("<p><b>Cons</b></p><ul>" + "".join(f"<li>{E(x)}</li>" for x in blk["cons"]) + "</ul>")
        if blk.get("pricing"):
            h.append(f"<p><b>Pricing:</b> {E(blk['pricing'])}</p>")
        if blk.get("g2"):
            h.append(f"<p><b>G2:</b> {E(blk['g2'])}</p>")
    if page.get("questions"):
        h.append("<h2>Questions to ask vendors</h2><ol>" + "".join(f"<li>{E(q)}</li>" for q in page["questions"]) + "</ol>")
    if page.get("choose_rows"):
        h.append(f"<h2>How do you choose?</h2><p>{E(page.get('choose_intro', ''))}</p><table>")
        for i, r in enumerate(page["choose_rows"]):
            tag = "th" if i == 0 else "td"
            h.append("<tr>" + "".join(f"<{tag}>{E(c)}</{tag}>" for c in r) + "</tr>")
        h.append("</table>")
    if page.get("vendor_pages"):
        h.append(f"<h2>Pages used for {E(comp)}</h2><ul class=src>" + "".join(f'<li><a href="{E(u)}">{E(u)}</a></li>' for u in page["vendor_pages"][:40]) + "</ul>")
    return _page(page["title"], "".join(h))

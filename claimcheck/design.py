"""Designed, print-ready documents (Letter, multi-page) for the comparison and the battlecard.
Look follows a calm sales-enablement style: white page, one navy, one accent, flat pale cards, no shadows, no gradients.
Everything visual comes from a theme dict, so any team can set its own name, logo, colours and font."""
import base64, html, os, re, subprocess

E = lambda s: html.escape(str(s if s is not None else ""))
DEFAULT_THEME = {"name": "Claimcheck", "navy": "#0D1D42", "accent": "#5E63EB", "pale": "#F3F4FD", "line": "#E4E6F5",
                 "body": "#525D79", "quiet": "#8A92B2", "font": "Inter, 'Helvetica Neue', Arial, sans-serif", "logo_svg": None, "logo_height": 26}

def theme_from(cfg, base="."):
    t = {**DEFAULT_THEME, **cfg.get("theme", {})}
    lp = cfg.get("theme", {}).get("logo_path")
    if lp:
        svg = open(os.path.join(base, lp)).read()
        svg = re.sub(r'fill="#[0-9a-fA-F]{3,6}"', f'fill="{t["navy"]}"', svg)
        t["logo_svg"] = "data:image/svg+xml;base64," + base64.b64encode(svg.encode()).decode()
    return t

def css(t):
    return f"""
@page {{ size: Letter; margin: 16mm 13mm 18mm; @bottom-right {{ content: "{E(t.get('footer', ''))}  " counter(page); font: 400 9px {t['font']}; color: {t['quiet']}; }} }}
* {{ box-sizing: border-box; }}
html {{ -webkit-print-color-adjust: exact; print-color-adjust: exact; }}
body {{ margin: 0; font: 400 11px/15px {t['font']}; color: {t['body']}; }}
@media screen {{ body {{ max-width: 816px; margin: 0 auto; padding: 36px 40px 48px; }} }}
.top {{ display: flex; align-items: center; justify-content: space-between; margin-bottom: 20px; }}
.brand {{ display: flex; align-items: center; gap: 12px; }}
.brand img {{ height: {t['logo_height']}px; }}
.brand .plus {{ color: {t['quiet']}; font-size: 16px; }}
.brand .partner {{ font-weight: 800; font-size: 20px; color: {t['navy']}; letter-spacing: -0.4px; }}
.eyebrow {{ font-size: 10.5px; font-weight: 700; color: {t['accent']}; text-transform: uppercase; letter-spacing: 1.6px; }}
h1 {{ font-size: 34px; line-height: 38px; font-weight: 800; color: {t['navy']}; letter-spacing: -0.8px; margin: 0 0 10px; }}
.sub {{ font-size: 14px; line-height: 21px; max-width: 640px; margin: 0 0 8px; }}
.disc {{ font-size: 10px; color: {t['quiet']}; margin: 0 0 22px; }}
.stats {{ display: flex; gap: 12px; margin: 0 0 26px; }}
.stat {{ flex: 1; background: {t['pale']}; border-radius: 14px; padding: 14px 16px; }}
.stat b {{ display: block; font-size: 28px; line-height: 30px; font-weight: 800; color: {t['navy']}; }}
.stat span {{ font-size: 11px; }}
.stat.dark {{ background: {t['navy']}; }} .stat.dark b {{ color: #fff; }} .stat.dark span {{ color: #C9CEF5; }}
.label {{ display: flex; align-items: center; gap: 12px; margin: 26px 0 12px; font-size: 11px; font-weight: 700; color: {t['accent']}; text-transform: uppercase; letter-spacing: 1.6px; break-after: avoid; }}
.label::after {{ content: ""; flex: 1; height: 1.2px; background: {t['line']}; }}
.cols {{ display: flex; gap: 12px; }} .cols > * {{ flex: 1; }}
.card {{ background: {t['pale']}; border-radius: 14px; padding: 14px 16px; break-inside: avoid; }}
.card h3 {{ margin: 0 0 8px; font-size: 14px; font-weight: 700; color: {t['navy']}; }}
.card ul {{ margin: 0; padding: 0; list-style: none; }}
.card li {{ position: relative; padding-left: 14px; margin-bottom: 7px; }}
.card li::before {{ content: ""; position: absolute; left: 0; top: 5px; width: 6px; height: 6px; border-radius: 50%; background: {t['accent']}; }}
.card.muted li::before {{ background: {t['quiet']}; }}
.card li b {{ color: {t['navy']}; }}
.panel {{ background: #fff; border: 1px solid {t['line']}; border-radius: 14px; overflow: hidden; }}
table {{ width: 100%; border-collapse: collapse; }}
thead {{ display: table-header-group; }}
th {{ background: {t['navy']}; color: #fff; font-size: 11px; font-weight: 700; text-align: left; padding: 9px 11px; }}
td {{ padding: 9px 11px; border-top: 1px solid {t['line']}; vertical-align: top; font-size: 10.5px; line-height: 14.5px; }}
tr {{ break-inside: avoid; }}
td.f {{ font-weight: 700; font-size: 11.5px; color: {t['navy']}; }}
td.us, th.us {{ background: {t['pale']}; }} th.us {{ background: #1B2C5C; }}
td ul {{ margin: 0; padding: 0; list-style: none; }} td li {{ padding-left: 11px; position: relative; margin-bottom: 3px; }}
td li::before {{ content: ""; position: absolute; left: 0; top: 6px; width: 4px; height: 4px; border-radius: 50%; background: {t['accent']}; }}
.chip {{ display: inline-block; font-size: 9px; font-weight: 700; padding: 2px 8px; border-radius: 9px; margin-bottom: 4px; letter-spacing: 0.2px; }}
.chip.own {{ background: {t['accent']}; color: #fff; }} .chip.both {{ background: #E8EAFB; color: {t['accent']}; }} .chip.them {{ background: #ECEEF4; color: {t['body']}; }}
.chip.keep {{ background: #E8EAFB; color: {t['accent']}; }} .chip.update {{ background: #FFF1D6; color: #8A5A00; }} .chip.hide {{ background: #ECEEF4; color: {t['body']}; }}
.src {{ margin-top: 4px; font-size: 9px; }} .src a {{ color: {t['accent']}; text-decoration: none; margin-right: 6px; }}
.num {{ display: flex; gap: 10px; margin-bottom: 8px; break-inside: avoid; }}
.num i {{ flex: none; width: 20px; height: 20px; border-radius: 50%; background: {t['accent']}; color: #fff; font: 700 10px/20px {t['font']}; text-align: center; font-style: normal; }}
.cta {{ background: {t['navy']}; border-radius: 16px; padding: 20px 24px; margin-top: 28px; break-inside: avoid; }}
.cta b {{ display: block; color: #fff; font-size: 17px; font-weight: 700; margin-bottom: 3px; }} .cta span {{ color: #C9CEF5; font-size: 12px; }}
.pages {{ columns: 2; column-gap: 18px; font-size: 8.5px; line-height: 12px; color: {t['quiet']}; word-break: break-all; }}
.tags {{ display: flex; flex-wrap: wrap; gap: 6px; margin: -10px 0 20px; align-items: center; }}
.tags em {{ font-style: normal; font-size: 10px; font-weight: 700; color: {t['quiet']}; text-transform: uppercase; letter-spacing: 1px; margin-right: 4px; }}
.tags span {{ background: #E8EAFB; color: {t['accent']}; font-weight: 700; font-size: 10px; padding: 3px 9px; border-radius: 9px; }}
.small {{ font-size: 10px; color: {t['quiet']}; }}
"""

def _doc(t, title, body):
    return f"<!doctype html><html><head><meta charset='utf-8'><title>{E(title)}</title><style>{css(t)}</style></head><body>{body}</body></html>"

def _top(t, partner, eyebrow):
    logo = f"<img src='{t['logo_svg']}'>" if t.get("logo_svg") else f"<span class='partner'>{E(t['name'])}</span>"
    return f"<div class='top'><div class='brand'>{logo}<span class='plus'>+</span><span class='partner'>{E(partner)}</span></div><div class='eyebrow'>{E(eyebrow)}</div></div>"

BUL = "\u2022"

def _strip(x):
    return x.lstrip(BUL + " ").strip()

def _cell(text):
    lines = [x for x in (text or "").split("\n") if x.strip()]
    if lines and all(x.startswith(BUL) for x in lines):
        return "<ul>" + "".join("<li>" + E(_strip(x)) + "</li>" for x in lines) + "</ul>"
    return "<br>".join(E(_strip(x)) for x in lines)

CHIP = {"own": "goes further", "both": "Both cover this", "them": "Different strengths"}

def _counts(page, skip_flagged=False):
    c = {"own": 0, "both": 0, "them": 0}
    for r in page["features"]:
        if skip_flagged and r.get("needs_recheck"):
            continue
        w = (r.get("edge") or {}).get("who")
        if w in c:
            c[w] += 1
    return c

def _feature_table(t, page, own, comp, show_sources=True, hide_flagged=False):
    h = [f"<div class='panel'><table><thead><tr><th style='width:15%'>Feature</th><th class='us' style='width:25%'>{E(own)}</th><th style='width:25%'>{E(comp)}</th><th>How they differ</th></tr></thead><tbody>"]
    for r in page["features"]:
        if r.get("needs_recheck") and hide_flagged:
            continue
        ed = r.get("edge") or {}
        who = ed.get("who")
        chip = f"<span class='chip {who}'>{E(own + ' goes further' if who == 'own' else CHIP.get(who, ''))}</span><br>" if who else ""
        if r.get("needs_recheck"):
            chip = "<span class='chip update'>Source changed: recheck before use</span><br>" + chip
        src = ""
        if show_sources and r.get("sources"):
            src = "<div class='src'>" + "".join(f"<a href='{E(u)}'>source {i + 1}</a>" for i, u in enumerate(r["sources"][:3])) + "</div>"
        h.append(f"<tr><td class='f'>{E(r['feature'])}</td><td class='us'>{_cell(r['own'])}</td><td>{_cell(r['theirs'])}{src}</td><td>{chip}{E(ed.get('text', ''))}</td></tr>")
    h.append("</tbody></table></div>")
    return "".join(h)

def comparison_html(t, page, cta=None):
    own, comp = page["own"], page["name"]
    n = _counts(page, skip_flagged=True)
    pending = [r["feature"] for r in page["features"] if r.get("needs_recheck")]
    b = [_top(t, comp, f"Feature comparison  |  {page['as_of_label']}")]
    b.append(f"<h1>{E(own)} vs {E(comp)}</h1><p class='sub'>{E(page['short_answer'])}</p><p class='disc'>{E(page['disclosure'])}</p>")
    b.append(f"<div class='stats'><div class='stat dark'><b>{n['own']}</b><span>features where {E(own)} goes further</span></div><div class='stat'><b>{n['both']}</b><span>features both cover</span></div><div class='stat'><b>{n['them']}</b><span>where {E(comp)} is different or stronger</span></div></div>")
    own_feats = [r["feature"].split(" (")[0] for r in page["features"] if (r.get("edge") or {}).get("who") == "own" and not r.get("needs_recheck")]
    if own_feats:
        b.append(f"<div class='tags'><em>{E(own)} goes further on</em>" + "".join(f"<span>{E(f)}</span>" for f in own_feats) + "</div>")
    b.append("<div class='label'>Feature by feature</div>")
    b.append(f"<p class='small' style='margin:-4px 0 10px'>{E(page['table_intro'])}</p>")
    b.append(_feature_table(t, page, own, comp, hide_flagged=True))
    nc = list(page.get("not_compared", [])) + [f + " (being rechecked)" for f in pending]
    if nc:
        b.append(f"<p class='small'>Not compared yet: {E(', '.join(nc))}.</p>")
    b.append("<div class='label'>Pros and cons</div><div class='cols'>")
    for blk in (page["own_block"], page["their_block"]):
        b.append(f"<div class='card'><h3>{E(blk['name'])}</h3>")
        if blk.get("built_for"):
            b.append(f"<p style='margin:0 0 8px'><b style='color:{t['navy']}'>Built for:</b> {E(blk['built_for'])}</p>")
        if blk.get("pros"):
            b.append("<ul>" + "".join(f"<li>{E(x)}</li>" for x in blk["pros"]) + "</ul>")
        b.append("</div>")
    b.append("</div><div class='cols' style='margin-top:12px'>")
    for blk in (page["own_block"], page["their_block"]):
        b.append(f"<div class='card muted'><h3>Where {E(blk['name'])} is limited</h3><ul>" + "".join(f"<li>{E(x)}</li>" for x in blk.get("cons", [])) + "</ul>")
        meta = " &nbsp; ".join(x for x in (f"<b style='color:{t['navy']}'>Pricing:</b> {E(blk['pricing'])}" if blk.get("pricing") else "", f"<b style='color:{t['navy']}'>G2:</b> {E(blk['g2'])}" if blk.get("g2") else "") if x)
        if meta:
            b.append(f"<p class='small' style='margin:8px 0 0'>{meta}</p>")
        b.append("</div>")
    b.append("</div>")
    if page.get("questions"):
        b.append("<div class='label'>Questions to ask any vendor</div><div class='cols'><div>")
        half = (len(page["questions"]) + 1) // 2
        for i, q in enumerate(page["questions"]):
            if i == half:
                b.append("</div><div>")
            b.append(f"<div class='num'><i>{i + 1}</i><div>{E(q)}</div></div>")
        b.append("</div></div>")
    if page.get("choose_rows"):
        b.append(f"<div class='label'>How to choose</div><p class='small' style='margin:-4px 0 10px'>{E(page.get('choose_intro', ''))}</p><div class='panel'><table><thead><tr>" + "".join(f"<th>{E(c)}</th>" for c in page["choose_rows"][0]) + "</tr></thead><tbody>")
        for r in page["choose_rows"][1:]:
            b.append("<tr><td class='f'>" + E(r[0]) + "</td>" + "".join(f"<td>{E(c)}</td>" for c in r[1:]) + "</tr>")
        b.append("</tbody></table></div>")
    if cta:
        b.append(f"<div class='cta'><b>{E(cta[0])}</b><span>{E(cta[1])}</span></div>")
    if page.get("vendor_pages"):
        b.append(f"<div class='label'>Pages used for {E(comp)}</div><div class='pages'>" + "<br>".join(E(u) for u in page["vendor_pages"][:40]) + "</div>")
    return _doc(t, f"{own} vs {comp}", "".join(b))

def battlecard_html(t, ctx, page, lead, watch):
    own, comp = ctx["own"], ctx["comp"]["name"]
    wl, n = ctx["winloss"], _counts(page)
    b = [_top(t, comp, "Battlecard  |  internal  |  sales enablement")]
    b.append(f"<h1>{E(own)} vs {E(comp)}</h1><p class='sub'>{E(page['short_answer'])}</p><p class='disc'>Internal. Facts checked {E(ctx['as_of'])}. Deal evidence is anonymised. Do not forward outside the company.</p>")
    b.append(f"<div class='stats'><div class='stat dark'><b>{len(wl['won'])}</b><span>deals won against {E(comp)}</span></div><div class='stat'><b>{len(wl['lost'])}</b><span>deals lost to {E(comp)}</span></div><div class='stat'><b>{len(wl['open'])}</b><span>open deals where it is named</span></div><div class='stat'><b>{n['own']}</b><span>features where {E(own)} goes further</span></div></div>")
    b.append("<div class='cols'><div class='card'><h3>Lead with</h3><ul>" + "".join(f"<li><b>{E(f)}.</b> {E(x)}</li>" for f, x in lead) + "</ul></div>")
    b.append("<div class='card muted'><h3>Watch for</h3><ul>" + "".join(f"<li><b>{E(f)}.</b> {E(x)}</li>" for f, x in watch) + "</ul></div></div>")
    for label, items in (("Why we win", wl["theme_won"]), ("Why we lose", wl["theme_lost"])):
        if items:
            b.append(f"<div class='label'>{label}</div><div class='panel'><table><thead><tr><th style='width:22%'>Theme</th><th>What buyers said (anonymised)</th><th style='width:9%'>Deals</th></tr></thead><tbody>")
            shown = set()
            for th, rs in ctx["rank"](items):
                fresh = [x for x in rs if x[2] not in shown][:2]
                shown.update(x[2] for x in fresh)
                if not fresh:
                    continue
                b.append(f"<tr><td class='f'>{E(th.replace('_', ' '))}</td><td>{'<br>'.join(E(x[2]) for x in fresh)}</td><td>{len({x[0] for x in rs})}</td></tr>")
            b.append("</tbody></table></div>")
    if wl.get("pains"):
        b.append(f"<div class='label'>What current buyers say about {E(comp)}</div><div class='card'><ul>" + "".join(f"<li>{E(x[2])}</li>" for x in wl["pains"]) + "</ul></div>")
    b.append("<div class='label'>Feature by feature</div>")
    b.append(_feature_table(t, page, own, comp, show_sources=False))
    if ctx.get("audit"):
        b.append("<div class='label'>Old card: keep, fix or pull</div><div class='panel'><table><thead><tr><th style='width:11%'>Verdict</th><th style='width:34%'>Current line</th><th>What the checked facts say</th></tr></thead><tbody>")
        for a in ctx["audit"]:
            cls = {"KEEP": "keep", "UPDATE": "update", "HIDE": "hide"}.get(a["verdict"], "hide")
            if a.get("needs_recheck"):
                a = {**a, "why": "A source page changed since this was checked. Recheck before use. " + (a.get("why") or "")}
            rep = f"<div style='margin-top:4px'><b style='color:{t['navy']}'>Use instead:</b> {E(a['replacement'])}</div>" if a.get("replacement") else ""
            b.append(f"<tr><td><span class='chip {cls}'>{E(a['verdict'])}</span></td><td>{E(a['text'])}<div class='small'>{E(a.get('section', ''))}</div></td><td>{E(a.get('why', ''))}{rep}</td></tr>")
        b.append("</tbody></table></div>")
    cols = []
    if ctx.get("do_not_say"):
        cols.append("<div class='card muted'><h3>Do not say</h3><ul>" + "".join(f"<li>{E(x)}</li>" for x in ctx["do_not_say"]) + "</ul></div>")
    if ctx.get("questions"):
        cols.append("<div class='card'><h3>Questions to ask the buyer</h3><ul>" + "".join(f"<li>{E(x)}</li>" for x in ctx["questions"]) + "</ul></div>")
    if cols:
        b.append("<div class='label'>Talk track</div><div class='cols'>" + "".join(cols) + "</div>")
    weak = [f for f in ctx["comp"]["facts"] if (f.get("confidence") or 0) < ctx["gate"]]
    if weak:
        b.append("<div class='label'>Not yet proven, keep inside the team</div><div class='card muted'><ul>" + "".join(f"<li><b>{E(f['topic'])}</b> (confidence {f.get('confidence')}): {E(f['competitor_text'])}</li>" for f in weak) + "</ul></div>")
    b.append(f"<div class='cta'><b>Refresh before every big deal.</b><span>Run Claimcheck again. A changed source page is flagged so you know which lines to recheck.</span></div>")
    return _doc(t, f"{own} vs {comp} battlecard", "".join(b))

def pick_lead_watch(ctx, page, feature_themes, k=4):
    """Lead with: features where we go further, ranked by how often buyers named the matching theme in won deals.
    Watch for: features where they differ or lead, then the most frequent loss themes."""
    won = ctx["winloss"]["theme_won"]
    score = lambda r: sum(len({x[0] for x in won.get(th, [])}) for th in feature_themes.get(r["feature"], []))
    own_rows = [r for r in page["features"] if (r.get("edge") or {}).get("who") == "own"]
    own_rows.sort(key=lambda r: -score(r))
    lead = [(r["feature"], r["edge"]["text"]) for r in own_rows[:k]]
    watch = [(r["feature"], r["edge"]["text"]) for r in page["features"] if (r.get("edge") or {}).get("who") == "them"][:2]
    for th, rs in ctx["rank"](ctx["winloss"]["theme_lost"])[: max(0, k - len(watch))]:
        watch.append((th.replace("_", " ").capitalize(), "Named in " + str(len({x[0] for x in rs})) + " lost deal(s): " + rs[0][2]))
    return lead, watch

def to_pdf(html_path, pdf_path, chrome="/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"):
    if not os.path.exists(chrome):
        return False
    r = subprocess.run([chrome, "--headless=new", "--disable-gpu", "--no-pdf-header-footer", f"--print-to-pdf={pdf_path}", "file://" + os.path.abspath(html_path)], capture_output=True, timeout=120)
    return os.path.exists(pdf_path)

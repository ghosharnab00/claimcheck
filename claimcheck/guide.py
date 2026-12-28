"""Read an existing guide or comparison doc (Google Docs JSON export) and learn from it:
the feature list, how each vendor is described, the wording, pros and cons, and the questions you ask buyers.
Nothing here is specific to one company or industry: it reads whatever table has a 'Feature' header."""
import json, re

def _par_text(p):
    return "".join(e.get("textRun", {}).get("content", "") for e in p.get("elements", [])).rstrip("\n").strip()

def _cell_text(cell):
    parts = []
    for c in cell.get("content", []):
        if "paragraph" in c:
            t = _par_text(c["paragraph"])
            if t:
                bullet = "bullet" in c["paragraph"]
                parts.append(("\u2022 " if bullet else "") + t)
    return "\n".join(parts)

def load(path):
    d = json.load(open(path))
    d = d.get("content", d)
    tabs = d["tabs"]
    body = tabs[0]["documentTab"]["body"]["content"]
    return d.get("title", ""), body

def flatten(body):
    """Return a list of blocks: ('h1'|'h2'|'h3'|'p'|'li', text) and ('table', rows)."""
    out = []
    for el in body:
        if "paragraph" in el:
            p = el["paragraph"]
            t = _par_text(p)
            if not t:
                continue
            st = p.get("paragraphStyle", {}).get("namedStyleType", "NORMAL_TEXT")
            kind = {"HEADING_1": "h1", "HEADING_2": "h2", "HEADING_3": "h3", "TITLE": "h1"}.get(st, "li" if "bullet" in p else "p")
            out.append((kind, t))
        elif "table" in el:
            rows = [[_cell_text(c) for c in r["tableCells"]] for r in el["table"]["tableRows"]]
            out.append(("table", rows))
    return out

def comparison_table(blocks):
    """The first table whose header row has a 'Feature' cell. Returns (vendors, {feature: {vendor: text}}, feature_order)."""
    for kind, v in blocks:
        if kind == "table" and v and v[0] and v[0][0].strip().lower() == "feature":
            vendors = [c.strip() for c in v[0][1:]]
            feats, order = {}, []
            for row in v[1:]:
                f = row[0].strip()
                order.append(f)
                feats[f] = {vendors[i]: row[i + 1].strip() for i in range(len(vendors)) if i + 1 < len(row)}
            return vendors, feats, order
    return [], {}, []

def vendor_blocks(blocks):
    """Numbered tool sections ('1. Name: tagline') with their intro, built-for, pros, cons."""
    out, cur, mode = {}, None, None
    for kind, t in blocks:
        if kind in ("h2", "h3") and re.match(r"^\d+\.\s", t):
            name = re.sub(r"^\d+\.\s*", "", t).split(":")[0].strip()
            cur = out.setdefault(name, {"tagline": t.split(":", 1)[-1].strip(), "intro": "", "built_for": "", "pros": [], "cons": []})
            mode = None
        elif cur is not None and kind == "h2":
            cur = None
        elif cur is not None:
            low = t.lower()
            if low.startswith("built for:"):
                cur["built_for"] = t.split(":", 1)[1].strip()
            elif low == "pros":
                mode = "pros"
            elif low == "cons":
                mode = "cons"
            elif low.startswith("pricing:"):
                cur["pricing"] = t.split(":", 1)[1].strip(); mode = None
            elif low.startswith("g2:"):
                cur["g2"] = t.split(":", 1)[1].strip(); mode = None
            elif low.startswith("offerings:"):
                mode = None
            elif kind in ("li",) and mode in ("pros", "cons"):
                cur[mode].append(t)
            elif kind == "p" and not cur["intro"] and mode is None:
                cur["intro"] = t
    return out

def section(blocks, heading_prefix):
    """Text lines under the first heading that starts with heading_prefix, until the next heading of the same level."""
    out, on = [], False
    for kind, t in blocks:
        if kind in ("h1", "h2") and t.lower().startswith(heading_prefix.lower()):
            on = True
            continue
        if on and kind in ("h1",):
            break
        if on:
            out.append((kind, t))
    return out


def linked_lines(body):
    """Paragraphs with the links inside them: [(text, [urls])]. Used for a 'sources for claims' doc."""
    out = []
    for el in body:
        p = el.get("paragraph")
        if not p:
            continue
        text, urls = "", []
        for e in p.get("elements", []):
            tr = e.get("textRun")
            if not tr:
                continue
            text += tr.get("content", "")
            u = tr.get("textStyle", {}).get("link", {}).get("url")
            if u:
                urls.append(u)
        text = text.strip()
        if text and urls:
            out.append((text, urls))
    return out

def norm(s):
    return re.sub(r"[^a-z0-9]+", " ", (s or "").lower()).strip()

def source_index(lines):
    """Entries (vendor_id, normalised claim, urls). Lines look like 'vendor: claim text source source'."""
    out = []
    for text, urls in lines:
        claim = re.sub(r"\s*source(\s+source)*\s*$", "", text).strip()
        vid = ""
        if ":" in claim[:25]:
            vid, claim = [x.strip() for x in claim.split(":", 1)]
        out.append((vid.lower(), norm(claim), urls))
    return out

def best_sources(index, vendor_id, cell, min_score=0.5):
    """Urls for the entry of this vendor whose text best matches the cell (word overlap). Empty if nothing is close."""
    ct = set(norm(cell).split())
    best, urls = 0.0, []
    for vid, claim, u in index:
        if vid and vendor_id and vid != vendor_id:
            continue
        t = set(claim.split())
        if not t or not ct:
            continue
        sc = len(ct & t) / len(ct | t)
        if sc > best:
            best, urls = sc, u
    return (urls, best) if best >= min_score else ([], best)


def check_edges(page):
    """Every 'goes further' line must be backed by a verbatim fragment of the two cells shown beside it.
    A gap is only claimed where the competitor's own cell says so (not documented, beta, add-on, separate product...)."""
    bad = []
    for r in page["features"]:
        ed = r.get("edge")
        if not ed:
            continue
        theirs, own = norm(r.get("theirs")), norm(r.get("own"))
        ok_t = bool(ed.get("because_them")) and norm(ed["because_them"]) in theirs
        ok_u = bool(ed.get("because_us")) and norm(ed["because_us"]) in own
        if ed.get("who") == "own" and not (ok_t or ok_u):
            bad.append(f"{page['name']} / {r['feature']}: no verified fragment for 'goes further'")
        if ed.get("because_them") and not ok_t:
            bad.append(f"{page['name']} / {r['feature']}: because_them not found in the competitor cell")
        if ed.get("because_us") and not ok_u:
            bad.append(f"{page['name']} / {r['feature']}: because_us not found in our cell")
    return bad

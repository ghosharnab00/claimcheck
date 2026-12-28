"""Existing battlecard audit: match each current line to checked facts, then apply a human or agent verdict."""
import re

STOP = set("the a an and or of to in for with is are it its no not on as by at be from this that than into out more most only any all can".split())

def toks(s):
    return {w for w in re.findall(r"[a-z0-9]+", s.lower()) if w not in STOP and len(w) > 2}

def worksheet(card_lines, facts):
    """For each current line, list the three checked facts with most word overlap. Judgement happens in the verdicts file."""
    rows = []
    for ln in card_lines:
        lt = toks(ln["text"])
        scored = []
        for f in facts:
            ft = toks(f["topic"] + " " + (f.get("competitor_text") or ""))
            if lt and ft:
                scored.append((len(lt & ft) / (len(lt) ** 0.5 * len(ft) ** 0.5), f["id"]))
        scored.sort(reverse=True)
        rows.append({**ln, "candidates": [i for s, i in scored[:3] if s > 0.05]})
    return rows

def apply(card_lines, verdicts):
    """Merge verdicts onto lines. Lines without a verdict are reported as NOT_REVIEWED (never silently kept)."""
    by = {v["id"]: v for v in verdicts}
    out = []
    for ln in card_lines:
        v = by.get(ln["id"])
        out.append({**ln, **(v or {"verdict": "NOT_REVIEWED", "why": "No verdict recorded"})})
    return out

NUM = re.compile(r"(\d[\d,]*\+?)\s+(?:(?:native|pre-built|prebuilt|free|ready|no-code)\s+)*(integrations|connectors)", re.I)

def inconsistencies(cards):
    """Same noun, different number across the card sheet (for example '100+ integrations' and '200+ connectors')."""
    seen = {}
    for cid, c in cards.items():
        for ln in c.get("lines", []):
            for m in NUM.finditer(ln["text"]):
                seen.setdefault(m.group(2).lower().rstrip("s") if False else "integrations/connectors", []).append((m.group(1), cid, ln["id"]))
    out = []
    for k, v in seen.items():
        if len({x[0] for x in v}) > 1:
            out.append({"topic": k, "values": sorted({x[0] for x in v}), "where": [f"{x[1]}:{x[2]} says {x[0]}" for x in v]})
    return out

"""Competitor registry: names, aliases, coverage, and discovery of names not yet tracked."""
import re

def build_index(registry):
    idx = {}
    for cid, c in registry.items():
        for a in [c["name"]] + c.get("aliases", []):
            idx[a.lower()] = cid
    return idx

def canonical(name, registry):
    return build_index(registry).get(name.strip().lower())

PATTERNS = [r"(?:lost|loss) to\s+([A-Z][\w.&-]+(?: [A-Z][\w.&-]+)?)", r"(?:chose|picked|went with|gone ahead with)\s+([A-Z][\w.&-]+)",
            r"(?:beat us)", r"(?:against|over|versus|vs\.?)\s+([A-Z][\w.&-]+)"]

def discover(text, registry, own_names=()):
    """Names that follow patterns like 'lost to X' or 'against X' and are not yet in the registry."""
    idx = build_index(registry)
    found = {}
    for pat in PATTERNS:
        for m in re.finditer(pat, text):
            if m.groups() and m.group(1):
                n = m.group(1).strip(" .,:;")
                if n.lower() not in idx and n.lower() not in {o.lower() for o in own_names}:
                    found[n] = found.get(n, 0) + 1
    return found

def coverage(registry, deals, facts, cards):
    """One row per competitor seen in deals or the registry: counts and whether we hold checked facts or a card."""
    rows = {}
    for cid, c in registry.items():
        rows[cid] = {"id": cid, "name": c["name"], "lost": 0, "won": 0, "open": 0,
                     "checked_facts": len([f for f in facts.get(cid, {}).get("facts", [])]), "has_card": cid in cards}
    for d in deals:
        for cid in d.get("competitors", []):
            r = rows.get(cid)
            if r is None:
                continue
            r[{"lost": "lost", "won": "won", "open": "open"}[d["outcome"]]] += 1
    return sorted(rows.values(), key=lambda r: -(r["lost"] + r["won"] + r["open"]))

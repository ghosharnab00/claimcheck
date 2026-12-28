"""Output lint: house rules, banned phrases and private strings must never reach an output file."""
import re

def lint(text, banned=(), private=()):
    """Return a list of (rule, snippet). banned = regex patterns, private = plain strings (names, domains)."""
    out = []
    if "\u2014" in text:
        out.append(("em dash", "found U+2014"))
    for pat in banned:
        for m in re.finditer(pat, text, re.I):
            s = max(0, m.start() - 25)
            out.append((f"banned: {pat}", text[s:m.end() + 25].replace("\n", " ")))
    for p in private:
        if p and re.search(r"(?<![A-Za-z0-9])" + re.escape(p) + r"(?![A-Za-z0-9])", text, re.I):
            out.append(("private string", p))
    return out

def drop_sentences(text, patterns):
    """Remove whole sentences that match any pattern. Returns (clean_text, removed_sentences)."""
    parts = re.split(r"(?<=[.!?])\s+", text or "")
    keep, gone = [], []
    for s in parts:
        (gone if any(re.search(p, s, re.I) for p in patterns) else keep).append(s)
    return " ".join(keep), gone

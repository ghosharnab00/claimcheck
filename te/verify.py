"""Stage 1: check that every quoted evidence line really appears on its page, then score each claim.
Verdicts: VERIFIED_2SRC, CONFLICT (stale or wrong, two sources agree), SINGLE_SRC, UNPROVEN."""
from . import net

def verify(claims, cache):
    out = []
    for c in claims:
        for ev in c["evidence"]:
            ev["quote_found"] = net.norm(ev["quote"]) in net.norm(net.text(ev["url"], cache))
        ok = [e for e in c["evidence"] if e["quote_found"]]
        srcs = lambda role: {e["url"] for e in ok if e["role"] == role}
        if len(srcs("contradicts")) >= 2:
            v = "CONFLICT"
        elif len(srcs("supports")) >= 2:
            v = "VERIFIED_2SRC"
        elif len(srcs("supports")) == 1:
            v = "SINGLE_SRC"
        else:
            v = "UNPROVEN"
        out.append({**c, "verdict": v})
    return out

CONF = {"VERIFIED_2SRC": 95, "CONFLICT": 95, "SINGLE_SRC": 70, "UNPROVEN": 50}

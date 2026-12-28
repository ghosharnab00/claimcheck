"""Win/loss mining: themes per competitor from structured deal records. Deal names never leave the private block."""
THEMES = {
    "ai_contracts": ["ai contract", "contract ingestion", "pdf ingestion", "ai roadmap", "ai feature"],
    "usage_reporting": ["usage report", "usage reporting", "real time monitoring", "rating details"],
    "reporting_analytics": ["reporting", "analytics", "arr by", "granular"],
    "ui_usability": ["ui ", "usab", "easier to use", "complex ui", "navigate", "one-off invoice"],
    "cpq_quoting": ["cpq", "quoting"],
    "integration_lift": ["integration lift", "lower lift", "integrate", "pull method", "stack", "data warehouse", "snowflake"],
    "implementation_time": ["implementation", "weeks", "go-live"],
    "pricing_cost": ["price", "pricing", "cost", "% based"],
    "payouts_credits": ["payout", "credit memo", "debit memo", "negative invoice"],
    "customer_portal": ["customer portal", "portal"],
    "marketplace": ["marketplace"],
    "erp_crm_fit": ["netsuite", "salesforce", "quickbooks", "xero", "hubspot", "erp"],
    "data_ingestion": ["usage ingestion", "data format", "schema", "ingest"],
    "rev_rec_depth": ["rev rec", "revrec", "revenue recognition", "deferred revenue", "complexity"],
    "trust_relationship": ["relationship", "trust", "support", "demo"],
    "flexibility": ["flexib", "contract flexibility"],
}

def tag(text):
    low = text.lower()
    return [t for t, kws in THEMES.items() if any(k in low for k in kws)]

def summarize(deals, comp_id):
    """Counts and themes for one competitor. Reasons carry a deal id and month only."""
    mine = [d for d in deals if comp_id in d.get("competitors", [])]
    out = {"lost": [], "won": [], "open": [], "theme_lost": {}, "theme_won": {}, "pains": [], "liked": []}
    for d in mine:
        out[d["outcome"]].append(d)
        bucket = {"lost": "theme_lost", "won": "theme_won"}.get(d["outcome"])
        if bucket:
            for r in d.get("reasons", []):
                for t in r.get("themes") or tag(r["text"]):
                    out[bucket].setdefault(t, []).append((d["id"], d["month"], r["text"]))
    for d in deals:
        for p in d.get("pains", []):
            if p["competitor"] == comp_id:
                out["pains"].append((d["id"], d["month"], p["text"]))
        if d["outcome"] == "lost" and comp_id in d.get("competitors", []):
            out["liked"] += [(d["id"], d["month"], x) for x in d.get("liked", [])]
    return out

def rank(theme_map):
    return sorted(theme_map.items(), key=lambda kv: -len({x[0] for x in kv[1]}))

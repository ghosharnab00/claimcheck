"""Polite fetcher with a local cache, plus page snapshots for staleness checks."""
import os, re, html, hashlib, subprocess, json, datetime

def _path(cache, url):
    return os.path.join(cache, hashlib.md5(url.encode()).hexdigest())

def get(url, cache):
    os.makedirs(cache, exist_ok=True)
    p = _path(cache, url)
    if not os.path.exists(p):
        subprocess.run(["curl", "-sL", "-m", "25", "-A", "Mozilla/5.0 (truth-engine; public pages only)", "-o", p, "-w", "%{http_code}", url],
                       capture_output=True)
    return open(p, errors="ignore").read() if os.path.exists(p) else ""

def text(url, cache):
    r = get(url, cache)
    r = re.sub(r"(?s)<(script|style|svg|noscript)\b.*?</\1>", " ", r)
    r = re.sub(r"</(p|li|h\d|div|tr|td|th)>", "\n", r)
    r = html.unescape(re.sub(r"<[^>]+>", " ", r))
    return re.sub(r"\n\s*\n+", "\n", re.sub(r"[ \t\xa0]+", " ", r))

def norm(s):
    return re.sub(r"\s+", " ", s.replace("|", " ")).strip().lower()

def snapshot(urls, cache, store_path, refresh=True):
    """Hash each page's visible text. Compare with the stored snapshot: NEW, SAME, CHANGED or UNREADABLE."""
    old = json.load(open(store_path)) if os.path.exists(store_path) else {}
    now, report = {}, {}
    for u in urls:
        if refresh and os.path.exists(_path(cache, u)):
            os.remove(_path(cache, u))  # always compare against the live page, never the cache
        t = text(u, cache)
        if len(t) < 200:
            report[u] = "UNREADABLE"
            now[u] = old.get(u, {})
            continue
        h = hashlib.sha256(norm(t).encode()).hexdigest()
        now[u] = {"hash": h, "len": len(t), "date": datetime.date.today().isoformat()}
        report[u] = "NEW" if u not in old else ("SAME" if old[u].get("hash") == h else "CHANGED")
    json.dump({**old, **{k: v for k, v in now.items() if v}}, open(store_path, "w"), indent=1)
    return report

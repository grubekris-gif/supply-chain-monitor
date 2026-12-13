"""Fetch news RSS feeds for the dashboard and write news.json (stdlib only)."""
import json, sys, time, urllib.parse, urllib.request, xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime

def gn(q):
    return "https://news.google.com/rss/search?" + urllib.parse.urlencode(
        {"q": q + " when:2d", "hl": "en-US", "gl": "US", "ceid": "US:en"})

# Keep the topic names in step with TOPICS in index.html.
TOPICS = {
    "Ports & shipping": [gn("port congestion OR port strike OR container shipping OR Suez Canal OR Panama Canal"), "https://gcaptain.com/feed/"],
    "Pharma supply": [gn("drug shortage OR sterile injectable OR anesthesia drug supply OR pharmaceutical supply chain")],
    "Trade & geopolitics": [gn('tariffs OR sanctions OR "Section 301" OR "Strait of Hormuz" OR "Red Sea" shipping')],
    "Fuel & freight": [gn("diesel prices OR oil prices OR freight rates OR trucking capacity"), "https://www.freightwaves.com/news/feed"],
    "Regional": [gn('"Lehigh Valley" OR "Port of New York and New Jersey" OR "Port of Philadelphia" OR "Port of Baltimore"')],
}

def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (dashboard feed reader)"})
    with urllib.request.urlopen(req, timeout=20) as r:
        root = ET.fromstring(r.read())
    chan = root.findtext("channel/title") or ""
    out = []
    for it in root.iter("item"):
        t = (it.findtext("title") or "").strip()
        src = it.findtext("source") or chan
        try:
            d = parsedate_to_datetime(it.findtext("pubDate")).isoformat()
        except Exception:
            d = None
        if "news.google" in url and " - " in t:
            t, _, src = t.rpartition(" - ")
        if t:
            out.append({"t": t, "l": it.findtext("link") or "", "d": d, "s": src.strip()})
    return out

def main(path):
    result, errors = {}, []
    for k, urls in TOPICS.items():
        items = []
        for u in urls:
            try:
                items += fetch(u)
            except Exception as e:
                errors.append(f"{k}: {u[:60]}: {e}")
        seen, uniq = set(), []
        for i in sorted(items, key=lambda x: x["d"] or "", reverse=True):
            key = i["t"].lower()[:60]
            if key not in seen:
                seen.add(key); uniq.append(i)
        result[k] = uniq[:14]
    with open(path, "w") as f:
        json.dump({"at": int(time.time() * 1000), "topics": result, "errors": errors}, f)
    print(f"wrote {path}: " + ", ".join(f"{k}={len(v)}" for k, v in result.items()))
    for e in errors:
        print("warn:", e)

if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "news.json")

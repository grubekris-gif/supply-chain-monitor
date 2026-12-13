"""Fetch live data for the dashboard into live.json: EIA weekly diesel prices and GDACS disaster alerts."""
import io, json, sys, time, urllib.request, xml.etree.ElementTree as ET

UA = {"User-Agent": "Mozilla/5.0 (supply chain dashboard)"}

def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
        return r.read()

DIESEL = {
    "US average": "EMD_EPD2D_PTE_NUS_DPG",
    "Central Atlantic (PA, NJ, NY, MD, DE)": "EMD_EPD2D_PTE_R1Y_DPG",
}

def diesel():
    import xlrd
    out = {}
    for name, sid in DIESEL.items():
        try:
            book = xlrd.open_workbook(file_contents=get(f"https://www.eia.gov/dnav/pet/hist_xls/{sid}w.xls"))
            sh = book.sheet_by_name("Data 1")
            rows = []
            for i in range(3, sh.nrows):
                d, v = sh.cell_value(i, 0), sh.cell_value(i, 1)
                if isinstance(d, float) and v not in ("", None):
                    y, m, dd, *_ = xlrd.xldate_as_tuple(d, book.datemode)
                    rows.append([f"{y:04d}-{m:02d}-{dd:02d}", round(float(v), 3)])
            out[name] = rows[-26:]
            print(f"diesel {name}: {len(rows)} rows, latest {rows[-1]}")
        except Exception as e:
            print(f"warn: diesel {name}: {e}")
    return out

def gdacs():
    ns = {"gdacs": "http://www.gdacs.org", "geo": "http://www.w3.org/2003/01/geo/wgs84_pos#"}
    try:
        root = ET.fromstring(get("https://www.gdacs.org/xml/rss.xml"))
    except Exception as e:
        print(f"warn: gdacs: {e}")
        return None
    names = {"EQ": "Earthquake", "TC": "Tropical cyclone", "FL": "Flood", "VO": "Volcano", "DR": "Drought", "WF": "Wildfire"}
    out = []
    for it in root.iter("item"):
        lvl = (it.findtext("gdacs:alertlevel", "", ns) or "").strip()
        cur = (it.findtext("gdacs:iscurrent", "true", ns) or "true").strip().lower()
        if lvl not in ("Orange", "Red") or cur == "false":
            continue
        try:
            lat = float(it.findtext("geo:Point/geo:lat", "", ns)); lon = float(it.findtext("geo:Point/geo:long", "", ns))
        except ValueError:
            continue
        et = it.findtext("gdacs:eventtype", "", ns)
        out.append({"level": lvl, "type": names.get(et, et), "title": (it.findtext("title") or "").strip(),
                    "country": it.findtext("gdacs:country", "", ns), "lat": lat, "lon": lon,
                    "link": it.findtext("link") or "", "date": it.findtext("pubDate") or ""})
    print(f"gdacs: {len(out)} orange/red events")
    return out

if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else "live.json"
    data = {"at": int(time.time() * 1000), "diesel": diesel(), "gdacs": gdacs()}
    json.dump(data, open(path, "w"))
    print("wrote", path)

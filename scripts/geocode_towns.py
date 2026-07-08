# -*- coding: utf-8 -*-
"""Geocode each town centre via the GSI (Geospatial Information Authority of Japan)
address-search API — far more complete for Japanese town names than Nominatim, and not
rate-limited as strictly. Results cache to data/cache/gsi_cache.json (key "TOWN::<name>").

These centre points are used only as a sanity reference / fallback; the choropleth uses
the census-boundary polygons. Configure WARD for other wards.
"""
import json, time, argparse, urllib.parse, urllib.request
import wardconfig as wc

USER_AGENT = "kyoto-school-district-map/1.0 (+https://github.com/Greatdane/kyoto-school-districts)"

_ap = argparse.ArgumentParser(description="Geocode a ward's town centres (GSI)")
_ap.add_argument("--ward", default="nakagyo")
_slug = _ap.parse_args().ward
_cfg = wc.ward_cfg(_slug); P = wc.paths(_slug)
CLEAN, CACHE = P["clean"], P["cache_gsi"]
WARD = _cfg["name_ja"]; CITY = _cfg["city_ja"]

cache = json.loads(CACHE.read_text(encoding="utf-8")) if CACHE.exists() else {}

def gsi(q):
    url = "https://msearch.gsi.go.jp/address-search/AddressSearch?q=" + urllib.parse.quote(q)
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)

def geocode(name):
    key = "TOWN::" + name
    if cache.get(key): return cache[key]
    for q in [f"{CITY}{WARD}{name}", f"京都府{CITY}{WARD}{name}"]:
        try:
            data = gsi(q)
        except Exception as e:
            print("  ERR", name, e); time.sleep(1.5); continue
        time.sleep(0.4)
        best = None
        for f in (data or []):
            if name in f.get("properties", {}).get("title", ""): best = f; break
        if best is None and data and WARD in data[0].get("properties", {}).get("title", ""):
            best = data[0]
        if best:
            lon, lat = best["geometry"]["coordinates"][:2]
            cache[key] = {"lat": float(lat), "lon": float(lon),
                          "title": best["properties"].get("title", "")}
            CACHE.write_text(json.dumps(cache, ensure_ascii=False), encoding="utf-8")
            return cache[key]
    cache[key] = None
    CACHE.write_text(json.dumps(cache, ensure_ascii=False), encoding="utf-8")
    return None

def main():
    recs = json.loads(CLEAN.read_text(encoding="utf-8"))
    names = list(dict.fromkeys(r["town"] for r in recs))
    CACHE.parent.mkdir(parents=True, exist_ok=True)
    hit = miss = 0
    for i, name in enumerate(names):
        r = geocode(name)
        hit += bool(r); miss += (not r)
        if (i + 1) % 50 == 0: print(f"  {i+1}/{len(names)}  hit={hit} miss={miss}")
    print(f"done: {hit} located, {miss} missing of {len(names)}")

if __name__ == "__main__":
    main()

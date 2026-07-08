# -*- coding: utf-8 -*-
"""Geocode each elementary school (point marker) via OpenStreetMap Nominatim.

Schools are derived from the parsed town list. Results cache to data/cache/geocode_cache.json
(key "SCHOOL::<name>"), so re-runs are free. Respects Nominatim's 1 req/s policy.

NOTE: set a real contact in USER_AGENT before heavy use (Nominatim usage policy).
"""
import json, time, argparse, urllib.parse, urllib.request
import wardconfig as wc

USER_AGENT = "kyoto-school-district-map/1.0 (+https://github.com/Greatdane/kyoto-school-districts)"

_ap = argparse.ArgumentParser(description="Geocode a ward's elementary schools (Nominatim)")
_ap.add_argument("--ward", default="nakagyo")
WARD = _ap.parse_args().ward
P = wc.paths(WARD)
CLEAN, CACHE = P["clean"], P["cache_geo"]
cache = json.loads(CACHE.read_text(encoding="utf-8")) if CACHE.exists() else {}

def nominatim(q):
    url = "https://nominatim.openstreetmap.org/search?" + urllib.parse.urlencode(
        {"format": "json", "limit": 1, "q": q, "countrycodes": "jp"})
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)

def geocode(key, queries):
    if cache.get(key): return cache[key]
    for q in queries:
        try:
            data = nominatim(q)
        except Exception as e:
            print("  ERR", q, e); time.sleep(2); continue
        time.sleep(1.1)
        if data:
            d = data[0]
            cache[key] = {"lat": float(d["lat"]), "lon": float(d["lon"]),
                          "q": q, "display": d.get("display_name", "")}
            CACHE.write_text(json.dumps(cache, ensure_ascii=False), encoding="utf-8")
            return cache[key]
    return None   # don't cache misses — lets a re-run retry throttled/failed lookups

def main():
    recs = json.loads(CLEAN.read_text(encoding="utf-8"))
    schools = []
    for r in recs:
        for s in [r["elem"]] + [e["elem"] for e in r.get("extra", [])]:
            if s and s not in schools: schools.append(s)
    CACHE.parent.mkdir(parents=True, exist_ok=True)
    hit = miss = 0
    for s in schools:
        r = geocode("SCHOOL::" + s, [f"京都市立{s}小学校", f"{s}小学校 京都市"])
        hit += bool(r); miss += (not r)
        print("school", s, "->", "OK" if r else "MISS")
    print(f"done: {hit} located, {miss} missing")

if __name__ == "__main__":
    main()

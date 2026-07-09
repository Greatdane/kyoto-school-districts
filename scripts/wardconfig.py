# -*- coding: utf-8 -*-
"""Shared config + path resolution for the ward-driven pipeline.

Path convention (per ward slug):
  data/source/<slug>/<pdf>          BOE 通学区域 PDF
  data/source/<slug>/kml/           census 元学区 KML (<code>_*.kml)
  data/wards/<slug>/clean.json      parsed town -> school table
  data/wards/<slug>/map_data.json   built GeoJSON for the map
  site/<slug>.html                  the ward's map page
Shared:
  data/cache/geocode_cache.json     school points (Nominatim)
  data/cache/gsi_cache.json         town points (GSI)
  data/wards.json                   ward config
  data/schools.json                 city-wide school registry (romaji + colour palette)
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def wards():
    return json.loads((ROOT / "data" / "wards.json").read_text(encoding="utf-8"))["wards"]

def ward_cfg(slug):
    w = wards()
    if slug not in w:
        raise SystemExit(f"unknown ward '{slug}'. known: {', '.join(w)}")
    return w[slug]

REG_FILE = {"elem": "schools.json", "jhs": "jhs.json"}   # elementary / junior-high registries

def registry(level="elem"):
    return json.loads((ROOT / "data" / REG_FILE[level]).read_text(encoding="utf-8"))

def paths(slug):
    cfg = ward_cfg(slug)
    src = ROOT / "data" / "source" / slug
    out = ROOT / "data" / "wards" / slug
    return {
        "pdf":       src / cfg["pdf"],
        "kml_dir":   src / "kml",
        "kml_glob":  "*.kml",   # a ward's kml/ holds only its own files (may span prefixes)
        "clean":     out / "clean.json",
        "map_data":  out / "map_data.json",
        "map_data_jhs": out / "map_data_jhs.json",
        "site":      ROOT / "site" / f"{slug}.html",
        "cache_geo": ROOT / "data" / "cache" / "geocode_cache.json",
        "cache_gsi": ROOT / "data" / "cache" / "gsi_cache.json",
    }

def school_order_colors(elem_names, level="elem"):
    """Given the set of schools/districts present in a ward, return (order, colors, romaji)
    using the city-wide registry for `level`: order follows the registry, colours come from
    the palette by position (so a ward's districts are always mutually distinct)."""
    reg = registry(level)
    known = list(reg["schools"].keys())
    palette = reg["palette"]
    extra = [s for s in elem_names if s not in known]      # schools not yet registered
    order = [s for s in known if s in elem_names] + sorted(extra)
    colors = {s: palette[i % len(palette)] for i, s in enumerate(order)}
    romaji = {s: reg["schools"].get(s, {}).get("romaji", s) for s in order}
    return order, colors, romaji, extra

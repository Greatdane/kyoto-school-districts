# CLAUDE.md — notes for AI assistants working in this repo

Read this before changing things. It captures decisions and dead-ends so you don't
re-derive them.

## What this is
A static, self-contained Leaflet map of Kyoto elementary-school attendance zones
(通学区域). Currently one ward (中京区 / Nakagyō-ku). Pure data pipeline → one HTML file;
no server, no build framework.

## Pipeline (ward-driven — every script takes `--ward <slug>`, default `nakagyo`)
Config: `data/wards.json` (per-ward: PDF, KML `code`, spelling `aliases`) and
`data/schools.json` (city-wide registry: rōmaji + colour `palette`). `scripts/wardconfig.py`
loads both and resolves all paths by convention (`data/source/<slug>/`, `data/wards/<slug>/`,
`site/<slug>.html`).

- `build_ward.py <slug>` runs everything: `parse_pdf` → (`--geocode`: `geocode_*`) →
  `build_polygons` → `build_site` → `build_overview`.
- `parse_pdf.py` — BOE PDF → `data/wards/<slug>/clean.json` (PyMuPDF).
- `geocode_schools.py` (Nominatim) / `geocode_towns.py` (GSI) → shared `data/cache/*.json`.
- `build_polygons.py` — join census KML to PDF schools → `data/wards/<slug>/map_data.json`
  (colours/rōmaji/order come from `wardconfig.school_order_colors`).
- `build_site.py` — embed GeoJSON → `site/<slug>.html`. `build_overview.py` → `site/index.html`.
- `register_schools.py --ward <slug> --write` — append new schools to `schools.json`
  (rōmaji auto-suggested via pykakasi; **review before committing**).

Use the repo `.venv` (`pip install -r requirements.txt`: pymupdf, shapely; pykakasi optional).
Regression: rebuilding `nakagyo` must keep `map_data.json` content identical apart from the
`ward_ja`/`ward_en` fields.

## Key facts (don't re-research these)
- **No open GIS boundary exists for Kyoto City school zones.** 国土数値情報 A27 小学校区 has
  **zero** Kyoto-City coverage (checked 2010/2016/2021). City/prefecture/BODIK portals: none.
  gaccom's map is an *algorithmic estimate*, accuracy-disclaimed, and its ToS forbids reuse.
- So geometry = **e-Stat census 元学区 KML** (one polygon per town; `S_NAME` = 元学区 + town
  name) joined to the **BOE PDF** (authoritative town → current school). The 元学区 prefix is
  what disambiguates duplicate town names across the ward — keep using it.
- **Lot-level (番地) splits are not published by Kyoto City.** A cadastral approach
  (法務省 登記所備付地図) was tried and **dropped**: those parcels are in 任意座標系 (arbitrary
  local coordinates), so they can't be georeferenced cleanly. All split towns are now drawn
  as two-colour **stripes**; the exact 番地 ranges in popups come from `LOTRULES` in
  `build_polygons.py` (compiled from public aggregators), not from geometry.
- `parse_pdf.py` reproduces the committed `data/nakagyo_clean.json` exactly (498 records) —
  if you change the parser, re-verify against that count/content.

## Conventions
- Map UI is **bilingual**; all strings live in the `T = {ja:{}, en:{}}` object in
  `build_site.py`. Add new UI text there, not inline. School labels: JA `御所南小` / EN via
  `enName()` (朱雀第N → "Suzaku N", others → `ROMAJI`).
- `COLORS`, `ROMAJI`, `ORDER` are **data-driven** from `data/schools.json` via
  `wardconfig.school_order_colors(elem_names)`: order follows the registry, colours are the
  palette by position (so a ward's schools are always mutually distinct). Don't hard-code them.
- Keep the output a single self-contained HTML (data embedded). Only external deps are the
  Leaflet CDN and map tiles.

## Privacy / publishing
- This repo is meant to be public. **Do not add anyone's home address, "your school/your
  town" highlighting, personal names, or emails.** Geocoder `USER_AGENT`s use a placeholder
  GitHub URL — keep them generic. Town names from the public dataset are fine; never single
  one out as a person's residence.

## Extending to all of Kyoto City
Phase 1 (ward-parameterisation + school registry + per-ward output + landing page) is **done**.
Remaining is mostly data + validation: add each ward's PDF + KML, `register_schools`, validate
`parse_pdf` per ward, and a city-overview map. See `docs/ROADMAP.md`.

# CLAUDE.md — notes for AI assistants working in this repo

Read this before changing things. It captures decisions and dead-ends so you don't
re-derive them.

## What this is
A static, self-contained Leaflet map of Kyoto school attendance zones (通学区域). All 11
wards of Kyoto City, with a **小学校 ⟷ 中学校 (elementary/junior-high) level toggle** on each
ward page. Pure data pipeline → one HTML file; no server, no build framework. High school is
out of scope (exam-based admission over a single city-wide 通学圏 — not a residence map).

## Pipeline (ward-driven — every script takes `--ward <slug>`, default `nakagyo`)
Config: `data/wards.json` (per-ward: PDF, KML `code`, spelling `aliases`) and the two
city-wide registries `data/schools.json` (elementary) + `data/jhs.json` (junior-high) —
rōmaji + a shared colour `palette`. `wardconfig.REG_FILE[level]` maps `elem`/`jhs` to the
file; `wardconfig.registry(level)` / `school_order_colors(names, level)` read it.
`scripts/wardconfig.py` resolves all paths by convention (`data/source/<slug>/`,
`data/wards/<slug>/`, `site/<slug>.html`).

- **Level** (`elem` | `jhs`) is a first-class axis alongside ward: `build_polygons.py` and
  `register_schools.py` take `--level`; elementary uses the 小学校区 PDF column, junior-high
  the 中学校区 column. Elementary → `map_data.json`; junior-high → `map_data_jhs.json`.
- `build_ward.py <slug>` runs everything: `parse_pdf` → (`--geocode`: `geocode_*`) →
  `build_polygons` (elem) → `build_polygons --level jhs` → `build_site` → `build_overview`.
- `parse_pdf.py` — BOE PDF → `data/wards/<slug>/clean.json` (PyMuPDF). Each row carries both
  `elem` and `jhs`; a 小中一貫校 (name ends `小中`) that appears only in the 小学校区 column is
  mirrored into `jhs` so it is its own junior-high district.
- `geocode_schools.py` (Nominatim) / `geocode_towns.py` (GSI) → shared `data/cache/*.json`.
- `build_polygons.py [--level elem|jhs]` — join census KML to PDF schools →
  `map_data.json` / `map_data_jhs.json` (colours/rōmaji/order from `school_order_colors`).
- `build_site.py` — embeds **both** map_data files into `site/<slug>.html` and adds the
  in-page 小学校/中学校 toggle (`switchLevel()` swaps `DATA`/`COLORS`/`ORDER`/`active` and
  re-adds the layers). `build_overview.py` → `site/index.html` (elementary only).
- `register_schools.py --ward <slug> [--level jhs] --write` — append new districts to the
  matching registry (rōmaji auto-suggested via pykakasi; **review before committing**).

Use the repo `.venv` (`pip install -r requirements.txt`: pymupdf, shapely; pykakasi optional).
Regression: rebuilding `nakagyo` must keep the elementary `map_data.json` content identical
apart from the `ward_ja`/`ward_en` and `level` fields (the junior-high work only adds the
`jhs` field to `clean.json` and the separate `map_data_jhs.json` — it must not perturb the
elementary output).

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
  `build_site.py`. Add new UI text there, not inline. Strings that differ by level (title,
  sub, `schoolsH`, `stat`) are **functions** that read the live `level`, so `setLang` calls
  e.g. `tt.title()`. District labels are level-aware: JA `jaName()` adds `小`/`中` (小中一貫 →
  `学校`); EN via `enName()` (朱雀第N → "Suzaku N", others → `ROMAJI`). Popups show both the
  elementary (小) and junior-high (中) badge via the fixed `elemName()`/`jhsName()`.
- `COLORS`, `ROMAJI`, `ORDER` are **data-driven** from the level's registry via
  `wardconfig.school_order_colors(names, level)`: order follows the registry, colours are the
  palette by position (so a ward's districts are always mutually distinct). They are `let`s in
  the page — `switchLevel()` reassigns them. Don't hard-code them.
- Hatch-pattern `<pattern>` ids are namespaced by level (`hatch_<level>_<i>_<j>`) so the
  elementary and junior-high stripe fills don't collide after a toggle.
- Keep the output a single self-contained HTML (data embedded). Only external deps are the
  Leaflet CDN and map tiles.

## Privacy / publishing
- This repo is meant to be public. **Do not add anyone's home address, "your school/your
  town" highlighting, personal names, or emails.** Geocoder `USER_AGENT`s use a placeholder
  GitHub URL — keep them generic. Town names from the public dataset are fine; never single
  one out as a person's residence.

## Extending to all of Kyoto City
Ward-parameterisation + school registry + per-ward output + landing page + all 11 wards +
the **junior-high level toggle** are all **done**. High school is out of scope (see above).
Possible future work: a single vector-tile (PMTiles) city map, and a refresh script that
re-pulls the BOE PDFs when they change. See `docs/ROADMAP.md`.

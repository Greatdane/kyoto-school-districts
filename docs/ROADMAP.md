# Roadmap — from one ward to all of Kyoto City

Goal: extend the current 中京区 (Nakagyō-ku) map to **all 11 wards of 京都市**
(北・上京・左京・中京・東山・下京・南・右京・伏見・山科・西京).

The good news: the pipeline already works ward-agnostically in spirit — `parse_pdf.py`
strips any ward prefix, geocoding derives schools from the data, and the join logic is
generic. The work is mostly **parameterising by ward**, **sourcing each ward's data**, and
**handling scale** (≈150 elementary schools, several thousand towns city-wide).

## Inputs per ward (all public)
1. **BOE 通学区域 PDF** — every ward is linked from the same index page
   <https://www.city.kyoto.lg.jp/kyoiku/page/0000246308.html>, same table template.
2. **Census 元学区 KML** — from the 京都市統計ポータル 国勢調査地図 (the source of the
   `16_*.kml` files used here), available per ward. (Alternative: one e-Stat 町丁・字 boundary
   file for 京都市 26100 — but it lacks the 元学区 grouping that disambiguates duplicate town
   names, so the 統計ポータル KML is preferred.)

## What needs to change
1. **Ward config.** Add `data/wards.json`: `[{code, name, pdf, kml_dir}]`. Drive every
   script from it; output per-ward files under `data/wards/<ward>/` and `site/<ward>.html`.
2. **City-wide school registry.** `COLORS`/`ROMAJI`/`ORDER` are hard-coded for Nakagyō's 15
   schools. Build `data/schools.json` (kanji → rōmaji + colour) for every elementary school.
   - Rōmaji: auto-generate with a kana→Latin library (e.g. `pykakasi`) over the school
     readings, with a small manual-override list for proper-noun quirks.
   - Colour: ~150 schools can't be globally distinct. Assign palettes **per ward** (each
     ward map shows ~10–25 distinct colours); the city overview colours **by ward** instead.
3. **`parse_pdf.py` validation per ward.** The template is consistent, but validate each ward
   (column x-bins, school set, annotation styles, duplicate-name density). Add a `--check`
   that flags rows with empty town/elem. Expect a couple of wards to need minor x-bin tweaks.
4. **Splits.** Geographic/cross-street/JR splits come free from each PDF — keep showing them
   striped with the PDF rule. **Drop the per-town 番地 `LOTRULES`** for the city build (it
   required manual per-town aggregator research and doesn't scale); just flag "番地 — ask BOE".
5. **Output / performance.** ~5000+ town polygons in one HTML would be multi-MB and sluggish.
   - Default: **one self-contained page per ward** (current approach, ~0.6 MB each).
   - Add a **city landing page** (`site/index.html`) — a ward selector + an overview map
     coloured by ward (dissolved ward outlines, light).
   - Optional later: a single performant city map via **vector tiles (PMTiles)** +
     simplified geometry, if a one-page city view is wanted.

## Suggested phases
- **Phase 1 — generalise (no new data): ✅ DONE.** `data/wards.json` + `data/schools.json`,
  `scripts/wardconfig.py`, per-ward paths (`data/source/<slug>/`, `data/wards/<slug>/`,
  `site/<slug>.html`), a `--ward` flag on every script, `build_ward.py` / `build_overview.py` /
  `register_schools.py` (pykakasi rōmaji), and a landing page. Nakagyō was re-run through the
  new structure and its `map_data.json` is identical apart from the added ward-name fields.
- **Phase 2 — 2–3 more wards: ✅ DONE** (validated on 上京区 first; shook out parser quirks).
- **Phase 3 — all 11 wards: ✅ DONE.** Census KML from the 京都市 国勢統計区地図 open-data base
  + BOE PDFs from the index page; parsed and built — ~5,400 towns, 154 schools, one
  self-contained page per ward.
- **Phase 4 — city site: ✅ DONE.** `site/index.html` is a colour-by-ward overview map (click through to each ward); GitHub
  Pages deploy via `.github/workflows/pages.yml`.
- **京北 matching: ✅ DONE** (whole 旧京北町 → 京都京北小中学校).
- **Phase 5 — junior-high districts: ✅ DONE.** The BOE PDF already carries each town's 中学校区
  next to its 小学校区, so junior-high needed no new data — only a **`--level elem|jhs` axis**
  through `build_polygons.py` / `register_schools.py` (registry `data/jhs.json`, 69 districts)
  and an in-page **小学校 ⟷ 中学校 toggle** in `build_site.py` (both `map_data*.json` embedded;
  `switchLevel()` swaps the active layer/legend/labels). 小中一貫校 that list only in the
  小学校区 column are mirrored into 中学校区 in `parse_pdf.py`.
- **High school: out of scope (by design).** Kyoto public high schools admit **by examination**
  across a single wide 通学圏 — the whole city (plus 乙訓) is essentially one zone, except 京北 →
  口丹通学圏. There is no residence-based, town-level high-school district to map, so the toggle
  stops at 小学校/中学校.
- **Phase 6 (optional):** single vector-tile city map; a refresh script that re-pulls BOE PDFs
  when they change; extend the city-overview landing page with a level toggle too.

### Parser robustness learned across wards (all handled)
- Column x-positions drift per ward: 町名 can start just under x60 (右京); 中学校区 can sit at
  ~x495 (北区). The No./elem boundaries were widened to suit.
- 小中一貫校 names captured twice (`衣笠衣笠`) → collapsed by an exact-double check.
- Malformed rows (伏見 向島; cross-boundary 高槻市/久御山町) put non-school text in the 小学校区
  cell → filtered (parens / >6 chars) and drawn as unmatched grey.

## Known risks
- **Parser drift** across wards (odd layouts, more split towns). Mitigation: per-ward checks.
- **Census KML acquisition** for 11 wards (manual download from the portal; script if an API
  exists).
- **Rōmaji quality** for proper nouns — keep a manual override map.
- **Colour distinctness** at city scale — solved by per-ward palettes + colour-by-ward overview.
- **Map weight** — solved by per-ward pages (and PMTiles only if a single city map is needed).

# Kyoto Elementary School District Map

### 🌐 Live map → **https://greatdane.github.io/kyoto-school-districts/**

An interactive, self-contained web map of the **public elementary-school attendance
zones (通学区域 / 小学校区)** of Kyoto City — **all 11 wards, ~5,400 towns, 154 schools**.
Every town (町) is shaded by its elementary school, the school names are labelled on the
map, towns that are split between schools are shown striped, and the whole UI toggles
between **Japanese and English**.

> **Status:** all 11 wards built (北・上京・左京・中京・東山・下京・南・右京・西京・伏見・山科).
> `site/index.html` is a **city overview map coloured by ward** — click a ward to open its
> detailed map. The pipeline is fully ward-parameterised — see *Adding another ward* below
> and [`docs/ROADMAP.md`](docs/ROADMAP.md).
>
> A few census units couldn't be confidently matched to a current school and are drawn light
> grey — now only **≈0.3%** of towns citywide (a small 伏見 小栗栖宮山 pocket; the former 京北町
> rural area in Ukyō is now matched to 京都京北小中学校).

## View it

**Online (nothing to install):** open the live site —
**<https://greatdane.github.io/kyoto-school-districts/>**. It's a **city overview map,
coloured by ward**; click any ward to open its detailed map.

**Locally:** open `site/index.html` in a browser (double-click works; it needs internet only
for Leaflet and the map tiles), or serve the folder:

```bash
cd site && python3 -m http.server 8000   # then visit http://localhost:8000/
```

**How the live site is published:** a GitHub Actions workflow (`.github/workflows/pages.yml`)
deploys `site/` to GitHub Pages on every push to `main` (Settings → Pages → Source: GitHub
Actions). Fork it and it will publish to `https://<your-user>.github.io/<repo>/`.

## What's on the map

- All **11** of the ward's elementary-school districts as shaded town polygons, each
  district outlined and labelled with its school name.
- **Split towns** (one town spanning two schools) drawn as **two-colour diagonal stripes ⚠**;
  the popup gives the rule (JR 山陰線 / 西大路通 line, or a "confirm with the Board of Education"
  note for lot-number splits).
- **Search** by town name, kana reading, or school (kanji or rōmaji).
- Click a school in the legend to isolate it; toggle district outlines / school labels /
  town names; switch a clean (CARTO) basemap ↔ full OpenStreetMap.
- **日本語 / EN** language toggle (top-right of the map).

## How it works (pipeline)

Everything is driven by two config files — `data/wards.json` (per-ward: PDF, KML code,
spelling aliases) and `data/schools.json` (city-wide registry: rōmaji + colour palette) —
so every script takes a `--ward <slug>`.

```
data/wards.json + data/schools.json ─ config ─┐
                                              ▼
BOE PDF ──parse_pdf.py──▶ clean.json ──┐
census KML (元学区) ────────────────────┤
geocode caches ─────────────────────────┤
                                        ▼
                        build_polygons.py ──▶ map_data.json ──build_site.py──▶ site/<ward>.html
                                                                     build_overview.py──▶ site/index.html (city overview)
```

1. **`parse_pdf.py`** — extracts the BOE town table with PyMuPDF (font size filters out the
   small "same-name in another ward" notes; cell x/y geometry rebuilds the columns), merging
   the JR-line / street split sub-rows into each town.
2. **`geocode_schools.py`** (Nominatim) / **`geocode_towns.py`** (GSI 国土地理院) — school
   points / town centres, cached to `data/cache/`. Caches are committed, so you build offline
   without re-geocoding.
3. **`build_polygons.py`** — parses the per-元学区 census KML (one polygon per town), joins
   each to its **current** school from the PDF (the former district 元学区 disambiguates
   duplicate town names; a rare remaining tie goes to the nearest school), applies the
   registry's colours/rōmaji, detects split towns, and dissolves into current-school districts.
4. **`build_site.py`** — embeds the GeoJSON into one self-contained bilingual Leaflet page.
   **`build_overview.py`** — regenerates the city overview landing map (dissolves each ward).

## Build from scratch

```bash
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt

python scripts/build_ward.py nakagyo            # full pipeline (uses committed geocode caches)
# add --geocode to also (re)run geocoding (network); set USER_AGENT in the geocode scripts first
```

Or run the steps individually (each takes `--ward`):

```bash
python scripts/parse_pdf.py       --ward nakagyo
python scripts/build_polygons.py  --ward nakagyo
python scripts/build_site.py      --ward nakagyo
python scripts/build_overview.py
```

## Adding another ward

1. Download the ward's BOE PDF (from the [index page](https://www.city.kyoto.lg.jp/kyoiku/page/0000246308.html))
   and its census 元学区 KML (from the 京都市統計ポータル 国勢調査地図).
2. Place them at `data/source/<slug>/<pdf>` and `data/source/<slug>/kml/`.
3. Add a `<slug>` entry to `data/wards.json` (`code` = the KML filename prefix; `aliases` for
   any census-vs-PDF spelling differences you find).
4. `python scripts/parse_pdf.py --ward <slug>` then
   `python scripts/register_schools.py --ward <slug> --write` (adds any new schools; **review
   the auto rōmaji**), and `python scripts/geocode_schools.py --ward <slug>`.
5. `python scripts/build_ward.py <slug>` → `site/<slug>.html`, added to the landing page.

See [`docs/ROADMAP.md`](docs/ROADMAP.md) for the city-wide plan and open questions (colour
scaling, map performance, per-ward validation).

## Repository layout

```
data/
  wards.json                     per-ward config (PDF, KML code, spelling aliases)
  schools.json                   city-wide school registry (rōmaji + colour palette)
  source/<ward>/<pdf>            Kyoto BOE 通学区域 town list PDF
  source/<ward>/kml/<code>_*.kml e-Stat census 元学区 boundaries
  cache/*.json                   geocode caches (coordinates only; committed)
  wards/<ward>/clean.json        parsed town → school table
  wards/<ward>/map_data.json     built GeoJSON for the map
scripts/
  wardconfig.py                  config + path resolution shared by all scripts
  parse_pdf.py · geocode_*.py · build_polygons.py · build_site.py
  register_schools.py            add new schools to the registry (rōmaji via pykakasi)
  build_overview.py              city overview landing   ·   build_ward.py  end-to-end runner
site/
  index.html                     city overview map (click a ward)
  <ward>.html                    a ward's self-contained map
docs/ROADMAP.md                  plan to cover all of Kyoto City
```

## Data sources & licensing

- **School assignments:** 京都市教育委員会「通学区域 町名一覧（中京区・令和2年10月1日現在）」.
  Index: <https://www.city.kyoto.lg.jp/kyoiku/page/0000246308.html>. Current as of writing;
  reflects 御所東小 (opened 2018) and the absence of 朱雀第五小 (closed 1943).
- **Town boundaries:** e-Stat 令和2年国勢調査 町丁・字等別境界データ (総務省統計局), obtained
  via the 京都市統計ポータル 国勢調査地図, dissolved with Shapely. 政府標準利用規約 (CC BY 4.0 compatible).
- **Lot-number (番地) splits:** Kyoto City does not publish lot-level rules, so this build
  does not assert them — split-town popups show the JR/street rule from the PDF or a
  "confirm with the Board of Education 調査課 ☎075-334-9222" note. (`LOTRULES` in
  `build_polygons.py` is an optional local hook if you compile ranges yourself.)
- **Basemaps:** © OpenStreetMap contributors, © CARTO.
- **Code:** MIT (see `LICENSE`).

## Accuracy & caveats

- Boundaries are census **国勢統計区 / 元学区** town units shaded by the *current* school —
  accurate at the town level. A handful of towns are split by lot number / JR line / street;
  these are shown striped, with the rule in the popup. Confirm a specific lot with the BOE.
- The map is a community/best-effort visualisation built from open data, **not** an official
  Board of Education product.

## Why this approach

There is **no** open GIS boundary file for Kyoto City school zones: the national
国土数値情報 A27 小学校区 dataset contains no Kyoto-City data, and the city/prefecture open-data
portals publish none. So the authoritative inputs are the BOE PDF (town → school) joined to
e-Stat census town geometry — which is exactly what this project does.

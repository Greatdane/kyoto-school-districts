# -*- coding: utf-8 -*-
"""Register a ward's schools/districts into the registry for a level.

Finds districts in the ward's parsed clean.json (小学校区 for --level elem, 中学校区 for
--level jhs) not yet in the registry and proposes a rōmaji (via pykakasi if installed:
`pip install pykakasi`). Prints the suggestions; pass --write to append them. ALWAYS review
the rōmaji (proper nouns transliterate imperfectly). Colours are assigned automatically per
ward from the palette — you only maintain rōmaji here.

    python scripts/register_schools.py --ward <slug> [--level elem|jhs]           # dry run
    python scripts/register_schools.py --ward <slug> [--level elem|jhs] --write   # append
"""
import json, argparse, re
import wardconfig as wc

HEADERS = {"小学校区", "中学校区"}   # column headers that can bleed into a data row

def romaji_for(names):
    try:
        import pykakasi
    except ImportError:
        print("  (pykakasi not installed — leaving rōmaji blank; `pip install pykakasi`)")
        return {n: "" for n in names}
    kks = pykakasi.kakasi()
    out = {}
    for n in names:
        if n.startswith("朱雀第"):
            out[n] = "Suzaku " + n[3:]           # reviewer converts 一/二… to a number if wanted
        else:
            out[n] = "-".join(t["hepburn"].capitalize() for t in kks.convert(n) if t["hepburn"])
    return out

def main():
    ap = argparse.ArgumentParser(description="Register a ward's districts into the registry")
    ap.add_argument("--ward", default="nakagyo")
    ap.add_argument("--level", default="elem", choices=["elem", "jhs"])
    ap.add_argument("--write", action="store_true")
    args = ap.parse_args()
    field = "elem" if args.level == "elem" else "jhs"
    reg_path = wc.ROOT / "data" / wc.REG_FILE[args.level]
    # seed a new registry (with the shared palette) if this level's file doesn't exist yet
    if reg_path.exists():
        reg = json.loads(reg_path.read_text(encoding="utf-8"))
    else:
        base = wc.registry("elem")
        reg = {"_comment": f"City-wide {args.level} registry (kanji -> rōmaji). Colours are "
               "assigned per ward from `palette` by position.", "palette": base["palette"], "schools": {}}

    P = wc.paths(args.ward)
    clean = json.loads(P["clean"].read_text(encoding="utf-8"))
    names = []
    for r in clean:
        for s in [r[field]] + [e[field] for e in r["extra"]]:
            if s and s not in names: names.append(s)
    # skip artifacts: column headers, parenthesised out-of-city notes, >6-char merges
    new = [s for s in names if s not in reg["schools"] and s not in HEADERS
           and not re.search(r"[()（）]", s) and len(s) <= 6]
    if not new:
        print(f"all {args.level} districts already registered ✓"); return
    sugg = romaji_for(new)
    print(f"{len(new)} new {args.level} district(s):")
    for s in new:
        print(f'    "{s}": {{"romaji": "{sugg[s]}"}},')
    if args.write:
        for s in new:
            reg["schools"][s] = {"romaji": sugg[s]}
        reg_path.write_text(json.dumps(reg, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"→ appended to data/{wc.REG_FILE[args.level]}. REVIEW the rōmaji before committing.")

if __name__ == "__main__":
    main()

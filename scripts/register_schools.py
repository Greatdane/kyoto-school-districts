# -*- coding: utf-8 -*-
"""Register a ward's elementary schools into data/schools.json.

Finds schools in the ward's parsed clean.json that are not yet in the registry and proposes
a rōmaji (via pykakasi if installed: `pip install pykakasi`). Prints the suggestions; pass
--write to append them. ALWAYS review the rōmaji (proper nouns transliterate imperfectly)
before committing. Colours are assigned automatically per ward from the palette — you only
maintain rōmaji here.

    python scripts/register_schools.py --ward <slug>            # dry run (print)
    python scripts/register_schools.py --ward <slug> --write    # append to data/schools.json
"""
import json, argparse, re
import wardconfig as wc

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
    ap = argparse.ArgumentParser(description="Register a ward's schools into data/schools.json")
    ap.add_argument("--ward", default="nakagyo")
    ap.add_argument("--write", action="store_true")
    args = ap.parse_args()
    P = wc.paths(args.ward); reg = wc.registry()
    clean = json.loads(P["clean"].read_text(encoding="utf-8"))
    elems = []
    for r in clean:
        for s in [r["elem"]] + [e["elem"] for e in r["extra"]]:
            if s and s not in elems: elems.append(s)
    # skip artifacts: parenthesised out-of-city notes, and >6-char names (real short-names are ≤5)
    new = [s for s in elems if s not in reg["schools"] and not re.search(r"[()（）]", s) and len(s) <= 6]
    if not new:
        print("all", len(elems), "schools already registered ✓"); return
    sugg = romaji_for(new)
    print(f"{len(new)} new school(s):")
    for s in new:
        print(f'    "{s}": {{"romaji": "{sugg[s]}"}},')
    if args.write:
        for s in new:
            reg["schools"][s] = {"romaji": sugg[s]}
        (wc.ROOT / "data" / "schools.json").write_text(
            json.dumps(reg, ensure_ascii=False, indent=2), encoding="utf-8")
        print("→ appended to data/schools.json. REVIEW the rōmaji before committing.")

if __name__ == "__main__":
    main()

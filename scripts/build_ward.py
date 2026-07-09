# -*- coding: utf-8 -*-
"""Build one ward end to end: parse PDF -> (geocode) -> polygons -> site page -> landing.

    python scripts/build_ward.py nakagyo            # uses committed geocode caches
    python scripts/build_ward.py <slug> --geocode   # also (re)run geocoding (needs network)
"""
import subprocess, sys, argparse
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent

def run(script, ward=None, extra=()):
    cmd = [sys.executable, str(SCRIPTS / script)] + (["--ward", ward] if ward else []) + list(extra)
    print("»", " ".join(str(c) for c in cmd))
    subprocess.run(cmd, check=True)

def main():
    ap = argparse.ArgumentParser(description="Build one ward end to end")
    ap.add_argument("ward")
    ap.add_argument("--geocode", action="store_true", help="also (re)run geocoding (network access)")
    args = ap.parse_args()
    run("parse_pdf.py", args.ward)
    if args.geocode:
        run("geocode_schools.py", args.ward)
        run("geocode_towns.py", args.ward)
    run("build_polygons.py", args.ward)                        # elementary (小学校区)
    run("build_polygons.py", args.ward, ["--level", "jhs"])    # junior-high (中学校区)
    run("build_site.py", args.ward)
    run("build_overview.py")           # refresh the city overview landing map
    print("✓ done:", args.ward)

if __name__ == "__main__":
    main()

"""Copy the list of forest and scrub data years from the vegetation manifest into data/data.json.

Reads world/exports/vegetation/manifest.json (made by world/source/terrain/vegetation_layers.py) and writes
the top-level "vegetation_layers" list described in data/README.md. Then runs the format check.
Run: python3 data/scripts/add_vegetation_layers.py
"""
import json, os, subprocess, sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "../.."))
DATA = os.path.join(ROOT, "data/data.json")
MANIFEST = os.path.join(ROOT, "world/exports/vegetation/manifest.json")

manifest = json.load(open(MANIFEST))
data = json.load(open(DATA))
layers = []
for yr in manifest["years"]:
    for side, r in yr["sides"].items():
        if r.get("files") is None:  # the whole side is missing that year
            entry = {"year": yr["year"], "side": side,
                     "forest": {"status": "missing", "sources": []}, "scrub": {"status": "missing", "sources": []},
                     "note": r["reason"]}
        else:
            entry = {"year": yr["year"], "side": side, "note": r["source"]}
            for kind in ("forest", "scrub"):
                st = r[kind]["status"]
                entry[kind] = {"status": st, "sources": [] if st == "missing" else r["sources"]}
                if st == "missing":
                    entry["note"] += f". {kind.capitalize()} missing: " + r[kind]["reason"]
        layers.append({k: entry[k] for k in ("year", "side", "forest", "scrub", "note")})
data["vegetation_layers"] = layers
data["meta"]["updated"] = "2026-12-02"

tmp = DATA + ".tmp"
json.dump(data, open(tmp, "w"), indent=2, ensure_ascii=False)
check = subprocess.run([sys.executable, os.path.join(ROOT, "data/scripts/validate_data.py"), tmp])
if check.returncode != 0:
    os.remove(tmp)
    sys.exit("data.json not changed: format check failed")
os.replace(tmp, DATA)
print(f"wrote {len(layers)} vegetation layer entries to data/data.json")

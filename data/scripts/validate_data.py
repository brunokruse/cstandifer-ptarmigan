"""Check data/data.json against the format in data/README.md. Exits with an error listing every problem.

Checks: statuses are known, every value that is not missing names a source or is a placeholder, missing values
are null, years after today hold one value per future, the vegetation_layers list is well formed and the tree height
bands are in order.
Run: python3 data/scripts/validate_data.py [path to data.json]
"""
import json, os, sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "../.."))
path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "data/data.json")
STATUSES = {"reconstructed", "measured", "measured-interpolated", "projected", "scenario", "placeholder", "missing"}
NUMBER_FIELDS = ("treeline_m", "snowline_m", "habitat_share", "habitat_band_low_m", "habitat_band_high_m")
TRAIL_STATES = {"single", "widened", "braided", "restored"}
errors = []
d = json.load(open(path))


def check_value(where, v, allowed=None):
    if not isinstance(v, dict) or "status" not in v or "sources" not in v:
        errors.append(f"{where}: needs value, status and sources")
        return
    if v["status"] not in STATUSES:
        errors.append(f"{where}: unknown status {v['status']!r}")
    if v["status"] == "missing" and v.get("value") is not None:
        errors.append(f"{where}: missing but has a value")
    if v["status"] not in ("missing", "placeholder") and not v["sources"]:
        errors.append(f"{where}: {v['status']} with no source")
    if allowed and v.get("value") is not None and v["value"] not in allowed:
        errors.append(f"{where}: value {v['value']!r} not one of {sorted(allowed)}")


for key in ("meta", "years", "facts", "events"):
    if key not in d:
        errors.append(f"top level: '{key}' missing")
meta = d.get("meta", {})
for key in ("today_year", "first_year", "last_year", "futures"):
    if key not in meta:
        errors.append(f"meta: '{key}' missing")
futures = set(meta.get("futures", {}))
today = meta.get("today_year", 0)

for y in d.get("years", []):
    yr = y.get("year")
    if not isinstance(yr, int) or not meta.get("first_year", 0) <= yr <= meta.get("last_year", 9999):
        errors.append(f"year {yr}: outside the timeline")
        continue
    for f in NUMBER_FIELDS + ("trail_condition",):
        if f not in y:
            errors.append(f"{yr}: field {f} missing")
            continue
        allowed = TRAIL_STATES if f == "trail_condition" else None
        if yr > today:
            if set(y[f]) != futures:
                errors.append(f"{yr} {f}: needs one value per future {sorted(futures)}")
            for fut in futures & set(y[f]):
                check_value(f"{yr} {f} {fut}", y[f][fut], allowed)
        else:
            check_value(f"{yr} {f}", y[f], allowed)

for i, e in enumerate(d.get("events", [])):
    if e.get("status") not in STATUSES or e.get("path") not in {"both"} | futures or not e.get("sources"):
        errors.append(f"event {i} ({e.get('year')}): needs status, path and sources")

for i, v in enumerate(d.get("vegetation_layers", [])):
    where = f"vegetation_layers {i} ({v.get('year')} {v.get('side')})"
    if v.get("side") not in ("fr", "ch") or not isinstance(v.get("year"), int):
        errors.append(f"{where}: needs a year and side fr or ch")
    for kind in ("forest", "scrub"):
        if kind not in v:
            errors.append(f"{where}: {kind} missing")
            continue
        k = v[kind]
        if k.get("status") not in {"reconstructed", "measured", "missing"}:
            errors.append(f"{where} {kind}: status must be reconstructed, measured or missing")
        if k.get("status") != "missing" and not k.get("sources"):
            errors.append(f"{where} {kind}: no source")
        if k.get("status") == "missing" and k.get("sources"):
            errors.append(f"{where} {kind}: missing but lists sources")
pairs = [(v.get("year"), v.get("side")) for v in d.get("vegetation_layers", [])]
if len(pairs) != len(set(pairs)):
    errors.append("vegetation_layers: a year and side appears twice")

# Tree heights by ground band (read by web/src/tree-heights.js): bands in order, touching, the first open below and
# the last open above, with p25 <= median <= p75.
th = d.get("tree_heights_m")
if th is not None:
    if th.get("status") not in STATUSES or (th.get("status") not in ("missing", "placeholder") and not th.get("sources")):
        errors.append("tree_heights_m: needs a known status and sources")
    bands = th.get("bands") or []
    if len(bands) < 2:
        errors.append("tree_heights_m: needs at least two bands")
    for i, b in enumerate(bands):
        where = f"tree_heights_m band {i}"
        if not all(isinstance(b.get(k), (int, float)) for k in ("p25", "median", "p75")):
            errors.append(f"{where}: needs p25, median and p75")
        elif not b["p25"] <= b["median"] <= b["p75"]:
            errors.append(f"{where}: p25, median, p75 out of order")
        if (b.get("ground_from_m") is None) != (i == 0) or (b.get("ground_to_m") is None) != (i == len(bands) - 1):
            errors.append(f"{where}: only the first band may be open below and only the last open above")
        if i and b.get("ground_from_m") != bands[i - 1].get("ground_to_m"):
            errors.append(f"{where}: does not start where the band before ends")

text = open(path, encoding="utf-8").read()
if chr(0x2014) in text:  # the long dash character
    errors.append("em dash found: the writing rules do not allow them")

if errors:
    print("data.json format check FAILED:")
    print("\n".join("  - " + e for e in errors))
    sys.exit(1)
print(f"data.json format check passed ({path})")

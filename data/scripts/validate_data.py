"""Check data/data.json against the format in data/README.md. Exits with an error listing every problem.

Checks: statuses are known, every value that is not missing names a source or is a placeholder, missing values
are null, years after today hold one value per future, the vegetation_layers list is well formed, the tree height
bands are in order, the forest limit, climbing-trees and scrub blocks (timberline_projections, treeline_climb_scenario,
scrub_timeline, forest_timeline) name their status, sources and mask files, with every source ID present in
research/sources-log.md, and the fields the scene builds its words from are there.
Run: python3 data/scripts/validate_data.py [path to data.json]
"""
import json
import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "../.."))
VEG = os.path.join(ROOT, "world/exports/vegetation")
GRIDS = ("core_10m", "near_1m")
STATUSES = {"reconstructed", "measured", "measured-interpolated", "projected", "scenario", "placeholder", "missing"}
NUMBER_FIELDS = ("treeline_m", "snowline_m", "habitat_share", "habitat_band_low_m", "habitat_band_high_m")
TRAIL_STATES = {"single", "widened", "braided", "restored"}

errors = []


def read_text(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read()


SOURCES_LOG = read_text(os.path.join(ROOT, "research/sources-log.md"))


def is_number(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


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


def check_known_ids(where, ids):
    # Every source ID named must be in research/sources-log.md. An empty list is allowed here.
    if not isinstance(ids, list):
        errors.append(f"{where}: sources must be a list")
        return
    for source_id in ids:
        if f"| {source_id} |" not in SOURCES_LOG:
            errors.append(f"{where}: source {source_id} not in research/sources-log.md")


def check_sources(where, ids):
    # At least one source, each in research/sources-log.md.
    if not ids:
        errors.append(f"{where}: no source")
    check_known_ids(where, ids or [])


def check_masks(where, pattern):
    for grid in GRIDS:
        name = pattern.replace("<grid>", grid)
        if not os.path.exists(os.path.join(VEG, name)):
            errors.append(f"{where}: mask file {name} not found")


def check_words(where, block, sources_needed=True):
    # A {words, sources} block the scene shows as a sentence with its sources.
    if not isinstance(block, dict) or not block.get("words"):
        errors.append(f"{where}: needs words")
        return
    (check_sources if sources_needed else check_known_ids)(where, block.get("sources"))


def check_top(data):
    for key in ("meta", "years", "facts", "events"):
        if key not in data:
            errors.append(f"top level: '{key}' missing")
    meta = data.get("meta", {})
    for key in ("today_year", "first_year", "last_year", "futures"):
        if key not in meta:
            errors.append(f"meta: '{key}' missing")


def check_years(data, meta, futures):
    today = meta.get("today_year", 0)
    for entry in data.get("years", []):
        year = entry.get("year")
        if not isinstance(year, int) or not meta.get("first_year", 0) <= year <= meta.get("last_year", 9999):
            errors.append(f"year {year}: outside the timeline")
            continue
        for field in NUMBER_FIELDS + ("trail_condition",):
            if field not in entry:
                errors.append(f"{year}: field {field} missing")
                continue
            allowed = TRAIL_STATES if field == "trail_condition" else None
            if year > today:
                if set(entry[field]) != futures:
                    errors.append(f"{year} {field}: needs one value per future {sorted(futures)}")
                for future in futures & set(entry[field]):
                    check_value(f"{year} {field} {future}", entry[field][future], allowed)
            else:
                check_value(f"{year} {field}", entry[field], allowed)


def check_events(data, futures):
    for i, event in enumerate(data.get("events", [])):
        if event.get("status") not in STATUSES or event.get("path") not in {"both"} | futures or not event.get("sources"):
            errors.append(f"event {i} ({event.get('year')}): needs status, path and sources")


def check_vegetation_layers(data):
    layers = data.get("vegetation_layers", [])
    for i, layer in enumerate(layers):
        where = f"vegetation_layers {i} ({layer.get('year')} {layer.get('side')})"
        if layer.get("side") not in ("fr", "ch") or not isinstance(layer.get("year"), int):
            errors.append(f"{where}: needs a year and side fr or ch")
        for kind in ("forest", "scrub"):
            if kind not in layer:
                errors.append(f"{where}: {kind} missing")
                continue
            entry = layer[kind]
            if entry.get("status") not in {"reconstructed", "measured", "missing"}:
                errors.append(f"{where} {kind}: status must be reconstructed, measured or missing")
            if entry.get("status") != "missing" and not entry.get("sources"):
                errors.append(f"{where} {kind}: no source")
            if entry.get("status") == "missing" and entry.get("sources"):
                errors.append(f"{where} {kind}: missing but lists sources")
    pairs = [(layer.get("year"), layer.get("side")) for layer in layers]
    if len(pairs) != len(set(pairs)):
        errors.append("vegetation_layers: a year and side appears twice")


def check_tree_heights(heights):
    # Tree heights by ground band (read by web/src/tree-heights.js): bands in order, touching, the first open below
    # and the last open above, with p25 <= median <= p75.
    status = heights.get("status")
    if status not in STATUSES or (status not in ("missing", "placeholder") and not heights.get("sources")):
        errors.append("tree_heights_m: needs a known status and sources")
    bands = heights.get("bands") or []
    if len(bands) < 2:
        errors.append("tree_heights_m: needs at least two bands")
    for i, band in enumerate(bands):
        where = f"tree_heights_m band {i}"
        if not all(is_number(band.get(k)) for k in ("p25", "median", "p75")):
            errors.append(f"{where}: needs p25, median and p75")
        elif not band["p25"] <= band["median"] <= band["p75"]:
            errors.append(f"{where}: p25, median, p75 out of order")
        if (band.get("ground_from_m") is None) != (i == 0) or (band.get("ground_to_m") is None) != (i == len(bands) - 1):
            errors.append(f"{where}: only the first band may be open below and only the last open above")
        if i and band.get("ground_from_m") != bands[i - 1].get("ground_to_m"):
            errors.append(f"{where}: does not start where the band before ends")


def check_timberline(projections, futures):
    # Forest limit per future (read by web/src/timberline.js).
    if set(projections) != futures:
        errors.append(f"timberline_projections: needs one entry per future {sorted(futures)}")
    for future, entry in projections.items():
        where = f"timberline_projections {future}"
        if entry.get("status") != "projected" or not entry.get("pathway") or not entry.get("model"):
            errors.append(f"{where}: needs status projected, a pathway and a model")
        check_sources(where, entry.get("sources"))
        check_masks(where, f"timberline_{entry.get('mask')}_<grid>.png")


def check_climb(climb, meta, futures):
    # The climbing-trees scenario (read by web/src/tree-climb.js, timberline.js and hud.js).
    where = "treeline_climb_scenario"
    if climb.get("status") != "scenario":
        errors.append(f"{where}: status must be scenario (a possible future, not a forecast)")
    check_sources(where, climb.get("sources"))
    for end in ("low", "high"):
        check_sources(f"{where} range {end}", (climb.get("range_sources") or {}).get(end))
    rates = [climb.get(k) for k in ("rate_low_m_per_decade", "rate_m_per_decade", "rate_high_m_per_decade")]
    span = (climb.get("end_year") or 0) - (climb.get("start_year") or 0)
    if not all(is_number(r) and r > 0 for r in rates) or rates != sorted(rates):
        errors.append(f"{where}: rates must be positive with low <= main <= high")
    elif span <= 0 or not meta.get("first_year", 0) <= climb["start_year"] <= climb["end_year"] <= meta.get("last_year", 0):
        errors.append(f"{where}: start_year and end_year must sit inside the timeline, start first")
    else:
        for rate, key in zip(rates, ("rise_by_end_low_m", "rise_by_end_m", "rise_by_end_high_m")):
            if abs((climb.get(key) or 0) - rate * span / 10) > 0.1:
                errors.append(f"{where}: {key} is not rate x years")
    # The published paces faster than our range, named so our range never reads as the published one.
    faster = climb.get("faster_published")
    if not isinstance(faster, list) or not faster:
        errors.append(f"{where}: needs faster_published (published paces above our high end)")
    else:
        for i, pace in enumerate(faster):
            check_words(f"{where} faster_published {i}", pace)
            if not is_number(pace.get("m_per_decade")) or (is_number(rates[2]) and pace["m_per_decade"] <= rates[2]):
                errors.append(f"{where} faster_published {i}: m_per_decade must be above rate_high_m_per_decade")
    if not climb.get("faster_not_used_because"):
        errors.append(f"{where}: needs faster_not_used_because")
    caps = climb.get("caps") or {}
    if set(caps) != futures:
        errors.append(f"{where}: needs a cap per future {sorted(futures)}")
    for future, cap in caps.items():
        for side_key in ("ch", "fr"):
            cap_where = f"{where} cap {future} {side_key}"
            if side_key not in cap:
                errors.append(f"{cap_where}: missing")
                continue
            side_cap = cap[side_key]
            if side_cap.get("status") not in STATUSES:
                errors.append(f"{cap_where}: unknown status")
            if side_key == "fr" and side_cap.get("status") == "projected":
                errors.append(f"{cap_where}: our own derivation can never be labelled projected")
            check_sources(cap_where, side_cap.get("sources"))
            check_masks(cap_where, f"timberline_{side_cap.get('mask')}_<grid>.png")
            # The engine reads these as named fields, never from the file name.
            if not all(side_cap.get(k) for k in ("period", "first_year", "pathway", "model")):
                errors.append(f"{cap_where}: needs period, first_year, pathway and model")
    check_words(f"{where} french_side_caveat", climb.get("french_side_caveat"))
    check_sources(f"{where} rate_sources", climb.get("rate_sources"))
    if not climb.get("rate_study") or set(climb.get("range_studies") or {}) != {"low", "high"}:
        errors.append(f"{where}: needs rate_study and range_studies (low, high), the words shown on screen")
    start_from = climb.get("start_from")
    if not isinstance(start_from, dict) or set(start_from) != {"ch", "fr"}:
        errors.append(f"{where}: start_from needs one entry per side (ch, fr)")


def check_scrub(scrub, meta):
    # Scrub before the first map and after the last one (read by web/src/vegetation-layers.js and hud.js; written by
    # data/scripts/scrub_timeline.py). Never a measured or projected status: these are our assumptions.
    where = "scrub_timeline"
    rates = scrub.get("rates_ha_per_year") or {}
    check_sources(f"{where} rates", rates.get("sources"))
    for box in ("core", "near"):
        box_rates = rates.get(box) or {}
        if not all(is_number(box_rates.get(k)) and box_rates[k] > 0 for k in ("low", "mean", "high")) \
                or not box_rates["low"] <= box_rates["mean"] <= box_rates["high"]:
            errors.append(f"{where} rates {box}: needs positive low <= mean <= high")
    for side_key in ("ch", "fr"):
        side = (scrub.get("sides") or {}).get(side_key)
        if not side:
            errors.append(f"{where}: side {side_key} missing")
            continue
        for segment_key in ("before", "after"):
            segment = side.get(segment_key) or {}
            segment_where = f"{where} {side_key} {segment_key}"
            if segment.get("status") not in ("placeholder", "scenario"):
                errors.append(f"{segment_where}: status must be placeholder or scenario (an assumption, never a record)")
            if segment_key == "after":
                if segment.get("status_until_today") not in ("placeholder", "scenario", None):
                    errors.append(f"{segment_where}: status_until_today must be placeholder or scenario")
                if not segment.get("pace_words"):
                    errors.append(f"{segment_where}: needs pace_words (shown to the visitor)")
            if not segment.get("rule") or not segment.get("derived_from"):
                errors.append(f"{segment_where}: needs the rule and what it is derived from (shown to the visitor)")
            check_sources(segment_where, segment.get("sources"))
            check_masks(segment_where, f"{segment.get('mask')}_<grid>.png")
            year_key = "first_map_year" if segment_key == "before" else "last_map_year"
            if not isinstance(segment.get(year_key), int):
                errors.append(f"{segment_where}: needs {year_key}")
        before = side.get("before") or {}
        grow_from = before.get("grow_from_year")
        if not isinstance(grow_from, int) or not meta.get("first_year", 0) <= grow_from <= (before.get("first_map_year") or 0):
            errors.append(f"{where} {side_key} before: grow_from_year must sit between the first year and the first map")
    swiss_before = ((scrub.get("sides") or {}).get("ch") or {}).get("before") or {}
    check_words(f"{where} ch before grow_from_basis", swiss_before.get("grow_from_basis"))
    if not (swiss_before.get("grow_from_basis") or {}).get("short"):
        errors.append(f"{where} ch before grow_from_basis: needs short (the HUD words)")
    check_words(f"{where} ch before floor_basis", swiss_before.get("floor_basis"))
    check_words(f"{where} fr after caveat", (((scrub.get("sides") or {}).get("fr") or {}).get("after") or {}).get("caveat"))
    check_words(f"{where} same_pace_basis", scrub.get("same_pace_basis"))
    caps = scrub.get("caps") or {}
    for key in ("alder_dense_max_m", "any_scrub_max_m", "front_max_m_per_decade"):
        cap = caps.get(key) or {}
        if not is_number(cap.get("value")):
            errors.append(f"{where} caps {key}: needs a value")
        check_sources(f"{where} caps {key}", cap.get("sources"))
    check_sources(f"{where} caps never_on", caps.get("never_on_sources"))
    if (caps.get("alder_dense_max_m") or {}).get("value", 0) > (caps.get("any_scrub_max_m") or {}).get("value", 0):
        errors.append(f"{where} caps: dense alder limit above the any-scrub limit")
    if (scrub.get("placement") or {}).get("status") != "placeholder":
        errors.append(f"{where} placement: the cell ranking is a guess, status placeholder")


def check_forest_timeline(timeline, meta):
    # Forest maps derived by us for years no map covers (read by web/src/vegetation-layers.js as an extra driving
    # map, and by hud.js and index.html for the words; written by data/scripts/swiss_forest_before_1982.py).
    # Never a record: status placeholder or scenario.
    for side_key, side in (timeline.get("sides") or {}).items():
        derived_map = (side or {}).get("derived_map")
        where = f"forest_timeline {side_key} derived_map"
        if side_key not in ("fr", "ch") or not derived_map:
            errors.append(f"forest_timeline: side {side_key!r} needs a derived_map")
            continue
        if derived_map.get("status") not in ("placeholder", "scenario"):
            errors.append(f"{where}: status must be placeholder or scenario (derived by us, never a record)")
        year = derived_map.get("year")
        if not isinstance(year, int) or not meta.get("first_year", 0) <= year <= meta.get("last_year", 0):
            errors.append(f"{where}: needs a year inside the timeline")
        for key in ("words", "rule", "derived_from", "linear_scaling", "lost_forest", "siegfried_years", "credit"):
            if not derived_map.get(key):
                errors.append(f"{where}: needs {key} (shown to the visitor or in the About drawer)")
        for key in ("swiss_map_year", "band_m"):
            if not is_number(derived_map.get(key)):
                errors.append(f"{where}: needs {key}, a number")
        french_years = derived_map.get("french_years")
        if not isinstance(french_years, list) or len(french_years) != 2 or not all(isinstance(y, int) for y in french_years):
            errors.append(f"{where}: french_years needs the two French map years")
        scaling = derived_map.get("scaling_years") or {}
        if not all(is_number(scaling.get(k)) for k in ("swiss", "french")):
            errors.append(f"{where}: scaling_years needs swiss and french")
        # The numbers the About drawer reads: a renamed key would show "undefined ha" on screen.
        for key in ("area_ha", "p95_m"):
            values = derived_map.get(key) or {}
            for map_key in ("derived_1863", "arealstatistik_1982"):
                if not is_number(values.get(map_key)):
                    errors.append(f"{where}: {key}.{map_key} needs a number")
        caveats = derived_map.get("caveats")
        if not isinstance(caveats, list) or not caveats:
            errors.append(f"{where}: needs caveats (shown in the About drawer)")
        else:
            for i, caveat in enumerate(caveats):
                check_words(f"{where} caveat {i}", caveat, sources_needed=False)
        check_words(f"{where} lost_forest_caveat", derived_map.get("lost_forest_caveat"), sources_needed=False)
        check_sources(where, derived_map.get("sources"))
        check_masks(where, f"{derived_map.get('mask')}_<grid>.png")
        check_masks(f"{where} coverage", f"{derived_map.get('coverage')}_<grid>.png")


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "data/data.json")
    text = read_text(path)
    data = json.loads(text)
    meta = data.get("meta", {})
    futures = set(meta.get("futures", {}))

    check_top(data)
    check_years(data, meta, futures)
    check_events(data, futures)
    check_vegetation_layers(data)
    if data.get("tree_heights_m") is not None:
        check_tree_heights(data["tree_heights_m"])
    if data.get("timberline_projections") is not None:
        check_timberline(data["timberline_projections"], futures)
    if data.get("treeline_climb_scenario") is not None:
        check_climb(data["treeline_climb_scenario"], meta, futures)
    if data.get("scrub_timeline") is not None:
        check_scrub(data["scrub_timeline"], meta)
    if data.get("forest_timeline") is not None:
        check_forest_timeline(data["forest_timeline"], meta)
    if chr(0x2014) in text:  # the long dash character
        errors.append("em dash found: the writing rules do not allow them")

    if errors:
        print("data.json format check FAILED:")
        print("\n".join("  - " + e for e in errors))
        sys.exit(1)
    print(f"data.json format check passed ({path})")


main()

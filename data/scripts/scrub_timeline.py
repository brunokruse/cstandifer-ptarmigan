"""Scrub every year from 1850 to 2100, on both sides: before each side's first scrub map and after its last one.

Caitlin (2026-12-07): the land changes every year. Real dated maps where they exist; elsewhere labelled assumptions
derived from our data; gradual change between data years. The rules come from the forest ecologist's review,
research/reviews/forest-2026-12-07-scrub-change.md (section 5). Everything here is our assumption on measured maps:
no published scrub map or rate exists for Balme before 1982 or after 2016.

The rules, per box (core box 8 x 8 km, near box 2.5 km around the pass):
  Swiss curve A(y), from the Swiss BFS Arealstatistik scrub maps 1982, 1995, 2007, 2016 (S274, S275):
    r      = the 1982 to 2016 mean rate, (A2016 - A1982) / 34 (core about 2.08 ha a year, near about 1.05)
    1850 to 1960   flat at the floor A(1960) = A1982 - r x 22 (cows still on the alps: S44, S85, S307)
    1960 to 1982   linear from the floor to the 1982 map (cows leave; 1960 is our assumption)
    1982 to 2016   the maps
    after 2016     A2016 + r x (y - 2016)
  Swiss side:  the curve itself.                                  Status: placeholder; scenario after today.
  French side: the 2023 French map scaled by the Swiss curve, FR(y) = FR2023 x A(y) / A(2023), where
               A(2023) = A2016 + 7r ("derived from the Swiss series"). After 2023 it grows by r / A(2023) of the
               French 2023 area each year.                         Status: placeholder; scenario after today.

Which cells (deterministic, documented):
  Before the first map (shrinking backwards): the cells of the first map, ranked by a keep score, the sum of three
    percentile ranks: low ground, many scrub cells close by (not isolated), and gully or moist north slope. The
    lowest score goes first backwards, so it appears last going forward (review: remove the highest, most isolated
    patches on open grass first; keep alder in gullies).
  After the last map (growing): open cells of the same side, ranked by distance from the last map's scrub (spreading
    across open ground only), minus a bonus for gullies and moist north slopes (review: next to existing scrub first,
    then gullies and moist slopes, then other grass). Caps (review): never on rock, scree, ice, water, buildings,
    today's tracks and lift pads, or inside the last mapped forest; nothing above 2,500 m; the upper front climbs no
    faster than 33 m per decade above the scrub it spreads from. Dense green alder only to 2,300 m: the engine draws
    no green alder in new scrub above that height (web/src/vegetation.js).
  Gully or moist: topographic position (height minus the mean height within 30 m; lower = gully) and how much the
  slope faces north, each as a percentile rank, averaged. No stream or avalanche map is used: none is in hand.

Grids: near_1m covers the near box; core_10m covers the rest of the core box (cells inside the near box are left
255 there, because the engine reads the near grid wherever it covers a point). So a core-box area is the near grid
plus the core grid outside the near box, and each grid gets its own share of the curve: near = the near curve,
outside = the core curve minus the near curve.

Output rasters, world/exports/vegetation/scrub_<side>_<before|after>_<grid>.png, 8-bit greyscale on the manifest's
grids: the year a cell's scrub is full grown, as year - 1850 (0 = there from 1850 on), 255 = none.
  before: only cells of the side's first scrub map. after: only cells not in the side's last scrub map.

Reads: world/exports/vegetation/manifest.json (grids, masks, scrub stats), world/exports/terrain_heights/ (ground
heights, changes masks), world/source/dem-raw/landcover/ (swissTLM3D 2026-02 and OCS GE 2023 land cover, for rock,
scree, ice, water and built ground), data/data.json (meta).
Writes: the rasters above, the manifest block scrub_timeline, the data.json block scrub_timeline (checked with
validate_data.py before it is saved), and research/findings/2026-12-07-scrub-timeline-stats.json (area every year).
Needs: Python 3 with numpy and Pillow; GDAL's ogr2ogr and gdal_rasterize on the path.
Run: python3 data/scripts/scrub_timeline.py <scratch dir>   (after vegetation_layers.py; any time after that; the full
order is in data/methods.md, "Run order")
"""
import datetime
import json
import os
import subprocess
import sys

import numpy as np
from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "../.."))
VEG_DIR = os.path.join(ROOT, "world/exports/vegetation")
HEIGHTS_DIR = os.path.join(ROOT, "world/exports/terrain_heights")
LANDCOVER = os.path.join(ROOT, "world/source/dem-raw/landcover")
DATA_PATH = os.path.join(ROOT, "data/data.json")
STATS_PATH = os.path.join(ROOT, "research/findings/2026-12-07-scrub-timeline-stats.json")

FIRST_YEAR, LAST_YEAR = 1850, 2100
NONE = 255  # raster value: no scrub from this rule
# The scrub maps the scene draws per side (web/src/config.js, vegetation.drivingYears.scrub; decisions 2026-12-02).
MAP_YEARS = {"ch": [1982, 1995, 2007, 2016], "fr": [2023]}
SWISS_SERIES = MAP_YEARS["ch"]

# From the review (section 5), our assumptions or general values, each named in data.json with its basis.
GRAZING_END_YEAR = 1960        # Swiss growth starts: middle of the 1950s to 1960s cow departures (S85, S44)
ALDER_DENSE_MAX_M = 2300       # S263
ANY_SCRUB_MAX_M = 2500         # S263, S305
FRONT_M_PER_DECADE = 33        # S297; Balme 29 to 36 m per decade (ours)
# Placement guesses (ours): how the ranking is built. Not data.
GULLY_RADIUS_M = 30            # topographic position: height minus the mean height within this distance
DENSITY_RADIUS_M = 50          # "isolated": few first-map scrub cells within this distance
GULLY_BONUS_M = 20             # a gully cell this much farther from scrub ranks level with an open-grass cell
REACH_M = 300                  # new scrub only within this distance of the last map's scrub (across open ground)
NORTH_MIN_SLOPE_DEG = 5        # under this slope a cell faces nowhere in particular (northness 0)

# Land cover that never takes scrub (review: rock, scree, ice, water, buildings).
CH_BARRED = ("Fels", "Fels locker", "Felsbloecke", "Lockergestein", "Lockergestein locker", "Gletscher",
             "Schneefeld Toteis", "Stehende Gewaesser", "Fliessgewaesser")
FR_BARRED_SQL = "code_cs LIKE 'CS1.%'"  # OCS GE: built (CS1.1), bare ground (CS1.2.1), water (CS1.2.2), ice (CS1.2.3)
CH_SHP = os.path.join(LANDCOVER, "ch/swissTLM3D_TLM_BODENBEDECKUNG_WEST.shp")
FR_GPKG = os.path.join(LANDCOVER, "fr/OCS-GE_2-0__GPKG_LAMB93_D074_2023-01-01/OCS-GE/1_DONNEES_LIVRAISON_2025-09-00023/"
                                  "OCSGE_2-0_GPKG_LAMB93_D74-2023/OCCUPATION_SOL.gpkg")


def load_json(path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def read_mask(name):
    with Image.open(os.path.join(VEG_DIR, name)) as image:
        return np.array(image) > 127


def read_bytes(path):
    with Image.open(path) as image:
        return np.array(image)


def read_heights(grid_name):
    info = load_json(os.path.join(HEIGHTS_DIR, "info.json"))
    g = next(g for g in info["grids"] if g["name"] == grid_name)
    raw = np.fromfile(os.path.join(HEIGHTS_DIR, g["file"]), np.uint16).reshape(g["cells"], g["cells"])
    return g["min_m"] + raw.astype(np.float64) / 65535 * (g["max_m"] - g["min_m"])


def box_mean(values, radius):
    # Mean within a square of +-radius cells, edges clamped, by a summed-area table.
    n = values.shape[0]
    padded = np.pad(values, radius + 1, mode="edge")
    table = padded.cumsum(0).cumsum(1)
    k = 2 * radius + 1
    total = table[k:k + n, k:k + n] - table[0:n, k:k + n] - table[k:k + n, 0:n] + table[0:n, 0:n]
    return total / (k * k)


def percentile_rank(values, within):
    # 0 to 1 rank of each value among the cells in `within` (others 0).
    out = np.zeros(values.shape)
    order = np.argsort(values[within], kind="stable")
    ranks = np.empty(len(order))
    ranks[order] = np.arange(len(order)) / max(1, len(order) - 1)
    out[within] = ranks
    return out


def cell_hash(shape, seed):
    # Repeatable 0 to 1 numbers per cell, to break ties the same way every run.
    rows, cols = np.indices(shape, dtype=np.uint64)
    h = (rows * np.uint64(374761393)) ^ (cols * np.uint64(668265263)) ^ np.uint64(seed * 2147483647)
    h = (h ^ (h >> np.uint64(13))) * np.uint64(1274126177)
    h ^= h >> np.uint64(16)
    return (h & np.uint64(0xFFFFFFFF)).astype(np.float64) / 4294967296


def shifted(values, dr, dc, fill):
    out = np.full_like(values, fill)
    n = values.shape[0]
    out[max(0, dr):n + min(0, dr), max(0, dc):n + min(0, dc)] = values[max(0, -dr):n + min(0, -dr),
                                                                       max(0, -dc):n + min(0, -dc)]
    return out


def spread(seed, heights, region, cell_m, reach_m, enough):
    """Distance in metres from `seed`, spreading through `region` only, and the height of the seed it came from
    (the highest one when several meet). Alternating 4- and 8-neighbour steps give round-ish rings. Stops at reach_m,
    or once `enough` region cells are reached."""
    dist = np.full(seed.shape, np.inf)
    ref = np.full(seed.shape, -np.inf)
    dist[seed] = 0
    ref[seed] = heights[seed]
    reached = seed.copy()
    four = [(1, 0), (-1, 0), (0, 1), (0, -1)]
    eight = four + [(1, 1), (1, -1), (-1, 1), (-1, -1)]
    steps = int(reach_m / cell_m)
    for step in range(1, steps + 1):
        from_ref = np.where(reached, ref, -np.inf)
        best = np.full(seed.shape, -np.inf)
        for dr, dc in (eight if step % 2 else four):
            best = np.maximum(best, shifted(from_ref, dr, dc, -np.inf))
        new = ~reached & region & np.isfinite(best)
        if not new.any():
            break
        ref[new] = best[new]
        dist[new] = step * cell_m
        reached |= new
        if (reached & region & ~seed).sum() >= enough:
            break
    return dist, ref


def gully_or_moist(heights, cell_m, within):
    # 0 to 1, higher = more of a gully or a more north-facing slope (percentile ranks within `within`, averaged).
    position = heights - box_mean(heights, max(1, round(GULLY_RADIUS_M / cell_m)))
    smooth = box_mean(heights, max(1, round(GULLY_RADIUS_M / cell_m / 2)))
    d_south, d_east = np.gradient(smooth, cell_m)  # rows run north to south
    steep = np.hypot(d_south, d_east)
    # Faces north where the ground rises toward the south.
    north = np.where(np.degrees(np.arctan(steep)) >= NORTH_MIN_SLOPE_DEG, d_south / np.maximum(steep, 1e-9), 0)
    return 0.5 * percentile_rank(-position, within) + 0.5 * percentile_rank(north, within)


def rasterize_barred(grid, scratch, grid_name):
    """Cells whose land cover never takes scrub: swissTLM3D rock, scree, ice, water; OCS GE built, bare, water, ice."""
    n, cell = grid["cells"], grid["cell_m"]
    x0, y1 = grid["top_left_utm32n"]
    box = [str(x0), str(y1 - n * cell), str(x0 + n * cell), str(y1)]
    out = np.zeros((n, n), bool)
    jobs = [("ch", CH_SHP, "OBJEKTART IN (" + ", ".join(f"'{c}'" for c in CH_BARRED) + ")"),
            ("fr", FR_GPKG, FR_BARRED_SQL)]
    for name, src, where in jobs:
        cut = os.path.join(scratch, f"barred_{name}.gpkg")
        if not os.path.exists(cut):
            subprocess.run(["ogr2ogr", "-q", "-f", "GPKG", cut, src, "-spat", *box, "-spat_srs", "EPSG:32632",
                            "-t_srs", "EPSG:32632", "-where", where, "-nln", "barred", "-dim", "XY"], check=True)
        tif = os.path.join(scratch, f"barred_{name}_{grid_name}.tif")
        subprocess.run(["gdal_rasterize", "-q", "-burn", "1", "-te", *box, "-tr", str(cell), str(cell), "-ot", "Byte",
                        "-init", "0", "-l", "barred", cut, tif], check=True)
        subprocess.run(["gdal_translate", "-q", "-of", "ENVI", tif, tif + ".bin"], check=True)
        out |= np.fromfile(tif + ".bin", np.uint8).reshape(n, n) > 0
    return out


# --- The Swiss curve and the area targets -----------------------------------------------------------------------

manifest = load_json(os.path.join(VEG_DIR, "manifest.json"))
data = load_json(DATA_PATH)
today = data["meta"]["today_year"]


def map_stats(year, side):
    entry = next(y for y in manifest["years"] if y["year"] == year)["sides"][side]
    s = entry["stats"]["scrub"]
    return {"core": s["area_ha_core_box"], "near": s["area_ha_near_box"]}


swiss_maps = {y: map_stats(y, "ch") for y in SWISS_SERIES}
first_ch, last_ch = SWISS_SERIES[0], SWISS_SERIES[-1]


def rate(box, a, b):
    return (swiss_maps[b][box] - swiss_maps[a][box]) / (b - a)


RATES = {box: {"mean": rate(box, first_ch, last_ch), "low": rate(box, SWISS_SERIES[0], SWISS_SERIES[1]),
               "high": rate(box, SWISS_SERIES[-2], SWISS_SERIES[-1])} for box in ("core", "near")}
FLOOR = {box: swiss_maps[first_ch][box] - RATES[box]["mean"] * (first_ch - GRAZING_END_YEAR) for box in RATES}
FR_MAP_YEAR = MAP_YEARS["fr"][0]
FR_2023 = map_stats(FR_MAP_YEAR, "fr")


def swiss_curve(box, year):
    # Swiss scrub area (ha) in a box in any year: flat floor, linear to the first map, the maps (linear between),
    # then the mean rate after the last map.
    if year <= GRAZING_END_YEAR:
        return FLOOR[box]
    if year <= first_ch:
        return FLOOR[box] + RATES[box]["mean"] * (year - GRAZING_END_YEAR)
    for a, b in zip(SWISS_SERIES, SWISS_SERIES[1:]):
        if year <= b:
            return swiss_maps[a][box] + (swiss_maps[b][box] - swiss_maps[a][box]) * (year - a) / (b - a)
    return swiss_maps[last_ch][box] + RATES[box]["mean"] * (year - last_ch)


def french_curve(box, year):
    return FR_2023[box] * swiss_curve(box, year) / swiss_curve(box, FR_MAP_YEAR)


CURVE = {"ch": swiss_curve, "fr": french_curve}


def zone_target(side, zone, year):
    # Area target (ha) for one grid's share of the box: near = near curve; outside = core curve minus near curve.
    curve = CURVE[side]
    return curve("near", year) if zone == "near" else curve("core", year) - curve("near", year)


# --- Per side and grid --------------------------------------------------------------------------------------------

if len(sys.argv) < 2:
    sys.exit("usage: scrub_timeline.py <scratch dir>")
scratch = os.path.abspath(sys.argv[1])
os.makedirs(scratch, exist_ok=True)

# Each grid and the share of the box it holds: near_1m the near box, core_10m the rest ("outside"). The heights file
# has the same name as the grid.
GRIDS = {"near_1m": "near", "core_10m": "outside"}
grids = manifest["grids"]
results = {}      # (side, grid_name) -> {"before": array, "after": array, ...}
shortfall = {}

for grid_name, zone in GRIDS.items():
    grid = grids[grid_name]
    n, cell_m = grid["cells"], grid["cell_m"]
    cell_ha = cell_m * cell_m / 1e4
    heights = read_heights(grid_name)
    in_zone = np.ones((n, n), bool)
    if zone == "outside":
        near = grids["near_1m"]
        c0 = (near["x_min_m_from_pass"] - grid["x_min_m_from_pass"]) // cell_m
        r0 = (grid["y_max_m_from_pass"] - near["y_max_m_from_pass"]) // cell_m
        k = near["cells"] * near["cell_m"] // cell_m
        in_zone[r0:r0 + k, c0:c0 + k] = False
    changes = read_bytes(os.path.join(HEIGHTS_DIR, f"changes_{grid_name}.png"))
    barred = rasterize_barred(grid, scratch, grid_name) | (changes == 1) | (changes == 2)
    tie = cell_hash((n, n), 7)

    for side, years in MAP_YEARS.items():
        side_mask = read_mask(f"side_{side}_{grid_name}.png") & in_zone
        first, last = years[0], years[-1]

        def scrub_in(year):
            return (read_mask(f"{year}_{side}_scrub_{grid_name}.png") & read_mask(f"{year}_{side}_coverage_{grid_name}.png")
                    & side_mask)

        first_map, last_map = scrub_in(first), scrub_in(last)
        last_forest = (read_mask(f"{last}_{side}_forest_{grid_name}.png") & read_mask(f"{last}_{side}_coverage_{grid_name}.png"))
        moist = gully_or_moist(heights, cell_m, side_mask)

        # Before the first map: rank the first map's cells by the keep score; the lowest go first backwards.
        density = box_mean(first_map.astype(float), max(1, round(DENSITY_RADIUS_M / cell_m)))
        keep = (percentile_rank(-heights, first_map) + percentile_rank(density, first_map)
                + percentile_rank(moist, first_map) + tie * 1e-6)
        order = np.flatnonzero(first_map.ravel())[np.argsort(-keep.ravel()[first_map.ravel()], kind="stable")]
        count_first = len(order)
        base = zone_target(side, zone, first)
        full_year = np.empty(count_first)
        # Cells present each year (rounded), and from those, the year each ranked cell is full grown.
        present = {y: round(count_first * zone_target(side, zone, y) / base) for y in range(GRAZING_END_YEAR, first + 1)}
        present[first] = count_first
        floor_count = present[GRAZING_END_YEAR]
        full_year[:floor_count] = FIRST_YEAR
        for y in range(GRAZING_END_YEAR + 1, first + 1):
            full_year[present[y - 1]:present[y]] = y
        before = np.full((n, n), NONE, np.uint8)
        before.ravel()[order] = (full_year - FIRST_YEAR).astype(np.uint8)

        # After the last map: open cells, ranked by distance from the last map's scrub minus the gully bonus, each
        # no earlier than the upper front allows.
        open_ground = side_mask & ~barred & ~last_forest & ~last_map & (heights <= ANY_SCRUB_MAX_M)
        per_year_ha = zone_target(side, zone, last + 1) - zone_target(side, zone, last)
        per_year_cells = per_year_ha / cell_ha
        needed = int(per_year_cells * (LAST_YEAR - last)) + 1
        dist, ref = spread(last_map, heights, open_ground | last_map, cell_m, REACH_M, enough=needed * 3)
        candidate = open_ground & np.isfinite(dist)
        earliest = last + 1 + np.ceil(np.maximum(0, heights - ref) / (FRONT_M_PER_DECADE / 10))
        priority = dist - GULLY_BONUS_M * moist + tie * 1e-3
        cand = np.flatnonzero(candidate.ravel())
        cand = cand[np.argsort(priority.ravel()[cand], kind="stable")]
        cand_earliest = earliest.ravel()[cand]
        taken = np.zeros(len(cand), bool)
        after = np.full((n, n), NONE, np.uint8)
        done = 0
        short = None
        for y in range(last + 1, LAST_YEAR + 1):
            want = round(per_year_cells * (y - last)) - done
            if want <= 0:
                continue
            pick = np.flatnonzero(~taken & (cand_earliest <= y))[:want]
            taken[pick] = True
            after.ravel()[cand[pick]] = y - FIRST_YEAR
            done += len(pick)
            if len(pick) < want and short is None:
                short = y
        shortfall[(side, grid_name)] = short
        results[(side, grid_name)] = {"before": before, "after": after, "first_map": first_map, "last_map": last_map,
                                      "cell_ha": cell_ha, "years": years, "grid": grid_name, "side_mask": side_mask}
        Image.fromarray(before).save(os.path.join(VEG_DIR, f"scrub_{side}_before_{grid_name}.png"), optimize=True)
        Image.fromarray(after).save(os.path.join(VEG_DIR, f"scrub_{side}_after_{grid_name}.png"), optimize=True)
        print(f"{side} {grid_name}: first map {count_first * cell_ha:.1f} ha, floor {floor_count * cell_ha:.1f} ha, "
              f"new by {LAST_YEAR} {done * cell_ha:.1f} ha (wanted {per_year_ha * (LAST_YEAR - last):.1f})"
              + (f", ran out of ground from {short}" if short else ""))


# --- Area in every year, as the scene shows it (full-grown cells) ---------------------------------------------------

map_area_cache = {}


def map_area(side, grid_name, year):
    key = (side, grid_name, year)
    if key not in map_area_cache:
        r = results[(side, grid_name)]
        m = (read_mask(f"{year}_{side}_scrub_{grid_name}.png") & read_mask(f"{year}_{side}_coverage_{grid_name}.png")
             & r["side_mask"])
        map_area_cache[key] = float(m.sum() * r["cell_ha"])
    return map_area_cache[key]


def shown_ha(side, grid_name, year):
    r = results[(side, grid_name)]
    years = r["years"]
    if year < years[0]:
        return float(((r["before"] != NONE) & (r["before"] <= year - FIRST_YEAR)).sum() * r["cell_ha"])
    if year > years[-1]:
        grown = ((r["after"] != NONE) & (r["after"] <= year - FIRST_YEAR)).sum()
        return float((r["last_map"].sum() + grown) * r["cell_ha"])
    # Map years: the map. Between two maps: linear in area (the scene grows each differing plant steadily).
    for a, b in zip(years, years[1:]):
        if a < year < b:
            return map_area(side, grid_name, a) + (map_area(side, grid_name, b) - map_area(side, grid_name, a)) * (year - a) / (b - a)
    return map_area(side, grid_name, year)


area_by_year = {}
for side in MAP_YEARS:
    area_by_year[side] = {}
    for year in range(FIRST_YEAR, LAST_YEAR + 1):
        near_ha = shown_ha(side, "near_1m", year)
        core_ha = near_ha + shown_ha(side, "core_10m", year)
        area_by_year[side][year] = {"core": round(core_ha, 1), "near": round(near_ha, 1)}

REPORT_YEARS = [1850, 1900, 1950, 1960, 1982, 2000, 2016, 2023, 2026, 2050, 2100]
with open(STATS_PATH, "w", encoding="utf-8") as fh:
    json.dump({"what": "Scrub area shown each year (full-grown cells), ha, core box (8 x 8 km) and near box "
                       "(2.5 km around the pass). Core = near grid + core grid outside the near box.",
               "made_by": "data/scripts/scrub_timeline.py",
               "rates_ha_per_year": RATES, "floor_ha": FLOOR,
               "ran_out_of_ground_from": {f"{s} {g}": y for (s, g), y in shortfall.items()},
               "area_ha": {s: {str(y): v for y, v in a.items()} for s, a in area_by_year.items()}},
              fh, indent=1)


# --- Manifest block ------------------------------------------------------------------------------------------------

manifest["scrub_timeline"] = {
    "what": "Scrub before each side's first scrub map and after its last one: the year each cell's scrub is full "
            "grown. Our assumption from the Swiss BFS Arealstatistik series (S274, S275) and the grazing history "
            "(S44, S85, S307); rules from research/reviews/forest-2026-12-07-scrub-change.md. Not mapped.",
    "made_by": "data/scripts/scrub_timeline.py",
    "files": "scrub_<side>_<before|after>_<grid>.png: 8-bit, value = year - 1850 when the cell's scrub is full "
             "grown (0 = there from 1850), 255 = none. before: cells of the side's first scrub map only. after: "
             "cells not in the side's last scrub map only. core_10m is 255 inside the near box: read near_1m there.",
    "map_years": MAP_YEARS,
    "status": "placeholder before today, scenario after today (data.json scrub_timeline)",
}
with open(os.path.join(VEG_DIR, "manifest.json"), "w", encoding="utf-8") as fh:
    json.dump(manifest, fh, indent=1, ensure_ascii=False)


# --- data.json block -----------------------------------------------------------------------------------------------

SIDE_WORDS = {"ch": "Swiss side", "fr": "French side"}
GRID_WORDS = {"near_1m": "near the col", "core_10m": "farther out"}


def round2(v):
    return round(v, 2)


segments = {
    "ch": {
        "before": {
            "status": "placeholder",
            "first_map_year": first_ch,
            "grow_from_year": GRAZING_END_YEAR,
            "floor_share_of_first_map": {b: round2(FLOOR[b] / swiss_maps[first_ch][b]) for b in FLOOR},
            "floor_ha": {b: round(FLOOR[b], 1) for b in FLOOR},
            "rule": f"Flat from {FIRST_YEAR} to {GRAZING_END_YEAR} at the {first_ch} map minus {first_ch - GRAZING_END_YEAR} "
                    f"years of the {first_ch} to {last_ch} mean rate, then growing at that rate to the {first_ch} map",
            "derived_from": f"Swiss BFS Arealstatistik scrub {first_ch} to {last_ch} (our computation)",
            "sources": ["S274", "S275", "S44", "S85", "S307"],
            "mask": "scrub_ch_before",
            # Words the scene shows for where the start year comes from: short in the HUD, full in the About drawer.
            "grow_from_basis": {
                "short": "a start year borrowed from the French Chamonix valley; Swiss-side dates missing; Balme is "
                         "still grazed in summer",
                "words": "our assumed year, borrowed from the French Chamonix valley, where the last farming families "
                         "gave up their cows in the 1950s and 1960s. Dates for the Swiss side are missing, and Balme "
                         "still has a summer herd today",
                "sources": ["S85", "S44"],
            },
            "floor_basis": {"words": "many green alder stands changed little for decades", "sources": ["S307"]},
            "note": f"Start year {GRAZING_END_YEAR} is our assumption, borrowed from the French Chamonix valley: the "
                    "middle of the 1950s to 1960s cow departures there (S85, S44). Swiss-side dates are missing, and "
                    "Balme is still grazed today, a herd from mid-June to early September (S85). Flat before it because "
                    "no rate exists. Pre-1982 scrub at Balme is not mapped (missing).",
        },
        "after": {
            "status": "scenario",
            "status_until_today": "placeholder",
            "last_map_year": last_ch,
            "rate_ha_per_year": {b: round2(RATES[b]["mean"]) for b in RATES},
            "rule": f"Grows from the {last_ch} map at the {first_ch} to {last_ch} mean Balme rate, the same in both futures",
            "derived_from": f"Swiss BFS Arealstatistik scrub {first_ch} to {last_ch} (our computation)",
            "sources": ["S274", "S275", "S308"],
            "mask": "scrub_ch_after",
            "pace_words": "the measured Balme pace (Swiss maps)",
            "note": "Same rate in both futures: the one study we found with rates per pathway (one 61 ha Swiss "
                    "pasture, RCP4.5 against RCP8.5) finds no faster woody encroachment under RCP8.5, and finds grazing "
                    "the strongest lever (S308). A 'same pace as before' scenario, mixing grazing and warming, not a "
                    "climate projection. Years after the map up to today are not mapped (placeholder).",
        },
    },
    "fr": {
        "before": {
            "status": "placeholder",
            "first_map_year": FR_MAP_YEAR,
            "grow_from_year": GRAZING_END_YEAR,
            "floor_share_of_first_map": {b: round2(french_curve(b, FIRST_YEAR) / FR_2023[b]) for b in FR_2023},
            "rule": f"The {FR_MAP_YEAR} French map scaled by the Swiss scrub curve: French area = {FR_MAP_YEAR} area x "
                    f"Swiss area that year / Swiss area in {FR_MAP_YEAR}",
            "derived_from": "derived from the Swiss series (BFS Arealstatistik scrub, the Swiss curve above)",
            "sources": ["S183", "S274", "S275", "S44", "S85"],
            "mask": "scrub_fr_before",
            "hud_words": f"the {FR_MAP_YEAR} map scaled back by the Swiss scrub curve, derived from the Swiss series",
            "note": "Ours. The French grazing history (S44, S85) has the same timing as the Swiss side's borrowed start. "
                    "BD Foret v2 2008 (775 ha) is not used against OCS GE (426 ha): different methods, no trend.",
        },
        "after": {
            "status": "scenario",
            "status_until_today": "placeholder",
            "last_map_year": FR_MAP_YEAR,
            "rate_ha_per_year": {b: round2(FR_2023[b] * RATES[b]["mean"] / swiss_curve(b, FR_MAP_YEAR)) for b in FR_2023},
            "rule": f"Grows from the {FR_MAP_YEAR} map at the Swiss rate as a share of the area (Swiss mean rate / Swiss "
                    f"area in {FR_MAP_YEAR}), the same in both futures",
            "derived_from": "derived from the Swiss series (BFS Arealstatistik scrub)",
            "sources": ["S183", "S274", "S275", "S308"],
            "mask": "scrub_fr_after",
            "pace_words": "the Swiss pace, derived from the Swiss series",
            # Shown in the About drawer. S200 hedges the cause ("may be attributed"), and its fall is a regional mean.
            "caveat": {
                "words": "The French side is a ski area, where pistes may keep scrub down. Across Haute-Savoie, a "
                         "regional average that includes Balme's French side, the forest line fell after 1994, and the "
                         "study says pressure from tourism may be the cause",
                "sources": ["S200"],
            },
            "note": "The French side is a ski area: pistes may keep scrub down. Across Haute-Savoie (a regional mean, "
                    "not Balme) the forest line fell after 1994, which S200 says may be due to tourism pressure. No "
                    "source at Balme. Shown anyway, as a possible future.",
        },
    },
}
data["scrub_timeline"] = {
    "what": "Scrub every year from 1850 to 2100 where no map exists: held flat while the cows were on the alps, "
            "growing after they left, and growing after the last map at the measured Balme rate. Our assumption from "
            "the Swiss maps, never a record.",
    "review": "research/reviews/forest-2026-12-07-scrub-change.md",
    "computed_by": "data/scripts/scrub_timeline.py",
    "rates_ha_per_year": {
        "what": "Swiss scrub growth in the Balme boxes, from the BFS Arealstatistik maps (our computation)",
        "status": "measured",
        "sources": ["S274", "S275"],
        "core": {k: round2(v) for k, v in RATES["core"].items()},
        "near": {k: round2(v) for k, v in RATES["near"].items()},
        "mean_period": f"{first_ch} to {last_ch}",
        "low_period": f"{SWISS_SERIES[0]} to {SWISS_SERIES[1]}",
        "high_period": f"{SWISS_SERIES[-2]} to {SWISS_SERIES[-1]}",
        "boxes": "core: 8 x 8 km around the pass; near: 2.5 km around the pass",
    },
    "sides": segments,
    # Why the pace is the same in both futures (shown in the About drawer).
    "same_pace_basis": {
        "words": "the one study we found with rates per pathway, on one 61 ha Swiss pasture comparing RCP4.5 with "
                 "RCP8.5, does not find faster scrub under the warmer one, and finds grazing the strongest lever",
        "sources": ["S308"],
    },
    "caps": {
        "alder_dense_max_m": {"value": ALDER_DENSE_MAX_M, "sources": ["S263"],
                              "basis": "general Alpine range for dense green alder (1,600 to 2,300 m), not measured at Balme"},
        "any_scrub_max_m": {"value": ANY_SCRUB_MAX_M, "sources": ["S263", "S305"],
                            "basis": "scattered alder to 2,500 m (S263); Stelvio shrubland reached 2,500 m by 2003 (S305)"},
        "front_max_m_per_decade": {"value": FRONT_M_PER_DECADE, "sources": ["S297"],
                                   "basis": "Alpine woody plants +32.7 m per decade (S297); Balme scrub top 29 to 36 m per "
                                            "decade 1982 to 2016 (our computation)"},
        "never_on": "rock, scree, ice, water, built ground, today's tracks and lift pads, mapped forest "
                    "(swissTLM3D 2026-02, OCS GE 2023, the scene's last forest map per side)",
        "never_on_sources": ["S182", "S183"],
    },
    "placement": {
        "status": "placeholder",
        "what": "How cells are ranked: our guess, not data",
        "gully_radius_m": GULLY_RADIUS_M,
        "density_radius_m": DENSITY_RADIUS_M,
        "gully_bonus_m": GULLY_BONUS_M,
        "reach_m": REACH_M,
        "growth_order": "Distance from the last map's scrub across open ground, minus a bonus for gullies and moist "
                        "north slopes (S263, S307; infill first borrowed from forest, S50)",
        "loss_order": "Backwards from the first map: highest, most isolated, least gully-like cells go first (S263, S307)",
        "sources": ["S263", "S307", "S50"],
    },
    # Where the caps leave too little open ground for the rate, the year growth stops (shown in the About drawer).
    "ran_out_of_open_ground": {f"{SIDE_WORDS[s]} {GRID_WORDS[g]}": y for (s, g), y in shortfall.items() if y},
    "area_ha": {s: {str(y): area_by_year[s][y] for y in REPORT_YEARS} for s in area_by_year},
    "area_note": "Scrub shown in the scene (full-grown cells), core box and near box. Every year: "
                 "research/findings/2026-12-07-scrub-timeline-stats.json",
}
data["meta"]["updated"] = datetime.date.today().isoformat()

tmp_path = DATA_PATH + ".tmp"
with open(tmp_path, "w", encoding="utf-8") as fh:
    json.dump(data, fh, indent=2, ensure_ascii=False)
if subprocess.run([sys.executable, os.path.join(ROOT, "data/scripts/validate_data.py"), tmp_path]).returncode != 0:
    os.remove(tmp_path)
    sys.exit("data.json not changed: format check failed")
os.replace(tmp_path, DATA_PATH)
print(json.dumps(data["scrub_timeline"]["area_ha"], indent=1))

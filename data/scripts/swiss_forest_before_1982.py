"""The Swiss forest before 1982, derived by us from the French change since 1863, plus the forest the 1879 Swiss map shows.

Caitlin (2026-12-08, option A): "Build the Swiss forest before 1982 from the French change since 1863: take how the
French forest changed at each elevation and on each slope direction, and run that backwards from the 1982 Swiss map.
Then add every spot the 1879 map clearly shows as forest. Labelled derived by us."

No published forest outline exists for the Swiss side before the 1982 Arealstatistik survey. This is our assumption,
never a record. Status placeholder, the same word as the scrub assumptions in the past (scrub_timeline).

Steps (core_10m grid, 10 m cells; heights from world/source/dem-raw/build/core_10m.bin, the DEM the manifest stats use)
 1. French change. On the French side, inside both maps' coverage: the IGN 1863 Etat-major forest (S236, S273) and the
    IGN OCS GE 2023 forest (S183). Cells are binned by ground height (100 m bands) and slope direction (8 sectors of
    45 degrees, N = 0; aspect from the DEM blurred with a 25 m Gaussian, the same as timberline_derived_fr.py).
    Per bin:  gained = share of 2023 forest that was not forest in 1863
              lost   = share of 1863 forest that is not forest in 2023
              net    = (2023 area - 1863 area) / 2023 area   (= gained - lost x 1863 area / 2023 area)
    Thin bins are pooled: bands with under MIN_BAND_CELLS French forest cells (either year) join the band next to them
    (from the bottom up; a thin top group joins the one below). Inside a band group, a sector with under
    MIN_SECTOR_CELLS cells takes the group's all-directions value.
 2. Which share runs backwards: the NET share, not the gross gained share. Why: the 1863 map's positions are off by
    41 to 95 m RMS (S273), so at the upper edge the two maps barely overlap and both gross shares come out near 100%
    (2,000 to 2,100 m: gained 98%, lost 97%; see the stats). Removing the gross gained share while placing no lost
    forest (step 4) would count the position error as change. The net share cancels it.
 3. Scaled to the Swiss gap. The French gap is 160 years (1863 to 2023), the Swiss one 119 (1863 to 1982). Our
    assumption: each French bin's forest area changed linearly in time. The Swiss 1982 forest then sits 119/160 of
    the way along that line, so the share of it that is new since 1863 is
              q = k x net / (1 - net + k x net),   k = 119 / 160,   q = 0 where net <= 0.
    Per cell, q slides smoothly between band-group centres (height) and sector centres (direction), and on near-flat
    ground (under 5 degrees) blends to the all-directions value, so there is no step at a band or sector edge.
 4. Which Swiss cells go. Candidates: 1982 forest cells (BFS Arealstatistik, S274, S275) not on the 1879 map. Ranked
    by how deep they sit inside the forest (1982 plus 1879 forest; distance from open ground, in 10 m steps), shallow
    first, then higher ground first: the fringe goes first, the core stays. The rank (0 to 1) is taken among the
    candidates within 50 m of the cell's own height, so the order picks which cells go at a height, and the French
    share for that height still sets how many. A cell goes when its rank is under c x q(cell); c is the one number
    that makes the total removed equal the sum of q over the candidates (it comes out near 1).
    Lost forest (1863 forest gone by 1982) is placed only where the Siegfried map shows it (step 5). We have no
    defensible place for any other lost forest, so none is placed. Its expected size is reported.
 5. Force in every Swiss cell of the Siegfried map, first editions 1878/79 (S230, S231; our symbol reading,
    research/findings/2026-12-07-siegfried-forest.md): forest_siegfried_1879_ch_<grid>.png. That reading
    under-counts open forest and the upper edge.
 6. near_1m: the 1982 near-box forest (0 ha), minus removed 10 m cells, plus the Siegfried near mask.

Outputs
  world/exports/vegetation/forest_ch_derived_1863_<grid>.png   255 = forest in the derived 1863 map, Swiss side
  manifest.json block forest_derived_ch, and the 1863 Swiss entry's reason
  data.json block forest_timeline (checked with validate_data.py before it is saved), and the 1863 Swiss note
  research/findings/2026-12-08-swiss-forest-before-1982/stats.json and compare.png
Needs: Python 3 with numpy and Pillow.
Run: python3 data/scripts/swiss_forest_before_1982.py   (after world/source/terrain/siegfried_forest.py and
data/scripts/add_vegetation_layers.py; the full order is in data/methods.md, "Run order")
"""
import datetime
import json
import os
import subprocess
import sys

import numpy as np
from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "../.."))
VEG = os.path.join(ROOT, "world/exports/vegetation")
MANIFEST_PATH = os.path.join(VEG, "manifest.json")
DEM = os.path.join(ROOT, "world/source/dem-raw/build/core_10m.bin")
DATA_PATH = os.path.join(ROOT, "data/data.json")
OUT_DIR = os.path.join(ROOT, "research/findings/2026-12-08-swiss-forest-before-1982")
MASK_STEM = "forest_ch_derived_1863"
SIEGFRIED_STEM = "forest_siegfried_1879_ch"

FR_YEARS = (1863, 2023)        # the French maps the change is measured between
CH_MAP_YEAR = 1982             # the first Swiss forest map in the scene
DERIVED_YEAR = 1863            # the year the derived Swiss map stands for
SIEGFRIED_YEAR = 1879          # swisstopo data status of the Siegfried sheets used (1878 and 1879)
SIEGFRIED_YEARS = "1878/79"    # the same, as the visitor reads it
SWISS_GAP = CH_MAP_YEAR - DERIVED_YEAR     # 119 years
FRENCH_GAP = FR_YEARS[1] - FR_YEARS[0]     # 160 years
SCALE = SWISS_GAP / FRENCH_GAP

# Binning and pooling: our choices, documented in data/methods.md.
BAND_M = 100
SECTORS = ["N", "NE", "E", "SE", "S", "SW", "W", "NW"]
BLUR_M = 25                    # same aspect blur as timberline_derived_fr.py (BAFU's 25 m DEM, S260)
FLAT_DEG = 5                   # under this slope, use the all-directions value
MIN_BAND_CELLS = 1000          # 10 ha of French forest (1863 or 2023) for a band group of its own
MIN_SECTOR_CELLS = 1000        # 10 ha for a sector of its own inside a band group (3 ha let single 1863 patches
                               # of a few hectares decide a whole sector at the top; see data/methods.md)
RANK_WINDOW_M = 50             # the fringe-first order is ranked among Swiss cells within this height of each other

SOURCES = ["S236", "S273", "S183", "S274", "S275", "S230", "S231", "S265"]
WORDS = "derived by us from the French 1863 to 2023 change, plus forest the 1879 Swiss map shows"
# Shown in the About drawer, in this order, each with its sources (none where the caveat is our own finding).
CAVEATS = [
    {"words": "The French valley is not the Trient valley", "sources": []},
    {"words": "The 1863 French map's positions can be off by 41 to 95 m", "sources": ["S273"]},
    {"words": "Our reading of the Siegfried map misses open forest and the upper edge", "sources": []},
    {"words": "Old Swiss mountain maps mix rock, scree and forest signs, so mapping rules can fake change",
     "sources": ["S265"]},
]
# Shown right after the sentence on forest that disappears before 1982 (check 2026-12-08; findings note
# research/findings/2026-12-07-siegfried-forest.md: patches "can spill 40 to 80 m past the symbols").
SPILL_CAVEAT = {"words": "Our tracing of the Siegfried map can spill 40 to 80 m past the map's forest symbols, so "
                         "part of that lost forest may be our tracing, not forest that was really there",
                "sources": []}


def load_json(path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def mask(name):
    with Image.open(os.path.join(VEG, name)) as image:
        return np.array(image) > 127


def save_mask(cells, name):
    Image.fromarray(np.where(cells, 255, 0).astype(np.uint8)).save(os.path.join(VEG, name), optimize=True)


def blur(values, sigma_cells):
    # Separable Gaussian blur, edges padded with the edge value (as in timberline_derived_fr.py).
    radius = int(3 * sigma_cells)
    x = np.arange(-radius, radius + 1)
    kernel = np.exp(-x ** 2 / (2 * sigma_cells ** 2))
    kernel /= kernel.sum()
    padded = np.pad(values, radius, mode="edge")
    padded = np.apply_along_axis(lambda v: np.convolve(v, kernel, "valid"), 0, padded)
    return np.apply_along_axis(lambda v: np.convolve(v, kernel, "valid"), 1, padded)


def aspect_and_slope(heights, cell_m):
    # Aspect = compass direction the slope faces, degrees clockwise from grid north. Rows run north to south.
    d_south, d_east = np.gradient(blur(heights, BLUR_M / cell_m), cell_m)
    aspect = (np.degrees(np.arctan2(-d_east, d_south)) + 360) % 360
    return aspect, np.degrees(np.arctan(np.hypot(d_east, d_south)))


def shifted(values, dr, dc, fill):
    out = np.full_like(values, fill)
    n = values.shape[0]
    out[max(0, dr):n + min(0, dr), max(0, dc):n + min(0, dc)] = values[max(0, -dr):n + min(0, -dr),
                                                                       max(0, -dc):n + min(0, -dc)]
    return out


def depth_inside(forest):
    # How many steps in from open ground each forest cell sits (1 = on the edge). Alternating 4- and 8-neighbour
    # erosion gives round-ish rings. The box edge counts as forest, so a forest cut by the box is not an edge there.
    depth = np.zeros(forest.shape, int)
    left = forest.copy()
    four = [(1, 0), (-1, 0), (0, 1), (0, -1)]
    eight = four + [(1, 1), (1, -1), (-1, 1), (-1, -1)]
    step = 0
    while left.any():
        step += 1
        keep = left.copy()
        for dr, dc in (eight if step % 2 == 0 else four):
            keep &= shifted(left, dr, dc, True)
        depth[left & ~keep] = step
        left = keep
    return depth


def edge_cells(forest, side):
    # Forest cells with open ground of the same side next to them (4-neighbours). Not the border or the box edge.
    edge = np.zeros_like(forest)
    for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        edge |= ~shifted(forest, dr, dc, True) & shifted(side, dr, dc, False)
    return forest & edge


def percentile_of(values, p):
    return int(round(float(np.percentile(values, p)))) if len(values) else None


def as_percent(share):
    return round(100 * share, 1)


def area_stats(forest, heights, side, cell_ha):
    cells = heights[forest]
    edge = heights[edge_cells(forest, side)]
    return {"area_ha_core_box": round(float(forest.sum() * cell_ha), 1),
            "median_m": percentile_of(cells, 50), "p95_m": percentile_of(cells, 95), "max_m": percentile_of(cells, 100),
            "edge_median_m": percentile_of(edge, 50), "edge_p95_m": percentile_of(edge, 95)}


def backwards(net):
    # Share of the Swiss 1982 forest that is new since 1863, if the French bin changed linearly in time.
    return SCALE * net / (1 - net + SCALE * net) if net > 0 else 0.0


# --- 1. The French change by height band and slope direction -------------------------------------------------------

def band_groups(band, either):
    """Band groups, bottom up: a band joins the group until the group holds MIN_BAND_CELLS cells; a thin top joins
    the group below."""
    groups, current = [], []
    for b in sorted(set(band[either].tolist())):
        current.append(b)
        if (either & np.isin(band, current)).sum() >= MIN_BAND_CELLS:
            groups.append(current)
            current = []
    if current:
        if groups:
            groups[-1] += current
        else:
            groups.append(current)
    return groups


def french_change_table(heights, band, sector, forest_old, forest_new):
    """Per band group, and per slope direction inside it: the French gained, lost and net shares, and q, the share of
    the Swiss 1982 forest that goes."""
    either = forest_old | forest_new

    def shares(selection):
        n_old, n_new = int((forest_old & selection).sum()), int((forest_new & selection).sum())
        gained = int((forest_new & ~forest_old & selection).sum())
        lost = int((forest_old & ~forest_new & selection).sum())
        return {"cells_1863": n_old, "cells_2023": n_new,
                "gained": gained / n_new if n_new else 0.0, "lost": lost / n_old if n_old else 0.0,
                "net": (n_new - n_old) / n_new if n_new else 0.0}

    table = []
    for group in band_groups(band, either):
        in_group = np.isin(band, group)
        row = {"from_m": group[0] * BAND_M, "to_m": (group[-1] + 1) * BAND_M,
               "centre_m": float(np.mean(heights[either & in_group])), "all": shares(in_group), "sectors": {}}
        row["all"]["q"] = backwards(row["all"]["net"])
        for i, name in enumerate(SECTORS):
            share = shares(in_group & (sector == i))
            share["own"] = share["cells_1863"] + share["cells_2023"] >= MIN_SECTOR_CELLS
            share["q"] = backwards(share["net"]) if share["own"] else row["all"]["q"]
            row["sectors"][name] = share
        table.append(row)
    return table, shares(np.ones_like(either))


# --- 3. A share for every cell, smooth in height and direction ---------------------------------------------------

def share_per_cell(per_sector, per_group_all, centres, heights, aspect, slope):
    """Each cell's value from a groups x sectors table: linear between group centres in height (held flat beyond the
    lowest and highest centre) and between sector centres in direction, blended to the all-directions value on
    near-flat ground. per_group_all is None for no blend."""
    along_height = lambda values: np.interp(heights, centres, values)
    by_direction = between_sectors(np.stack([along_height(per_sector[:, i]) for i in range(len(SECTORS))]), aspect)
    if per_group_all is None:
        return by_direction
    slope_weight = np.clip(slope / FLAT_DEG, 0, 1)
    return slope_weight * by_direction + (1 - slope_weight) * along_height(per_group_all)


def between_sectors(by_sector, aspect):
    # by_sector: one map per sector, each sector centred on i x 45 degrees. Slide linearly between the two sector
    # centres on either side of each cell's aspect (the same idea as limit_height in timberline_derived_fr.py).
    sector_position = aspect / 45
    below = np.floor(sector_position).astype(int) % len(SECTORS)
    sector_fraction = sector_position - np.floor(sector_position)
    above = (below + 1) % len(SECTORS)
    return (np.take_along_axis(by_sector, below[None], 0)[0] * (1 - sector_fraction)
            + np.take_along_axis(by_sector, above[None], 0)[0] * sector_fraction)


# --- 4. Which Swiss 1982 cells go ------------------------------------------------------------------------------------

def local_rank(candidates, depth, heights):
    """Each candidate's place in the order (shallow first, then high first) among the candidates within RANK_WINDOW_M
    of its own height, 0 to 1; inf elsewhere. Local, so the order decides which cells go at a given height, never how
    many: that stays with the French share for the height."""
    candidate_cells = np.flatnonzero(candidates.ravel())
    order_key = depth.ravel()[candidate_cells] * 1e5 - heights.ravel()[candidate_cells]
    candidate_heights = heights.ravel()[candidate_cells]
    by_height = np.argsort(candidate_heights, kind="stable")
    sorted_heights, sorted_keys = candidate_heights[by_height], order_key[by_height]
    rank = np.empty(len(candidate_cells))
    for j in range(len(candidate_cells)):
        lo, hi = np.searchsorted(sorted_heights, [sorted_heights[j] - RANK_WINDOW_M, sorted_heights[j] + RANK_WINDOW_M],
                                 side="left")
        window = sorted_keys[lo:hi]
        rank[by_height[j]] = ((window < sorted_keys[j]).sum() + 0.5 * (window == sorted_keys[j]).sum()) / len(window)
    rank_map = np.full(heights.size, np.inf)
    rank_map[candidate_cells] = rank
    return rank_map.reshape(heights.shape)


def cells_to_remove(candidates, rank_map, share):
    """Candidates that go under the share map: rank under c x share, with c set so the count equals the sum of the
    share over the candidates. Returns the cells and c."""
    target = int(round(share[candidates].sum()))
    lo, hi = 0.0, 1000.0
    for _ in range(60):
        mid = (lo + hi) / 2
        if (candidates & (rank_map < mid * share)).sum() < target:
            lo = mid
        else:
            hi = mid
    return candidates & (rank_map < hi * share), hi


# --- 6. near_1m ------------------------------------------------------------------------------------------------------

def near_mask(removed, core, near):
    """The derived map on the near_1m grid: the 1982 near-box forest, minus removed 10 m cells, plus the Siegfried
    near mask. Also returns the 1982 and Siegfried near masks, for the numbers."""
    col0 = (near["x_min_m_from_pass"] - core["x_min_m_from_pass"]) // core["cell_m"]
    row0 = (core["y_max_m_from_pass"] - near["y_max_m_from_pass"]) // core["cell_m"]
    core_cells_across = near["cells"] * near["cell_m"] // core["cell_m"]
    near_cells_per_core_cell = core["cell_m"] // near["cell_m"]
    removed_box = removed[row0:row0 + core_cells_across, col0:col0 + core_cells_across]
    removed_near = np.repeat(np.repeat(removed_box, near_cells_per_core_cell, 0), near_cells_per_core_cell, 1)
    side_ch_near = mask("side_ch_near_1m.png")
    forest_1982_near = (mask(f"{CH_MAP_YEAR}_ch_forest_near_1m.png") & mask(f"{CH_MAP_YEAR}_ch_coverage_near_1m.png")
                        & side_ch_near)
    siegfried_near = mask(f"{SIEGFRIED_STEM}_near_1m.png") & side_ch_near
    return (forest_1982_near & ~removed_near) | siegfried_near, forest_1982_near, siegfried_near


def main():
    manifest = load_json(MANIFEST_PATH)
    core, near = manifest["grids"]["core_10m"], manifest["grids"]["near_1m"]
    cells_across, cell_m = core["cells"], core["cell_m"]
    cell_ha = cell_m * cell_m / 1e4

    # 1. The French change.
    heights = np.fromfile(DEM, np.float32).reshape(cells_across, cells_across).astype(np.float64)
    aspect, slope = aspect_and_slope(heights, cell_m)
    sector = np.floor((aspect + 22.5) / 45).astype(int) % len(SECTORS)
    band = np.floor(heights / BAND_M).astype(int)
    side_fr, side_ch = mask("side_fr_core_10m.png"), mask("side_ch_core_10m.png")
    french_coverage = (side_fr & mask(f"{FR_YEARS[0]}_fr_coverage_core_10m.png")
                       & mask(f"{FR_YEARS[1]}_fr_coverage_core_10m.png"))
    forest_old = mask(f"{FR_YEARS[0]}_fr_forest_core_10m.png") & french_coverage
    forest_new = mask(f"{FR_YEARS[1]}_fr_forest_core_10m.png") & french_coverage
    table, everything = french_change_table(heights, band, sector, forest_old, forest_new)

    # 3. q for every cell.
    centres = np.array([row["centre_m"] for row in table])
    q_by_sector = np.array([[row["sectors"][s]["q"] for s in SECTORS] for row in table])  # groups x sectors
    q_all = np.array([row["all"]["q"] for row in table])
    q_cell = share_per_cell(q_by_sector, q_all, centres, heights, aspect, slope)

    # 4 and 5. Which Swiss 1982 cells go, then every Siegfried cell forced in.
    forest_1982 = (mask(f"{CH_MAP_YEAR}_ch_forest_core_10m.png") & mask(f"{CH_MAP_YEAR}_ch_coverage_core_10m.png")
                   & side_ch)
    siegfried = mask(f"{SIEGFRIED_STEM}_core_10m.png") & side_ch
    candidates = forest_1982 & ~siegfried
    rank_map = local_rank(candidates, depth_inside(forest_1982 | siegfried), heights)
    removed, calibration = cells_to_remove(candidates, rank_map, q_cell)
    derived = (forest_1982 & ~removed) | siegfried

    # Lost forest: the French rule's expected 1863 forest gone by 1982 (not placed), next to what the 1879 map places.
    lost_by_sector = np.array([[row["sectors"][s]["lost"] if row["sectors"][s]["own"] else row["all"]["lost"]
                                for s in SECTORS] for row in table])
    lost_cell = share_per_cell(lost_by_sector, None, centres, heights, aspect, slope)
    expected_lost_ha = float((SCALE * lost_cell[derived]).sum() * cell_ha)

    # For comparison only: the gross gained share run backwards the same way (what the brief's first reading gives).
    q_gross = np.array([backwards(row["all"]["gained"]) for row in table])
    gross_removed, _ = cells_to_remove(candidates, rank_map, np.interp(heights, centres, q_gross))
    gross_derived = (forest_1982 & ~gross_removed) | siegfried

    # 6. near_1m, and save.
    derived_near, forest_1982_near, siegfried_near = near_mask(removed, core, near)
    save_mask(derived, f"{MASK_STEM}_core_10m.png")
    save_mask(derived_near, f"{MASK_STEM}_near_1m.png")

    # Numbers.
    near_ha = lambda cells: round(float(cells.sum()) / 1e4, 1)
    swiss_stats = {
        "derived_1863": {**area_stats(derived, heights, side_ch, cell_ha), "area_ha_near_box": near_ha(derived_near)},
        "siegfried_1879": {**area_stats(siegfried, heights, side_ch, cell_ha),
                           "area_ha_near_box": near_ha(siegfried_near)},
        "arealstatistik_1982": {**area_stats(forest_1982, heights, side_ch, cell_ha),
                                "area_ha_near_box": near_ha(forest_1982_near)},
        "french_1863": area_stats(forest_old, heights, side_fr, cell_ha),
        "french_2023": area_stats(forest_new, heights, side_fr, cell_ha),
    }
    removed_ha = float(removed.sum() * cell_ha)
    added_ha = float((siegfried & ~forest_1982).sum() * cell_ha)
    write_stats(table, everything, band, forest_1982, siegfried, removed, derived, q_cell, candidates, swiss_stats,
                removed_ha, added_ha, calibration, expected_lost_ha, area_stats(gross_derived, heights, side_ch, cell_ha))
    save_picture(heights, side_fr, side_ch, forest_1982, removed, siegfried, forest_old)
    write_manifest(manifest, swiss_stats)
    write_data(manifest, swiss_stats, removed_ha, added_ha, expected_lost_ha)

    print(f"French groups: {[(row['from_m'], row['to_m']) for row in table]}")
    for row in table:
        print(f"  {row['from_m']} to {row['to_m']:>5}  1863 {row['all']['cells_1863'] * cell_ha:6.1f} ha  "
              f"2023 {row['all']['cells_2023'] * cell_ha:6.1f} ha  gained {as_percent(row['all']['gained']):5.1f}%  "
              f"lost {as_percent(row['all']['lost']):5.1f}%  net {as_percent(row['all']['net']):5.1f}%  "
              f"Swiss removed {as_percent(row['all']['q']):5.1f}%")
    print(json.dumps(swiss_stats, indent=1))
    print(f"removed {removed_ha:.1f} ha, Siegfried added {added_ha:.1f} ha, expected gross loss not placed "
          f"{expected_lost_ha:.1f} ha, c = {calibration:.3f}")


def write_stats(table, everything, band, forest_1982, siegfried, removed, derived, q_cell, candidates, swiss_stats,
                removed_ha, added_ha, calibration, expected_lost_ha, gross_stats):
    french_table = [{
        "band_m": f"{row['from_m']} to {row['to_m']}",
        "cells_1863": row["all"]["cells_1863"], "cells_2023": row["all"]["cells_2023"],
        "gained_pct": as_percent(row["all"]["gained"]), "lost_pct": as_percent(row["all"]["lost"]),
        "net_pct": as_percent(row["all"]["net"]),
        "swiss_removed_pct": as_percent(row["all"]["q"]),
        "sectors": {s: {"cells_1863": v["cells_1863"], "cells_2023": v["cells_2023"],
                        "gained_pct": as_percent(v["gained"]), "lost_pct": as_percent(v["lost"]),
                        "net_pct": as_percent(v["net"]), "own_value": v["own"],
                        "swiss_removed_pct": as_percent(v["q"])} for s, v in row["sectors"].items()},
    } for row in table]
    # Per Swiss band: what the rule wanted removed against what was removed (the smooth rule does not hit each band
    # exactly).
    swiss_bands = []
    for b in sorted(set(band[forest_1982].tolist())):
        in_band = band == b
        swiss_bands.append({"band_m": f"{b * BAND_M} to {(b + 1) * BAND_M}",
                            "cells_1982": int((forest_1982 & in_band).sum()),
                            "wanted_removed": round(float(q_cell[candidates & in_band].sum()), 1),
                            "removed": int((removed & in_band).sum()),
                            "siegfried_added": int((siegfried & ~forest_1982 & in_band).sum()),
                            "cells_1863_derived": int((derived & in_band).sum())})
    os.makedirs(OUT_DIR, exist_ok=True)
    with open(os.path.join(OUT_DIR, "stats.json"), "w", encoding="utf-8") as fh:
        json.dump({"made_by": "data/scripts/swiss_forest_before_1982.py", "date": datetime.date.today().isoformat(),
                   "what": "Swiss forest standing for 1863, derived by us. Core box 8 x 8 km, Swiss side; heights from "
                           "core_10m.bin. edge_* = forest cells with open ground of the same side next to them.",
                   "scale": f"{SWISS_GAP} / {FRENCH_GAP}",
                   "french_all_bins": {k: (as_percent(v) if isinstance(v, float) else v) for k, v in everything.items()},
                   "french_bands": french_table, "swiss_bands": swiss_bands, "stats": swiss_stats,
                   "removed_from_1982_ha": round(removed_ha, 1), "siegfried_added_ha": round(added_ha, 1),
                   "calibration_c": round(calibration, 3),
                   "expected_lost_by_1982_ha_not_placed": round(expected_lost_ha, 1),
                   "gross_gained_instead_of_net": {**gross_stats, "note": "comparison only, not used"}}, fh, indent=1)


def save_picture(heights, side_fr, side_ch, forest_1982, removed, siegfried, forest_old):
    # Comparison picture: 1982 only (removed), kept, Siegfried added, on a grey Swiss side.
    picture = np.full(heights.shape + (3,), 235, np.uint8)
    picture[side_fr] = (250, 250, 250)
    shade = ((heights - heights.min()) / (heights.max() - heights.min()) * 60).astype(np.uint8)
    picture[side_ch] = np.stack([200 - shade[side_ch]] * 3, -1)
    picture[forest_1982 & ~removed] = (40, 110, 50)
    picture[removed] = (230, 160, 40)
    picture[siegfried & forest_1982] = (20, 60, 140)
    picture[siegfried & ~forest_1982] = (60, 140, 230)
    picture[forest_old & side_fr] = (150, 190, 150)
    Image.fromarray(picture).save(os.path.join(OUT_DIR, "compare.png"), optimize=True)


def write_manifest(manifest, swiss_stats):
    method = (f"French change {FR_YEARS[0]} (IGN Etat-major) to {FR_YEARS[1]} (OCS GE) per {BAND_M} m band and "
              f"{len(SECTORS)} slope directions, pooled where thin; the net share run backwards from the Swiss "
              f"{CH_MAP_YEAR} Arealstatistik forest, scaled to {SWISS_GAP} of {FRENCH_GAP} years (linear in time: our "
              f"assumption); fringe and higher cells go first; every Swiss cell of the Siegfried {SIEGFRIED_YEARS} "
              f"mask forced in. Lost forest placed only where the Siegfried map shows it. "
              f"data/scripts/swiss_forest_before_1982.py; data/methods.md")
    manifest["forest_derived_ch"] = {
        "what": f"Swiss forest standing for {DERIVED_YEAR}, {WORDS}. Our assumption, not a record: no published forest "
                f"outline exists for the Swiss side before {CH_MAP_YEAR}.",
        "made_by": "data/scripts/swiss_forest_before_1982.py",
        "files": f"{MASK_STEM}_<grid>.png: 255 = forest, Swiss side only. Coverage: side_ch_<grid>.png",
        "siegfried_files": f"{SIEGFRIED_STEM}_<grid>.png (world/source/terrain/siegfried_forest.py)",
        "status": "placeholder",
        "sources": SOURCES,
        "method": method,
        "credit": "Siegfried map, ©swisstopo",
        "licence_note": "swisstopo free geodata terms (credit ©swisstopo); not yet confirmed for the Siegfried layer "
                        "(same as S230 in research/sources-log.md).",
        "caveats": [
            "The French 1863 map's positions are off by 41 to 95 m RMS (S273): the gross gained and lost shares at "
            "the upper edge are mostly that error, so the net share is used.",
            "The French bins end near 2,150 m; Swiss forest above that takes the top French group's value.",
            "The Siegfried reading under-counts open forest and the upper edge "
            "(research/findings/2026-12-07-siegfried-forest.md).",
            "S265: Siegfried mountain sheets mix rock, scree and forest signs, and changes in mapping rules can fake "
            "change.",
            "The French side is mostly the Chamonix valley (Le Tour, Argentiere); its grazing and tourism history "
            "differs from the Trient side.",
            "The Siegfried reading can spill 40 to 80 m past the map's symbols, so part of the forest that disappears "
            "before 1982 (placed only from that reading) may be the tracing, not real loss.",
        ],
        "stats": {k: swiss_stats[k] for k in ("derived_1863", "siegfried_1879", "arealstatistik_1982")},
    }
    for entry in manifest["years"]:
        if entry["year"] == DERIVED_YEAR and entry["sides"].get("ch", {}).get("files") is None:
            entry["sides"]["ch"]["reason"] = ("No forest outline for the Swiss side in the 1860s. The scene uses a "
                                              f"forest map {WORDS} (block forest_derived_ch), labelled placeholder.")
    with open(MANIFEST_PATH, "w", encoding="utf-8") as fh:
        json.dump(manifest, fh, indent=1, ensure_ascii=False)


def write_data(manifest, swiss_stats, removed_ha, added_ha, expected_lost_ha):
    data = load_json(DATA_PATH)
    stat_keys = ("derived_1863", "siegfried_1879", "arealstatistik_1982")
    data["forest_timeline"] = {
        "what": "Forest in years no map covers, where the scene needs it. Our assumption, never a record.",
        "computed_by": "data/scripts/swiss_forest_before_1982.py",
        "sides": {
            "ch": {
                "derived_map": {
                    "year": DERIVED_YEAR,
                    "status": "placeholder",
                    "words": WORDS,
                    "mask": MASK_STEM,
                    "coverage": "side_ch",
                    "rule": f"The Swiss {CH_MAP_YEAR} forest, minus the share the French forest gained at the same "
                            f"height and slope direction between {FR_YEARS[0]} and {FR_YEARS[1]} (net, scaled to "
                            f"{SWISS_GAP} of {FRENCH_GAP} years), fringe and higher ground first; plus every spot the "
                            f"{SIEGFRIED_YEAR} Siegfried map shows as forest",
                    "derived_from": f"French forest maps {FR_YEARS[0]} (IGN Etat-major) and {FR_YEARS[1]} (IGN OCS "
                                    f"GE); Swiss {CH_MAP_YEAR} Arealstatistik; Siegfried map {SIEGFRIED_YEAR}",
                    "sources": SOURCES,
                    "credit": "Siegfried map, ©swisstopo",
                    # The method's numbers, for the words on screen (About drawer and map legend).
                    "french_years": list(FR_YEARS),
                    "swiss_map_year": CH_MAP_YEAR,
                    "siegfried_years": SIEGFRIED_YEARS,
                    "band_m": BAND_M,
                    "scaling_years": {"swiss": SWISS_GAP, "french": FRENCH_GAP},
                    "linear_scaling": f"Our assumption: each French height and direction bin changed linearly in "
                                      f"time, so the Swiss {CH_MAP_YEAR} map sits {SWISS_GAP}/{FRENCH_GAP} of the way "
                                      f"along",
                    "lost_forest": f"Placed only where the {SIEGFRIED_YEAR} map shows forest the {CH_MAP_YEAR} map "
                                   f"does not ({added_ha:.1f} ha). The French rule expects about "
                                   f"{expected_lost_ha:.0f} ha of gross loss, mostly the 1863 map's position error; "
                                   f"no other lost forest is placed. Part of the {added_ha:.1f} ha may be our tracing "
                                   f"spilling 40 to 80 m past the map's symbols, not real loss",
                    "lost_forest_caveat": SPILL_CAVEAT,
                    "caveats": CAVEATS,
                    "note": "Between this map and 1982 each tree that differs grows or shrinks steadily (placeholder "
                            "transition); before 1863 this map is held back. S265: Swiss forest grew from 1880 to "
                            "2000, mainly on former pasture, and Siegfried mountain sheets are hard to read; mapping "
                            "rules can fake change. The French valley's history is not the Trient's.",
                    "area_ha": {k: swiss_stats[k]["area_ha_core_box"] for k in stat_keys},
                    "p95_m": {k: swiss_stats[k]["p95_m"] for k in stat_keys},
                    "removed_from_1982_ha": round(removed_ha, 1),
                    "siegfried_added_ha": round(added_ha, 1),
                },
            },
        },
    }
    for entry in data["vegetation_layers"]:
        if entry["year"] == DERIVED_YEAR and entry["side"] == "ch":
            entry["note"] = next(y for y in manifest["years"] if y["year"] == DERIVED_YEAR)["sides"]["ch"]["reason"]
    data["meta"]["updated"] = datetime.date.today().isoformat()

    # Check the format on a copy first; data.json only changes if the check passes.
    tmp_path = DATA_PATH + ".tmp"
    with open(tmp_path, "w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=2, ensure_ascii=False)
    if subprocess.run([sys.executable, os.path.join(ROOT, "data/scripts/validate_data.py"), tmp_path]).returncode != 0:
        os.remove(tmp_path)
        sys.exit("data.json not changed: format check failed")
    os.replace(tmp_path, DATA_PATH)


if __name__ == "__main__":
    main()

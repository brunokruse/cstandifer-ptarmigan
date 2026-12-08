"""Climbing-trees scenario: how far the forest edge shown today could climb by 2100, and how that compares with each
future's forest limit.

Scenario (Caitlin, 2026-12-07): above the forest edge the scene shows today, young trees creep uphill at about 10 m
per decade from 2023 (S16, checked against S51 and S200), the same pace in both futures, never past that future's
forest limit. Range: 3.5 m per decade (S296, Northern Hemisphere mean) to 15 m per decade (S51, Becca di Viou 1974 to
2008). Rates and range from research/reviews/forest-2026-12-04-climb-rates.md. Past rates mix pastures being left and
warming.

Start edge, per side (Caitlin, 2026-12-07): the forest the scene shows today.
- French side: IGN OCS GE 2023.
- Swiss side: BFS Arealstatistik 2016, held to 2023 (the Swiss forest series the scene draws, web/src/config.js
  vegetation.drivingYears). The swissTLM3D 2023 map is not used here because the scene does not draw it.

The check (asked for in that review): for every cell on the top edge of the start forest, how far below the limit
line it sits. Limit lines: Swiss side, the BAFU masks (S293); French side, our derived masks
(world/source/terrain/timberline_derived_fr.py).
- Top edge cell: a start-forest cell with at least one higher neighbour (8 around it) that is mapped, on the same
  side, and not forest.
- Limit line cell: a cell below the limit with at least one higher neighbour (4 around it) on the same side that is
  above the limit. The border with the other country is not a line.
- Gap: height of the nearest limit line cell minus the height of the edge cell. 0 or less: the edge is already at or
  above the limit there.
- "Reaches by 2100": gap no more than the climb from 2023 to 2100 (77 m at 10 m per decade).
Also reported for the highest quarter of each side's edge cells: low edges are mostly clearings and meadows in the
valley, where the gap says little about a treeline.

Reads: world/exports/vegetation/manifest.json (grid, masks, the derived French limit), data/data.json
(timberline_projections: period, pathway and model per future), world/source/dem-raw/build/core_10m.tif.
Writes: the treeline_climb_scenario block in data/data.json (and meta.updated, today's date),
research/findings/2026-12-07-treeline-climb-stats.json, and the draft map
research/findings/2026-12-07-treeline-climb-and-derived-limit.png. data.json is checked with validate_data.py before
it is saved.
Needs: Python 3 with numpy, Pillow and matplotlib; GDAL's gdal_translate on the path.
Run: python3 data/scripts/treeline_climb.py <scratch dir>   (after world/source/terrain/timberline_derived_fr.py; the
full order is in data/methods.md, "Run order")
"""
import datetime
import json
import os
import subprocess
import sys

import numpy as np
from PIL import Image
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "../.."))
VEG_DIR = os.path.join(ROOT, "world/exports/vegetation")
FINDINGS_DIR = os.path.join(ROOT, "research/findings")
DATA_PATH = os.path.join(ROOT, "data/data.json")
STATS_PATH = os.path.join(FINDINGS_DIR, "2026-12-07-treeline-climb-stats.json")
MAP_PATH = os.path.join(FINDINGS_DIR, "2026-12-07-treeline-climb-and-derived-limit.png")

START_YEAR, END_YEAR = 2023, 2100
RATE, RATE_LOW, RATE_HIGH = 10, 3.5, 15  # m per decade: S16; S296; S51
# The forest map each side's climb starts from: the one the scene shows in the start year (see the docstring).
START_MAP = {
    "fr": {"year": 2023, "words": "French side: IGN OCS GE 2023 forest (2023_fr_forest)"},
    "ch": {"year": 2016, "words": "Swiss side: BFS Arealstatistik 2016 forest, held to 2023 (2016_ch_forest), "
                                 "the Swiss forest the scene shows"},
}
CHUNK = 2000  # edge cells per step when finding the nearest line cell, to keep memory small


def load_json(path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def rise(rate):
    return round(rate * (END_YEAR - START_YEAR) / 10, 1)


def read_mask(name):
    with Image.open(os.path.join(VEG_DIR, name)) as image:
        return np.array(image) > 127


def neighbours(values, fill, eight, n):
    # Every neighbour of every cell as a shifted copy, with `fill` beyond the box edge.
    steps = [(1, 0), (-1, 0), (0, 1), (0, -1)] + ([(1, 1), (1, -1), (-1, 1), (-1, -1)] if eight else [])
    padded = np.pad(values, 1, constant_values=fill)
    return [padded[1 + dy:1 + dy + n, 1 + dx:1 + dx + n] for dy, dx in steps]


def higher_neighbour_where(cond, heights, eight):
    # True where some neighbour is higher than the cell and meets `cond`.
    n = heights.shape[0]
    out = np.zeros((n, n), bool)
    for cond_n, height_n in zip(neighbours(cond, False, eight, n), neighbours(heights, -1e9, eight, n)):
        out |= cond_n & (height_n > heights)
    return out


def share_within(gaps, metres):
    return round(float(np.mean(gaps <= metres)), 2)


manifest = load_json(os.path.join(VEG_DIR, "manifest.json"))
data = load_json(DATA_PATH)
grid = manifest["grids"]["core_10m"]
N, CELL = grid["cells"], grid["cell_m"]
X0, Y0 = grid["top_left_utm32n"]
# Col de Balme pass marker, the scene's origin, in UTM 32N metres.
PASS_UTM = (X0 - grid["x_min_m_from_pass"], Y0 - grid["y_max_m_from_pass"])
# Each future's Swiss projection (period, pathway, model, mask) from data.json; the French mask sits beside it.
projections = data["timberline_projections"]
derived_fr = manifest["timberline_derived_fr"]

if len(sys.argv) < 2:
    sys.exit("usage: treeline_climb.py <scratch dir>")
scratch = os.path.abspath(sys.argv[1])
os.makedirs(scratch, exist_ok=True)
subprocess.run(["gdal_translate", "-q", "-of", "ENVI", "-ot", "Float32",
                os.path.join(ROOT, "world/source/dem-raw/build/core_10m.tif"), os.path.join(scratch, "dem.bin")],
               check=True)
heights = np.fromfile(os.path.join(scratch, "dem.bin"), dtype=np.float32).reshape(N, N).astype(float)

side_mask = {s: read_mask(f"side_{s}_core_10m.png") for s in ("ch", "fr")}
forest = {s: read_mask(f"{START_MAP[s]['year']}_{s}_forest_core_10m.png") for s in side_mask}
coverage = {s: read_mask(f"{START_MAP[s]['year']}_{s}_coverage_core_10m.png") for s in side_mask}
mask_id = {(s, f): p["mask"] + ("_derived_fr" if s == "fr" else "") for s in side_mask for f, p in projections.items()}
limit = {key: read_mask(f"timberline_{mid}_core_10m.png") & side_mask[key[0]] for key, mid in mask_id.items()}
rows, cols = np.mgrid[0:N, 0:N]

# The gap check.
stats = {"start_map": {s: START_MAP[s]["words"] for s in side_mask},
         "rise_by_2100_m": {"low": rise(RATE_LOW), "main": rise(RATE), "high": rise(RATE_HIGH)}, "sides": {}}
for s in side_mask:
    edge = forest[s] & higher_neighbour_where(~forest[s] & coverage[s] & side_mask[s], heights, True)
    top_quarter = heights >= np.percentile(heights[edge], 75)
    side_stats = {"edge_cells": int(edge.sum()),
                  "edge_height_m": {"median": round(float(np.median(heights[edge]))),
                                    "p75": round(float(np.percentile(heights[edge], 75))),
                                    "max": round(float(heights[edge].max()))},
                  "futures": {}}
    for f in projections:
        limit_mask = limit[(s, f)]
        line = limit_mask & higher_neighbour_where(~limit_mask & side_mask[s], heights, False)
        line_rows, line_cols = rows[line], cols[line]
        edge_rows, edge_cols = rows[edge], cols[edge]
        nearest = np.empty(len(edge_rows), int)
        distance = np.empty(len(edge_rows))
        for a in range(0, len(edge_rows), CHUNK):
            d2 = ((edge_rows[a:a + CHUNK, None] - line_rows[None, :]) ** 2
                  + (edge_cols[a:a + CHUNK, None] - line_cols[None, :]) ** 2)
            nearest[a:a + CHUNK] = d2.argmin(1)
            distance[a:a + CHUNK] = np.sqrt(d2.min(1)) * CELL
        gaps = heights[line_rows[nearest], line_cols[nearest]] - heights[edge]
        by_part = {}
        for part, sel in (("all_edge", np.ones(len(gaps), bool)), ("highest_quarter_of_edge", top_quarter[edge])):
            g = gaps[sel]
            by_part[part] = {
                "cells": int(sel.sum()),
                "gap_m": {"p25": round(float(np.percentile(g, 25))), "median": round(float(np.median(g))),
                          "p75": round(float(np.percentile(g, 75)))},
                "share_already_at_or_above_limit": share_within(g, 0),
                "share_reaching_limit_by_2100": {"low": share_within(g, rise(RATE_LOW)),
                                                 "main": share_within(g, rise(RATE)),
                                                 "high": share_within(g, rise(RATE_HIGH))},
                "distance_to_line_m_median": round(float(np.median(distance[sel]))),
            }
        by_part["limit_line_height_m_median"] = round(float(np.median(heights[line])))
        side_stats["futures"][f] = by_part
    stats["sides"][s] = side_stats
with open(STATS_PATH, "w", encoding="utf-8") as fh:
    json.dump(stats, fh, indent=1, ensure_ascii=False)


# The data.json block. Each cap carries its mask id, period, first year, pathway and model as named fields, so the
# engine never has to read them out of a file name.
def cap_for(future, side):
    projection = projections[future]
    period_key = projection["mask"]
    shared = {"mask": mask_id[(side, future)], "period": projection["period"],
              "first_year": projection["first_year"], "last_year": projection["last_year"],
              "pathway": projection["pathway"], "model": projection["model"], "sources": ["S293", "S260"]}
    if side == "ch":
        return {**shared, "status": projection["status"], "note": "FOEN/BAFU natural upper timberline, Swiss side"}
    return {**shared, "status": derived_fr["periods"][period_key]["status"],
            "note": "Derived by us from the Swiss FOEN model by elevation and aspect; not a published value "
                    "(manifest timberline_derived_fr). Status scenario (Caitlin, 2026-12-07)"}


caps = {f: {"pathway": p["pathway"], "model": p["model"], "ch": cap_for(f, "ch"), "fr": cap_for(f, "fr")}
        for f, p in projections.items()}
data["treeline_climb_scenario"] = {
    "what": "A possible future: young trees creep uphill above the forest edge shown today at the pace measured in "
            "other Alpine valleys, never past the chosen future's forest limit. Not a forecast.",
    "status": "scenario",
    "sources": ["S16", "S51", "S200"],
    "start_year": START_YEAR,
    "end_year": END_YEAR,
    "start_from": {s: START_MAP[s]["words"] for s in ("fr", "ch")},
    "rate_m_per_decade": RATE,
    "rate_low_m_per_decade": RATE_LOW,
    "rate_high_m_per_decade": RATE_HIGH,
    "range_sources": {"low": ["S296"], "high": ["S51"]},
    # Words the scene shows for where the pace and its range come from (About drawer and HUD).
    "rate_study": "Frei et al. 2023, Dischma valley near Davos, 1972 to 2012",
    "rate_sources": ["S16"],
    "range_studies": {"low": "Northern Hemisphere average over 143 sites, Lu et al. 2021",
                      "high": "Becca di Viou, 1974 to 2008, Leonelli et al. 2011"},
    # The low and high above are the ends WE chose (review: forest-2026-12-04-climb-rates.md). Faster paces are
    # published; the scene names them so our range never reads as the published range (check 2026-12-08).
    "range_is": "our choice",
    "faster_published": [
        {"m_per_decade": 35, "words": "the forest line in the French Pyrenees, 1993 to 2010", "sources": ["S302"]},
        {"m_per_decade": 42, "words": "the fastest spot in the Dischma valley study, a local maximum",
         "sources": ["S16"]},
        {"m_per_decade": 32.7, "words": "woody plants across the Alps, a shift of where species grow, not a treeline",
         "sources": ["S297"]},
    ],
    "faster_not_used_because": "they come from another mountain range, a single spot, or species rather than a "
                               "treeline",
    "rise_by_end_m": rise(RATE),
    "rise_by_end_low_m": rise(RATE_LOW),
    "rise_by_end_high_m": rise(RATE_HIGH),
    "same_rate_both_futures": True,
    "caps": caps,
    "gap_check": {f: {s: {"median_gap_m": stats["sides"][s]["futures"][f]["highest_quarter_of_edge"]["gap_m"]["median"],
                          "share_reaching_by_end": stats["sides"][s]["futures"][f]["highest_quarter_of_edge"]
                          ["share_reaching_limit_by_2100"]["main"]}
                      for s in side_mask} for f in projections},
    "gap_check_note": "Highest quarter of each side's start-forest edge cells (start_from); gap to the nearest limit "
                      "line cell. Full numbers in research/findings/2026-12-07-treeline-climb-stats.json",
    "note": "Past rates mix pastures being left and warming (S50, S200, S16, S297); Balme still has a summer herd "
            "(S85). So this is 'the same pace as before', not a climate projection, and never credited to climate "
            "alone. The rate measures scattered trees (the treeline), not mapped forest: the start forest stays as "
            "mapped, new trees are added above it. Same rate in both futures (no source gives a rate per pathway); "
            "only the cap differs. Where each new tree stands is a placeholder.",
    # Shown in the About drawer: the nearest regional record runs against a French-side climb.
    # S200 hedges the cause ("may be attributed") and the 69 m is a mean over all of Haute-Savoie (check 2026-12-08).
    "french_side_caveat": {
        "words": "In the French northern Alps the forest line stopped rising after 1994. Across Haute-Savoie, which "
                 "includes Balme's French side, it fell 69 m on average from 1994 to 2007: a regional average, not "
                 "a measurement at Balme. The study says pressure from tourism may be the cause",
        "sources": ["S200"],
        "note": "So the French-side climb is even more a possible future than the Swiss one. Kept as built "
                "(Caitlin, 2026-12-07: assumptions from the data, not stopping).",
    },
    "computed_by": "data/scripts/treeline_climb.py",
}
data["meta"]["updated"] = datetime.date.today().isoformat()
# Check the format on a copy first; data.json only changes if the check passes.
tmp_path = DATA_PATH + ".tmp"
with open(tmp_path, "w", encoding="utf-8") as fh:
    json.dump(data, fh, indent=2, ensure_ascii=False)
if subprocess.run([sys.executable, os.path.join(ROOT, "data/scripts/validate_data.py"), tmp_path]).returncode != 0:
    os.remove(tmp_path)
    sys.exit("data.json not changed: format check failed")
os.replace(tmp_path, DATA_PATH)

# Draft map: shaded relief, start forest, and each future's limit on each side.
dz_y, dz_x = np.gradient(heights, CELL)
slope = np.arctan(np.hypot(dz_x, dz_y))
aspect = np.arctan2(-dz_x, dz_y)
sun_azimuth, sun_altitude = np.radians(315), np.radians(45)
shade = np.sin(sun_altitude) * np.cos(slope) + np.cos(sun_altitude) * np.sin(slope) * np.cos(sun_azimuth - aspect)
extent = [X0, X0 + N * CELL, Y0 - N * CELL, Y0]
fig, ax = plt.subplots(figsize=(9, 9.6), dpi=150)
ax.imshow(shade, cmap="gray", extent=extent, vmin=-0.2, vmax=1.1)
ax.contour(np.flipud(heights), levels=range(1200, 3700, 200), colors="k", linewidths=0.3, alpha=0.4, extent=extent,
           origin="lower")
forest_image = np.zeros((N, N, 4))
forest_image[forest["ch"] | forest["fr"]] = (0.13, 0.45, 0.2, 0.55)
ax.imshow(forest_image, extent=extent)
ax.contour(np.flipud(side_mask["ch"].astype(float)), levels=[0.5], colors="white", linewidths=0.8, linestyles=":",
           extent=extent, origin="lower")
line_colours = {"action": "red", "usual": "#4b0082"}
for (s, f), limit_mask in limit.items():
    # Draw each limit only on its own side, so the border is not drawn as a limit.
    masked = np.ma.masked_array(limit_mask.astype(float), mask=~side_mask[s])
    ax.contour(np.flipud(masked), levels=[0.5], colors=line_colours[f], linewidths=1.4,
               linestyles="solid" if s == "ch" else "dashed", extent=extent, origin="lower")
ax.plot(*PASS_UTM, marker="^", color="white", markeredgecolor="k", markersize=10)
ax.annotate("Col de Balme", PASS_UTM, xytext=(8, 8), textcoords="offset points", fontsize=9, color="white",
            weight="bold")
ax.text(X0 + 7600, Y0 - 300, "Switzerland", ha="right", fontsize=9, color="white", weight="bold")
ax.text(X0 + 300, Y0 - 500, "France", fontsize=9, color="white", weight="bold")
legend = [Patch(color=(0.13, 0.45, 0.2, 0.7),
                label="Forest the climb starts from (BFS Arealstatistik 2016, held to 2023; IGN OCS GE 2023): measured")]
for f, p in projections.items():
    legend.append(Line2D([], [], color=line_colours[f], lw=1.4,
                         label=f"Limit {p['period']}, {p['pathway']}, Swiss side (FOEN/BAFU, S293): projected"))
for f, p in projections.items():
    legend.append(Line2D([], [], color=line_colours[f], lw=1.4, ls="--",
                         label=f"Limit {p['pathway']}, French side: derived by us from the Swiss model, not published"))
legend.append(Line2D([], [], color="white", lw=0.8, ls=":", label="Border"))
ax.legend(handles=legend, loc="lower left", fontsize=7, framealpha=0.85)
ax.set_title("DRAFT. The forest the climb starts from and the forest limit for each future, 8 x 8 km around "
             "Col de Balme\nLimits: where climate would allow forest (no people, no shrub forest), not where trees "
             "will stand. Contours every 200 m.", fontsize=8)
ax.set_xticks([])
ax.set_yticks([])
fig.tight_layout()
fig.savefig(MAP_PATH)

print(json.dumps(stats, indent=1))

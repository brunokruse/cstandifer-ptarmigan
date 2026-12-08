"""Swiss-side forest in the late 1870s, extracted by us from the swisstopo Siegfried map. Swiss side only.

What: a forest mask for the first Siegfried edition over our box, so the Swiss forest has a state before the 1982
Arealstatistik map. Caitlin approved using the Siegfried map (2026-12-07). This is our automatic reading of map
symbols, not a publisher's outline: read the findings note before using it
(research/findings/2026-12-07-siegfried-forest.md).

Source: swisstopo Siegfried map, WMS layer ch.swisstopo.hiks-siegfried at TIME=1879 (S230, S231, S232). Sheets in the
box and their "data status" year (api3 find on ch.swisstopo.hiks-siegfried, field datenstand, checked 2026-12-07):
  525 bis "Col de Balme" 1878 (south of LV95 N 1 098 000, i.e. the col and everything south of it)
  525 "Finhaut"          1879 (north of that line: the Trient valley, Bois Magnin, most of the forest)
  526 "Martigny", 529 "Orsieres" 1878 (east edge of the box only)
At TIME=1878 sheet 525 is not yet in the service, so 1878 alone would leave the forested strip blank. TIME=1879 shows
every sheet at its first edition. "Data status" is swisstopo's date for the sheet; the survey year printed in the
sheet margin was not read.

Method (all thresholds below, nothing tuned by hand on single places):
 1. Fetch only the Swiss part of the core box from the WMS in LV95 (EPSG:2056) at 1.25 m, then warp to UTM 32N 1 m
    (bilinear) over the same columns as the core grid.
 2. Black ink layer: dark and grey pixels (low colour), which drops the brown contours and the blue water and glaciers.
 3. Forest symbol: on this sheet forest is drawn as small open rings (about 12 to 20 m across) with dots between them,
    inside a dotted edge (S232 legend: open and closed forest symbols). Dots alone are not used, because scree is drawn
    with the same dots. A pixel is a ring centre when, looking out along 16 directions: ink is found between 4 and 10 m
    in at least 13 directions, the centre and the 2 m circle are clear (14 of 16), and the 12.5 to 14 m circle is clear
    in at least 13 directions (so lines, rock hatching and dense stipple fail). Only the best-scoring pixel within
    6 m keeps the centre; then, walking the map top to bottom, a centre is dropped when another kept centre already
    sits in its 8 x 8 m bucket or one of the 8 buckets around it (kept centres end up roughly 8 to 16 m apart).
 4. Rock filter: in rock and cliff areas this map draws contours and hatching in black. Long straight black strokes
    (ink 12 m both ways along a line) are measured per 10 m cell and averaged over 50 m; rings where that share is
    above 0.08 are dropped (rock hatching makes ring look-alikes).
 5. Forest = 10 m cells with at least 2 kept rings within 80 m, in patches holding at least 4 rings. Swiss side only.
 6. near_1m: each 1 m cell takes its 10 m parent cell (the method cannot place an edge better than tens of metres).

Outputs (world/exports/vegetation/): forest_siegfried_1879_ch_<grid>.png, 255 = forest symbols, 0 = not (or France).
Also research/findings/2026-12-07-siegfried-forest.png (map, our mask, 1982 mask) and
research/findings/2026-12-07-siegfried-forest-stats.json. Does not touch manifest.json.
Run: python3 -I world/source/terrain/siegfried_forest.py <scratch dir>   (before data/scripts/swiss_forest_before_1982.py;
the full order is in data/methods.md, "Run order")
Needs numpy, Pillow, matplotlib, curl and GDAL (gdal_translate, gdalwarp) on the path. Downloads about 25 MB once.
"""
import json
import os
import subprocess
import sys

import numpy as np
from PIL import Image
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../.."))
VEG = os.path.join(ROOT, "world/exports/vegetation")
FIND = os.path.join(ROOT, "research/findings")
DEM = os.path.join(ROOT, "world/source/dem-raw/build/core_10m.tif")
YEAR = 1879
MAP_PIXEL_M = 1                 # the map clip is warped to 1 m pixels
FIRST_SWISS_COL = 275           # the Swiss part of the core grid starts at this column (x 341 661)
LV95_BOX = (2562300, 1091200, 2568000, 1099500)  # covers the Swiss part of the core box, in the map's own grid
WMS = ("https://wms.geo.admin.ch/?SERVICE=WMS&REQUEST=GetMap&VERSION=1.3.0&LAYERS=ch.swisstopo.hiks-siegfried"
       f"&STYLES=&TIME={YEAR}&CRS=EPSG:2056&BBOX={','.join(map(str, LV95_BOX))}&WIDTH=4560&HEIGHT=6640&FORMAT=image/png")
INK_ON, INK_OFF = 110, 60       # ink layer 0..255: above = ink, below = clear paper
RING_ON, RING_OUT, RING_IN = 13, 13, 14   # of 16 directions, see step 3
PEAK_RADIUS_PX = 6              # step 3: a ring centre is the best score within this many pixels
BUCKET_PX = 8                   # step 3: one kept centre per bucket of this many pixels and its neighbours
LINE_MAX = 0.08                 # step 4
RING_RADIUS_CELLS = 8           # step 5: count rings within this many 10 m cells (80 m)
MIN_RINGS, PATCH_RINGS = 2, 4   # step 5
PAD = 16                        # padding (pixels) so the direction checks can look past the clip edge

with open(os.path.join(VEG, "manifest.json"), encoding="utf-8") as fh:
    GRIDS = json.load(fh)["grids"]
CORE, NEAR = GRIDS["core_10m"], GRIDS["near_1m"]
CORE_CELLS, CORE_CELL_M = CORE["cells"], CORE["cell_m"]
PX_PER_CELL = CORE_CELL_M // MAP_PIXEL_M
# The Swiss part of the core grid in map pixels: from FIRST_SWISS_COL to the east edge, all rows.
X0 = CORE["top_left_utm32n"][0] + FIRST_SWISS_COL * CORE_CELL_M
Y0 = CORE["top_left_utm32n"][1]
NX = (CORE_CELLS - FIRST_SWISS_COL) * PX_PER_CELL
NY = CORE_CELLS * PX_PER_CELL


def run(*command):
    subprocess.run(list(command), check=True)


def read_mask(name):
    with Image.open(os.path.join(VEG, name)) as image:
        return np.array(image) > 0


def save(mask, name):
    Image.fromarray(np.where(mask, 255, 0).astype(np.uint8), mode="L").save(os.path.join(VEG, name), optimize=True)


def at(padded, dy, dx):
    # The padded layer shifted by (dy, dx) pixels, cut back to the clip's size.
    return padded[PAD + dy:PAD + dy + NY, PAD + dx:PAD + dx + NX]


def step(radius, angle):
    # The pixel offset (dy, dx) at this radius and angle.
    return int(round(radius * np.sin(angle))), int(round(radius * np.cos(angle)))


def disc_sum(values, radius):
    # Sum over a disc of `radius` cells around each cell, zeros past the edge.
    out = np.zeros_like(values, dtype=np.float32)
    padded = np.pad(values.astype(np.float32), radius)
    h, w = values.shape
    for dy in range(-radius, radius + 1):
        for dx in range(-radius, radius + 1):
            if dy * dy + dx * dx <= radius * radius:
                out += padded[radius + dy:radius + dy + h, radius + dx:radius + dx + w]
    return out


def hectares(mask):
    return round(float(mask.sum()) / 100, 1)


if len(sys.argv) < 2:
    sys.exit("usage: python3 -I siegfried_forest.py <scratch dir>")
TMP = os.path.abspath(sys.argv[1])
os.makedirs(TMP, exist_ok=True)

# 1. Map clip --------------------------------------------------------------------------------------------------
png = os.path.join(TMP, f"siegfried_{YEAR}_lv95.png")
if not os.path.exists(png):
    run("curl", "-s", "-f", "-o", png, WMS)
lv95 = os.path.join(TMP, "siegfried_lv95.tif")
utm = os.path.join(TMP, "siegfried_utm_1m.tif")
raw = os.path.join(TMP, "siegfried_utm_1m.bin")
x0, y0, x1, y1 = LV95_BOX
run("gdal_translate", "-q", "-a_srs", "EPSG:2056", "-a_ullr", str(x0), str(y1), str(x1), str(y0),
    "-b", "1", "-b", "2", "-b", "3", png, lv95)
run("gdalwarp", "-q", "-overwrite", "-t_srs", "EPSG:32632", "-r", "bilinear",
    "-te", str(X0), str(Y0 - NY), str(X0 + NX), str(Y0), "-ts", str(NX), str(NY), lv95, utm)
run("gdal_translate", "-q", "-of", "ENVI", utm, raw)
rgb = np.fromfile(raw, np.uint8).reshape(NY, NX, 3)  # ENVI from GDAL: pixel interleaved

# 2. Black ink -----------------------------------------------------------------------------------------------
colour = rgb.astype(np.float32)
mean, chroma = colour.mean(2), colour.max(2) - colour.min(2)
ink = (np.clip((210 - mean) / 90, 0, 1) * np.clip((80 - chroma) / 40, 0, 1) * 255).astype(np.uint8)
on, off = ink > INK_ON, ink < INK_OFF
del colour, mean, chroma
on_padded = np.pad(on, PAD)
off_padded = np.pad(off, PAD, constant_values=True)

# 3. Ring centres --------------------------------------------------------------------------------------------
n_on = np.zeros((NY, NX), np.int8)
n_out = np.zeros_like(n_on)
n_in = np.zeros_like(n_on)
for angle in np.arange(16) * 2 * np.pi / 16:
    hit = np.zeros((NY, NX), bool)
    for radius in range(4, 11):
        hit |= at(on_padded, *step(radius, angle))
    n_on += hit
    n_out += at(off_padded, *step(12.5, angle)) & at(off_padded, *step(14, angle))
    n_in += at(off_padded, *step(2, angle))
ok = (n_on >= RING_ON) & (n_out >= RING_OUT) & (n_in >= RING_IN) & off
score = np.where(ok, n_on.astype(np.float32) + n_out + n_in, 0)
del n_on, n_out, n_in, ok
# The best score within PEAK_RADIUS_PX pixels of each pixel.
peak = score.copy()
for dy in range(-PEAK_RADIUS_PX, PEAK_RADIUS_PX + 1):
    for dx in range(-PEAK_RADIUS_PX, PEAK_RADIUS_PX + 1):
        peak = np.maximum(peak, np.roll(np.roll(score, dy, 0), dx, 1))
candidates = sorted(zip(*np.nonzero((score > 0) & (score >= peak))))
# Walking top to bottom: keep a centre only if no kept centre is in its bucket or the 8 buckets around it.
rings, taken = [], set()
for y, x in candidates:
    bucket = (y // BUCKET_PX, x // BUCKET_PX)
    if any((bucket[0] + i, bucket[1] + j) in taken for i in (-1, 0, 1) for j in (-1, 0, 1)):
        continue
    taken.add(bucket)
    rings.append((y, x))
rings = np.array(rings)
del score, peak

# 4. Rock filter: long black strokes ------------------------------------------------------------------------
line = np.zeros((NY, NX), bool)
for angle in np.arange(12) * np.pi / 12:
    stroke = on.copy()
    for d in (-12, -8, -4, 4, 8, 12):
        stroke &= at(on_padded, *step(d, angle))
    line |= stroke
# Share of stroke pixels per 10 m cell, then averaged over 5 cells (50 m) around each cell.
line_cell = line.reshape(CORE_CELLS, PX_PER_CELL, NX // PX_PER_CELL, PX_PER_CELL).mean((1, 3))
cells_in_disc = disc_sum(np.ones_like(line_cell), 5)
line_share = disc_sum(line_cell, 5) / cells_in_disc
rock = line_share[rings[:, 0] // PX_PER_CELL, rings[:, 1] // PX_PER_CELL] > LINE_MAX
kept = rings[~rock]

# 5. Ring density -> forest cells, then patches ----------------------------------------------------------------
side = read_mask("side_ch_core_10m.png")
rings_per_cell = np.zeros((CORE_CELLS, CORE_CELLS), np.float32)
np.add.at(rings_per_cell, (kept[:, 0] // PX_PER_CELL, FIRST_SWISS_COL + kept[:, 1] // PX_PER_CELL), 1)
forest = (disc_sum(rings_per_cell, RING_RADIUS_CELLS) >= MIN_RINGS) & side
# Label 4-connected patches, then keep the patches holding at least PATCH_RINGS rings.
patch = np.zeros((CORE_CELLS, CORE_CELLS), np.int32)
patch_count = 0
for start_y, start_x in zip(*np.nonzero(forest)):
    if patch[start_y, start_x]:
        continue
    patch_count += 1
    patch[start_y, start_x] = patch_count
    stack = [(start_y, start_x)]
    while stack:
        y, x = stack.pop()
        for yy, xx in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
            if 0 <= yy < CORE_CELLS and 0 <= xx < CORE_CELLS and forest[yy, xx] and not patch[yy, xx]:
                patch[yy, xx] = patch_count
                stack.append((yy, xx))
rings_per_patch = np.bincount(patch.ravel(), weights=rings_per_cell.ravel(), minlength=patch_count + 1)
good = rings_per_patch >= PATCH_RINGS
good[0] = False
forest = good[patch]

# 6. Save ------------------------------------------------------------------------------------------------------
save(forest, f"forest_siegfried_{YEAR}_ch_core_10m.png")
# near_1m: the core cells under the near box, each 10 m cell -> 10 x 10 one-metre cells.
near_row0 = (CORE["y_max_m_from_pass"] - NEAR["y_max_m_from_pass"]) // CORE_CELL_M
near_col0 = (NEAR["x_min_m_from_pass"] - CORE["x_min_m_from_pass"]) // CORE_CELL_M
near_cells_in_core = NEAR["cells"] * NEAR["cell_m"] // CORE_CELL_M
near_per_core = CORE_CELL_M // NEAR["cell_m"]
near_box = forest[near_row0:near_row0 + near_cells_in_core, near_col0:near_col0 + near_cells_in_core]
near = np.repeat(np.repeat(near_box, near_per_core, 0), near_per_core, 1)
near &= read_mask("side_ch_near_1m.png")
save(near, f"forest_siegfried_{YEAR}_ch_near_1m.png")

# 7. Check against the 1982 Arealstatistik mask the scene uses -------------------------------------------------
dem_raw = os.path.join(TMP, "dem_core.bin")
run("gdal_translate", "-q", "-of", "ENVI", "-ot", "Float32", DEM, dem_raw)
dem = np.fromfile(dem_raw, np.float32).reshape(CORE_CELLS, CORE_CELLS)
dem[dem < -1000] = np.nan
forest_1982 = read_mask("1982_ch_forest_core_10m.png") & side


def elevation_stats(mask):
    z = dem[mask & ~np.isnan(dem)]
    return {"median_m": round(float(np.median(z))), "p95_m": round(float(np.percentile(z, 95))),
            "p99_m": round(float(np.percentile(z, 99))), "max_m": round(float(z.max()))}


both = forest & forest_1982
stats = {
    "made_by": "world/source/terrain/siegfried_forest.py", "map_time": YEAR,
    "rings_found": int(len(rings)), "rings_dropped_as_rock": int(rock.sum()), "rings_kept": int(len(kept)),
    "siegfried": {"area_ha_core_box": hectares(forest), "area_ha_near_box": round(float(near.sum()) / 10000, 1),
                  **elevation_stats(forest)},
    "arealstatistik_1982": {"area_ha_core_box": hectares(forest_1982), **elevation_stats(forest_1982)},
    "overlap_ha": hectares(both), "share_of_siegfried_in_1982_forest": round(both.sum() / forest.sum(), 2),
    "share_of_1982_in_siegfried_forest": round(both.sum() / forest_1982.sum(), 2),
    "iou": round(both.sum() / (forest | forest_1982).sum(), 2),
    "siegfried_only_ha": hectares(forest & ~forest_1982), "only_1982_ha": hectares(forest_1982 & ~forest),
}
with open(os.path.join(FIND, "2026-12-07-siegfried-forest-stats.json"), "w") as fh:
    json.dump(stats, fh, indent=1)
print(json.dumps(stats, indent=1))

# 8. Picture: map clip, our mask with the rings it used, the 1982 mask ---------------------------------------
# Core cells shown: rows 0 to 330, columns 450 to the east edge, the Trient side, where all the forest is.
r0, r1, c0, c1 = 0, 330, 450, CORE_CELLS
clip = rgb[r0 * PX_PER_CELL:r1 * PX_PER_CELL, (c0 - FIRST_SWISS_COL) * PX_PER_CELL:(c1 - FIRST_SWISS_COL) * PX_PER_CELL]
extent = [c0, c1, r1, r0]
fig, axs = plt.subplots(1, 3, figsize=(18, 6.6), dpi=110)
axs[0].imshow(clip, extent=extent)
axs[0].set_title(f"Siegfried map, first editions (swisstopo, TIME={YEAR}):\nsheet 525 Finhaut 1879 above the line, "
                 "525 bis Col de Balme 1878 below", fontsize=9, loc="left")
panels = ((axs[1], forest, (0.05, 0.40, 0.15),
           f"Our extraction: forest symbols ({hectares(forest)} ha)\n"
           f"dots: rings used ({len(kept)}); crosses: rings dropped as rock ({int(rock.sum())})"),
          (axs[2], forest_1982, (0.10, 0.25, 0.55),
           f"Arealstatistik 1982 forest, 100 m points ({hectares(forest_1982)} ha)\n"
           f"outline: our 1879 extraction; overlap {hectares(both)} ha"))
for ax, mask, rgb_colour, title in panels:
    ax.imshow(clip, extent=extent, alpha=0.35)
    overlay = np.zeros((CORE_CELLS, CORE_CELLS, 4))
    overlay[mask] = (*rgb_colour, 0.6)
    ax.imshow(overlay[r0:r1, c0:c1], extent=extent, interpolation="nearest")
    ax.set_title(title, fontsize=9, loc="left")


def in_view(points):
    return (points[:, 0] < r1 * PX_PER_CELL) & (FIRST_SWISS_COL * PX_PER_CELL + points[:, 1] >= c0 * PX_PER_CELL)


kept_shown, dropped_shown = kept[in_view(kept)], rings[rock][in_view(rings[rock])]
axs[1].plot(FIRST_SWISS_COL + kept_shown[:, 1] / PX_PER_CELL, kept_shown[:, 0] / PX_PER_CELL, ".", color="magenta",
            ms=3)
axs[1].plot(FIRST_SWISS_COL + dropped_shown[:, 1] / PX_PER_CELL, dropped_shown[:, 0] / PX_PER_CELL, "x", color="red",
            ms=3)
axs[2].contour(np.arange(c0, c1), np.arange(r0, r1), forest[r0:r1, c0:c1].astype(float), levels=[0.5], colors="k",
               linewidths=0.8)
for ax in axs:
    ax.set_xlim(c0, c1)
    ax.set_ylim(r1, r0)
    ax.set_xticks([])
    ax.set_yticks([])
fig.suptitle("Swiss-side forest on the Siegfried map vs Arealstatistik 1982, north-east of Col de Balme "
             f"({(c1 - c0) * 10 / 1000:.1f} x {(r1 - r0) * 10 / 1000:.1f} km). Our automatic reading of map symbols: "
             "edges good to tens of metres at best.", fontsize=10)
fig.subplots_adjust(left=0.01, right=0.99, bottom=0.02, top=0.85, wspace=0.03)
out = os.path.join(FIND, "2026-12-07-siegfried-forest.png")
fig.savefig(out)
print("wrote", out)

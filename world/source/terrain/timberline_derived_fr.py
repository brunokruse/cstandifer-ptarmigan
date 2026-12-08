"""French-side forest limit, derived by us from the Swiss FOEN/BAFU timberline model by elevation and aspect.

Not a published value. BAFU (S293, layer description S260) only covers Switzerland. Caitlin (2026-12-07): trees climb
on the French side too, with the limit taken "from similar data as the swiss side", by elevation and the way a slope
faces. So we learn, on the Swiss side of the core box, how high the BAFU limit sits for each slope direction, and draw
that height on the French side.

Steps
 1. Ground height: core_10m.tif. Slope direction (aspect) from that DEM after a light blur (Gaussian, sigma 25 m).
    Why the blur: BAFU built its model on DHM25, a 25 m terrain model (S260), so slope directions at 25 m scale are
    the ones it saw; a raw 10 m aspect flips from cell to cell and gives a jagged line.
 2. Swiss side only, for each period: split cells into 8 slope directions (N, NE, ... NW, 45 degrees each). In each,
    the limit height is the one height that best separates "below the BAFU limit" from "above it" (the fewest cells
    on the wrong side). A sector keeps the all-directions height if it has under 300 cells within 150 m of it.
 3. Check before use: fit on one half of the Swiss side, test on the other (east vs west, north vs south). Agreement =
    share of test cells put on the same side of the line as BAFU, over all cells and over the cells within 150 m of
    the limit (the only ones where it is not obvious). Same check without aspect, to see if aspect earns its place.
    Slope steepness: limit height fitted separately for gentle (under 25 degrees) and steep cells, per sector.
 4. On the French side: the limit height slides smoothly between sector centres (no step at a sector border), and on
    near-flat ground (under 5 degrees), where a slope direction means little, it blends toward the all-directions
    height. Cell is "below the limit" when its ground is lower than that height.
 5. near_1m grid: the limit height from the 10 m grid is resampled smoothly (bilinear) and compared with the 1 m
    ground, so the edge follows the 1 m terrain without new 1 m aspect noise.

Outputs (world/exports/vegetation/): timberline_<period>_derived_fr_<grid>.png, 255 = below the derived limit on the
French side, 0 = above it or in Switzerland. Adds the "timberline_derived_fr" block to manifest.json and writes the
fit and check numbers to research/findings/2026-12-07-timberline-derived-fr.json.
Run order: after timberline_potential.py (reads its masks); the full order is in data/methods.md, "Run order".
Run: python3 world/source/terrain/timberline_derived_fr.py <scratch dir>
Needs numpy, Pillow and GDAL's gdal_translate on the path.
"""
import json, os, subprocess, sys
import numpy as np
from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../.."))
VEG = os.path.join(ROOT, "world/exports/vegetation")
MANIFEST_PATH = os.path.join(VEG, "manifest.json")
DEM = {"core_10m": "world/source/dem-raw/build/core_10m.tif", "near_1m": "world/source/dem-raw/build/near_1m.tif"}
PERIODS = {  # period key in the timberline_potential block -> label
    "1981-2010": "1981-2010 climate",
    "2070-2099_rcp26": "2070-2099, RCP2.6",
    "2070-2099_rcp85": "2070-2099, RCP8.5",
}
SECTORS = ["N", "NE", "E", "SE", "S", "SW", "W", "NW"]
BLUR_M = 25        # sigma of the DEM blur before aspect (BAFU input DEM is 25 m, S260)
NEAR_M = 150       # "close to the limit" band for the check, and for the minimum-cells rule
MIN_NEAR = 300     # a sector needs this many cells near the limit to get its own height
FLAT_DEG = 5       # below this slope, blend toward the all-directions height
STEEP_DEG = 25     # gentle vs steep split for the slope check

if len(sys.argv) < 2:
    sys.exit("usage: timberline_derived_fr.py <scratch dir>")
TMP = os.path.abspath(sys.argv[1])
os.makedirs(TMP, exist_ok=True)

with open(MANIFEST_PATH, encoding="utf-8") as fh:
    manifest = json.load(fh)
# Each grid as (cells across, cell size in m, top-left x, top-left y in UTM 32N), from the manifest.
GRIDS = {name: (g["cells"], g["cell_m"], *g["top_left_utm32n"]) for name, g in manifest["grids"].items()}


def read_dem(grid):
    n = GRIDS[grid][0]
    out = os.path.join(TMP, f"dem_{grid}.bin")
    subprocess.run(["gdal_translate", "-q", "-of", "ENVI", "-ot", "Float32", os.path.join(ROOT, DEM[grid]), out],
                   check=True)
    return np.fromfile(out, dtype=np.float32).reshape(n, n).astype(np.float64)


def mask(name):
    with Image.open(os.path.join(VEG, name)) as image:
        return np.array(image) > 127


def blur(a, sigma_cells):
    # Separable Gaussian blur, edges padded with the edge value.
    r = int(3 * sigma_cells)
    x = np.arange(-r, r + 1)
    k = np.exp(-x ** 2 / (2 * sigma_cells ** 2))
    k /= k.sum()
    p = np.pad(a, r, mode="edge")
    p = np.apply_along_axis(lambda v: np.convolve(v, k, "valid"), 0, p)
    return np.apply_along_axis(lambda v: np.convolve(v, k, "valid"), 1, p)


def aspect_slope(z, cell):
    # Aspect = the compass direction the slope faces (downhill), degrees clockwise from grid north.
    # Rows run north to south, so d/drow is a southward gradient. UTM grid north is about 1.4 degrees off true
    # north here: far below the 45 degree sectors, ignored.
    gy, gx = np.gradient(blur(z, BLUR_M / cell), cell)
    asp = (np.degrees(np.arctan2(-gx, gy)) + 360) % 360
    return asp, np.degrees(np.arctan(np.hypot(gx, gy)))


def best_height(z, below):
    # The height that puts the fewest cells on the wrong side ("below" cells under it, the rest over it).
    # If several heights tie, take the middle of the tie.
    o = np.argsort(z)
    zs, bs = z[o], below[o]
    n_below_under = np.concatenate([[0], np.cumsum(bs)])
    n_above_under = np.concatenate([[0], np.cumsum(~bs)])
    right = n_below_under + (n_above_under[-1] - n_above_under)
    ks = np.nonzero(right == right.max())[0]
    k = (ks[0] + ks[-1]) // 2
    lo = zs[max(k - 1, 0)]
    hi = zs[min(k, len(zs) - 1)]
    return float((lo + hi) / 2)


def fit(z, sector, sel, below, by_aspect=True):
    # Returns (height per sector, all-directions height, cells near the limit per sector).
    t0 = best_height(z[sel], below[sel])
    t = np.full(8, t0)
    near = np.zeros(8, dtype=int)
    for i in range(8):
        s = sel & (sector == i)
        near[i] = int((s & (np.abs(z - t0) < NEAR_M)).sum())
        if by_aspect and near[i] >= MIN_NEAR:
            t[i] = best_height(z[s], below[s])
    return t, t0, near


def limit_height(t, t0, asp, slope):
    # Slide between sector centres (0, 45, ... 315 degrees), then blend to t0 on near-flat ground.
    a = asp / 45
    i0 = np.floor(a).astype(int) % 8
    f = a - np.floor(a)
    th = t[i0] * (1 - f) + t[(i0 + 1) % 8] * f
    w = np.clip(slope / FLAT_DEG, 0, 1)
    return w * th + (1 - w) * t0


def to_near(a10):
    # Bilinear resample of a core_10m field onto the near_1m grid (cell centres).
    n1, c1, x1, y1 = GRIDS["near_1m"]
    n10, c10, x10, y10 = GRIDS["core_10m"]
    centres = np.arange(n1) + 0.5
    col = (x1 + centres * c1 - x10) / c10 - 0.5
    row = (y10 - (y1 - centres * c1)) / c10 - 0.5
    c0 = np.floor(col).astype(int); fc = col - c0
    r0 = np.floor(row).astype(int); fr = row - r0
    A = a10[np.ix_(r0, c0)]; B = a10[np.ix_(r0, c0 + 1)]
    C = a10[np.ix_(r0 + 1, c0)]; D = a10[np.ix_(r0 + 1, c0 + 1)]
    fc = fc[None, :]; fr = fr[:, None]
    return (A * (1 - fc) + B * fc) * (1 - fr) + (C * (1 - fc) + D * fc) * fr


def save(m, name):
    Image.fromarray(np.where(m, 255, 0).astype(np.uint8)).save(os.path.join(VEG, name), optimize=True)


def edge_cells(m, side):
    # Cells on the mask edge (4-neighbours), not counting the border with the other country.
    e = np.zeros_like(m)
    for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        nb = np.roll(np.roll(m, dy, 0), dx, 1)
        nside = np.roll(np.roll(side, dy, 0), dx, 1)
        e |= m & ~nb & nside
    return e & side


CORE_CELLS, CORE_CELL_M = GRIDS["core_10m"][:2]
z = read_dem("core_10m")
asp, slope = aspect_slope(z, CORE_CELL_M)
# Sector i is centred on i x 45 degrees (N = 0), so a cell joins the nearest centre: round, not floor.
# limit_height (above) uses floor on purpose: it slides between the two centres on either side of the cell.
sector = np.round(asp / 45).astype(int) % 8
ch, fr = mask("side_ch_core_10m.png"), mask("side_fr_core_10m.png")
rows, cols = np.mgrid[0:CORE_CELLS, 0:CORE_CELLS]
halves = {
    "west_vs_east": (cols < np.median(cols[ch]), cols >= np.median(cols[ch])),
    "north_vs_south": (rows < np.median(rows[ch]), rows >= np.median(rows[ch])),
}

z_near = read_dem("near_1m")
fr_near = mask("side_fr_near_1m.png")
stats = {"settings": {"dem_blur_sigma_m": BLUR_M, "near_limit_band_m": NEAR_M, "min_cells_near_limit": MIN_NEAR,
                      "flat_below_deg": FLAT_DEG, "steep_from_deg": STEEP_DEG},
         "swiss_cells_by_sector": {SECTORS[i]: int((ch & (sector == i)).sum()) for i in range(8)},
         "french_cells_by_sector": {SECTORS[i]: int((fr & (sector == i)).sum()) for i in range(8)},
         "periods": {}}

for period, label in PERIODS.items():
    below = mask(f"timberline_{period}_core_10m.png")
    t, t0, near = fit(z, sector, ch, below)
    ps = {"label": label,
          "limit_m_all_directions": round(t0),
          "limit_m_by_sector": {SECTORS[i]: round(t[i]) for i in range(8)},
          "swiss_cells_near_limit_by_sector": {SECTORS[i]: int(near[i]) for i in range(8)}}

    # Check: fit on one half, test on the other, with and without aspect.
    checks = {}
    for split, (a, b) in halves.items():
        for name, fit_on, test_on in ((f"{split}: fit first, test second", a, b),
                                      (f"{split}: fit second, test first", b, a)):
            row = {}
            for use_aspect in (True, False):
                tt, tt0, _ = fit(z, sector, ch & fit_on, below, use_aspect)
                pred = z < (limit_height(tt, tt0, asp, slope) if use_aspect else tt0)
                test = ch & test_on
                close = test & (np.abs(z - tt0) < NEAR_M)
                key = "with_aspect" if use_aspect else "elevation_only"
                row[key] = {"all_cells": round(float(np.mean(pred[test] == below[test])), 3),
                            "cells_near_limit": round(float(np.mean(pred[close] == below[close])), 3),
                            "n_near": int(close.sum())}
            checks[name] = row
    ps["check_split_halves"] = checks

    # Slope steepness check: per sector, the limit for gentle vs steep cells.
    sl = {}
    for i in range(8):
        r = {}
        for key, s in (("gentle", slope < STEEP_DEG), ("steep", slope >= STEEP_DEG)):
            sel = ch & (sector == i) & s
            r[key] = round(best_height(z[sel], below[sel])) if (sel & (np.abs(z - t0) < NEAR_M)).sum() >= MIN_NEAR \
                else None
        sl[SECTORS[i]] = r
    ps["slope_check_limit_m"] = sl

    # Whole Swiss side with the full fit, as drawn (sector heights slid smoothly): agreement with BAFU.
    lim = limit_height(t, t0, asp, slope)
    pred = z < lim
    close = ch & (np.abs(z - t0) < NEAR_M)
    ps["fit_on_all_swiss"] = {"all_cells": round(float(np.mean(pred[ch] == below[ch])), 3),
                              "cells_near_limit": round(float(np.mean(pred[close] == below[close])), 3)}
    # Edge roughness: edge cells per km2 below the limit, BAFU on the Swiss side vs ours on the French side.
    der_core = fr & pred
    ps["edge_cells_per_km2_below"] = {
        "bafu_swiss": round(float(edge_cells(below & ch, ch).sum() / ((below & ch).sum() / 1e4)), 1),
        "derived_french": round(float(edge_cells(der_core, fr).sum() / (der_core.sum() / 1e4)), 1)}
    cell_ha = CORE_CELL_M * CORE_CELL_M / 1e4
    ps["area_below_limit_ha_core_box"] = {"bafu_swiss": round(float((below & ch).sum()) * cell_ha, 1),
                                          "derived_french": round(float(der_core.sum()) * cell_ha, 1)}

    save(der_core, f"timberline_{period}_derived_fr_core_10m.png")
    save(fr_near & (z_near < to_near(lim)), f"timberline_{period}_derived_fr_near_1m.png")
    stats["periods"][period] = ps

with open(os.path.join(ROOT, "research/findings/2026-12-07-timberline-derived-fr.json"), "w") as f:
    json.dump(stats, f, indent=1, ensure_ascii=False)



def period_entry(period):
    # One period of the manifest block. Only the 2070-2099 futures are shown; the past climate is for checks only.
    entry = {"label": PERIODS[period]}
    if period.startswith("2070"):
        entry["status"] = "scenario"
    else:
        entry["status"] = "placeholder"
        entry["note"] = "Past climate, for comparison and checks only; not meant for display"
    entry["limit_m_by_sector"] = stats["periods"][period]["limit_m_by_sector"]
    entry["limit_m_all_directions"] = stats["periods"][period]["limit_m_all_directions"]
    swiss = manifest["timberline_potential"]["periods"][period]
    if "pathway" in swiss:
        entry["pathway"] = swiss["pathway"]
        entry["model"] = swiss["model"]
    return entry


manifest["timberline_derived_fr"] = {
    "what": "French-side forest limit derived by us from the Swiss FOEN model by elevation and aspect; not a "
            "published value. For each slope direction, the height of the BAFU limit on the Swiss side of the core "
            "box, drawn on the French side. Same meaning as the Swiss line: where climate would allow forest, "
            "no people, no shrub forest. Not where trees stand.",
    "made_by": "world/source/terrain/timberline_derived_fr.py",
    "sources": ["S293", "S260"],
    "derived_from": "timberline_potential",
    "files": "timberline_<period>_derived_fr_<grid>.png (255 = below the derived limit, French side only); "
             "Swiss side: use the BAFU masks in timberline_potential",
    "status": "scenario",
    # Caitlin's decision, recorded here where the block is made, so any run order keeps the right label.
    "status_note": "Scenario (Caitlin, 2026-12-07). Not 'projected': no published model covers the French side; "
                   "this is our transfer of a Swiss projection across the border.",
    "method": "Aspect from core_10m.tif blurred with a 25 m Gaussian (BAFU used the 25 m DHM25, S260). 8 sectors; "
              "per sector the height that best separates BAFU below-limit from above-limit Swiss cells. On the "
              "French side the height slides smoothly between sector centres and blends to the all-directions "
              "height under 5 degrees of slope. near_1m: the 10 m limit height resampled bilinearly, compared with "
              "the 1 m ground. Slope steepness left out (changed the height by less than about 25 m). Assumes the "
              "French slopes have the same climate for a given height and aspect as the Swiss slopes a few km "
              "away; BAFU also uses July rain, snow-free days and bedrock (S260), which we do not transfer. "
              "Details and the split-half check: research/findings/2026-12-07-timberline-derived-fr.json.",
    "periods": {period: period_entry(period) for period in PERIODS},
}
with open(MANIFEST_PATH, "w", encoding="utf-8") as fh:
    json.dump(manifest, fh, indent=1, ensure_ascii=False)
print(json.dumps(stats, indent=1))

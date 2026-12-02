# How far below solid rock each spot is, for sorting scree (geology review section 12d: "Below rock" = downhill
# distance from the nearest rock cell, or from ground of 40 degrees or more). Loose stones come from the rock above
# them, so near the rock they are small and toward the toe of the scree they are bigger (review 11a, 12c).
#
# Works on a 2 m grid over the near area (2.5 x 2.5 km around the pass). Starting from every rock cell (map values 3,
# 4 and 6) and every cell of 40 degrees or more, it spreads outward step by step, carrying the source's height, up to
# MAX_M. A cell counts as "below" a source only if it lies lower than it. Distances are in whole metres, 255 = not
# below any rock within MAX_M.
#
# Input: world/exports/terrain_heights/ground_near_1m.png and near_1m.u16. Output: below_rock_near_2m.png.
# Run from the project folder after ground_types.py: python3 world/source/terrain/below_rock.py
import json
import numpy as np
from PIL import Image

OUT = "world/exports/terrain_heights"
STEP = 2          # metres per cell of the output
MAX_M = 200       # how far to look
STEEP_DEG = 40

ground = np.array(Image.open(f"{OUT}/ground_near_1m.png"))
info = json.load(open(f"{OUT}/info.json"))
near = next(g for g in info["grids"] if g["name"] == "near_1m")
n = near["cells"]
raw = np.fromfile(f"{OUT}/{near['file']}", np.uint16).reshape(n, n).astype(np.float64)
height = near["min_m"] + raw / 65535 * (near["max_m"] - near["min_m"])
gy, gx = np.gradient(height, near["cell_m"])
slope = np.degrees(np.arctan(np.hypot(gx, gy)))

# Down to the 2 m grid: a cell is a source if any of its 1 m cells is rock or steep.
m = n // STEP
src = (np.isin(ground, [3, 4, 6]) | (slope >= STEEP_DEG)).reshape(m, STEP, m, STEP).any(axis=(1, 3))
h = height.reshape(m, STEP, m, STEP).mean(axis=(1, 3))

dist = np.where(src, 0.0, np.inf)
src_h = np.where(src, h, -np.inf)
diag = STEP * 2 ** 0.5
for _ in range(int(MAX_M / STEP)):
    changed = False
    for dy, dx, step in ((1, 0, STEP), (-1, 0, STEP), (0, 1, STEP), (0, -1, STEP),
                         (1, 1, diag), (1, -1, diag), (-1, 1, diag), (-1, -1, diag)):
        nd = np.full_like(dist, np.inf)
        nh = np.full_like(src_h, -np.inf)
        ys = slice(max(dy, 0), m + min(dy, 0)); yd = slice(max(-dy, 0), m + min(-dy, 0))
        xs = slice(max(dx, 0), m + min(dx, 0)); xd = slice(max(-dx, 0), m + min(-dx, 0))
        nd[yd, xd] = dist[ys, xs] + step
        nh[yd, xd] = src_h[ys, xs]
        better = (nd < dist) & (nd <= MAX_M) & (h < nh)  # only spread downhill of the source
        if better.any():
            changed = True
            dist[better] = nd[better]
            src_h[better] = nh[better]
    if not changed:
        break

out = np.where(np.isfinite(dist), np.minimum(dist, 254), 255).astype(np.uint8)
Image.fromarray(out).save(f"{OUT}/below_rock_near_2m.png", optimize=True)
below = (out > 0) & (out < 255)
print("cells below rock:", round(below.mean() * 100, 1), "% of the near area; sources:", round(src.mean() * 100, 1), "%")

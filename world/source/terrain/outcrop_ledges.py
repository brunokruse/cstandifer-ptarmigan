# Rock ledges: a height offset that turns the slope into steps where the land-cover map says solid rock
# (Caitlin, 2026-12-01, chose option C, starting with A: "the ground itself raised into ledges"; geology review
# section 12: at Balme formations are mostly bedrock ledges and steps belonging to the slope).
#
# A LOOK built on real data: WHERE comes from the map (swissTLM3D Fels and Fels locker, values 3 and 4; French bare
# ground of 40 degrees or more by our rule, value 6); the step shape is a look, not survey data.
#
# How: inside the rock, the height is snapped to treads every STEP_M metres of height, with short steep risers between
# them, then raised a little so the rock stands out of the slope. Because the steps follow height, they run along the
# contours by themselves. The offset (stepped height minus real height, plus the lift) fades to 0 toward the rock
# area's edge over FADE_M, through a wobbly blurred mask, so the edge looks natural and meets the turf smoothly.
#
# Output: world/exports/terrain_heights/outcrop_ledges_near_2m.png (8 bit, 2 m cells) and outcrop_ledges_near_2m.json. The game adds it to the near ground and to heightAt.
# Run from the project folder after ground_types.py: python3 world/source/terrain/outcrop_ledges.py
import json
import numpy as np
from PIL import Image

OUT = "world/exports/terrain_heights"
STEP_M = 1.5      # smallest step height (a look)
TREAD_M = 6.0     # rough width of each tread across the slope, in metres (a look)
RISER = 0.25      # share of each step that is the steep riser (the rest is the gentle tread)
LIFT_M = 0.8      # how far the rock stands out of the slope at its middle (a look)
FADE_M = 6        # fade to nothing over this distance inside the rock edge
MAX_M = 3.0       # offsets are clipped to +/- this

ground = np.array(Image.open(f"{OUT}/ground_near_1m.png"))
info = json.load(open(f"{OUT}/info.json"))
near = next(g for g in info["grids"] if g["name"] == "near_1m")
n = near["cells"]
raw = np.fromfile(f"{OUT}/{near['file']}", np.uint16).reshape(n, n).astype(np.float64)
height = near["min_m"] + raw / 65535 * (near["max_m"] - near["min_m"])

rock = np.isin(ground, [3, 4, 6]).astype(np.float64)


def blur(a, r):
    # Box blur of radius r (cells), done with cumulative sums, repeated twice for a softer edge.
    for _ in range(2):
        p = np.pad(a, r, mode="edge")
        c = p.cumsum(0).cumsum(1)
        c = np.pad(c, ((1, 0), (1, 0)))
        k = 2 * r + 1
        a = (c[k:, k:] - c[:-k, k:] - c[k:, :-k] + c[:-k, :-k]) / (k * k)
    return a


# Wobbly mask: blur the rock map, add value noise at two sizes, keep the inside part.
rng = np.random.default_rng(7)
def value_noise(scale):
    m = n // scale + 2
    g = rng.random((m, m))
    yy, xx = np.mgrid[0:n, 0:n] / scale
    i, j = yy.astype(int), xx.astype(int)
    fy, fx = yy - i, xx - j
    fy, fx = fy * fy * (3 - 2 * fy), fx * fx * (3 - 2 * fx)
    return (g[i, j] * (1 - fx) + g[i, j + 1] * fx) * (1 - fy) + (g[i + 1, j] * (1 - fx) + g[i + 1, j + 1] * fx) * fy


soft = blur(rock, FADE_M // 2)
wobble = (value_noise(25) - 0.5) * 0.5 + (value_noise(7) - 0.5) * 0.2
mask = np.clip((soft + wobble - 0.5) / 0.4 + 0.5, 0, 1)
mask = mask * mask * (3 - 2 * mask)

# Steps: snap height to treads with short risers. Steeper rock gets taller steps, so each tread stays roughly
# TREAD_M wide (a fixed 2 m step gave treads under a metre wide on steep rock: a busy pattern the 2 m game mesh can't
# show). The step height can't vary smoothly from place to place (height / step then jumps wildly), so the map is
# made with three fixed step heights and blended between them by slope. Heights and slopes are smoothed first, so
# 1 m bumps in the survey don't break the steps up.
smooth = blur(height, 3)
gy, gx = np.gradient(blur(height, 10), near["cell_m"])
want = np.clip(TREAD_M * np.hypot(gx, gy), STEP_M, 8.0)
shift = value_noise(40) - 0.5  # where the step lines fall wanders a little, so they don't look ruled


def stepped_by(step):
    k = (smooth + shift * step * 0.8) / step
    frac = k - np.floor(k)
    t = np.clip((frac - (1 - RISER)) / RISER, 0, 1)
    return (np.floor(k) + t * t * (3 - 2 * t)) * step - shift * step * 0.8


levels = [STEP_M, 3.5, 7.0]
stepped = np.zeros_like(smooth)
weight = np.zeros_like(smooth)
# Triangle weights over log step height.
lw = np.log(want)
logs = np.log(levels)
for idx, L in enumerate(logs):
    lo = logs[idx - 1] if idx > 0 else L - 1
    hi = logs[idx + 1] if idx + 1 < len(logs) else L + 1
    wgt = np.where(lw <= L, np.clip((lw - lo) / (L - lo), 0, 1), np.clip((hi - lw) / (hi - L), 0, 1))
    if idx == 0:
        wgt = np.where(lw <= L, 1.0, wgt)
    if idx == len(logs) - 1:
        wgt = np.where(lw >= L, 1.0, wgt)
    stepped += wgt * stepped_by(levels[idx])
    weight += wgt
stepped /= np.maximum(weight, 1e-6)
offset = np.clip((stepped - smooth) + LIFT_M, -MAX_M, MAX_M) * mask

# Saved at 2 m (the game's near ground is a 2 m mesh, so finer detail could not show) as an 8-bit PNG:
# offset_m = (value / 255 - 0.5) * 2 * MAX_M, steps of about 2.4 cm. Mostly 128 (no offset), so it compresses small.
scale = MAX_M
off2 = offset.reshape(n // 2, 2, n // 2, 2).mean(axis=(1, 3))
data = np.round((off2 / scale * 0.5 + 0.5) * 255).astype(np.uint8)
Image.fromarray(data).save(f"{OUT}/outcrop_ledges_near_2m.png", optimize=True)
json.dump({
    "file": "outcrop_ledges_near_2m.png",
    "grid": "1250 x 1250 cells of 2 m over the near_1m area (x from -1250, row 0 = north edge at +1000 m north)",
    "encoding": f"8 bit; offset_m = (value / 255 - 0.5) * 2 * {scale}",
    "what": "Height offset that turns mapped solid rock into ledges (a look on real placement; see the script)",
    "from": "ground_near_1m values 3, 4 (swissTLM3D Fels, S182) and 6 (French bare ground >= 40 degrees, our rule, S183)",
    "step_m_min": STEP_M, "tread_m": TREAD_M, "lift_m": LIFT_M, "fade_m": FADE_M,
}, open(f"{OUT}/outcrop_ledges_near_2m.json", "w"), indent=1)
inside = mask > 0.01
print(f"ledges over {inside.mean() * 100:.1f}% of the near area; offset {offset[inside].min():.2f} to {offset[inside].max():.2f} m")

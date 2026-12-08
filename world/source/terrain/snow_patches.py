# Fixes the white snow patches in the aerial photo (thread "Fix snow patches that turn to rock up close",
# 2026-12-04/05). The photo was flown partly in late June (French side), so it shows more snow than the game's
# summer (July to early September; "some snow lingers consistently just above home ground", Caitlin 2026-11-29).
#
# Near area (2.5 x 2.5 km around the pass, 1 m cells, same grid as near_1m.u16):
#   snow_near_1m.png   red: snow patches we KEEP, those whose middle height is at or above KEEP_ABOVE_M (Caitlin,
#                      2026-12-05: "just above the col unless it looks weird"). Up close they stay snow: no grass,
#                      no stones, no grey rock ground (web/src/terrain.js, web/src/ground-types.js).
#                      green: snow patches we REMOVE (below KEEP_ABOVE_M) and pale blotches on meadow (see
#                      MEADOW_PALE_LUM), painted with snow_fill_near_1m.jpg.
#                      blue: where the game darkens pale ground (see GROUND_SLOPE_DEG).
#   snow_fill_near_1m.jpg  the colour of the ground around each removed patch.
# Core area (8 x 8 km, 4 m cells, same box as core_10m.u16), used outside the near area:
#   snow_core_4m.png   green: snow patches we REMOVE, those whose middle height is below CORE_REMOVE_BELOW_M
#                      (Caitlin, 2026-12-05: remove the white on the ground south of the col, "like removing the white
#                      if possible"; the high peaks keep their snow). Painted with snow_fill_core_4m.jpg.
#                      blue: where the game darkens pale ground (see GROUND_SLOPE_DEG).
#
# What counts as snow is read from the photo's colour: very bright, almost no colour, not warm. The thresholds and
# heights are a LOOK CHOICE, not data: the land-cover maps (swissTLM3D, OCS GE) have no seasonal snow class.
# Photo: IGN BD ORTHO, flights at the pass 25 Jun 2025 and 22-24 Aug 2023 (French side); SWISSIMAGE tiles
# 2017 to 2023 (Swiss side). Which flight each French patch comes from is not known.
# (A first try toned down pale rock everywhere, mountains included; Caitlin preferred the mountains as they were,
# 2026-12-05, so the toning is now limited to the ground.)
#
# Inputs: world/source/dem-raw/build/near_tex.jpg and core_tex.jpg (git-ignored; prepare_build.sh),
# world/exports/terrain_heights/near_1m.u16, core_10m.u16, ground_near_1m.png and info.json. Needs Python 3 with numpy, Pillow and scipy.
# Run from the project folder: python3 world/source/terrain/snow_patches.py
import json
import numpy as np
from PIL import Image
from scipy import ndimage as nd

Image.MAX_IMAGE_PIXELS = None
OUT = "world/exports/terrain_heights"
BUILD = "world/source/dem-raw/build"

KEEP_ABOVE_M = 2300         # near area: keep patches whose middle is at or above this (the col is about 2,191 m)
CORE_REMOVE_BELOW_M = 2700  # core area: remove patches whose middle is below this
SNOW_LUM, SNOW_SAT = 0.82, 0.08   # snow: photo brightness over this, colourfulness under this (0 to 1). Look choice
EDGE_LUM = 0.60                   # a patch's soft edge: pixels next to it brighter than this. Look choice
# Pale ground: the game's sunlight makes pale grey ground (photo brightness about 0.5 to 0.6) read as snow from afar
# (Caitlin, 2026-12-05: the ground south of the col "looks like snow ... removing the white"). The game darkens pale,
# greyish photo colours, but only on the ground: gentler than GROUND_SLOPE_DEG and lower than GROUND_BELOW_M, so the
# mountain faces stay as photographed ("the mountains to me look like mountains"). The curve itself (how much darker)
# is GROUND_KNEE in web/src/terrain.js. All look choices.
GROUND_SLOPE_DEG = (30, 38)       # full toning below the first, none above the second
GROUND_BELOW_M = (2600, 2750)     # full toning below the first height, none above the second
# Pale blotches on meadow: on ground the land-cover map calls meadow (ground_near_1m.png value 0), below KEEP_ABOVE_M,
# pale grey photo colours (old wet snow or bleached grass) showed as white blotches under the grass (Caitlin's
# screenshot at about 2,070 m, 2026-12-05). They are painted with the grass around them, like the removed snow.
MEADOW_PALE_LUM, MEADOW_PALE_SAT = 0.48, 0.10   # brighter and greyer than this. Look choice
MEADOW_PALE_MIN_M2 = 40                          # blotches at least this big (smaller specks are left). Look choice
MEADOW_PALE_SLOPE_DEG = 28                       # only on ground gentler than this, so rocky faces stay. Look choice
FILL_MAX_LUM = 0.42               # fill colours are taken only from ground darker than this (no pale scree or slush,
                                  # which made the fill look like dirty snow, Caitlin 2026-12-07). Look choice
SNOW_EDGE_M = 4                   # no toning on kept snow or this close to it (its wet edge stays as photographed)


def heights(info, name, cells):
    g = next(g for g in info["grids"] if g["name"] == name)
    h = np.fromfile(f"{OUT}/{g['file']}", "<u2").reshape(g["cells"], g["cells"])
    h = (g["min_m"] + h / 65535.0 * (g["max_m"] - g["min_m"])).astype(np.float32)
    if g["cells"] != cells:
        h = np.asarray(Image.fromarray(h).resize((cells, cells), Image.BILINEAR))
    return h


def patches(tex, cell_m):
    """Snow patches in a photo: labels and count. Grown by a few metres to take in each patch's soft edge."""
    lum = tex @ np.array([0.3, 0.59, 0.11], np.float32)
    sat = tex.max(-1) - tex.min(-1)
    warm = tex[..., 0] - tex[..., 2]
    snow = nd.binary_opening((lum > SNOW_LUM) & (sat < SNOW_SAT) & (warm < 0.01))
    grow = max(1, round(2 / cell_m))
    snow |= nd.binary_dilation(snow, iterations=grow) & (lum > EDGE_LUM)
    return nd.label(snow)


def fill_from_around(tex, hole, cell_m):
    """The colour of the darker ground around each hole: repeated blurs of the photo that ignore the hole and anything
    pale, plus fine grain."""
    lum = tex @ np.array([0.3, 0.59, 0.11], np.float32)
    known = ~nd.binary_dilation(hole, iterations=max(1, round(2 / cell_m))) & (lum < FILL_MAX_LUM)
    fill = np.zeros_like(tex)
    done = np.zeros(hole.shape, bool)
    weight = known.astype(np.float32)
    for sigma_m in (2, 5, 12, 30, 80, 200):
        s = max(0.8, sigma_m / cell_m)
        w = nd.gaussian_filter(weight, s)
        need = (w > 1e-3) & ~done
        for k in range(3):
            v = nd.gaussian_filter(tex[..., k] * weight, s)
            fill[..., k] = np.where(need, v / np.maximum(w, 1e-6), fill[..., k])
        done |= need
    rng = np.random.default_rng(7)
    grain = nd.gaussian_filter(rng.standard_normal(hole.shape).astype(np.float32), 1.5) * 0.12
    fill = np.clip(fill * (1 + grain[..., None]), 0, 1)
    return np.where(hole[..., None], fill, tex)


def soft(mask, cell_m):
    return np.maximum(nd.gaussian_filter(mask.astype(np.float32), max(0.6, 0.8 / cell_m)), mask * 0.9)


def ground_weight(h, cell_m, smooth_m):
    """1 on gentle, lower ground; 0 on steep faces and high up. Smoothed so the edge never shows."""
    hs = nd.gaussian_filter(h, max(0.5, smooth_m / cell_m))
    gz, gx = np.gradient(hs, cell_m)
    slope = np.degrees(np.arctan(np.hypot(gx, gz)))
    ramp = lambda v, a, b: 1 - np.clip((v - a) / (b - a), 0, 1)
    w = ramp(slope, *GROUND_SLOPE_DEG) * ramp(h, *GROUND_BELOW_M)
    return nd.gaussian_filter(w.astype(np.float32), max(0.5, 6 / cell_m))


def save(name, rgb):
    a = (np.clip(rgb, 0, 1) * 255 + 0.5).astype(np.uint8)
    if name.endswith(".png"):
        Image.fromarray(a, "RGB").save(f"{OUT}/{name}", optimize=True)
    else:
        Image.fromarray(a, "RGB").save(f"{OUT}/{name}", quality=88)


def main():
    info = json.load(open(f"{OUT}/info.json"))
    ha = lambda m, cell: m.sum() * cell * cell / 1e4

    # Near: 1 m cells.
    n = 2500
    tex = np.asarray(Image.open(f"{BUILD}/near_tex.jpg").convert("RGB").resize((n, n), Image.BILINEAR), np.float32) / 255
    h = heights(info, "near_1m", n)
    lab, count = patches(tex, 1)
    mid = nd.median(h, lab, np.arange(1, count + 1))
    keep = np.isin(lab, np.flatnonzero(mid >= KEEP_ABOVE_M) + 1)
    drop = (lab > 0) & ~keep
    ground = np.asarray(Image.open(f"{OUT}/ground_near_1m.png"))
    lum = tex @ np.array([0.3, 0.59, 0.11], np.float32)
    sat = tex.max(-1) - tex.min(-1)
    pale = nd.binary_opening((lum > MEADOW_PALE_LUM) & (sat < MEADOW_PALE_SAT))
    pale |= nd.binary_dilation(pale, iterations=2) & (lum > MEADOW_PALE_LUM - 0.06) & (sat < MEADOW_PALE_SAT + 0.03)
    hs = nd.gaussian_filter(h, 3)
    gz, gx = np.gradient(hs)
    gentle = np.degrees(np.arctan(np.hypot(gx, gz))) < MEADOW_PALE_SLOPE_DEG
    meadow_pale = pale & (ground == 0) & gentle & (h < KEEP_ABOVE_M) & (nd.distance_transform_edt(~keep) > SNOW_EDGE_M)
    plab, pn = nd.label(meadow_pale)
    psize = nd.sum(meadow_pale, plab, np.arange(1, pn + 1))
    meadow_pale = np.isin(plab, np.flatnonzero(psize >= MEADOW_PALE_MIN_M2) + 1)
    meadow_pale = nd.binary_dilation(meadow_pale, iterations=1) & pale
    drop |= meadow_pale
    zero = np.zeros((n, n), np.float32)
    tone = ground_weight(h, 1, 5) * np.clip((nd.distance_transform_edt(~keep) - 1) / (SNOW_EDGE_M - 1), 0, 1)
    save("snow_near_1m.png", np.dstack([nd.gaussian_filter(keep.astype(np.float32), 1.0), soft(drop, 1), tone]))
    save("snow_fill_near_1m.jpg", fill_from_around(tex, drop, 1))
    print(f"near: {count} patches, kept {ha(keep, 1):.2f} ha (at or above {KEEP_ABOVE_M} m), painted out {ha(drop, 1):.2f} ha "
          f"(of which pale meadow {ha(meadow_pale, 1):.2f} ha)")

    # Core: 4 m cells, 8 km box.
    n = 2000
    tex = np.asarray(Image.open(f"{BUILD}/core_tex.jpg").convert("RGB").resize((n, n), Image.BILINEAR), np.float32) / 255
    h = heights(info, "core_10m", n)
    lab, count = patches(tex, 4)
    mid = nd.median(h, lab, np.arange(1, count + 1))
    drop = np.isin(lab, np.flatnonzero(mid < CORE_REMOVE_BELOW_M) + 1)
    zero = np.zeros((n, n), np.float32)
    save("snow_core_4m.png", np.dstack([zero, soft(drop, 4), ground_weight(h, 4, 15)]))
    save("snow_fill_core_4m.jpg", fill_from_around(tex, drop, 4))
    print(f"core: {count} patches, removed {ha(drop, 4):.2f} ha (below {CORE_REMOVE_BELOW_M} m), "
          f"left {ha((lab > 0) & ~drop, 4):.2f} ha")


if __name__ == "__main__":
    main()

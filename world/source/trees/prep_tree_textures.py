# Web-sized textures for the two realistic trees (2026-12-02). Run with plain Python 3 (Pillow and numpy), before
# make_realistic_trees.py:
#
#   python3 world/source/trees/prep_tree_textures.py
#
# Sources (CC BY 4.0, credits in SKETCHFAB_CREDITS.md, raw files in sketchfab/, not committed):
#   larch    "Larch tree" by Georgeous (S288)
#   conifer  "Realistic HD Norway spruce (1/43)" by PlantCatalog (S289)
#
# What this does (part of the adaptation, listed in README.md):
#   larch    M_Branch atlas (2048 x 2048): the top half holds a bare winter twig with cones and a sprig with
#            yellowing needles. Both are replaced by a copy of the bottom half (two summer sprigs), so the cards that
#            used them now show summer needles. UVs untouched. Result 1024 x 1024. Bark 512 x 2048 -> 256 x 1024 JPEG.
#   conifer  The five needle strips (256 px wide, up to 8192 tall) and the two cut-wood pictures are packed side by
#            side into one 1024 x 2048 atlas. The "dying" (brown) strip is not used: its cards get the healthy
#            strip. 2048 tall because the longest strip already loses 3/4 of its length in pixels; at 1024 the
#            needles blur into a smear. Bark 1024 x 4096 -> 256 x 1024 JPEG.
# Normal maps are dropped to keep the files light. Writes textures/trees/ plus atlas_rects.json (where each source
# picture landed, for the UV remap).

import json
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
SF = os.path.join(HERE, "sketchfab")
OUT = os.path.join(HERE, "textures", "trees")
os.makedirs(OUT, exist_ok=True)
sys.path.insert(0, HERE)
from make_leaf_cards import bleed  # noqa: E402  (fills empty pixels with nearby colour, for clean mipmaps)


def sharpen_alpha(img):
    arr = np.array(img)
    al = arr[..., 3].astype(np.float32) / 255
    arr[..., 3] = (np.clip((al - 0.5) * 1.6 + 0.5, 0, 1) * 255).astype(np.uint8)
    return Image.fromarray(arr, "RGBA")


def save_png(img, name):
    path = os.path.join(OUT, name)
    img.quantize(colors=256, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.FLOYDSTEINBERG).save(path, optimize=True)
    print(name, img.size, os.path.getsize(path) // 1024, "KB")


def save_jpg(img, name):
    path = os.path.join(OUT, name)
    img.convert("RGB").save(path, quality=85, optimize=True)
    print(name, img.size, os.path.getsize(path) // 1024, "KB")


rects = {}

if "--cards" in sys.argv:
    # After make_realistic_trees.py: shrink the rendered far cards to 256-colour PNGs (alpha kept).
    cdir = os.path.join(HERE, "..", "..", "exports", "trees", "cards")
    for f in sorted(os.listdir(cdir)):
        if f.endswith(".png"):
            p = os.path.join(cdir, f)
            Image.open(p).convert("RGBA").quantize(colors=256, method=Image.Quantize.FASTOCTREE).save(p, optimize=True)
            print(f, os.path.getsize(p) // 1024, "KB")
    sys.exit(0)

# ---------------------------------------------------------------- larch
L = os.path.join(SF, "larch_tree", "textures")
br = Image.open(os.path.join(L, "M_Branch_baseColor.png")).convert("RGBA")
w, h = br.size
bottom = br.crop((0, h // 2, w, h))
summer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
summer.paste(bottom, (0, 0))
summer.paste(bottom, (0, h // 2))
save_png(bleed(sharpen_alpha(summer.resize((1024, 1024), Image.LANCZOS))), "larch_foliage.png")
save_jpg(Image.open(os.path.join(L, "M_Bark_baseColor.png")).resize((256, 1024), Image.LANCZOS), "larch_bark.jpg")

# ---------------------------------------------------------------- spruce (conifer)
P = os.path.join(SF, "realistic_hd_norway_spruce_143", "textures")
AW, AH, GAP = 1024, 2048, 8
atlas = Image.new("RGBA", (AW, AH), (0, 0, 0, 0))
x = 0
# (material name in the model, picture, column width in the atlas)
columns = [("Picea_fol_1", "Picea_fol_1", 128), ("Picea_fol_2", "Picea_fol_2", 200),
           ("Picea_fol_2_long", "Picea_fol_2_long", 168), ("Picea_fol_2_short", "Picea_fol_2_short", 256)]
for mat, pic, cw in columns:
    im = Image.open(os.path.join(P, pic + "_baseColor.png")).convert("RGBA").resize((cw, AH), Image.LANCZOS)
    atlas.alpha_composite(im, (x, 0))
    # Rect in UV terms (u0, u1, v0, v1), v = 0 at the bottom of the image as in Blender.
    rects[mat] = (x / AW, (x + cw) / AW, 0.0, 1.0)
    x += cw + GAP
rects["Picea_fol_1_dying"] = rects["Picea_fol_1"]
# Cut-wood ends: opaque squares in the last column.
cw = AW - x
for k, mat in enumerate(["Picea_brch_cut_02", "Picea_trunk_cut"]):
    im = Image.open(os.path.join(P, mat + "_baseColor.png")).convert("RGBA").resize((cw, cw), Image.LANCZOS)
    y = k * (cw + GAP)
    atlas.alpha_composite(im, (x, y))
    rects[mat] = (x / AW, (x + cw) / AW, 1 - (y + cw) / AH, 1 - y / AH)
save_png(bleed(sharpen_alpha(atlas)), "conifer_foliage.png")
save_jpg(Image.open(os.path.join(P, "Picea_branch_baseColor.png")).resize((256, 1024), Image.LANCZOS), "conifer_bark.jpg")

# Half-size copies for the mid-distance trees (make_lods_and_shrub_cards.py). Same layout, so the same UVs work.
for kind in ("larch", "conifer"):
    f = Image.open(os.path.join(OUT, f"{kind}_foliage.png")).convert("RGBA")
    save_png(f.resize((f.width // 2, f.height // 2), Image.LANCZOS), f"{kind}_foliage_lod1.png")
    b = Image.open(os.path.join(OUT, f"{kind}_bark.jpg"))
    save_jpg(b.resize((b.width // 2, b.height // 2), Image.LANCZOS), f"{kind}_bark_lod1.jpg")

with open(os.path.join(OUT, "atlas_rects.json"), "w") as fh:
    json.dump(rects, fh, indent=1)

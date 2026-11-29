# Adds landmark labels to the preview renders made by preview_blender.py.
# Run with system python3 (needs Pillow): python3 world/source/terrain/annotate_preview.py
import json, os
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
PRE = os.path.join(HERE, "..", "dem-raw", "work", "preview")
d = json.load(open(os.path.join(PRE, "labels.json")))
NICE = {"Tete de Balme": "Tête de Balme", "Le Brevent": "Le Brévent", "Aiguille du Belvedere": "Aiguille du Belvédère"}

def font(size):
    for p in ["/System/Library/Fonts/Supplemental/Arial.ttf", "/System/Library/Fonts/Helvetica.ttc"]:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()

F = font(26)
for view, labels in d["labels"].items():
    im = Image.open(os.path.join(PRE, view + ".png")).convert("RGB")
    W, H = im.size
    dr = ImageDraw.Draw(im)
    placed = []  # label boxes already drawn, so new ones step up instead of overlapping
    for l in sorted(labels, key=lambda l: -l["v"]):
        x, y = l["u"] * W, l["v"] * H
        name = NICE.get(l["name"], l["name"])
        text = f"{name}  {l['height_m']:,} m, {l['dist_km']} km"
        if l["hidden"]:
            text += " (hidden behind ridge)"
        ty = max(10, y - 90)
        col = (120, 120, 120) if l["hidden"] else (20, 20, 20)
        dr.ellipse([x - 7, y - 7, x + 7, y + 7], outline=col, width=3, fill=None if l["hidden"] else (255, 255, 255))
        tw = dr.textlength(text, font=F)
        tx = min(max(8, x - tw / 2), W - tw - 8)
        while any(tx < b[2] and tx + tw > b[0] and ty < b[3] and ty + 34 > b[1] for b in placed) and ty > 10:
            ty -= 40
        placed.append((tx - 6, ty - 2, tx + tw + 6, ty + 34))
        dr.line([(x, y), (x, ty + 30)], fill=col, width=3)
        dr.rectangle([tx - 6, ty - 2, tx + tw + 6, ty + 32], fill=(255, 255, 255))
        dr.text((tx, ty), text, fill=col, font=F)
    im.save(os.path.join(PRE, view + "_labeled.png"))
print("labeled", list(d["labels"]))

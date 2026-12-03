# Leaf card atlases for the realistic shrubs (test round, 2026-12-02). Run with plain Python 3 (Pillow and numpy):
#
#   python3 world/source/trees/make_leaf_cards.py
#
# Writes world/source/trees/textures/cards/{green_alder,rhododendron,juniper}_atlas.png, one 1024 x 1024 RGBA atlas
# per species. make_shrubs.py (Blender) then builds the shrubs from these.
#
# Atlas layout (same for all three, image pixels, y down):
#   four sprig cells, each 512 wide x 448 high, in the top 896 rows (cell 0 top left, 1 top right, 2, 3 below)
#   a bark strip, 1024 x 128, in the bottom 128 rows. Bark grain runs left to right and repeats left to right.
# Alpha: leaf shapes cut out (alpha-tested at 0.5 in the engine, never blended). Colour is bled into the empty
# pixels so mipmaps do not get dark fringes.
#
# Where each picture comes from (licences in textures/LICENSE.md):
#   green alder   leaves: ambientCG LeafSet024 (photo scans, CC0), darkened. Twigs drawn here.
#   rhododendron  leaves: ambientCG LeafSet022 (photo scans, CC0), narrowed and recoloured dark glossy green, a few
#                 turned to show the rusty underside. Shoots drawn here.
#   juniper       needles: procedural, drawn here (no CC0 juniper picture was found; see README).
#   bark strip    ambientCG Bark005 (photo scan, CC0), tinted per species.
#
# Leaf sizes on the card: alder 7 to 10 cm (S263 gives 7 to 14 cm), rhododendron 2 to 4 cm and juniper needles
# 0.8 to 1.5 cm are look choices for the last two (no source in the forest review gives them).

import math
import os
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
TEX = os.path.join(HERE, "textures")
ACG = os.path.join(TEX, "ambientcg")
OUT = os.path.join(TEX, "cards")
os.makedirs(OUT, exist_ok=True)

ATLAS = 1024
CELL_W, CELL_H = 512, 448
SS = 2  # draw at twice the size, then shrink, for clean edges

# Real size of one cell in metres (width). make_shrubs.py reads the same numbers from cards_meta.json.
CELL_M = {"green_alder": 0.40, "rhododendron": 0.20, "juniper": 0.30}


def load_leaves(name):
    """Cut each leaf out of an ambientCG leaf-set sheet. Returns RGBA images, stalk at the bottom."""
    col = Image.open(os.path.join(ACG, name, f"{name}_1K-JPG_Color.jpg")).convert("RGB")
    op = Image.open(os.path.join(ACG, name, f"{name}_1K-JPG_Opacity.jpg")).convert("L")
    rgba = col.copy()
    rgba.putalpha(op)
    a = np.array(op) > 128
    # Leaves sit on a regular grid: find the empty columns and rows between them.
    leaves = []
    cols = a.any(axis=0)
    xs = runs(cols)
    for x0, x1 in xs:
        rows = a[:, x0:x1].any(axis=1)
        for y0, y1 in runs(rows):
            if (x1 - x0) * (y1 - y0) > 20000:
                leaves.append(rgba.crop((x0, y0, x1, y1)))
    return leaves


def runs(mask):
    out, start = [], None
    for i, v in enumerate(list(mask) + [False]):
        if v and start is None:
            start = i
        elif not v and start is not None:
            if i - start > 30:
                out.append((start, i))
            start = None
    return out


def recolour(leaf, mul, add=(0, 0, 0), gamma=1.0):
    arr = np.array(leaf).astype(np.float32)
    rgb = arr[..., :3] / 255.0
    rgb = np.clip(rgb ** gamma * np.array(mul) + np.array(add) / 255.0, 0, 1)
    arr[..., :3] = rgb * 255
    return Image.fromarray(arr.astype(np.uint8), "RGBA")


def paste_leaf(canvas, leaf, base, angle_deg, length_px, width_scale, shade, shadow=True):
    """Put a leaf with its stalk end at `base`, pointing at angle_deg (0 = up, clockwise positive)."""
    w, h = leaf.size
    s = length_px / h
    lf = leaf.resize((max(2, int(w * s * width_scale)), max(2, int(length_px))), Image.LANCZOS)
    if shade != 1.0:
        lf = recolour(lf, (shade, shade, shade))
    # Pad so the stalk end (bottom centre) is the rotation centre.
    W, H = lf.size
    pad = Image.new("RGBA", (W, H * 2), (0, 0, 0, 0))
    pad.paste(lf, (0, 0))
    rot = pad.rotate(-angle_deg, resample=Image.BICUBIC, expand=True)
    cx, cy = rot.size[0] / 2, rot.size[1] / 2
    pos = (int(base[0] - cx), int(base[1] - cy))
    if shadow:
        # Soft contact shadow on what is already drawn underneath, so overlapping leaves read as layers.
        a = rot.split()[3].filter(ImageFilter.GaussianBlur(6 * SS))
        sh = Image.new("RGBA", rot.size, (0, 0, 0, 0))
        sh.putalpha(a.point(lambda v: int(v * 0.35)))
        under = canvas.crop((pos[0] + 4 * SS, pos[1] + 6 * SS, pos[0] + 4 * SS + rot.size[0], pos[1] + 6 * SS + rot.size[1]))
        ua = under.split()[3]
        dark = Image.alpha_composite(under, sh)
        dark.putalpha(ua)
        canvas.paste(dark, (pos[0] + 4 * SS, pos[1] + 6 * SS))
    canvas.alpha_composite(rot, (max(0, pos[0]), max(0, pos[1])),
                           (max(0, -pos[0]), max(0, -pos[1])))


def curve(p0, p1, bend, n=24):
    """A gently bent line from p0 to p1 (quadratic), as a list of points."""
    mx, my = (p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    L = math.hypot(dx, dy) or 1
    c = (mx - dy / L * bend, my + dx / L * bend)
    pts = []
    for i in range(n + 1):
        t = i / n
        x = (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * c[0] + t * t * p1[0]
        y = (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * c[1] + t * t * p1[1]
        pts.append((x, y))
    return pts


def draw_twig(canvas, pts, w0, w1, colour):
    d = ImageDraw.Draw(canvas)
    n = len(pts) - 1
    for i in range(n):
        t = i / n
        w = w0 + (w1 - w0) * t
        c = tuple(int(v) for v in colour) + (255,)
        d.line([pts[i], pts[i + 1]], fill=c, width=max(1, int(w)))
        r = w / 2
        d.ellipse([pts[i + 1][0] - r, pts[i + 1][1] - r, pts[i + 1][0] + r, pts[i + 1][1] + r], fill=c)


def at(pts, t):
    i = min(len(pts) - 2, int(t * (len(pts) - 1)))
    f = t * (len(pts) - 1) - i
    x = pts[i][0] + (pts[i + 1][0] - pts[i][0]) * f
    y = pts[i][1] + (pts[i + 1][1] - pts[i][1]) * f
    dx, dy = pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1]
    ang = math.degrees(math.atan2(dx, -dy))  # 0 = up, clockwise positive
    return (x, y), ang


# ---------------------------------------------------------------- green alder

def alder_cell(rng, leaves, kind):
    W, H = CELL_W * SS, CELL_H * SS
    cv = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    px_per_cm = W / (CELL_M["green_alder"] * 100)
    twig_col = (88, 78, 66)
    shoots = []
    if kind in (0, 1):
        side = 1 if kind == 0 else -1
        shoots.append(curve((W * 0.5, H * 0.99), (W * (0.5 + 0.08 * side), H * 0.2), 40 * SS * side))
    else:
        # A fan of two or three shoots from one point: what a branch end looks like from above.
        k = 3 if kind == 2 else 2
        for j in range(k):
            a = math.radians((j - (k - 1) / 2) * 34 + rng.uniform(-6, 6))
            L = H * rng.uniform(0.75, 0.92)
            p1 = (W * 0.5 + math.sin(a) * L, H * 0.99 - math.cos(a) * L)
            shoots.append(curve((W * 0.5, H * 0.99), p1, rng.uniform(-30, 30) * SS))
    for pts in shoots:
        draw_twig(cv, pts, 5 * SS, 1.6 * SS, twig_col)
    jobs = []
    for pts in shoots:
        n = rng.randint(7, 9) if len(shoots) == 1 else rng.randint(4, 6)
        for i in range(n):
            t = 0.12 + 0.8 * (i / max(1, n - 1))
            base, ang = at(pts, t)
            side = 1 if i % 2 == 0 else -1
            size_cm = rng.uniform(7.0, 10.0) * (0.65 if t > 0.92 else 1.0)
            jobs.append((base, ang + side * rng.uniform(35, 62), size_cm, rng))
        # The tip leaf points along the shoot.
        base, ang = at(pts, 1.0)
        jobs.append((base, ang + rng.uniform(-10, 10), rng.uniform(4.5, 6.5), rng))
    rng.shuffle(jobs)
    for base, ang, size_cm, r in jobs:
        leaf = r.choice(leaves)
        shade = r.uniform(0.82, 1.05)
        paste_leaf(cv, leaf, base, ang, size_cm * px_per_cm * 1.08, r.uniform(0.62, 1.0), shade)
    return cv


# ---------------------------------------------------------------- rhododendron

def rhodo_cell(rng, leaves_dark, leaves_rust, leaves_new, kind):
    W, H = CELL_W * SS, CELL_H * SS
    cv = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    px_per_cm = W / (CELL_M["rhododendron"] * 100)
    twig_col = (92, 62, 48)

    def rosette(centre, n, spread=360, up=0.0, bigger=1.0):
        jobs = []
        for i in range(n):
            a = up + (i / n) * spread - spread / 2 + rng.uniform(-12, 12)
            size = rng.uniform(2.2, 3.8) * bigger
            pick = rng.random()
            pool = leaves_rust if pick < 0.08 else (leaves_new if pick < 0.18 else leaves_dark)
            jobs.append((centre, a, size, pool, rng.uniform(0.6, 0.78)))
        return jobs

    jobs = []
    if kind == 0:
        # Seen from above: one full rosette, a second one behind.
        jobs += rosette((W * 0.38, H * 0.42), 12, bigger=0.95)
        jobs += rosette((W * 0.62, H * 0.6), 14)
        jobs += rosette((W * 0.7, H * 0.3), 11, bigger=0.9)
        jobs += rosette((W * 0.3, H * 0.72), 10, bigger=0.9)
    else:
        k = {1: 2, 2: 3, 3: 4}[kind]
        for j in range(k):
            a = math.radians((j - (k - 1) / 2) * 28 + rng.uniform(-8, 8))
            L = H * rng.uniform(0.45, 0.6)
            p1 = (W * 0.5 + math.sin(a) * L, H * 0.99 - math.cos(a) * L)
            pts = curve((W * 0.5, H * 0.99), p1, rng.uniform(-20, 20) * SS)
            draw_twig(cv, pts, 4 * SS, 2.2 * SS, twig_col)
            # Scattered older leaves on the lower shoot, a crowded rosette at the tip.
            for i in range(4):
                base, ang = at(pts, rng.uniform(0.35, 0.85))
                jobs.append((base, ang + rng.choice((-1, 1)) * rng.uniform(40, 75), rng.uniform(2.0, 3.0),
                             leaves_dark, rng.uniform(0.58, 0.75)))
            base, ang = at(pts, 1.0)
            jobs += rosette(base, rng.randint(8, 11), spread=260, up=math.degrees(a))
    rng.shuffle(jobs)
    for base, ang, size, pool, ws in jobs:
        paste_leaf(cv, rng.choice(pool), base, ang, size * px_per_cm, ws, rng.uniform(0.85, 1.08))
    return cv


# ---------------------------------------------------------------- juniper (procedural needles)

def juniper_cell(rng, kind):
    W, H = CELL_W * SS, CELL_H * SS
    cv = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(cv)
    px_per_cm = W / (CELL_M["juniper"] * 100)
    stem_col = (104, 72, 52)

    def needle(base, ang_deg, length_cm, age):
        # Subspecies nana: short, crowded needles curved toward the shoot, with a broad pale band on top.
        L = length_cm * px_per_cm
        a = math.radians(ang_deg)
        ux, uy = math.sin(a), -math.cos(a)
        vx, vy = -uy, ux
        w = 0.07 * px_per_cm  # half width, so about 1.4 mm wide at the base
        tip = (base[0] + ux * L, base[1] + uy * L)
        if age > 0.8 and rng.random() < 0.25:
            body, band = (120, 96, 66), (146, 124, 92)  # a few old brown needles low on the sprig
        else:
            k = rng.uniform(0.82, 1.1) * (0.8 + 0.2 * (1 - age))
            body = tuple(int(c * k) for c in (58, 84, 74))
            band = tuple(int(min(255, c * k)) for c in (150, 172, 172))
        poly = [(base[0] + vx * w, base[1] + vy * w), tip, (base[0] - vx * w, base[1] - vy * w)]
        d.polygon(poly, fill=body + (255,))
        if rng.random() < 0.8:
            b0 = (base[0] + ux * L * 0.1, base[1] + uy * L * 0.1)
            b1 = (base[0] + ux * L * 0.75, base[1] + uy * L * 0.75)
            d.line([b0, b1], fill=band + (255,), width=max(1, int(w * 1.1)))

    def shoot(p0, p1, bend, w0, age0, age1, whorls_per_cm=5.0):
        pts = curve(p0, p1, bend)
        draw_twig(cv, pts, w0 * SS, 1.0 * SS, stem_col)
        L_cm = math.hypot(p1[0] - p0[0], p1[1] - p0[1]) / px_per_cm
        n = max(2, int(L_cm * whorls_per_cm))
        for i in range(n):
            t = 0.03 + 0.97 * i / max(1, n - 1)
            base, ang = at(pts, t)
            age = age0 + (age1 - age0) * t
            ln = rng.uniform(0.7, 1.15) * (0.75 if t > 0.9 else 1.0)
            # Whorls of three: two seen spreading, one toward or away from us (drawn short).
            spread = rng.uniform(30, 52)
            needle(base, ang + spread, ln, age)
            needle(base, ang - spread, ln, age)
            needle(base, ang + rng.uniform(-12, 12), ln * rng.uniform(0.3, 0.6), age)
        return pts

    def branch(p0, ang_deg, length, w0, age0, depth):
        a = math.radians(ang_deg)
        p1 = (p0[0] + math.sin(a) * length, p0[1] - math.cos(a) * length)
        pts = curve(p0, p1, rng.uniform(-0.08, 0.08) * length)
        if depth > 0:
            n = {2: rng.randint(10, 13), 1: rng.randint(3, 5)}[depth]
            kids = []
            for i in range(n):
                t = 0.12 + 0.78 * i / max(1, n - 1) + rng.uniform(-0.03, 0.03)
                base, ang = at(pts, t)
                side = 1 if i % 2 == 0 else -1
                kl = length * rng.uniform(0.38, 0.55) * (1.15 - 0.6 * t) * (0.7 if depth == 1 else 1.0)
                kids.append((base, ang + side * rng.uniform(32, 52), kl, w0 * 0.6, age0 + 0.3 * (1 - t), depth - 1))
            shoot(p0, p1, rng.uniform(-0.08, 0.08) * length, w0, age0, age0 - 0.5)
            for k in kids:
                branch(*k)
        else:
            shoot(p0, p1, rng.uniform(-0.1, 0.1) * length, w0, min(1, age0), 0.0)

    lean = rng.uniform(-6, 6) + {0: -4, 1: 5, 2: -10, 3: 9}[kind]
    branch((W * 0.5, H * 0.99), lean, H * 0.82, 3.5, 1.0, 2)
    return cv


# ---------------------------------------------------------------- bark strip and atlas assembly

def bark_strip(tint):
    b = Image.open(os.path.join(ACG, "Bark005", "Bark005_1K-JPG_Color.jpg")).convert("RGB")
    # Grain runs along the tile's height; turn it so it runs left to right, along the stem in the UVs.
    b = b.rotate(90, expand=True).resize((ATLAS, 128), Image.LANCZOS)
    arr = np.array(b).astype(np.float32) / 255
    lum = arr.mean(axis=2, keepdims=True)
    arr = np.clip(lum * np.array(tint) * 2.2, 0, 1)
    img = Image.fromarray((arr * 255).astype(np.uint8), "RGB").convert("RGBA")
    return img


def box_blur(a, r):
    """Mean over a (2r+1) square, edges clamped. Plain numpy (Pillow cannot blur float images)."""
    def one_axis(x, axis):
        pad = [(0, 0), (0, 0)]
        pad[axis] = (r + 1, r)
        c = np.cumsum(np.pad(x, pad, mode="edge"), axis=axis)
        n = x.shape[axis]
        hi = np.take(c, np.arange(2 * r + 1, 2 * r + 1 + n), axis=axis)
        lo = np.take(c, np.arange(0, n), axis=axis)
        return (hi - lo) / (2 * r + 1)
    return one_axis(one_axis(a, 0), 1)


def bleed(img):
    """Fill the colour of empty pixels from nearby leaves (alpha stays 0)."""
    arr = np.array(img).astype(np.float32)
    a = (arr[..., 3] > 8).astype(np.float32)
    rgb = arr[..., :3] * a[..., None]
    out = arr.copy()
    filled = a.copy()
    acc_rgb, acc_a = rgb.copy(), a.copy()
    for r in (2, 6, 16, 40, 100):
        blur_rgb = np.stack([box_blur(acc_rgb[..., c], r) for c in range(3)], -1)
        blur_a = box_blur(acc_a, r)
        m = (filled == 0) & (blur_a > 1e-4)
        out[..., :3][m] = blur_rgb[m] / blur_a[m][:, None]
        filled[m] = 1
    out[..., :3][filled == 0] = rgb[a > 0].mean(axis=0) if a.any() else 0
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), "RGBA")


def build(name, cells, bark_tint):
    atlas = Image.new("RGBA", (ATLAS, ATLAS), (0, 0, 0, 0))
    for i, c in enumerate(cells):
        c = c.resize((CELL_W, CELL_H), Image.LANCZOS)
        atlas.alpha_composite(c, ((i % 2) * CELL_W, (i // 2) * CELL_H))
    # Sharpen alpha a little so the 0.5 cut keeps thin needles and twigs.
    arr = np.array(atlas)
    al = arr[..., 3].astype(np.float32) / 255
    al = np.clip((al - 0.5) * 1.6 + 0.5, 0, 1)
    arr[..., 3] = (al * 255).astype(np.uint8)
    atlas = bleed(Image.fromarray(arr, "RGBA"))
    atlas.paste(bark_strip(bark_tint), (0, ATLAS - 128))
    path = os.path.join(OUT, f"{name}_atlas.png")
    # 256-colour palette PNG keeps the file small; foliage hides the banding.
    q = atlas.quantize(colors=256, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.FLOYDSTEINBERG)
    q.save(path, optimize=True)
    print(name, path, os.path.getsize(path) // 1024, "KB")


def main():
    rng = random.Random(7)
    alder_src = load_leaves("LeafSet024")
    # Darker than the scans (which read as fresh spring leaves) toward a summer alder. Look choice.
    alder = [recolour(l, (0.74, 0.82, 0.74), gamma=1.05) for l in alder_src]
    build("green_alder", [alder_cell(rng, alder, k) for k in range(4)], (0.42, 0.40, 0.36))

    rh_src = load_leaves("LeafSet022")
    # Drop the two scans with dark spots; narrow the rest toward the slim rhododendron leaf (done at paste time).
    rh_src = [l for i, l in enumerate(rh_src) if i not in (0, 1)] or rh_src
    dark = [recolour(l, (0.33, 0.45, 0.42), gamma=1.25) for l in rh_src]
    rust = [recolour(l, (0.55, 0.32, 0.18), gamma=1.2) for l in rh_src]   # rusty underside (the species' name)
    new = [recolour(l, (0.50, 0.66, 0.50), gamma=1.1) for l in rh_src]    # this year's lighter shoots
    build("rhododendron", [rhodo_cell(rng, dark, rust, new, k) for k in range(4)], (0.40, 0.30, 0.25))

    build("juniper", [juniper_cell(rng, k) for k in range(4)], (0.44, 0.32, 0.25))


if __name__ == "__main__":
    main()

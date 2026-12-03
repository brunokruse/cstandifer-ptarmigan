# Realistic shrubs for the Col de Balme slope (test round, 2026-12-02). Summer look only, same in every year.
# Drafted by script (AI) for Caitlin to judge; credit shared. Replaces the stylised shrubs of make_trees.py.
#
#   green_alder   thicket of many stems from one base, lying downslope then rising (S263), leafy sprigs
#   rhododendron  knee-high cushion of shoots ending in rosettes of dark leathery leaves, no flowers (look choice)
#   juniper       flat prostrate mat of blue-grey needle sprigs
#
# How they are built: a few low-poly woody stems (bark from the atlas strip) carry many small leaf cards. A card is
# one quad (2 triangles) showing a photo-scanned sprig cut out with alpha (make_leaf_cards.py). Cards are alpha-tested
# (glTF alphaMode MASK, cut-off 0.5), never alpha-blended, so nothing needs sorting.
# Card normals are bent outward from the shrub's centre (custom normals), so the whole shrub shades like one soft
# volume instead of hundreds of flat planes. The vertex colour (COLOR_0) is a grey shading term: darker deep inside
# and near the ground. GLTFLoader multiplies it in by itself.
#
# Coordinates: Blender is z-up; the glTF files are y-up (the exporter converts). Every variant has its origin at the
# stem base on the ground, centred. Alder stems lie toward glTF +z (Blender -y): the engine turns +z downslope, as
# with the rock fins. Units are metres.
#
# Run (after make_leaf_cards.py):
#   /Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --python world/source/trees/make_shrubs.py
# Writes world/exports/trees/{green_alder,rhododendron,juniper}.glb, world/source/trees/shrubs_realistic.blend and
# world/source/trees/preview_shrubs_realistic.png. Does not touch conifer.glb or larch.glb.

import bpy, bmesh, json, math, os, random
import numpy as np
from mathutils import Vector, Matrix, Quaternion

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
OUT = os.path.join(ROOT, "world", "exports", "trees")
CARD_TEX = os.path.join(HERE, "textures", "cards")

# ---------------------------------------------------------------- settings

TRI_BUDGET = 4900  # per variant, under the 5,000 asked for

# Atlas layout, shared with make_leaf_cards.py: four sprig cells (512 x 448 px) above a bark strip (1024 x 128 px).
ATLAS, CELL_W, CELL_H, BARK_H = 1024, 512, 448, 128
CELL_M = {"green_alder": 0.40, "rhododendron": 0.20, "juniper": 0.30}  # real width of one cell, metres

# Variants: (name, height m, width m, seed). Alder heights sit in the 0.5 to 3 m of S263; alder widths and all
# rhododendron and juniper sizes are look choices from the brief (README marks which).
ALDER = [("green_alder_1", 2.2, 3.4, 11), ("green_alder_2", 1.5, 2.6, 12), ("green_alder_3", 3.0, 4.2, 13)]
RHODO = [("rhododendron_1", 0.6, 1.2, 21), ("rhododendron_2", 0.4, 0.9, 22), ("rhododendron_3", 0.8, 1.6, 23)]
JUNIPER = [("juniper_1", 0.3, 2.0, 31), ("juniper_2", 0.2, 1.2, 32), ("juniper_3", 0.4, 3.0, 33)]

# Roughness: look choices. Rhododendron leaves are glossy and leathery, juniper needles waxy-matt.
ROUGH = {"green_alder": 0.6, "rhododendron": 0.6, "juniper": 0.72}

Z = Vector((0, 0, 1))


def cell_uv(i):
    """UV rectangle of sprig cell i (Blender UVs: v = 0 at the bottom of the image)."""
    u0 = (i % 2) * 0.5
    v1 = 1 - (i // 2) * CELL_H / ATLAS
    return u0, u0 + CELL_W / ATLAS, v1 - CELL_H / ATLAS, v1


BARK_V0, BARK_V1 = 0.004, BARK_H / ATLAS - 0.004


def smoothstep(a, b, x):
    t = max(0.0, min(1.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def perp(v):
    a = Vector((1, 0, 0)) if abs(v.x) < 0.9 else Vector((0, 1, 0))
    return v.cross(a).normalized()


# ---------------------------------------------------------------- mesh builder

class Builder:
    """Collects woody tubes and leaf cards, then writes one mesh with UVs, a shading colour and custom normals."""

    def __init__(self):
        self.verts, self.faces, self.face_uvs, self.face_kind = [], [], [], []
        self.tubes = []   # (polyline, radii, sides)
        self.cards = []   # (base, up, side, w, h, cell)

    def tube(self, pts, radii, sides):
        self.tubes.append((pts, radii, sides))

    def card(self, base, up, side, w, h, cell):
        self.cards.append((base, up.normalized(), side.normalized(), w, h, cell))

    def top(self):
        z = [p.z for pts, r, n in self.tubes for p in pts]
        z += [(base + up * h).z + 0.12 * h for base, up, side, w, h, cell in self.cards]  # + the corner fold
        return max(z)

    def tris(self):
        t = sum(2 * s * (len(p) - 1) for p, r, s in self.tubes)
        return t + 2 * len(self.cards)

    def build(self, name, centre, radii, ao_floor, normal_bend, u_metres):
        """centre and radii: the ellipsoid the shading and bent normals use."""
        verts, faces, uvs, loop_normals, ao = [], [], [], [], []

        def shade(p):
            d = Vector(((p.x - centre.x) / radii.x, (p.y - centre.y) / radii.y, (p.z - centre.z) / radii.z)).length
            ground = 0.72 + 0.28 * smoothstep(0.0, 0.5 * (centre.z + radii.z), p.z)
            return (ao_floor + (1 - ao_floor) * smoothstep(0.1, 1.0, d)) * ground

        def outward(p):
            v = Vector(((p.x - centre.x) / radii.x ** 2, (p.y - centre.y) / radii.y ** 2,
                        (p.z - centre.z) / radii.z ** 2))
            return v.normalized() if v.length > 1e-6 else Z.copy()

        # Woody parts: rings along the polyline (parallel-transport frames), smooth radial normals.
        for pts, rad, sides in self.tubes:
            t0 = (pts[1] - pts[0]).normalized()
            n0 = perp(t0)
            frames, s_len = [], [0.0]
            for i in range(len(pts)):
                t = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
                n0 = (n0 - t * n0.dot(t)).normalized()
                frames.append((t, n0.copy(), t.cross(n0)))
                if i:
                    s_len.append(s_len[-1] + (pts[i] - pts[i - 1]).length)
            first = len(verts)
            for i, p in enumerate(pts):
                t, a, b = frames[i]
                for k in range(sides):
                    ang = 2 * math.pi * k / sides
                    verts.append(p + (a * math.cos(ang) + b * math.sin(ang)) * rad[i])
                    ao.append(shade(p))
            for i in range(len(pts) - 1):
                for k in range(sides):
                    k1 = (k + 1) % sides
                    q = [first + i * sides + k, first + i * sides + k1,
                         first + (i + 1) * sides + k1, first + (i + 1) * sides + k]
                    faces.append(q)
                    uu = [s_len[i] / u_metres, s_len[i] / u_metres, s_len[i + 1] / u_metres, s_len[i + 1] / u_metres]
                    vv = [BARK_V0 + (BARK_V1 - BARK_V0) * (k / sides), BARK_V0 + (BARK_V1 - BARK_V0) * ((k + 1) / sides)]
                    uvs.append([(uu[0], vv[0]), (uu[1], vv[1]), (uu[2], vv[1]), (uu[3], vv[0])])
                    ln = []
                    for (ii, kk) in ((i, k), (i, k1), (i + 1, k1), (i + 1, k)):
                        t, a, b = frames[ii]
                        ang = 2 * math.pi * kk / sides
                        ln.append((a * math.cos(ang) + b * math.sin(ang)).normalized())
                    loop_normals.append(ln)

        # Leaf cards: front face turned outward, normals bent toward "away from the centre".
        for base, up, side, w, h, cell in self.cards:
            n = side.cross(up)
            mid = base + up * (h * 0.5)
            if n.dot(outward(mid)) < 0:
                side = -side
                n = -n
            c = [base - side * (w / 2), base + side * (w / 2), base + side * (w / 2) + up * h,
                 base - side * (w / 2) + up * h]
            # Lift one top corner off the plane a little: the 2 triangles fold, so the card is not dead flat.
            c[2] = c[2] + n * (h * random.uniform(-0.12, 0.12))
            c[3] = c[3] + n * (h * random.uniform(-0.12, 0.12))
            first = len(verts)
            verts.extend(c)
            ao.extend(shade(p) for p in c)
            faces.append([first, first + 1, first + 2, first + 3])
            u0, u1, v0, v1 = cell_uv(cell)
            uvs.append([(u0, v0), (u1, v0), (u1, v1), (u0, v1)])
            loop_normals.append([(n * (1 - normal_bend) + outward(p) * normal_bend).normalized() for p in c])

        me = bpy.data.meshes.new(name)
        me.from_pydata([tuple(v) for v in verts], [], faces)
        uv = me.uv_layers.new(name="UVMap")
        col = me.color_attributes.new("Col", "BYTE_COLOR", "POINT")
        for i, a in enumerate(ao):
            col.data[i].color = (a, a, a, 1.0)
        normals = []
        for f, fu, fn in zip(me.polygons, uvs, loop_normals):
            for j, l in enumerate(f.loop_indices):
                uv.data[l].uv = fu[j]
                normals.append(fn[j])
        me.update()
        # Quads here; the glTF exporter splits each into 2 triangles, which is what the counts report.
        me.normals_split_custom_set(normals)
        me.validate()
        return me


# ---------------------------------------------------------------- green alder

def make_alder(name, H, W, seed):
    rng = random.Random(seed)
    random.seed(seed)
    b = Builder()
    branches = []  # (pts, eligible-from t) for leaf placement
    n_stems = rng.randint(10, 13)
    reach = W * 0.5
    for i in range(n_stems):
        az = math.radians(-90 + rng.uniform(-80, 80))
        base = Vector((rng.gauss(0, 0.07), rng.gauss(0, 0.07) + 0.08, -0.04))
        L = rng.uniform(0.8, 1.15) * math.hypot(H, reach * 0.8)
        knee = rng.uniform(0.2, 0.4)
        # Lying out downslope, then rising (S263: "prostrate to rising"). Angles are look choices.
        e0, e1 = math.radians(rng.uniform(4, 14)), math.radians(rng.uniform(28, 58))
        segs = 6
        pts, p = [base.copy()], base.copy()
        drift = math.radians(rng.uniform(-15, 15))
        for s_ in range(segs):
            t = (s_ + 0.5) / segs
            e = e0 + (e1 - e0) * smoothstep(knee - 0.15, knee + 0.25, t)
            a_ = az + drift * t
            step = Vector((math.cos(a_) * math.cos(e), math.sin(a_) * math.cos(e), math.sin(e))) * (L / segs)
            p = p + step
            pts.append(p.copy())
        r0 = rng.uniform(0.022, 0.038)
        b.tube(pts, [r0 * (1 - 0.8 * k / segs) for k in range(segs + 1)], 4)
        branches.append((pts, 0.25))
        # Side branches: spread sideways in near-flat sprays, the way alder holds its leaves to the light.
        for j in range(rng.randint(4, 6)):
            t = rng.uniform(0.3, 0.9)
            k = t * segs
            i0 = min(segs - 1, int(k))
            q0 = pts[i0].lerp(pts[i0 + 1], k - i0)
            tan = (pts[i0 + 1] - pts[i0]).normalized()
            side_h = tan.cross(Z)
            side_h = side_h.normalized() if side_h.length > 1e-3 else perp(tan)
            sgn = 1 if j % 2 == 0 else -1
            dirn = (tan * rng.uniform(0.4, 0.9) + side_h * sgn + Z * rng.uniform(0.0, 0.3)).normalized()
            bl = (1 - t) * L * rng.uniform(0.35, 0.6) + 0.2
            bp = [q0.copy()]
            for s_ in range(3):
                dirn = (dirn + Z * 0.08).normalized()
                bp.append(bp[-1] + dirn * (bl / 3))
            rb = r0 * (1 - 0.8 * t) * 0.6
            b.tube(bp, [rb, rb * 0.7, rb * 0.45, rb * 0.25], 3)
            branches.append((bp, 0.05))
    return b, branches


def place_alder_cards(b, branches, H, rng):
    lengths = []
    for pts, t0 in branches:
        L = sum((pts[i + 1] - pts[i]).length for i in range(len(pts) - 1))
        lengths.append(L * (1 - t0))
    total = sum(lengths)
    n_cards = (TRI_BUDGET - b.tris()) // 2
    allpts = [q for pts, _ in branches for q in pts]
    lo = Vector((min(q.x for q in allpts), min(q.y for q in allpts), 0))
    hi = Vector((max(q.x for q in allpts), max(q.y for q in allpts), max(q.z for q in allpts)))
    centre = (lo + hi) / 2
    centre.z = hi.z * 0.35
    rad = (hi - lo) / 2
    rad.z = hi.z * 0.68
    axis = centre
    h_cell = CELL_M["green_alder"] * CELL_H / CELL_W
    # Low-frequency lumps on the outer shell, so the crown is not a smooth dome.
    lobes = [(Vector((rng.gauss(0, 1), rng.gauss(0, 1), abs(rng.gauss(0, 1)))).normalized(), rng.uniform(0.1, 0.22))
             for _ in range(5)]

    def lump(d):
        return 1 + sum(amp * (max(0.0, d.dot(v)) ** 3 - 0.2) for v, amp in lobes)

    for n in range(n_cards):
        if rng.random() < 0.7:
            # On a branch or stem.
            r = rng.uniform(0, total)
            k = 0
            while r > lengths[k] and k < len(lengths) - 1:
                r -= lengths[k]
                k += 1
            pts, t0 = branches[k]
            t = t0 + (1 - t0) * (rng.random() ** 0.6)
            f = t * (len(pts) - 1)
            i0 = min(len(pts) - 2, int(f))
            p = pts[i0].lerp(pts[i0 + 1], f - i0)
            tan = (pts[i0 + 1] - pts[i0]).normalized()
        else:
            # Filling the outer crown between the stems, where the side shoots of side shoots would be.
            d = Vector((rng.gauss(0, 1), rng.gauss(0, 1), abs(rng.gauss(0, 1)) * 0.9 + 0.05)).normalized()
            f = rng.uniform(0.7, 1.0) * lump(d)
            p = Vector((centre.x + rad.x * f * d.x, centre.y + rad.y * f * d.y, centre.z + rad.z * f * d.z))
            if p.z < 0.15:
                p.z = 0.15 + rng.uniform(0, 0.2)
            tan = Vector((d.x, d.y, 0)).normalized() if Vector((d.x, d.y, 0)).length > 1e-3 else perp(Z)
        out = p - axis
        out.z = 0
        out = out.normalized() if out.length > 1e-4 else perp(Z)
        tan_h = Vector((tan.x, tan.y, 0))
        tan_h = tan_h.normalized() if tan_h.length > 1e-3 else out
        rnd = Vector((rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0, 1))).normalized()
        if rng.random() < 0.75:
            # Flat spray: card nearly level, leaves facing the sky.
            up = (out * 0.55 + tan_h * 0.35 + Z * rng.uniform(-0.05, 0.35) + rnd * 0.25).normalized()
            roll = rng.uniform(-30, 30)
        else:
            up = (tan * 0.5 + out * 0.4 + Z * 0.4 + rnd * 0.4).normalized()
            roll = rng.uniform(-60, 60)
        s0 = up.cross(Z)
        s0 = s0.normalized() if s0.length > 1e-3 else perp(up)
        side = Quaternion(up, math.radians(roll)) @ s0
        sc = rng.uniform(0.75, 1.05)
        b.card(p, up, side, CELL_M["green_alder"] * sc, h_cell * sc, rng.randrange(4))


# ---------------------------------------------------------------- rhododendron

def make_rhodo(name, H, W, seed):
    rng = random.Random(seed)
    random.seed(seed)
    b = Builder()
    a, bb, c = W / 2, W / 2 * rng.uniform(0.8, 0.95), H
    for i in range(rng.randint(18, 24)):
        az = rng.uniform(0, 2 * math.pi)
        el = math.radians(rng.uniform(10, 60))
        f = rng.uniform(0.55, 0.8)
        end = Vector((a * f * math.cos(az) * math.cos(el), bb * f * math.sin(az) * math.cos(el), c * f * math.sin(el)))
        start = Vector((rng.gauss(0, 0.04), rng.gauss(0, 0.04), -0.03))
        mid = start.lerp(end, 0.5)
        mid.z = end.z * 0.35
        pts = [start, mid.lerp(start, 0.4), mid, end]
        r0 = rng.uniform(0.008, 0.014)
        b.tube(pts, [r0, r0 * 0.8, r0 * 0.6, r0 * 0.4], 3)
    h_cell = CELL_M["rhododendron"] * CELL_H / CELL_W
    area = 2 * math.pi * ((a * bb + a * c + bb * c) / 3)  # rough upper-half ellipsoid surface
    n_cards = min((TRI_BUDGET - b.tris()) // 2, int(12 * area / (CELL_M["rhododendron"] * h_cell)))
    # Lumps: a cushion is several shoot clusters pressed together, not a smooth dome.
    lobes = [(Vector((rng.gauss(0, 1), rng.gauss(0, 1), abs(rng.gauss(0, 1)) + 0.3)).normalized(),
              rng.uniform(0.12, 0.25)) for _ in range(7)]
    for _ in range(n_cards):
        az = rng.uniform(0, 2 * math.pi)
        el = math.asin(rng.uniform(-0.05, 1.0))
        d = Vector((math.cos(az) * math.cos(el), math.sin(az) * math.cos(el), math.sin(el)))
        bump = 1 + sum(amp * (max(0.0, d.dot(v)) ** 4 - 0.15) for v, amp in lobes)
        f = (0.62 + 0.38 * rng.random() ** 0.6) * bump * (1.12 if rng.random() < 0.08 else 1.0)
        dz = math.sin(el)
        p = Vector((a * f * math.cos(az) * math.cos(el), bb * f * math.sin(az) * math.cos(el), c * f * dz ** 0.85
                    if dz > 0 else 0.0))
        p.z = max(p.z, 0.03)
        nrm = Vector((p.x / a ** 2, p.y / bb ** 2, p.z / c ** 2)).normalized()
        rnd = Vector((rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0, 1))).normalized()
        up = (nrm * 0.6 + Z * 0.5 + rnd * 0.35).normalized()
        s0 = up.cross(Z)
        s0 = s0.normalized() if s0.length > 1e-3 else perp(up)
        side = Quaternion(up, math.radians(rng.uniform(-60, 60))) @ s0
        sc = rng.uniform(0.8, 1.1)
        h = h_cell * sc
        b.card(p - up * (h * 0.45), up, side, CELL_M["rhododendron"] * sc, h, rng.randrange(4))
    return b


# ---------------------------------------------------------------- juniper

def make_juniper(name, H, W, seed):
    rng = random.Random(seed)
    random.seed(seed)
    b = Builder()
    a = W / 2
    bb = a * rng.uniform(0.6, 0.75)

    def zmax(px, py):
        rho = min(1.0, math.hypot(px / a, py / bb))
        return H * (1 - rho ** 2) ** 0.6

    arms = []
    for i in range(rng.randint(9, 12)):
        az = (i / 11) * 2 * math.pi + rng.uniform(-0.25, 0.25)
        dirn = Vector((math.cos(az), math.sin(az) * bb / a, 0))
        reach = rng.uniform(0.55, 0.82) * a * math.hypot(math.cos(az), math.sin(az) * bb / a)
        pts = []
        for s in range(5):
            t = s / 4
            q = dirn.normalized() * reach * t
            q.z = 0.01 + 0.35 * zmax(q.x, q.y) * math.sin(math.pi * t) - 0.03 * (1 - t)
            q += Vector((rng.gauss(0, 0.03), rng.gauss(0, 0.03), 0)) * t
            pts.append(q)
        r0 = rng.uniform(0.014, 0.024)
        b.tube(pts, [r0 * (1 - 0.75 * k / 4) for k in range(5)], 4)
        arms.append(pts)
    h_cell = CELL_M["juniper"] * CELL_H / CELL_W
    area = math.pi * a * bb
    n_cards = min((TRI_BUDGET - b.tris()) // 2, int(16 * area / (CELL_M["juniper"] * h_cell)))
    for _ in range(n_cards):
        # Near an arm, or anywhere in the mat.
        if rng.random() < 0.6:
            pts = rng.choice(arms)
            t = rng.uniform(0.15, 1.0)
            f = t * 4
            i0 = min(3, int(f))
            p = pts[i0].lerp(pts[i0 + 1], f - i0) + Vector((rng.gauss(0, 0.12), rng.gauss(0, 0.12), 0))
        else:
            rr = math.sqrt(rng.random()) * 0.95
            az = rng.uniform(0, 2 * math.pi)
            p = Vector((a * rr * math.cos(az), bb * rr * math.sin(az), 0))
        zm = zmax(p.x, p.y)
        p.z = max(0.02, zm * (0.35 + 0.65 * rng.random() ** 0.5))
        out = Vector((p.x / a ** 2, p.y / bb ** 2, 0))
        out = out.normalized() if out.length > 1e-4 else perp(Z)
        out = Quaternion(Z, math.radians(rng.uniform(-40, 40))) @ out
        up = (out + Z * math.tan(math.radians(rng.uniform(5, 30)))).normalized()
        s0 = up.cross(Z).normalized()
        side = Quaternion(up, math.radians(rng.uniform(-22, 22))) @ s0
        sc = rng.uniform(0.8, 1.15)
        h = h_cell * sc
        b.card(p - up * (h * 0.5), up, side, CELL_M["juniper"] * sc, h, rng.randrange(4))
    return b


# ---------------------------------------------------------------- materials

def material(species):
    m = bpy.data.materials.new(species)
    m.use_nodes = True
    m.use_backface_culling = False  # exported as doubleSided
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = ROUGH[species]
    tex = nt.nodes.new("ShaderNodeTexImage")
    path = os.path.join(CARD_TEX, f"{species}_atlas.png")
    tex.image = bpy.data.images.load(path)
    tex.image.alpha_mode = "STRAIGHT"
    attr = nt.nodes.new("ShaderNodeVertexColor")
    attr.layer_name = "Col"
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.blend_type = "MULTIPLY"
    mix.inputs["Factor"].default_value = 1.0
    nt.links.new(tex.outputs["Color"], mix.inputs["A"])
    nt.links.new(attr.outputs["Color"], mix.inputs["B"])
    nt.links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])
    # Round the alpha to 0 or 1: the glTF exporter reads this as alphaMode MASK (cut-off 0.5).
    rnd = nt.nodes.new("ShaderNodeMath")
    rnd.operation = "ROUND"
    nt.links.new(tex.outputs["Alpha"], rnd.inputs[0])
    nt.links.new(rnd.outputs[0], bsdf.inputs["Alpha"])
    return m


# ---------------------------------------------------------------- build everything

for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)
scene = bpy.context.scene
coll = scene.collection

stats = {}
groups = {"green_alder": [], "rhododendron": [], "juniper": []}
mats = {k: material(k) for k in groups}


def finish(species, name, b, H, W, centre, radii, ao_floor, bend, u_metres):
    me = b.build(name, centre, radii, ao_floor, bend, u_metres)
    me.materials.append(mats[species])
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    # Last small correction so the tallest point is the target height (uniform; fitted() keeps it near 1).
    zs = [v.co.z for v in me.vertices]
    k = H / max(zs)
    me.transform(Matrix.Scale(k, 4))
    me.update()
    xs = [v.co.x for v in me.vertices]
    ys = [v.co.y for v in me.vertices]
    stats[name] = {
        "triangles": sum(len(p.vertices) - 2 for p in me.polygons),
        "cards": len(b.cards),
        "height_m": round(max(v.co.z for v in me.vertices), 2),
        "width_x_m": round(max(xs) - min(xs), 2),
        "depth_y_m": round(max(ys) - min(ys), 2),
        "scale_applied": round(k, 3),
    }
    groups[species].append(ob)


def fitted(make, H):
    """Build, then rebuild with the shape height corrected so the top of the leaves lands on H. Leaf cards keep
    their real size; only the woody frame stretches."""
    Hs = H
    for _ in range(3):
        b = make(Hs)
        Hs *= H / b.top()
    return make(Hs)


def alder_full(H, W, seed):
    b, branches = make_alder(None, H, W, seed)
    place_alder_cards(b, branches, H, random.Random(seed + 100))
    return b


for name, H, W, seed in ALDER:
    b = fitted(lambda h: alder_full(h, W, seed), H)
    allp = [c[0] for c in b.cards]
    lo = Vector((min(p.x for p in allp), min(p.y for p in allp), 0))
    hi = Vector((max(p.x for p in allp), max(p.y for p in allp), max(p.z for p in allp)))
    centre = (lo + hi) / 2
    centre.z = hi.z * 0.45
    finish("green_alder", name, b, H, W, centre, (hi - lo) / 2 + Vector((0.2, 0.2, 0.2)), 0.5, 0.6, 0.6)

for name, H, W, seed in RHODO:
    b = fitted(lambda h: make_rhodo(name, h, W, seed), H)
    finish("rhododendron", name, b, H, W, Vector((0, 0, H * 0.25)), Vector((W / 2, W / 2, H * 0.8)), 0.4, 0.7, 0.3)

for name, H, W, seed in JUNIPER:
    b = fitted(lambda h: make_juniper(name, h, W, seed), H)
    finish("juniper", name, b, H, W, Vector((0, 0, -H * 0.3)), Vector((W / 2, W / 2 * 0.7, H * 1.3)), 0.45, 0.65,
           0.3)

# ---------------------------------------------------------------- export

os.makedirs(OUT, exist_ok=True)
for species, objs in groups.items():
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    path = os.path.join(OUT, f"{species}.glb")
    kw = dict(filepath=path, export_format="GLB", use_selection=True, export_apply=True, export_yup=True,
              export_normals=True, export_texcoords=True, export_image_format="AUTO")
    try:
        bpy.ops.export_scene.gltf(**kw, export_vertex_color="ACTIVE")
    except TypeError:
        bpy.ops.export_scene.gltf(**kw)
    stats[species + ".glb KB"] = round(os.path.getsize(path) / 1024)

print("SHRUB_STATS " + json.dumps(stats))
with open(os.path.join(HERE, "shrub_stats.json"), "w") as fh:
    json.dump(stats, fh, indent=1)

# ---------------------------------------------------------------- preview scene

sc = scene
sc.render.engine = "CYCLES"
try:
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "METAL"
    prefs.get_devices()
    for d in prefs.devices:
        d.use = True
    sc.cycles.device = "GPU"
except Exception as e:
    print("GPU not used:", e)
sc.cycles.samples = 128
sc.cycles.use_denoising = True
sc.render.film_transparent = False

world = bpy.data.worlds.new("sky")
world.use_nodes = True
sc.world = world
bg = world.node_tree.nodes["Background"]
bg.inputs["Color"].default_value = (0.42, 0.58, 0.85, 1)
bg.inputs["Strength"].default_value = 0.9

# Sun as in the scene (web/src/main.js): azimuth 125 degrees clockwise from north, elevation 33 degrees.
# Blender: north is +y, east is +x.
sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
coll.objects.link(sun)
sun.data.energy = 4.0
sun.data.angle = math.radians(0.6)
az, el = math.radians(125), math.radians(33)
to_sun = Vector((math.sin(az) * math.cos(el), math.cos(az) * math.cos(el), math.sin(el)))
sun.rotation_euler = to_sun.to_track_quat("Z", "Y").to_euler()

# Grass-coloured ground: two greens mixed by noise (colours near the sunny grass in web/src/ground-detail.js).
gm = bpy.data.materials.new("ground")
gm.use_nodes = True
nt = gm.node_tree
gb = nt.nodes["Principled BSDF"]
gb.inputs["Roughness"].default_value = 0.95
noise = nt.nodes.new("ShaderNodeTexNoise")
noise.inputs["Scale"].default_value = 3.0
noise.inputs["Detail"].default_value = 8.0
ramp = nt.nodes.new("ShaderNodeValToRGB")
ramp.color_ramp.elements[0].color = (0.10, 0.17, 0.035, 1)   # about sRGB (92,116,52)
ramp.color_ramp.elements[1].color = (0.25, 0.27, 0.09, 1)    # about sRGB (137,142,84), drier
nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
nt.links.new(ramp.outputs["Color"], gb.inputs["Base Color"])
bm = bmesh.new()
bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=60)
ground = bpy.data.objects.new("ground", bpy.data.meshes.new("ground"))
bm.to_mesh(ground.data)
bm.free()
ground.data.materials.append(gm)
coll.objects.link(ground)

# A 1.8 m figure (plain grey stand-in: legs, body, arms, head).
fm = bpy.data.materials.new("figure")
fm.use_nodes = True
fm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.35, 0.35, 0.37, 1)
bm = bmesh.new()
for x in (-0.1, 0.1):
    bmesh.ops.create_cone(bm, cap_ends=True, segments=10, radius1=0.075, radius2=0.09, depth=0.86,
                          matrix=Matrix.Translation((x, 0, 0.43)))
bmesh.ops.create_cone(bm, cap_ends=True, segments=12, radius1=0.17, radius2=0.2, depth=0.62,
                      matrix=Matrix.Translation((0, 0, 1.16)))
for x in (-0.25, 0.25):
    bmesh.ops.create_cone(bm, cap_ends=True, segments=8, radius1=0.045, radius2=0.055, depth=0.66,
                          matrix=Matrix.Translation((x, 0, 1.12)))
bmesh.ops.create_uvsphere(bm, u_segments=14, v_segments=8, radius=0.115, matrix=Matrix.Translation((0, 0, 1.685)))
fig = bpy.data.objects.new("figure_1.8m", bpy.data.meshes.new("figure"))
bm.to_mesh(fig.data)
bm.free()
fig.data.materials.append(fm)
coll.objects.link(fig)

# Layout: the camera looks north (+y), upslope; alder stems lean toward the camera (downslope).
place = {
    "green_alder_1": (-1.7, 6.2, 0), "green_alder_2": (2.9, 7.6, 15), "green_alder_3": (-6.5, 9.5, -10),
    "rhododendron_1": (-0.5, 2.3, 0), "rhododendron_3": (2.4, 3.4, 40), "rhododendron_2": (3.6, 1.6, 0),
    "juniper_3": (-3.4, 2.6, 20), "juniper_1": (1.1, 0.7, -30), "juniper_2": (-1.6, -0.2, 0),
}
for name, (x, y, rot) in place.items():
    o = bpy.data.objects[name]
    o.location = (x, y, 0)
    o.rotation_euler = (0, 0, math.radians(rot))
fig.location = (0.9, 4.6, 0)

cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
coll.objects.link(cam)
sc.camera = cam
sc.render.resolution_x, sc.render.resolution_y = 1600, 900
sc.render.image_settings.file_format = "PNG"
sc.render.image_settings.color_mode = "RGB"


def shot(loc, target, focal, path):
    cam.location = loc
    cam.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = focal
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    img = bpy.data.images.load(path)
    px = np.empty(img.size[0] * img.size[1] * 4, dtype=np.float32)
    img.pixels.foreach_get(px)
    bpy.data.images.remove(img)
    os.remove(path)
    return px


tmp = os.path.join(HERE, "_tmp_preview")
a = shot((0.4, -5.2, 1.65), (0.2, 3.5, 0.75), 32, tmp + "_a.png")    # close-up, standing eye height
b2 = shot((0.7, -1.3, 0.30), (0.2, 3.0, 0.55), 20, tmp + "_b.png")   # ptarmigan eye height, 0.3 m

W_, H_ = sc.render.resolution_x, sc.render.resolution_y
out = bpy.data.images.new("preview", W_, H_ * 2 + 8)
gap = np.ones(W_ * 8 * 4, dtype=np.float32)
# Blender images start at the bottom row: the bird's view goes below, the close-up above.
out.pixels.foreach_set(np.concatenate([b2, gap, a]))
out.filepath_raw = os.path.join(HERE, "preview_shrubs_realistic.png")
out.file_format = "PNG"
out.save()

bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "shrubs_realistic.blend"), relative_remap=True)
print("done")

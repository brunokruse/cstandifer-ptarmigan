# RETIRED (2026-12-02): see the note at OUT below. Trees and shrubs for the Col de Balme slope, summer look only. Drafted by script (AI) for Caitlin to refine in
# Blender if she likes; credit shared.
#
# Trees (decision 2026-12-02, option B): one stylised low-poly pine from the free CC0 Quaternius "Pine Trees" group
# (quaternius/pines_C2.glb, licence in quaternius/LICENSE.md). It is a generic conifer, not a named species.
#   conifer   dark, dense: the stand-in for spruce and arolla
#   larch     the same model, lighter green, tiers thinned and spaced so the trunk and sky show through (summer larch)
# Shrubs (decision 2026-12-02, option A), made here:
#   green_alder   low dense thicket, several stems lying downslope then rising
#   rhododendron  knee-high rounded dark-green cushion, no flowers
#   juniper       flat prostrate mat, blue-grey green
# Far cards: one side-on picture with alpha of each tree, for distant forest.
#
# Sizes: see world/source/trees/README.md for which are sourced and which are look choices.
#
# Coordinates: Blender is z-up; the glTF files are y-up (the exporter converts). Every mesh has its origin at the
# trunk or stem base on the ground, centred. Shrub stems lean toward glTF +z (Blender -y): the engine turns +z
# downslope, like the rock fins. Units are metres.
#
# Colour: the material holds the hue (base colour) and the vertex colour (COLOR_0) holds only a grey shading term
# (darker underneath and inside), so the engine can retint a species without touching the shading.
#
# Run: /Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --python world/source/trees/make_trees.py
# Writes world/exports/trees/{conifer,larch,green_alder,rhododendron,juniper}.glb, world/exports/trees/cards/*.png
# and cards.json, world/source/trees/trees_draft.blend and world/source/trees/preview.png.

import bpy, bmesh, json, math, os, random
from mathutils import Vector, Matrix, noise

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
# RETIRED 2026-12-02. The stylised trees and shrubs are superseded by make_shrubs.py (shrubs) and
# make_realistic_trees.py (trees and far cards). Kept for reference only. So that a rerun can never overwrite the
# real exports again, it now writes into world/source/trees/retired_stylised/ (not world/exports/).
OUT = os.path.join(HERE, "retired_stylised")
CARDS = os.path.join(OUT, "cards")
os.makedirs(CARDS, exist_ok=True)
SOURCE_PINES = os.path.join(HERE, "quaternius", "pines_C2.glb")

# ---------------------------------------------------------------- settings

# Tree height of the tallest variant, in metres. 12 m is the top of the 10 to 12 m given for arolla (S264, Alps
# general). Larch and spruce heights are not sourced in the forest review. The engine can scale per instance.
TREE_HEIGHT_M = 12.0

# Colours in sRGB 0 to 255. All are look choices (no source gives a colour), made to sit with the grass colours in
# web/src/ground-detail.js (92,122,34 to 200,178,100) without matching them.
COL = {
    "conifer_leaf": (38, 60, 40),     # dark blue-green
    "conifer_bark": (76, 60, 50),
    "larch_leaf": (122, 154, 66),     # fresh light green (summer needles)
    "larch_bark": (112, 78, 60),      # warmer, redder bark
    "alder_leaf": (74, 116, 42),      # mid green, a little darker and bluer than the sunny grass
    "alder_stem": (98, 92, 84),       # grey-brown
    "rhodo_leaf": (36, 64, 34),       # dark glossy green
    "juniper_leaf": (84, 110, 96),    # blue-grey green
}

# Shrub variants: (name, height m, width m, seed). Heights in the alder row sit in the 0.5 to 3 m of S263; the others
# are look choices taken from the brief (README marks which).
ALDER = [("green_alder_1", 2.2, 3.4, 11), ("green_alder_2", 1.5, 2.6, 12), ("green_alder_3", 3.0, 4.2, 13)]
RHODO = [("rhododendron_1", 0.6, 1.2, 21), ("rhododendron_2", 0.4, 0.9, 22), ("rhododendron_3", 0.8, 1.6, 23)]
JUNIPER = [("juniper_1", 0.3, 2.0, 31), ("juniper_2", 0.2, 1.2, 32), ("juniper_3", 0.4, 3.0, 33)]


def lin(c):
    return tuple((v / 255) ** 2.2 for v in c) + (1.0,)


def material(name, colour, rough):
    # Base colour times the vertex colour (the grey shading term), so the preview shows what three.js will draw.
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = rough
    attr = nt.nodes.new("ShaderNodeVertexColor")
    attr.layer_name = "Col"
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.blend_type = "MULTIPLY"
    mix.inputs["Factor"].default_value = 1.0
    mix.inputs["A"].default_value = lin(colour)
    nt.links.new(attr.outputs["Color"], mix.inputs["B"])
    nt.links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])
    return m


def shade_mesh(me, fn):
    # Write a grey shading term per corner into the "Col" colour layer.
    if "Col" not in me.color_attributes:
        me.color_attributes.new("Col", "BYTE_COLOR", "CORNER")
    layer = me.color_attributes["Col"]
    for poly in me.polygons:
        for li in poly.loop_indices:
            v = me.vertices[me.loops[li].vertex_index]
            s = max(0.0, min(1.0, fn(v.co, v.normal, poly.material_index)))
            layer.data[li].color = (s, s, s, 1.0)


def tris(obj):
    return sum(len(p.vertices) - 2 for p in obj.data.polygons)


def link(obj):
    bpy.context.collection.objects.link(obj)
    return obj


def select_only(objs, active=None):
    for o in bpy.context.scene.objects:
        if o is not None:
            o.select_set(o in objs)
    bpy.context.view_layer.objects.active = active or (objs[0] if objs else None)


# ---------------------------------------------------------------- trees from the Quaternius group

def components(bm):
    seen, comps = set(), []
    for f in bm.faces:
        if f in seen:
            continue
        stack, comp = [f], []
        seen.add(f)
        while stack:
            g = stack.pop()
            comp.append(g)
            for e in g.edges:
                for h in e.link_faces:
                    if h not in seen:
                        seen.add(h)
                        stack.append(h)
        comps.append(comp)
    return comps


def centre(faces):
    vs = {v for f in faces for v in f.verts}
    return sum((v.co for v in vs), Vector()) / len(vs), min(v.co.z for v in vs), max(v.co.z for v in vs)


def load_pines():
    # The group holds about ten small pines. Each is one trunk (material 0) and five foliage tiers (material 1). Split
    # them, give each tier to the nearest trunk, and return the trees tallest first as lists of (kind, faces data).
    bpy.ops.import_scene.gltf(filepath=SOURCE_PINES)
    src = [o for o in bpy.context.scene.objects if o.type == "MESH"][0]
    bm = bmesh.new()
    bm.from_mesh(src.data)
    bm.transform(src.matrix_world)
    trunks, tiers = [], []
    for comp in components(bm):
        c, z0, z1 = centre(comp)
        polys = [[v.co.copy() for v in f.verts] for f in comp]
        (trunks if comp[0].material_index == 0 else tiers).append((c, z0, z1, polys))
    trees = [{"trunk": t, "tiers": []} for t in trunks]
    for tier in tiers:
        best = min(trees, key=lambda tr: (tr["trunk"][0].xy - tier[0].xy).length)
        best["tiers"].append(tier)
    for tr in trees:
        tr["height"] = max([tr["trunk"][2]] + [t[2] for t in tr["tiers"]]) - tr["trunk"][1]
    bm.free()
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    bpy.context.view_layer.update()
    trees = [t for t in trees if len(t["tiers"]) >= 4]
    trees.sort(key=lambda t: -t["height"])
    return trees


def build_tree(name, tree, scale, larch, seed):
    # One tree as a mesh, origin at the trunk base. For larch: each tier is narrowed and squashed about its own top
    # (so gaps open between tiers and the trunk shows), turned a little at random, and the trunk runs on to the tip.
    rnd = random.Random(seed)
    tc, tz0, tz1, tpolys = tree["trunk"]
    base = Vector((tc.x, tc.y, tz0))
    top = tz0 + tree["height"]
    bm = bmesh.new()

    def add(polys, mat, xf):
        for poly in polys:
            vs = [bm.verts.new(xf(p)) for p in poly]
            try:
                f = bm.faces.new(vs)
                f.material_index = mat
            except ValueError:
                pass

    def trunk_xf(p):
        q = p - base
        if larch:
            # Thinner trunk that runs on up to 85% of the tree height, tapering to a thin tip inside the top tier.
            z = q.z * (0.85 * tree["height"]) / (tz1 - tz0)
            t = z / tree["height"]
            k = 0.75 * (1 - 0.8 * t)
            q = Vector((q.x * k, q.y * k, z))
        return q * scale

    add(tpolys, 0, trunk_xf)
    for c, z0, z1, polys in tree["tiers"]:
        ang = rnd.uniform(-0.6, 0.6) if larch else 0.0
        rot = Matrix.Rotation(ang, 3, "Z")
        piv = Vector((tc.x, tc.y, z1))

        def tier_xf(p, piv=piv, rot=rot):
            q = p - piv
            if larch:
                q = Vector((q.x * 0.66, q.y * 0.66, q.z * 0.7))
            q = rot @ q
            return (q + piv - base) * scale

        add(polys, 1, tier_xf)
    bm.normal_update()
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    obj = link(bpy.data.objects.new(name, me))
    h = tree["height"] * scale

    def shade(co, n, mat):
        if mat == 0:
            return 0.85
        # Darker underneath the tiers and lower down the tree; a little lighter at the top.
        up = 0.5 + 0.5 * n.z
        return (0.55 + 0.35 * up) * (0.85 + 0.2 * co.z / h)

    shade_mesh(me, shade)
    return obj


# ---------------------------------------------------------------- shrubs

def blob(bm, centre_, radii, seed, subdiv=2):
    m = Matrix.Diagonal((radii[0], radii[1], radii[2], 1.0))
    m = Matrix.Translation(centre_) @ m
    res = bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=1.0, matrix=m)
    return res["verts"]


def tube(bm, points, r0, r1, sides=5):
    # A tapered tube along `points` (a stem). Open at both ends: the base sits under the ground, the tip in leaves.
    rings = []
    n = len(points)
    for i, p in enumerate(points):
        d = (points[min(i + 1, n - 1)] - points[max(i - 1, 0)]).normalized()
        a = d.orthogonal().normalized()
        b = d.cross(a)
        r = r0 + (r1 - r0) * i / (n - 1)
        rings.append([bm.verts.new(p + r * (math.cos(t) * a + math.sin(t) * b))
                      for t in (2 * math.pi * k / sides for k in range(sides))])
    for i in range(n - 1):
        for k in range(sides):
            bm.faces.new((rings[i][k], rings[i][(k + 1) % sides], rings[i + 1][(k + 1) % sides], rings[i + 1][k]))


def bezier(p0, p1, p2, steps):
    return [(1 - t) ** 2 * p0 + 2 * (1 - t) * t * p1 + t ** 2 * p2 for t in (i / steps for i in range(steps + 1))]


def fuse(obj, voxel, target_tris, bump, seed, floor=-0.05):
    # Same steps as the rock fins (make_fins.py): voxel remesh merges the overlapping blobs into one skin, smoothing
    # rounds it, two scales of noise make it lumpy (leaf masses), decimating brings it down to a game budget.
    select_only([obj])
    m = obj.modifiers.new("remesh", "REMESH")
    m.mode = "VOXEL"
    m.voxel_size = voxel
    bpy.ops.object.modifier_apply(modifier="remesh")
    m = obj.modifiers.new("smooth", "SMOOTH")
    m.factor = 0.6
    m.iterations = 4
    bpy.ops.object.modifier_apply(modifier="smooth")
    me = obj.data
    for v in me.vertices:
        p = v.co
        b = bump * (noise.noise(p * (3.0 / bump ** 0.5) + Vector((seed, 0, 0)))
                    + 0.4 * noise.noise(p * (9.0 / bump ** 0.5) + Vector((0, seed, 0))))
        v.co = p + v.normal * b
        if v.co.z < floor:
            v.co.z = floor
    me.update()
    m = obj.modifiers.new("decimate", "DECIMATE")
    m.ratio = min(1.0, target_tris / max(1, tris(obj)))
    bpy.ops.object.modifier_apply(modifier="decimate")
    for p in obj.data.polygons:
        p.use_smooth = True


def make_alder(name, h, w, seed):
    # Several stems from one root, lying out downslope (Blender -y = glTF +z) then rising: S263 "prostrate to
    # rising" stems. Leaf masses sit along the upper half of each stem and are fused into one lumpy canopy.
    rnd = random.Random(seed)
    stems_bm, leaf_bm = bmesh.new(), bmesh.new()
    k = h / 2.2
    for i in range(7):
        az = math.radians(-90 + rnd.uniform(-55, 55))          # around downslope
        out = w * rnd.uniform(0.22, 0.42)                         # how far it lies along the ground before rising
        rise = h * rnd.uniform(0.7, 0.95)
        d = Vector((math.cos(az), math.sin(az), 0))
        p0 = Vector((rnd.uniform(-0.15, 0.15), rnd.uniform(-0.15, 0.15), -0.1))
        p1 = p0 + d * out * 0.9 + Vector((0, 0, 0.15 * k))
        p2 = p0 + d * out * 1.25 + Vector((0, 0, rise))
        pts = bezier(p0, p1, p2, 6)
        tube(stems_bm, pts, 0.06 * k, 0.018 * k)
        for t in (0.45, 0.65, 0.82, 1.0):
            c = bezier(p0, p1, p2, 20)[int(t * 20)]
            r = rnd.uniform(0.32, 0.5) * k * (1.15 - 0.3 * t)
            blob(leaf_bm, c + Vector((rnd.uniform(-0.1, 0.1), rnd.uniform(-0.1, 0.1), 0.05 * k)),
                 (r * 1.25, r * 1.25, r * 0.8), seed + i)
    # Filler masses so the thicket reads as dense, not as separate balls.
    for j in range(5):
        a = rnd.uniform(0, 2 * math.pi)
        c = Vector((math.cos(a) * w * 0.18, -w * 0.2 + math.sin(a) * w * 0.18, h * rnd.uniform(0.35, 0.6)))
        r = 0.45 * k
        blob(leaf_bm, c, (r * 1.3, r * 1.3, r * 0.75), seed + 50 + j)
    leaves = link(bpy.data.objects.new(name + "_leaves", bpy.data.meshes.new(name + "_leaves")))
    leaf_bm.to_mesh(leaves.data)
    leaf_bm.free()
    fuse(leaves, 0.07 * k, 1500, 0.06 * k, seed, floor=0.15 * k)
    stems = link(bpy.data.objects.new(name, bpy.data.meshes.new(name)))
    stems_bm.to_mesh(stems.data)
    stems_bm.free()
    return join_parts(name, stems, leaves, "alder_stem", "alder_leaf", h)


def make_cushion(name, h, w, seed, flat, n_blobs, voxel, target, bump):
    # Rhododendron and juniper: overlapping squashed blobs in an irregular patch, fused into one lumpy body. `flat`
    # stretches the patch (juniper mats run out in one direction, a look choice).
    rnd = random.Random(seed)
    bm = bmesh.new()
    for i in range(n_blobs):
        a = rnd.uniform(0, 2 * math.pi)
        rr = rnd.random() ** 0.7
        x = math.cos(a) * rr * w * 0.32 * flat
        y = math.sin(a) * rr * w * 0.32 / flat
        edge = 1 - 0.55 * rr                                     # lower toward the rim, so it rounds off
        r = w * rnd.uniform(0.2, 0.3)
        blob(bm, Vector((x, y, h * 0.35 * edge)), (r, r, h * 0.62 * edge + 0.02), seed + i)
    obj = link(bpy.data.objects.new(name, bpy.data.meshes.new(name)))
    bm.to_mesh(obj.data)
    bm.free()
    fuse(obj, voxel, target, bump, seed, floor=-0.04)
    # Scale to the exact height asked for (ground at 0, the base sinks 4 cm into the turf).
    zmax = max(v.co.z for v in obj.data.vertices)
    for v in obj.data.vertices:
        v.co.z = v.co.z * h / zmax
    return obj


def join_parts(name, stems, leaves, stem_col, leaf_col, h):
    stems.data.materials.append(MATS[stem_col])
    leaves.data.materials.append(MATS[leaf_col])
    select_only([stems, leaves], stems)
    bpy.ops.object.join()
    for p in stems.data.polygons:
        p.use_smooth = True
    shade_mesh(stems.data, lambda co, n, mat: 0.8 if mat == 0 else (0.5 + 0.3 * (0.5 + 0.5 * n.z)) * (0.8 + 0.25 * co.z / h))
    return stems


# ---------------------------------------------------------------- build

bpy.ops.wm.read_factory_settings(use_empty=True)
MATS = {k: material(k, c, 0.5 if k == "rhodo_leaf" else 0.85) for k, c in COL.items()}

pines = load_pines()
scale = TREE_HEIGHT_M / pines[0]["height"]
groups = {"conifer": [], "larch": [], "green_alder": [], "rhododendron": [], "juniper": []}
for i, tree in enumerate(pines[:3]):
    for kind in ("conifer", "larch"):
        o = build_tree(f"{kind}_{i + 1}", tree, scale, kind == "larch", 70 + i)
        o.data.materials.append(MATS[f"{kind}_bark"])
        o.data.materials.append(MATS[f"{kind}_leaf"])
        groups[kind].append(o)

for name, h, w, seed in ALDER:
    groups["green_alder"].append(make_alder(name, h, w, seed))
for name, h, w, seed in RHODO:
    o = make_cushion(name, h, w, seed, 1.0, 12, 0.03, 700, 0.035)
    o.data.materials.append(MATS["rhodo_leaf"])
    shade_mesh(o.data, lambda co, n, mat, h=h: (0.55 + 0.4 * (0.5 + 0.5 * n.z)) * (0.8 + 0.25 * co.z / h))
    groups["rhododendron"].append(o)
for name, h, w, seed in JUNIPER:
    o = make_cushion(name, h, w, seed, 1.5, 16, 0.035, 800, 0.03)
    o.data.materials.append(MATS["juniper_leaf"])
    shade_mesh(o.data, lambda co, n, mat, h=h: (0.6 + 0.35 * (0.5 + 0.5 * n.z)) * (0.8 + 0.25 * co.z / h))
    groups["juniper"].append(o)

stats = {}
for kind, objs in groups.items():
    for o in objs:
        o.location = (0, 0, 0)
        xs = [v.co for v in o.data.vertices]
        stats[o.name] = dict(tris=tris(o), height=round(max(v.z for v in xs), 2),
                             width_x=round(max(v.x for v in xs) - min(v.x for v in xs), 2),
                             depth=round(max(v.y for v in xs) - min(v.y for v in xs), 2))

# Export: one file per species, each variant its own mesh at the origin (overlapping on purpose).
for kind, objs in groups.items():
    select_only(objs)
    path = os.path.join(OUT, f"{kind}.glb")
    kw = dict(filepath=path, export_format="GLB", use_selection=True, export_apply=True, export_yup=True)
    try:
        bpy.ops.export_scene.gltf(**kw, export_vertex_color="ACTIVE")
    except TypeError:
        bpy.ops.export_scene.gltf(**kw)
    stats[kind + ".glb bytes"] = os.path.getsize(path)

# ---------------------------------------------------------------- far cards (side-on picture with alpha)

sc = bpy.context.scene
sc.render.engine = "BLENDER_EEVEE"
sc.render.film_transparent = True
sc.view_settings.view_transform = "Standard"
world = bpy.data.worlds.new("w")
world.use_nodes = True
sc.world = world
bg = world.node_tree.nodes["Background"]
sun = link(bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN")))
cam = link(bpy.data.objects.new("cam", bpy.data.cameras.new("cam")))
sc.camera = cam


def render_card(obj, path, px_w=256, px_h=512):
    # Soft, even light (mostly sky, a weak sun from the camera side and above), so the card is close to plain colour
    # with gentle shading and the engine's own light can do the rest.
    for o in sc.objects:
        o.hide_render = o.type == "MESH" and o is not obj
    bg.inputs["Color"].default_value = (1, 1, 1, 1)
    bg.inputs["Strength"].default_value = 0.9
    sun.data.energy = 1.5
    sun.rotation_euler = (math.radians(40), 0, math.radians(-20))
    h = max(v.co.z for v in obj.data.vertices)
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = h * 1.02
    cam.location = (0, -50, h * 1.02 / 2)
    cam.rotation_euler = (math.radians(90), 0, 0)
    sc.render.resolution_x, sc.render.resolution_y = px_w, px_h
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGBA"
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    return dict(file=os.path.basename(path), height_m=round(h * 1.02, 3), width_m=round(h * 1.02 * px_w / px_h, 3),
                base_at_bottom_m=round(h * 0.01, 3), pixels=[px_w, px_h])


cards = {}
for kind in ("conifer", "larch"):
    cards[kind] = render_card(groups[kind][0], os.path.join(CARDS, f"{kind}_card.png"))
with open(os.path.join(CARDS, "cards.json"), "w") as f:
    json.dump({"note": "Side-on far cards of conifer_1 and larch_1. A quad of width_m by height_m with its bottom edge "
               "base_at_bottom_m below the ground point shows the tree at the scale of the GLB (TREE_HEIGHT_M).",
               "tree_height_m": TREE_HEIGHT_M, "cards": cards}, f, indent=2)

# ---------------------------------------------------------------- preview: everything in a row, with a 1.8 m figure

for o in sc.objects:
    o.hide_render = False
sc.render.film_transparent = False
bg.inputs["Color"].default_value = (0.55, 0.66, 0.82, 1)
bg.inputs["Strength"].default_value = 0.8
sun.data.energy = 3.5
sun.rotation_euler = (math.radians(50), 0, math.radians(-35))

# Figure 1.8 m (a plain red stand-in), placed between the trees and the shrubs so it shows in both panels.
fig_mat = bpy.data.materials.new("figure")
fig_mat.use_nodes = True
fig_mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.55, 0.12, 0.08, 1)
bm = bmesh.new()
bmesh.ops.create_cone(bm, cap_ends=True, segments=10, radius1=0.2, radius2=0.2, depth=1.55,
                      matrix=Matrix.Translation((0, 0, 0.775)))
bmesh.ops.create_uvsphere(bm, u_segments=10, v_segments=6, radius=0.125, matrix=Matrix.Translation((0, 0, 1.675)))
fig = link(bpy.data.objects.new("figure_1.8m", bpy.data.meshes.new("figure")))
bm.to_mesh(fig.data)
bm.free()
fig.data.materials.append(fig_mat)

x = 0.0
for o in groups["conifer"] + groups["larch"]:
    wx = stats[o.name]["width_x"]
    x += wx / 2
    o.location = (x, 0, 0)
    x += wx / 2 + 0.6
shrub_x0 = x
x += 0.4
fig.location = (x, 0, 0)
x += 1.0
for o in groups["green_alder"] + groups["rhododendron"] + groups["juniper"]:
    wx = stats[o.name]["width_x"]
    x += wx / 2
    o.location = (x, 0, 0)
    x += wx / 2 + 0.6

# A chequered scale bar along the front, 1 m per block.
bar_mats = []
for k, c in enumerate(((0.03, 0.03, 0.03, 1), (0.9, 0.9, 0.9, 1))):
    m = bpy.data.materials.new(f"bar{k}")
    m.use_nodes = True
    m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = c
    bar_mats.append(m)
for i in range(int(math.ceil(x))):
    bpy.ops.mesh.primitive_cube_add(size=1, location=(i + 0.5, -3.2, 0.02))
    c = bpy.context.active_object
    c.scale = (1, 0.15, 0.04)
    c.data.materials.append(bar_mats[i % 2])
bpy.ops.mesh.primitive_plane_add(size=1, location=(x / 2, 0, -0.01))
ground = bpy.context.active_object
ground.scale = (x + 20, 40, 1)
gm = bpy.data.materials.new("ground")
gm.use_nodes = True
gm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = lin((120, 136, 70))
ground.data.materials.append(gm)


def panel(x0, x1, px_w, px_h, z_mid, path):
    span = x1 - x0
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = span
    tilt = math.radians(6)
    cam.location = ((x0 + x1) / 2, -60, z_mid + 60 * math.tan(tilt))
    cam.rotation_euler = (math.radians(90) - tilt, 0, 0)
    sc.render.resolution_x, sc.render.resolution_y = px_w, px_h
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    img = bpy.data.images.load(path)
    px = list(img.pixels)
    bpy.data.images.remove(img)
    os.remove(path)
    return px


# Two panels stitched into one PNG: top, everything at the same scale; bottom, the shrubs and the figure close up
# (also at one shared scale). The chequered bar is 1 m per block in both.
W = 2600
top_h, low_h = 820, 620
top = panel(-0.8, x + 0.8, W, top_h, 5.6, os.path.join(HERE, "_top.png"))
low = panel(shrub_x0 - 0.3, x + 0.3, W, low_h, 1.6, os.path.join(HERE, "_low.png"))
out = bpy.data.images.new("preview", W, top_h + low_h + 8, alpha=False)
gap = [1.0, 1.0, 1.0, 1.0] * (W * 8)
out.pixels = low + gap + top  # Blender images start at the bottom row
out.filepath_raw = os.path.join(OUT, "preview.png")
out.file_format = "PNG"
out.save()

bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "trees_draft.blend"))
print("STATS", json.dumps(stats))
print("CARDS", json.dumps(cards))

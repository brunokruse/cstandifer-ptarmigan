# Rock fins, ribs and blades: the layered rock standing almost on edge that breaks through the turf along the Balme
# ridges (Caitlin's reference photos, private; geology review section 13). Drafted by script (AI) for Caitlin to
# refine in Blender if she likes; credit shared.
#
# Each piece is a stack of thin sheets (the layering) standing upright, 1 m tall before scaling in the game: sheets
# vary in height and length, are slightly offset and tilted, and their tops are broken into teeth, so the piece reads
# as layered rock split along its foliation, not a smooth blade. Local axes: x along the strike (the fin's length),
# y up, z across the layering (thickness). The game turns them to the real strike and dip.
#
# Run: /Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --python world/source/rocks/make_fins.py
# Writes world/source/rocks/fins_draft.blend, world/exports/rocks/fins.glb (one mesh per shape, named fin_1...)
# and world/source/rocks/fins_preview_{side,end,above}.png.

import bpy, bmesh, math, os, random
from mathutils import Vector, noise

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
GLB = os.path.join(ROOT, "world", "exports", "rocks", "fins.glb")
os.makedirs(os.path.dirname(GLB), exist_ok=True)

# Shapes: (name, length, sheets, sheet thickness, height variation, teeth). Lengths and thicknesses are relative to a
# 1 m height; a look built from the photos, not measured.
SHAPES = [
    # (name, length, sheets, sheet thickness, extra drop, teeth, front height, body depth): wedges with real depth
    # across the layering, many uneven sheets, the front tallest and the rest stepping down into the turf.
    ("fin_1", 2.4, 16, 0.02, 0.2, 6, 1.0, 2.4),
    ("fin_2", 1.6, 13, 0.025, 0.6, 5, 0.8, 1.8),
    ("fin_3", 3.2, 20, 0.02, 0.3, 7, 0.9, 3.2),
    ("fin_4", 1.4, 12, 0.03, 0.8, 4, 0.5, 2.0),   # low ledge, short raised edge
    ("fin_5", 2.2, 16, 0.02, 0.4, 5, 0.75, 2.4),
    ("fin_6", 2.8, 16, 0.025, 1.2, 5, 0.45, 3.0), # mostly low ledge
    ("fin_7", 1.8, 20, 0.012, 0.4, 6, 0.8, 2.0),  # thin layers (schist-like)
    ("fin_8", 1.6, 10, 0.04, 0.5, 4, 0.9, 2.2),   # thicker layers (gneiss-like)
]


def sheet(bm, rnd, x0, x1, z0, thick, h, teeth, seed, blocks=None, rise=0.0):
    # One sheet: a box from x0 to x1, z0 to z0 + thick, whose top is broken into teeth and whose faces are a bit rough.
    nx = max(4, teeth * 2)
    # Blocky broken top: the sheet is cut into `teeth` blocks of random height (steps where joints cross it), rising
    # toward one end, so the outline is stepped and sloping rather than a row of spikes.
    # Ragged: many blocks of very different height, some broken right down, plus chipped corners.
    # The blocks are shared by the whole fin (make_fin), each sheet only nudged a little, so neighbouring layers blend
    # into one ragged ledge instead of each sheet standing up on its own (Caitlin: "not a layercake", 2026-12-02).
    block_h = [b * (0.95 + 0.1 * rnd.random()) for b in blocks]
    top = []
    for i in range(nx + 1):
        t = i / nx
        b = block_h[min(teeth - 1, int(t * teeth))]
        # Ends broken off and tapering into the ground, not clean cuts.
        end = min(1.0, max(0.0, (0.5 - abs(t - 0.5)) * 3.5))
        top.append(h * b * (1 + rise * (t - 0.5)) * (0.1 + 0.9 * end ** 0.7) * (0.96 + 0.08 * rnd.random()))
    verts = {}
    for i in range(nx + 1):
        x = x0 + (x1 - x0) * i / nx
        for k, z in enumerate((z0, z0 + thick)):
            for j, y in enumerate((-0.45, top[i])):  # base sunk 45 cm below the ground
                # The layering leans: each sheet tilts across its thickness as it rises (steep, not vertical).
                p = Vector((x, y, z + 0.35 * max(y, 0.0)))
                p.z += 0.015 * noise.noise(Vector((x * 4, y * 4, seed)))
                p.x += 0.02 * noise.noise(Vector((y * 3, z * 9, seed + 5)))
                verts[i, k, j] = bm.verts.new(p)
    for i in range(nx):
        for k in (0, 1):
            f = (verts[i, k, 0], verts[i + 1, k, 0], verts[i + 1, k, 1], verts[i, k, 1])
            bm.faces.new(f if k == 1 else f[::-1])
        bm.faces.new((verts[i, 0, 1], verts[i + 1, 0, 1], verts[i + 1, 1, 1], verts[i, 1, 1]))  # top
        bm.faces.new((verts[i, 1, 0], verts[i + 1, 1, 0], verts[i + 1, 0, 0], verts[i, 0, 0]))  # bottom (closed, so it can be fused)
    for i, s in ((0, -1), (nx, 1)):
        f = (verts[i, 0, 0], verts[i, 1, 0], verts[i, 1, 1], verts[i, 0, 1])
        bm.faces.new(f if s < 0 else f[::-1])


def make_fin(name, length, sheets, thick, hvar, teeth, seed, loc, front=1.0, back_m=1.6):
    # A wedge, not a free-standing slab (Caitlin: they looked like tombstones or rock crystal): a steep broken front
    # (the first sheets), then the body behind it stepping down sheet by sheet into the turf, its back merging with
    # the ground. `front` is the height of the front edge, `back_m` how far the ledge runs back (in 1 m units).
    # The stack runs from z = 0 (front) to z = back_m (back), so local +z points back into the slope.
    rnd = random.Random(seed)
    bm = bmesh.new()
    n = sheets
    step = back_m / n * 0.95
    # Ragged stepped ledges, not pillars: block heights close together, an occasional notch broken down.
    blocks = [(0.6 + 0.4 * rnd.random() ** 0.6) if rnd.random() > 0.18 else 0.4 + 0.15 * rnd.random() for _ in range(teeth)]
    rise = rnd.choice((-1, 1)) * (0.1 + 0.2 * rnd.random())
    ph = rnd.random() * 6.28
    z = 0.0
    bounds = []
    for s in range(n):
        t = s / max(1, n - 1)
        # Height falls away behind the front: a short steep front, then a long low ramp with small steps.
        # The ramp stays clearly above the turf (grass is 5 to 15 cm tall): a gentle fall from the front edge to a low
        # back lip of about a fifth of the front height, so the body reads as rock, not hidden under grass.
        # Height, length and offset change smoothly from sheet to sheet, so the ends and back read as one sloping surface.
        h = front * (0.22 + 0.78 * (1 - t) ** (0.7 + 0.5 * hvar)) * (0.95 + 0.05 * math.sin(ph + s * 0.6))
        ln = length * (1 - 0.3 * t) * (0.93 + 0.07 * math.sin(ph * 1.7 + s * 0.45))
        off = 0.06 * length * math.sin(ph * 0.6 + s * 0.35)
        th = step * (0.8 + 0.4 * rnd.random()) + thick
        sheet(bm, rnd, off - ln / 2, off + ln / 2, z, th, h, teeth, seed + s, blocks, rise)
        z += th * 0.97
        bounds.append(z)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new(name, me)
    obj["bounds"] = bounds[:-1]  # where the layers meet, for the grooves after fusing
    obj.location = loc
    bpy.context.collection.objects.link(obj)
    return obj


bpy.ops.wm.read_factory_settings(use_empty=True)
fins = [make_fin(n, L, s, t, hv, te, 100 + i, Vector((i * 3.6 - 12.6, 0, 0)), fr, bk) for i, (n, L, s, t, hv, te, fr, bk) in enumerate(SHAPES)]

# Bake the dense piece's surface into a normal map and an ambient-occlusion map on the light piece's own UVs, so the
# grooves and lumps stay crisp up close at a few thousand triangles. Small maps (BAKE_PX), one pair per piece.
BAKE_PX = 512
BAKE_DIR = os.path.join(ROOT, "world", "exports", "rocks", "fins")
os.makedirs(BAKE_DIR, exist_ok=True)


def bake_maps(low, high):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.samples = 128
    sc.render.bake.margin = 16
    if sc.world is None:
        sc.world = bpy.data.worlds.new('bake')
    sc.world.light_settings.distance = 0.3  # AO only from nearby rock, not the whole shape
    for o in bpy.data.objects:
        o.select_set(False)
    bpy.context.view_layer.objects.active = low
    low.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(85), island_margin=0.03, area_weight=1.0)
    bpy.ops.object.mode_set(mode="OBJECT")
    mat = bpy.data.materials.new(low.name + "_bake")
    mat.use_nodes = True
    low.data.materials.clear()
    low.data.materials.append(mat)
    if not high.data.materials:
        high.data.materials.append(mat)
    nodes = mat.node_tree.nodes
    for kind, colour in (("normal", False), ("ao", False)):
        img = bpy.data.images.new(f"{low.name}_{kind}", BAKE_PX, BAKE_PX, alpha=False)
        img.colorspace_settings.name = "Non-Color"
        tex = nodes.new("ShaderNodeTexImage")
        tex.image = img
        nodes.active = tex
        high.select_set(True)
        low.select_set(True)
        bpy.context.view_layer.objects.active = low
        sc.render.bake.use_selected_to_active = True
        sc.render.bake.cage_extrusion = 0.04
        sc.render.bake.max_ray_distance = 0.1
        if kind == "normal":
            sc.render.bake.normal_space = "TANGENT"
            bpy.ops.object.bake(type="NORMAL")
        else:
            bpy.ops.object.bake(type="AO")
        img.filepath_raw = os.path.join(BAKE_DIR, f"{low.name}_{kind}.png")
        img.file_format = "PNG"
        img.save()
        nodes.remove(tex)
    low.data.materials.clear()


# Fuse each piece into one solid rock (Caitlin: the sheets looked like cardboard layers stacked against each other):
# 1. voxel remesh merges the overlapping sheets into one body (a union) with an even 3.5 cm mesh;
# 2. smoothing rounds the sharp box edges, keeping the wedge and the stepped profile;
# 3. (no grooves: the layering shows only in the stepped shape, Caitlin 2026-12-02);
# 4. noise at two scales breaks up the flat planes;
# 5. decimating cuts the mesh to a few thousand triangles for the game (the sculpt, then decimate, step her teacher
#    described), then the dense version's surface is baked into normal and AO maps for the light one (bake_maps).
def fuse(obj, seed):
    bpy.context.view_layer.objects.active = obj
    for o in bpy.data.objects:
        o.select_set(o is obj)
    m = obj.modifiers.new("remesh", "REMESH")
    m.mode = "VOXEL"
    m.voxel_size = 0.05
    bpy.ops.object.modifier_apply(modifier="remesh")
    m = obj.modifiers.new("smooth", "SMOOTH")
    m.factor = 0.5
    m.iterations = 2
    bpy.ops.object.modifier_apply(modifier="smooth")
    bounds = list(obj.get("bounds", []))
    me = obj.data
    me.calc_normals_split() if hasattr(me, "calc_normals_split") else None
    for v in me.vertices:
        p = v.co
        # Grooves: push in along the normal near each old layer boundary (local z), a little ragged.
        # (Grooves at the old sheet boundaries were removed on 2026-12-02: they drew the layers as lines. The layering now
        # shows only in the shape.)
        groove = 0.0
        # Two scales of lumps, smaller near the ground.
        bump = 0.025 * noise.noise(p * 2.5 + Vector((seed, 0, 0))) + 0.008 * noise.noise(p * 9.0 + Vector((0, seed, 0)))
        v.co = p + v.normal * (bump - groove)
    me.update()
    for poly in me.polygons:
        poly.use_smooth = True
    # Keep the dense version to bake from, then make the light one.
    high = obj.copy()
    high.data = obj.data.copy()
    bpy.context.collection.objects.link(high)
    m = obj.modifiers.new("decimate", "DECIMATE")
    m.ratio = min(1.0, 2000 / max(1, len(me.polygons)))  # about 4,000 triangles
    bpy.ops.object.modifier_apply(modifier="decimate")
    for poly in obj.data.polygons:
        poly.use_smooth = True
    bake_maps(obj, high)
    bpy.data.objects.remove(high)



for i, f in enumerate(fins):
    fuse(f, 100 + i)
    print(f.name, "triangles about", sum(len(p.vertices) - 2 for p in f.data.polygons))

mat = bpy.data.materials.new("fin_preview")
mat.use_nodes = True
mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.32, 0.32, 0.31, 1)
mat.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.95
for f in fins:
    f.data.materials.append(mat)
    f.rotation_euler = (math.pi / 2, 0, 0)  # Blender is z-up; in the file the fins stand on the ground
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "fins_draft.blend"))

# Export: y-up glTF, fins standing, each its own mesh.
for o in bpy.data.objects:
    o.select_set(o in fins)
bpy.ops.export_scene.gltf(filepath=GLB, export_format="GLB", use_selection=True, export_apply=True, export_materials="NONE")

# Preview render.
bpy.ops.mesh.primitive_plane_add(size=40)
ground = bpy.context.active_object
gm = bpy.data.materials.new("g"); gm.use_nodes = True
gm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.16, 0.22, 0.08, 1)
ground.data.materials.append(gm)
sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
sun.data.energy = 4
sun.rotation_euler = (math.radians(50), 0, math.radians(30))
bpy.context.collection.objects.link(sun)
w = bpy.data.worlds.new("w"); w.use_nodes = True
w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.42, 0.55, 0.78, 1)
bpy.context.scene.world = w
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
cam.location = (6, -14, 5)
cam.rotation_euler = (math.radians(72), 0, math.radians(22))
cam.data.lens = 28
bpy.context.collection.objects.link(cam)
sc = bpy.context.scene
sc.camera = cam
for e in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE", "CYCLES"):
    try:
        sc.render.engine = e
        break
    except TypeError:
        pass
sc.render.resolution_x, sc.render.resolution_y = 1800, 520
# Three views to check none read as thin plates: side (across the layering), end (along the strike) and above.
views = {"side": ((-9, -6.5, 2.4), (75, 0, -20)), "end": ((-20, 1.2, 2.4), (78, 0, -90)), "above": ((-9, 1.2, 9), (0, 0, 0))}
for name, (loc, rot) in views.items():
    cam.location = loc
    cam.rotation_euler = tuple(math.radians(a) for a in rot)
    cam.data.lens = 18 if name != "end" else 50
    sc.render.filepath = os.path.join(HERE, f"fins_preview_{name}.png")
    bpy.ops.render.render(write_still=True)
print("fins written:", GLB)

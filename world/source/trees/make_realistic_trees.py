# Web-ready realistic trees, far cards and the combined preview (2026-12-02). AI adaptation for Caitlin to judge;
# credit shared. Replaces the stylised Quaternius stand-ins of make_trees.py.
#
#   conifer  "Realistic HD Norway spruce (1/43)" by PlantCatalog, CC BY 4.0 (S289). Stands in for spruce and arolla.
#   larch    "Larch tree" by Georgeous, CC BY 4.0 (S288).
# Credit lines: SKETCHFAB_CREDITS.md. Every change made here is listed in README.md ("Adaptation").
#
# Run from the project folder, after prep_tree_textures.py (and after make_shrubs.py, whose .blend the preview uses):
#   /Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --python world/source/trees/make_realistic_trees.py
# Writes world/exports/trees/{conifer,larch}.glb, world/exports/trees/cards/ (pictures and cards.json),
# world/source/trees/trees_realistic.blend and world/source/trees/preview_realistic_all.png.
# Then shrink the far cards: python3 world/source/trees/prep_tree_textures.py --cards
#
# Layout: metres, glTF y-up, origin at the trunk base on the ground. One variant per file (conifer_1, larch_1): the
# engine varies them by turning and scaling each instance.

import bpy, bmesh, json, math, os
import numpy as np
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
OUT = os.path.join(ROOT, "world", "exports", "trees")
CARDS = os.path.join(OUT, "cards")
SF = os.path.join(HERE, "sketchfab")
TEX = os.path.join(HERE, "textures", "trees")
os.makedirs(CARDS, exist_ok=True)

# Height of both trees, in metres. 12 m is the top of the 10 to 12 m given for arolla (S264, Alps general), the only
# tree height in the forest review. Using it for spruce and larch is a look choice (their heights are not sourced).
TREE_HEIGHT_M = 12.0

RECTS = json.load(open(os.path.join(TEX, "atlas_rects.json")))
stats = {}


def material(name, tex_file, foliage):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.use_backface_culling = not foliage
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = 0.75 if foliage else 0.9
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(os.path.join(TEX, tex_file))
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    if foliage:
        # Rounded alpha: the glTF exporter writes alphaMode MASK (cut-off 0.5). No blending.
        rnd = nt.nodes.new("ShaderNodeMath")
        rnd.operation = "ROUND"
        nt.links.new(tex.outputs["Alpha"], rnd.inputs[0])
        nt.links.new(rnd.outputs[0], bsdf.inputs["Alpha"])
    return m


def import_tree(folder):
    before = set(bpy.context.scene.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(SF, folder, "scene.gltf"))
    new = [o for o in bpy.context.scene.objects if o not in before]
    meshes = [o for o in new if o.type == "MESH"]
    # Bake the Sketchfab node scales (0.01 from the FBX) into the vertices.
    for o in meshes:
        o.data = o.data.copy()
        o.data.transform(o.matrix_world)
        o.parent = None
        o.matrix_world = Matrix.Identity(4)
    for o in [o for o in new if o.type != "MESH"]:
        bpy.data.objects.remove(o)
    return meshes


def keep_first_uv(me):
    while len(me.uv_layers) > 1:
        me.uv_layers.remove(me.uv_layers[-1])


def join(objs, name):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active
    ob.name = name
    ob.data.name = name
    return ob


def finish(ob, kind):
    me = ob.data
    zs = [v.co.z for v in me.vertices]
    k = TREE_HEIGHT_M / max(zs)
    me.transform(Matrix.Scale(k, 4))
    me.update()
    xs = [v.co.x for v in me.vertices]
    ys = [v.co.y for v in me.vertices]
    stats[kind] = {"triangles": sum(len(p.vertices) - 2 for p in me.polygons),
                   "height_m": round(max(v.co.z for v in me.vertices), 2),
                   "lowest_m": round(min(v.co.z for v in me.vertices), 2),
                   "width_x_m": round(max(xs) - min(xs), 2), "depth_y_m": round(max(ys) - min(ys), 2),
                   "scale_from_source": round(k, 3)}


bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

# ---------------------------------------------------------------- larch
objs = import_tree("larch_tree")
bark_m = material("larch_bark", "larch_bark.jpg", False)
fol_m = material("larch_foliage", "larch_foliage.png", True)
for o in objs:
    me = o.data
    keep_first_uv(me)
    is_fol = "Branch" in me.materials[0].name
    # UVs unchanged: prep_tree_textures.py already put summer sprigs where the winter twig and yellowing sprig were.
    me.materials.clear()
    me.materials.append(fol_m if is_fol else bark_m)
larch = join(objs, "larch_1")
# The model has its roots splayed out down to 1.9 m below the trunk base. Cut everything more than 15 cm below the
# ground: on a slope they would poke out of the terrain.
bm = bmesh.new()
bm.from_mesh(larch.data)
bmesh.ops.delete(bm, geom=[f for f in bm.faces if max(v.co.z for v in f.verts) < -0.15], context="FACES")
bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
bm.to_mesh(larch.data)
bm.free()
finish(larch, "larch")

# ---------------------------------------------------------------- conifer (spruce)
objs = import_tree("realistic_hd_norway_spruce_143")
bark_m = material("conifer_bark", "conifer_bark.jpg", False)
fol_m = material("conifer_foliage", "conifer_foliage.png", True)
for o in objs:
    me = o.data
    keep_first_uv(me)
    src = me.materials[0].name
    me.materials.clear()
    if src in RECTS:
        u0, u1, v0, v1 = RECTS[src]
        uv = me.uv_layers[0].data
        for d in uv:
            u, v = d.uv
            d.uv = (u0 + (u1 - u0) * min(max(u, 0.0), 1.0), v0 + (v1 - v0) * min(max(v, 0.0), 1.0))
        me.materials.append(fol_m)
    else:
        me.materials.append(bark_m)
conifer = join(objs, "conifer_1")
finish(conifer, "conifer")

# ---------------------------------------------------------------- export
for ob, kind in ((conifer, "conifer"), (larch, "larch")):
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    path = os.path.join(OUT, f"{kind}.glb")
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True, export_apply=True,
                              export_yup=True, export_image_format="AUTO")
    stats[kind]["glb_KB"] = round(os.path.getsize(path) / 1024)

# ---------------------------------------------------------------- far cards: two side-on pictures per tree
# Two side-on pictures per tree, from Blender -y (glTF +z) and from +x. The engine draws one upright quad that turns
# to face the camera and shows the picture taken closest to the view (web/src/plant-cards.js); the two-quad cross
# first suggested here cost too much on Apple graphics (web/README.md).
sc = scene
sc.render.engine = "BLENDER_EEVEE"
sc.render.film_transparent = True
sc.view_settings.view_transform = "Standard"
world = bpy.data.worlds.new("w")
world.use_nodes = True
sc.world = world
bg = world.node_tree.nodes["Background"]
bg.inputs["Color"].default_value = (0.75, 0.8, 0.9, 1)
bg.inputs["Strength"].default_value = 1.0
sun = bpy.data.objects.new("card_sun", bpy.data.lights.new("card_sun", "SUN"))
sc.collection.objects.link(sun)
sun.data.energy = 1.5
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
sc.collection.objects.link(cam)
sc.camera = cam

cards = {"note": ("Far cards: two side-on pictures per tree. file is the picture taken from local +z (glTF; camera "
                  "looking toward -z), file_90 the one taken from local +x. Each is width_m by height_m with its "
                  "bottom edge base_at_bottom_m below the ground point. The engine draws one upright quad that turns "
                  "to face the camera and shows the picture taken closest to the view (web/src/plant-cards.js). "
                  "Alpha-test at 0.5, no blending. The tree's own scale is the GLB's (tree_height_m); scale cards by "
                  "the same factor."),
         "tree_height_m": TREE_HEIGHT_M, "cards": {}}
for ob, kind in ((conifer, "conifer"), (larch, "larch")):
    for o in (conifer, larch):
        o.hide_render = o is not ob
    vs = [v.co for v in ob.data.vertices]
    half = max(max(abs(v.x) for v in vs), max(abs(v.y) for v in vs)) * 1.02
    base = 0.12
    H = TREE_HEIGHT_M + base + 0.12
    W = 2 * half
    px_h = 512
    px_w = int(round(px_h * W / H / 8)) * 8
    W = px_w * H / px_h
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = max(W, H)
    sc.render.resolution_x, sc.render.resolution_y = px_w, px_h
    files = []
    for label, loc, rot, sun_rot in (("", (0, -60, H / 2 - base), (math.radians(90), 0, 0), (math.radians(50), 0, math.radians(-20))),
                                     ("_90", (60, 0, H / 2 - base), (math.radians(90), 0, math.radians(90)), (math.radians(50), 0, math.radians(70)))):
        cam.location = loc
        cam.rotation_euler = rot
        sun.rotation_euler = sun_rot
        f = f"{kind}_card{label}.png"
        sc.render.filepath = os.path.join(CARDS, f)
        sc.render.image_settings.file_format = "PNG"
        sc.render.image_settings.color_mode = "RGBA"
        bpy.ops.render.render(write_still=True)
        files.append(f)
    cards["cards"][kind] = {"file": files[0], "file_90": files[1], "height_m": round(H, 2), "width_m": round(W, 2),
                            "base_at_bottom_m": base, "pixels": [px_w, px_h]}
    stats[kind]["card_KB"] = [round(os.path.getsize(os.path.join(CARDS, f)) / 1024) for f in files]
for o in (conifer, larch):
    o.hide_render = False
with open(os.path.join(CARDS, "cards.json"), "w") as fh:
    json.dump(cards, fh, indent=2)

print("TREE_STATS " + json.dumps(stats))
with open(os.path.join(HERE, "tree_stats.json"), "w") as fh:
    json.dump(stats, fh, indent=1)

# ---------------------------------------------------------------- combined preview (Cycles)
bpy.data.objects.remove(sun)
# The realistic shrubs, taken from make_shrubs.py's file so their materials (vertex shading) come along.
with bpy.data.libraries.load(os.path.join(HERE, "shrubs_realistic.blend")) as (src, dst):
    dst.objects = [n for n in src.objects if n.startswith(("green_alder_", "rhododendron_", "juniper_"))
                   or n in ("ground", "figure_1.8m")]
for o in dst.objects:
    sc.collection.objects.link(o)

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
sc.view_settings.view_transform = "AgX"
bg.inputs["Color"].default_value = (0.42, 0.58, 0.85, 1)
bg.inputs["Strength"].default_value = 0.9
sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
sc.collection.objects.link(sun)
sun.data.energy = 4.0
sun.data.angle = math.radians(0.6)
az, el = math.radians(125), math.radians(33)  # as in web/src/main.js; Blender north = +y, east = +x
sun.rotation_euler = Vector((math.sin(az) * math.cos(el), math.cos(az) * math.cos(el), math.sin(el))).to_track_quat("Z", "Y").to_euler()

# A small stand of trees behind the shrubs: linked copies, turned and scaled as the engine would.
stand = [("conifer", -9, 19, 0, 1.0), ("larch", -3.5, 24, 40, 0.95), ("conifer", 3.5, 21, 130, 0.85),
         ("larch", 9.5, 17, 200, 1.05), ("conifer", 15, 27, 260, 1.1), ("larch", -15, 28, 300, 0.9)]
src_obj = {"conifer": conifer, "larch": larch}
used = set()
for i, (kind, x, y, rot, s) in enumerate(stand):
    if kind not in used:
        o = src_obj[kind]  # the first of each kind is the exported tree itself
        used.add(kind)
    else:
        o = bpy.data.objects.new(f"{kind}_copy{i}", src_obj[kind].data)
        sc.collection.objects.link(o)
    o.location = (x, y, 0)
    o.rotation_euler = (0, 0, math.radians(rot))
    o.scale = (s, s, s)

place = {
    "green_alder_1": (-1.7, 6.2, 0), "green_alder_2": (2.9, 7.6, 15), "green_alder_3": (-6.5, 9.5, -10),
    "rhododendron_1": (-0.5, 2.3, 0), "rhododendron_3": (2.4, 3.4, 40), "rhododendron_2": (3.6, 1.6, 0),
    "juniper_3": (-3.4, 2.6, 20), "juniper_1": (1.1, 0.7, -30), "juniper_2": (-1.6, -0.2, 0),
}
for name, (x, y, rot) in place.items():
    o = bpy.data.objects[name]
    o.location = (x, y, 0)
    o.rotation_euler = (0, 0, math.radians(rot))
bpy.data.objects["figure_1.8m"].location = (0.9, 4.6, 0)
bpy.data.objects["ground"].scale = (2.5, 2.5, 1)

sc.render.resolution_x, sc.render.resolution_y = 1600, 900
sc.render.image_settings.file_format = "PNG"
sc.render.image_settings.color_mode = "RGB"


def shot(loc, target, focal, path):
    cam.location = loc
    cam.data.type = "PERSP"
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
a = shot((0.4, -6.5, 1.65), (0.2, 12.0, 4.2), 24, tmp + "_a.png")    # standing eye height
b = shot((0.7, -1.3, 0.30), (0.2, 8.0, 2.2), 18, tmp + "_b.png")     # ptarmigan eye height, 0.3 m
W_, H_ = sc.render.resolution_x, sc.render.resolution_y
out = bpy.data.images.new("preview", W_, H_ * 2 + 8)
out.pixels.foreach_set(np.concatenate([b, np.ones(W_ * 8 * 4, dtype=np.float32), a]))
out.filepath_raw = os.path.join(HERE, "preview_realistic_all.png")
out.file_format = "PNG"
out.save()

# Drop the unused full-size Sketchfab pictures and materials the import packed in, so the .blend stays small.
bpy.data.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)
for im in list(bpy.data.images):
    if im.packed_file and im.users == 0:
        bpy.data.images.remove(im)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "trees_realistic.blend"), relative_remap=True)
print("done")

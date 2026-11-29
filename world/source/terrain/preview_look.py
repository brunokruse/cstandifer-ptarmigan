# Preview round 2: the same real ground as preview_blender.py, shown with a low morning sun,
# shadows, aerial haze and ground painted by type, with cameras matched to reference photos.
# The painting is a LOOK for judging mood. It is not data and not any particular year:
#   glacier = OpenStreetMap outlines (survey date unknown); rock = steep ground;
#   grass, scree and forest = rough height and slope rules.
# Run headless:
#   /Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --python world/source/terrain/preview_look.py
# Writes PNGs to world/source/dem-raw/work/preview/look/ (git-ignored).

import bpy, json, math, os
import numpy as np
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
WORK = os.path.join(HERE, "..", "dem-raw", "work")
OUT = os.path.join(WORK, "preview", "look")
os.makedirs(OUT, exist_ok=True)
OX, OY = 342911, 5098980

GRIDS = {
    "core": dict(file="core_5m.bin", glacier="glacier_core_5m.bin", size=1600, cell=5, x0=338911, y0=5100980),
    "backdrop": dict(file="backdrop_20m.bin", glacier="glacier_back_20m.bin", size=1800, cell=20, x0=322911, y0=5109980),
}

# Cameras: position in local meters (x east, y north from the pass), eye height above ground,
# heading (degrees clockwise from north), tilt (degrees up), lens (mm, 36 mm wide sensor).
CAMERAS = json.load(open(os.path.join(HERE, "cameras.json")))


def srgb(c):
    return [(v / 255) ** 2.2 for v in c]


COL = {
    "glacier": srgb((236, 242, 250)),
    "rock": srgb((86, 82, 78)),
    "rock_high": srgb((110, 106, 102)),
    "scree": srgb((150, 142, 126)),
    "grass": srgb((132, 128, 58)),
    "forest": srgb((38, 58, 36)),
}


def ground_colors(a, glacier, cell):
    gy, gx = np.gradient(a, cell)
    slope = np.degrees(np.arctan(np.hypot(gx, gy)))
    c = np.zeros(a.shape + (3,), np.float32)
    t = np.clip((a - 2300) / 400, 0, 1)[..., None]           # grass fading to scree with height
    c[:] = np.array(COL["grass"]) * (1 - t) + np.array(COL["scree"]) * t
    forest = (a < 1900) & (slope < 42)
    c[forest] = COL["forest"]
    s = np.clip((slope - 30) / 10, 0, 1)[..., None]           # steep ground turns to rock
    rock = np.where((a > 3000)[..., None], np.array(COL["rock_high"]), np.array(COL["rock"]))
    c = c * (1 - s) + rock * s
    snow = (glacier > 0) | ((a > 3700) & (slope < 50))       # ice outlines, plus gentle ground near the summits
    c[snow] = COL["glacier"]
    return np.concatenate([c, np.ones(a.shape + (1,), np.float32)], axis=-1)


def build(name, g, drop_box=None):
    n, cell = g["size"], g["cell"]
    a = np.fromfile(os.path.join(WORK, g["file"]), "<f4").reshape(n, n)
    gl = np.fromfile(os.path.join(WORK, g["glacier"]), "u1").reshape(n, n)
    xs = g["x0"] - OX + (np.arange(n) + .5) * cell
    ys = g["y0"] - OY - (np.arange(n) + .5) * cell
    X, Y = np.meshgrid(xs, ys)
    Z = a.copy()
    if drop_box:
        x0, x1, y0, y1 = drop_box
        Z[(X > x0 + 20) & (X < x1 - 20) & (Y > y0 + 20) & (Y < y1 - 20)] -= 60
    verts = np.column_stack([X.ravel(), Y.ravel(), Z.ravel()]).astype(np.float32)
    idx = np.arange(n * n).reshape(n, n)
    quads = np.column_stack([idx[:-1, :-1].ravel(), idx[1:, :-1].ravel(), idx[1:, 1:].ravel(), idx[:-1, 1:].ravel()])
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(verts)); me.vertices.foreach_set("co", verts.ravel())
    me.loops.add(quads.size); me.loops.foreach_set("vertex_index", quads.ravel().astype(np.int32))
    me.polygons.add(len(quads))
    me.polygons.foreach_set("loop_start", np.arange(0, quads.size, 4, dtype=np.int32))
    me.polygons.foreach_set("loop_total", np.full(len(quads), 4, dtype=np.int32))
    me.update(calc_edges=True)
    me.polygons.foreach_set("use_smooth", np.ones(len(quads), dtype=bool))
    col = me.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
    col.data.foreach_set("color", ground_colors(a, gl, cell).ravel())
    me.attributes.new("haze", "FLOAT", "POINT")
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    ob.data.materials.append(MAT)
    return ob, verts, a, X, Y


def make_material():
    m = bpy.data.materials.new("ground_look")
    m.use_nodes = True
    nt = m.node_tree
    for nd in list(nt.nodes):
        nt.nodes.remove(nd)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.9
    colattr = nt.nodes.new("ShaderNodeAttribute"); colattr.attribute_name = "Col"
    haze = nt.nodes.new("ShaderNodeAttribute"); haze.attribute_name = "haze"
    mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"
    mix.inputs[7].default_value = (*HAZE, 1)
    nt.links.new(haze.outputs["Fac"], mix.inputs[0])
    nt.links.new(colattr.outputs["Color"], mix.inputs[6])
    nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])
    # haze also glows a little, so far slopes in shadow lift toward the sky color like real air
    em = nt.nodes.new("ShaderNodeMath"); em.operation = "MULTIPLY"; em.inputs[1].default_value = 0.5
    nt.links.new(haze.outputs["Fac"], em.inputs[0])
    bsdf.inputs["Emission Color"].default_value = (*HAZE, 1)
    nt.links.new(em.outputs[0], bsdf.inputs["Emission Strength"])
    nt.links.new(bsdf.outputs[0], out.inputs[0])
    return m


HAZE = tuple(srgb((170, 196, 228)))

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
MAT = make_material()
cg, bg = GRIDS["core"], GRIDS["backdrop"]
cx0 = cg["x0"] - OX; cy1 = cg["y0"] - OY
core_box = (cx0, cx0 + cg["size"] * cg["cell"], cy1 - cg["size"] * cg["cell"], cy1)
core_ob, core_v, core_a, _, _ = build("terrain_core", cg)
back_ob, back_v, back_a, _, _ = build("terrain_backdrop", bg, drop_box=core_box)


def ground(x, y):
    for g, a in ((cg, core_a), (bg, back_a)):
        c = (x + OX - g["x0"]) / g["cell"] - .5; r = (g["y0"] - (y + OY)) / g["cell"] - .5
        if 0 <= c < g["size"] - 1 and 0 <= r < g["size"] - 1:
            return float(a[int(r), int(c)])


# Sun: low morning light from the east-south-east, like the September reference photos.
sun_data = bpy.data.lights.new("sun", "SUN")
sun_data.energy = 6.5
sun_data.angle = math.radians(0.6)
sun_data.color = (1.0, 0.96, 0.9)
sun = bpy.data.objects.new("sun", sun_data)
scene.collection.objects.link(sun)
# 20 Sep, about 10:20 local time at 46 N, the time the matched photos were taken
az, el = math.radians(125), math.radians(33)
to_sun = Vector((math.sin(az) * math.cos(el), math.cos(az) * math.cos(el), math.sin(el)))
sun.rotation_euler = (-to_sun).to_track_quat("-Z", "Y").to_euler()

world = bpy.data.worlds.new("sky"); scene.world = world
world.use_nodes = True
bgn = world.node_tree.nodes["Background"]
bgn.inputs[0].default_value = (*srgb((95, 155, 235)), 1)
bgn.inputs[1].default_value = 0.75

scene.render.engine = "BLENDER_EEVEE"
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - High Contrast" if "AgX - High Contrast" in [i.identifier for i in scene.view_settings.bl_rna.properties["look"].enum_items] else "None"
scene.render.resolution_x, scene.render.resolution_y = 1600, 1067
try:
    scene.eevee.taa_render_samples = 32
    scene.eevee.use_shadows = True
    scene.eevee.shadow_ray_count = 2
except Exception:
    pass

cam_data = bpy.data.cameras.new("cam"); cam_data.clip_start, cam_data.clip_end = 1.0, 90000.0
cam_data.sensor_fit = "HORIZONTAL"; cam_data.sensor_width = 36
cam = bpy.data.objects.new("cam", cam_data); scene.collection.objects.link(cam); scene.camera = cam


def set_haze(ob, verts, pos):
    d = np.linalg.norm(verts - np.array(pos, np.float32), axis=1)
    h = 0.45 * (1 - np.exp(-d / 35000.0))
    ob.data.attributes["haze"].data.foreach_set("value", h.astype(np.float32))


for name, c in CAMERAS.items():
    x, y = c["x"], c["y"]
    pos = (x, y, ground(x, y) + c.get("eye", 1.6))
    yaw, pitch = math.radians(c["yaw"]), math.radians(c["pitch"])
    fwd = Vector((math.sin(yaw) * math.cos(pitch), math.cos(yaw) * math.cos(pitch), math.sin(pitch)))
    cam.location = pos
    cam.rotation_euler = fwd.to_track_quat("-Z", "Y").to_euler()
    cam_data.lens = c["lens"]
    w, h = c.get("size", [1600, 1067])
    scene.render.resolution_x, scene.render.resolution_y = w, h
    set_haze(core_ob, core_v, pos); set_haze(back_ob, back_v, pos)
    scene.render.filepath = os.path.join(OUT, name + ".png")
    bpy.ops.render.render(write_still=True)
    print("RENDERED", name, pos)
print("LOOK DONE")

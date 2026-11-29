# Rough preview of the real Col de Balme terrain, for Caitlin's checkpoint (not the final build).
# Run headless:
#   /Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --python world/source/terrain/preview_blender.py
# Round 1 preview (superseded). Reads backdrop_60m.bin from an earlier build_dem.sh, which now makes backdrop_20m;
# rerun only after re-creating that file. Reads the height grids made by build_dem.sh and writes PNG renders plus label positions
# to world/source/dem-raw/work/preview/ (git-ignored).
# Units: 1 Blender unit = 1 m. X is east, Y is north (UTM 32N grid), Z is height above sea level.
# Origin (0, 0) is the Col de Balme pass.

import bpy, json, math, os, csv
import numpy as np
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

HERE = os.path.dirname(os.path.abspath(__file__))
WORK = os.path.join(HERE, "..", "dem-raw", "work")
OUT = os.path.join(WORK, "preview")
os.makedirs(OUT, exist_ok=True)

OX, OY = 342911, 5098980  # Col de Balme in UTM 32N, same as build_dem.sh

# Grid facts copied from gdalinfo of the two files.
GRIDS = {
    "core": dict(file="core_10m.bin", size=800, cell=10, x0=338911, y0=5100980),
    "backdrop": dict(file="backdrop_60m.bin", size=600, cell=60, x0=322911, y0=5109980),
}


def load(g):
    a = np.fromfile(os.path.join(WORK, g["file"]), dtype="<f4").reshape(g["size"], g["size"])
    return a


def height_at(grid, a, x, y):
    """Bilinear height at local x, y (meters from the col)."""
    c = (x + OX - grid["x0"]) / grid["cell"] - 0.5
    r = (grid["y0"] - (y + OY)) / grid["cell"] - 0.5
    n = grid["size"]
    if not (0 <= c < n - 1 and 0 <= r < n - 1):
        return None
    c0, r0 = int(c), int(r)
    fc, fr = c - c0, r - r0
    top = a[r0, c0] * (1 - fc) + a[r0, c0 + 1] * fc
    bot = a[r0 + 1, c0] * (1 - fc) + a[r0 + 1, c0 + 1] * fc
    return float(top * (1 - fr) + bot * fr)


def grid_mesh(name, grid, a, colors, drop_inside=None):
    n, cell = grid["size"], grid["cell"]
    xs = grid["x0"] - OX + (np.arange(n) + 0.5) * cell
    ys = grid["y0"] - OY - (np.arange(n) + 0.5) * cell
    X, Y = np.meshgrid(xs, ys)
    Z = a.copy()
    if drop_inside is not None:
        x0, x1, y0, y1 = drop_inside
        inside = (X > x0) & (X < x1) & (Y > y0) & (Y < y1)
        Z[inside] -= 60.0  # tuck the coarse backdrop under the detailed core
    verts = np.column_stack([X.ravel(), Y.ravel(), Z.ravel()]).astype(np.float32)
    idx = np.arange(n * n).reshape(n, n)
    quads = np.column_stack([idx[:-1, :-1].ravel(), idx[1:, :-1].ravel(),
                             idx[1:, 1:].ravel(), idx[:-1, 1:].ravel()])
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(verts))
    me.vertices.foreach_set("co", verts.ravel())
    me.loops.add(quads.size)
    me.loops.foreach_set("vertex_index", quads.ravel().astype(np.int32))
    me.polygons.add(len(quads))
    me.polygons.foreach_set("loop_start", np.arange(0, quads.size, 4, dtype=np.int32))
    me.polygons.foreach_set("loop_total", np.full(len(quads), 4, dtype=np.int32))
    me.update(calc_edges=True)
    me.validate()
    attr = me.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
    attr.data.foreach_set("color", colors(X, Y, a).reshape(-1, 4).ravel())
    me.polygons.foreach_set("use_smooth", np.ones(len(quads), dtype=bool))
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def hexcol(h):
    h = h.lstrip("#")
    return [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]


GREY = hexcol("#b9b6ae")
HOME = hexcol("#e0a84a")     # pass and slopes 2,000 to 2,450 m (decision 2026-11-25)
RETREAT = hexcol("#7fa6c8")  # Glacier du Tour moraines, 2,500 m and up (decision 2026-11-25)
BELOW = hexcol("#a8b58f")    # below about 2,000 m, where the bird explores


def core_colors(X, Y, Z):
    c = np.empty(Z.shape + (4,), dtype=np.float32)
    c[...] = GREY + [1]
    near_col = np.hypot(X, Y) < 2500
    near_moraine = np.hypot(X - 1700, Y + 4100) < 1800  # between Albert 1er and the glacier
    c[(Z < 2000) & near_col] = BELOW + [1]
    c[(Z >= 2000) & (Z <= 2450) & near_col] = HOME + [1]
    c[(Z >= 2500) & (Z <= 3000) & near_moraine] = RETREAT + [1]
    return c


def back_colors(X, Y, Z):
    c = np.empty(Z.shape + (4,), dtype=np.float32)
    c[...] = hexcol("#a9a7a1") + [1]
    return c


# ---------- scene ----------
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.unit_settings.system = "METRIC"
scene.unit_settings.scale_length = 1.0

core_g, back_g = GRIDS["core"], GRIDS["backdrop"]
core_a, back_a = load(core_g), load(back_g)
cx0 = core_g["x0"] - OX; cy1 = core_g["y0"] - OY
core_box = (cx0, cx0 + core_g["size"] * core_g["cell"], cy1 - core_g["size"] * core_g["cell"], cy1)
grid_mesh("terrain_core", core_g, core_a, core_colors)
grid_mesh("terrain_backdrop", back_g, back_a, back_colors, drop_inside=core_box)


def ground(x, y):
    h = height_at(core_g, core_a, x, y)
    return h if h is not None else height_at(back_g, back_a, x, y)


landmarks = []
with open(os.path.join(HERE, "landmarks_local.csv")) as f:
    for r in csv.DictReader(f):
        x, y = float(r["x_east_m"]), float(r["y_north_m"])
        landmarks.append(dict(name=r["name"], x=x, y=y, z=ground(x, y)))
L = {m["name"]: m for m in landmarks}

# Render settings: Workbench, quick and neutral.
scene.render.engine = "BLENDER_WORKBENCH"
scene.render.resolution_x, scene.render.resolution_y = 1600, 900
scene.display.shading.light = "STUDIO"
scene.display.shading.color_type = "VERTEX"
scene.display.shading.show_shadows = True
scene.display.shading.shadow_intensity = 0.45
scene.display.light_direction = (0.4, -0.5, 0.75)
scene.display.shading.show_cavity = False
scene.world = bpy.data.worlds.new("sky")
scene.display.shading.background_type = "WORLD"
scene.world.color = hexcol("#c9dbe8")
scene.view_settings.view_transform = "Standard"

cam_data = bpy.data.cameras.new("cam")
cam_data.clip_start, cam_data.clip_end = 1.0, 80000.0
cam = bpy.data.objects.new("cam", cam_data)
scene.collection.objects.link(cam)
scene.camera = cam

EYE = 2.0  # meters above ground, roughly a person holding a camera, to match photos
views = {
    "1_toward_mont_blanc": dict(at="Col de Balme", eye=EYE, look="Mont Blanc", lens=35, back=(0, 0)),
    "2_toward_aiguilles_rouges": dict(at="Col de Balme", eye=EYE, look="Aiguille du Belvedere", lens=35, back=(0, 0)),
    "3a_toward_le_tour_glacier_from_col": dict(at="Col de Balme", eye=EYE, look="Glacier du Tour", lens=35, back=(0, 0)),
    # From the col the glacier is mostly hidden by the ridge, so also look from Tete de Balme (2,319 m), 0.6 km away.
    "3b_toward_le_tour_glacier_from_tete_de_balme": dict(at="Tete de Balme", eye=EYE, look="Glacier du Tour", lens=35, back=(0, 0)),
    "5_toward_trient": dict(at="Col de Balme", eye=EYE, look="Trient village", lens=35, back=(0, 0), level=True),
    "4_overview_from_above": dict(pos=(-5200, 3800, 4300), target=(600, -2600, 2300), lens=30),
}

depsgraph = bpy.context.evaluated_depsgraph_get()
labels = {}
for vname, v in views.items():
    if "pos" in v:
        pos = Vector(v["pos"]); target = Vector(v["target"])
    else:
        a = L[v["at"]]
        pos = Vector((a["x"], a["y"], a["z"] + v["eye"]))
        t = L[v["look"]]
        target = Vector((t["x"], t["y"], t["z"]))
        if v.get("level"):
            target.z = pos.z - 200  # look out across the valley, not straight down at it
    cam.location = pos
    cam.rotation_euler = (target - pos).to_track_quat("-Z", "Y").to_euler()
    cam_data.lens = v["lens"]
    bpy.context.view_layer.update()
    depsgraph = bpy.context.evaluated_depsgraph_get()
    scene.render.filepath = os.path.join(OUT, vname + ".png")
    bpy.ops.render.render(write_still=True)
    out = []
    for m in landmarks:
        p = Vector((m["x"], m["y"], m["z"] + 5))
        co = world_to_camera_view(scene, cam, p)
        if co.z <= 0 or not (0 <= co.x <= 1 and 0 <= co.y <= 1):
            continue
        d = p - pos
        hit, loc, *_ = scene.ray_cast(depsgraph, pos, d.normalized(), distance=d.length)
        # counts as hidden only if the blocking ground is well in front of the landmark,
        # so a summit that sits right on the skyline is not marked hidden
        hidden = hit and (loc - pos).length < d.length - max(80, 0.04 * d.length)
        out.append(dict(name=m["name"], u=co.x, v=1 - co.y, dist_km=round(d.length / 1000, 1),
                        hidden=bool(hidden), height_m=round(m["z"])))
    labels[vname] = out

json.dump(dict(labels=labels, landmarks=landmarks), open(os.path.join(OUT, "labels.json"), "w"), indent=1)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "terrain_preview.blend"))
print("PREVIEW DONE", OUT)

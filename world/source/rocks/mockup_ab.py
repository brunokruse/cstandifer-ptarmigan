# MOCKUP ONLY, for Caitlin to choose how outcrops should be built (2026-12-01). Not game code, not data.
# A 60 x 60 m patch of the real ground at the limestone outcrop about 400 m west and 850 m north of the col
# (near_1m heights; ground_near_1m map says where the rock is), shown three ways:
#   A: the ground itself raised and stepped into ledges and short faces where the map says rock, on a 1 m grid
#      (the game could do this on its 2 m mesh near the bird); rock coloured where steep or mapped rock
#   B: the real ground unchanged, with a few sculpted limestone shelves (beds, cracks) sunk into it
#   C: A and B together
# Each from the bird's eye height (40 cm bird, camera 1.1 m up and 2.2 m behind, as in the game) and from a wider view.
# Run: /Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --python world/source/rocks/mockup_ab.py
# Writes world/source/rocks/mockups/*.png (untracked).

import bpy, bmesh, json, math, os, random
import numpy as np
from mathutils import Vector, noise

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
OUT = os.path.join(HERE, "mockups")
os.makedirs(OUT, exist_ok=True)
TH = os.path.join(ROOT, "world", "exports", "terrain_heights")

CX, CN = -381, 860            # patch centre: metres east, metres north of the col
HALF = 30                     # 60 x 60 m

info = json.load(open(os.path.join(TH, "info.json")))
near = next(g for g in info["grids"] if g["name"] == "near_1m")
n = near["cells"]
raw = np.fromfile(os.path.join(TH, near["file"]), np.uint16).reshape(n, n).astype(np.float64)
H = near["min_m"] + raw / 65535 * (near["max_m"] - near["min_m"])


def load_ground():
    # Blender's Python has no image library, so the ground map is first saved as a numpy array by system Python:
    #   python3 -c "import numpy as np; from PIL import Image; np.save('world/source/rocks/mockups/ground_near_1m.npy',
    #   np.array(Image.open('world/exports/terrain_heights/ground_near_1m.png')))"
    path = os.path.join(OUT, "ground_near_1m.npy")
    return np.load(path) if os.path.exists(path) else None


G = load_ground()
col0, row0 = CX + 1250 - HALF, (near["y_max_m"] - CN) - HALF
patch = H[row0:row0 + 2 * HALF + 1, col0:col0 + 2 * HALF + 1]
gpatch = G[row0:row0 + 2 * HALF + 1, col0:col0 + 2 * HALF + 1] if G is not None else None
base = patch.min()


def srgb(c):
    return (*[(v / 255) ** 2.2 for v in c], 1)


def material(name, rgb, rough=0.9):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = srgb(rgb)
    b.inputs["Roughness"].default_value = rough
    return m


def is_rock(i, j):
    if gpatch is None:
        return False
    return int(gpatch[i, j]) in (3, 4, 6)


def terrain(name, stepped, ox):
    N = patch.shape[0]
    bm = bmesh.new()
    verts = {}
    for i in range(N):
        for j in range(N):
            x, y = j - HALF, HALF - i            # x east, y north
            z = patch[i, j] - base
            if stepped and is_rock(i, j):
                # Ledges: flatten into treads 1.5 m high with short steep risers, pushed out of the slope a little.
                step = 1.5
                k = z / step
                frac = k - math.floor(k)
                z = (math.floor(k) + min(1.0, frac * 3.5) ** 2.5) * step + 0.6 + 0.15 * noise.noise(Vector((x * 0.6, y * 0.6, 2)))
            verts[i, j] = bm.verts.new((x + ox, y, z))
    rock_faces = []
    for i in range(N - 1):
        for j in range(N - 1):
            f = bm.faces.new((verts[i, j], verts[i + 1, j], verts[i + 1, j + 1], verts[i, j + 1]))
            f.smooth = True
            f.material_index = 1 if (is_rock(i, j) and stepped) else 0
    bm.normal_update()
    if stepped:
        # Also rock where the stepped ground got steep.
        for f in bm.faces:
            if f.normal.z < 0.6:
                f.material_index = 1
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new(name, me)
    obj.data.materials.append(TURF)
    obj.data.materials.append(LIME)
    bpy.context.collection.objects.link(obj)
    return obj


def height_at(x, y):
    i, j = int(round(HALF - y)), int(round(x + HALF))
    i, j = max(0, min(patch.shape[0] - 1, i)), max(0, min(patch.shape[1] - 1, j))
    return patch[i, j] - base


def shelf(ox, x, y, size, seed, yaw):
    # A limestone shelf: thick beds stacked like a few slabs, each slightly set back, with cracks.
    rnd = random.Random(seed)
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=4, radius=1)
    planes = [(Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-0.2, 0.6))).normalized(), rnd.uniform(0.55, 0.85)) for _ in range(7)]
    for v in bm.verts:
        p = v.co * (1 + 0.1 * noise.noise(v.co * 1.5 + Vector((seed, 0, 0))))
        for nn, d in planes:
            s = p.dot(nn) - d
            if s > 0:
                p = p - nn * s
        layer = math.floor((p.z + 1) / 0.35)
        p.x *= 1 - 0.06 * (layer % 3)
        band = abs(((p.z + 1) / 0.35) % 1 - 0.5)
        if band < 0.06:
            p *= 0.96
        v.co = Vector((p.x * size[0], p.y * size[1], p.z * size[2]))
    me = bpy.data.meshes.new("shelf")
    bm.to_mesh(me)
    bm.free()
    for f in me.polygons:
        f.use_smooth = True
    obj = bpy.data.objects.new("shelf", me)
    obj.location = (x + ox, y, height_at(x, y) + size[2] * 0.1)
    obj.rotation_euler = (math.radians(rnd.uniform(-12, -4)), math.radians(rnd.uniform(-6, 6)), yaw)
    obj.data.materials.append(LIME)
    bpy.context.collection.objects.link(obj)


def bird(ox, x, y):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.2, location=(x + ox, y, height_at(x, y) + 0.2))
    bpy.context.active_object.data.materials.append(BIRD)


bpy.ops.wm.read_factory_settings(use_empty=True)
TURF = material("turf", (92, 112, 58))
LIME = material("limestone", (122, 124, 126))
BIRD = material("bird", (150, 140, 128))

# Where the rock is in the patch, to place B's shelves on it.
rock_cells = [(j - HALF, HALF - i) for i in range(0, 2 * HALF, 4) for j in range(0, 2 * HALF, 4) if is_rock(i, j)]
random.Random(5).shuffle(rock_cells)
shelf_spots = rock_cells[:4] if rock_cells else [(0, 5), (6, 8), (-6, 10)]
shelf_spots = sorted(rock_cells, key=lambda c: (c[0] - sum(q[0] for q in rock_cells) / len(rock_cells)) ** 2 + (c[1] - sum(q[1] for q in rock_cells) / len(rock_cells)) ** 2)[:4] if rock_cells else shelf_spots

# Rock centre of the patch: the cameras look at it, the bird sits 9 m downhill of it.
RX = sum(c[0] for c in rock_cells) / max(1, len(rock_cells)) if rock_cells else 0
RY = sum(c[1] for c in rock_cells) / max(1, len(rock_cells)) if rock_cells else 0
BX, BY = RX, RY - 9
print("rock centre", RX, RY, "shelves at", shelf_spots)
layouts = {"A": (True, False, -300), "B": (False, True, 0), "C": (True, True, 300)}
for name, (stepped, shelves, ox) in layouts.items():
    terrain(name, stepped, ox)
    if shelves:
        for k, (x, y) in enumerate(shelf_spots):
            shelf(ox, x, y, (4 + 2 * random.Random(k).random(), 2.5, 1.6), k + 11, random.Random(k + 1).uniform(0, 3.14))
    bird(ox, BX, BY)

sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
sun.data.energy = 3.5
sun.rotation_euler = (math.radians(55), 0, math.radians(35))
bpy.context.collection.objects.link(sun)
w = bpy.data.worlds.new("w")
w.use_nodes = True
w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.42, 0.55, 0.78, 1)
w.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.9
bpy.context.scene.world = w
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
bpy.context.collection.objects.link(cam)
sc = bpy.context.scene
sc.camera = cam
for e in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE", "CYCLES"):
    try:
        sc.render.engine = e
        break
    except TypeError:
        pass
sc.render.resolution_x, sc.render.resolution_y = 1000, 620


def shoot(tag, ox, view):
    if view == "bird":
        # Like the game's close camera: 2.2 m behind and 1.1 m above the bird, looking ahead up the slope.
        bx, by = BX, BY
        cam.location = (ox + bx, by - 2.2, height_at(bx, by) + 1.1)
        target = Vector((ox + RX, RY, height_at(RX, RY) + 0.5))
        cam.data.lens = 22
    else:
        cam.location = (ox + RX + 14, RY - 32, height_at(RX, RY) + 14)
        target = Vector((ox + RX, RY, height_at(RX, RY)))
        cam.data.lens = 30
    d = target - cam.location
    cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    sc.render.filepath = os.path.join(OUT, f"{tag}_{view}.png")
    bpy.ops.render.render(write_still=True)


for name, (_, _, ox) in layouts.items():
    for view in ("bird", "wide"):
        shoot(name, ox, view)
print("mockups written to", OUT, "rock cells in patch:", len(rock_cells))

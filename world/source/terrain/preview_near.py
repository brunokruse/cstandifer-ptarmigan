# Preview round 4: round 3 plus a sharp patch around the pass (25 cm aerial photo on a 2 m mesh)
# and a procedural grass-and-stone detail layer that fades in within about 100 m of the camera.
# The detail layer is a LOOK (noise patterns), not data. Round 3 notes follow.
# Preview round 3: round 2 (preview_look.py) with the real aerial photos draped over the ground:
# IGN BD ORTHO on the French side, swisstopo SWISSIMAGE on the Swiss side (merge_ortho.sh).
# Where neither covers (Italy), it falls back to the round 2 painted look.
# The painting is a LOOK for judging mood. It is not data and not any particular year:
#   glacier = OpenStreetMap outlines (survey date unknown); rock = steep ground;
#   grass, scree and forest = rough height and slope rules.
# Run headless:
#   /Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --python world/source/terrain/preview_near.py
# Writes PNGs to world/source/dem-raw/work/preview/near/ (git-ignored).
# Options by environment variable: CAMS (camera file, default cameras_near.json), NEAR_DEM, NEAR_N, NEAR_CELL (near grid).

import bpy, json, math, os
import numpy as np
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
WORK = os.path.join(HERE, "..", "dem-raw", "work")
OUT = os.path.join(WORK, "preview", "near")
ORTHO = os.path.join(HERE, "..", "dem-raw", "ortho")
os.makedirs(OUT, exist_ok=True)
OX, OY = 342911, 5098980

GRIDS = {
    "core": dict(ortho="core_ortho.jpg", file="core_5m.bin", glacier="glacier_core_5m.bin", size=1600, cell=5, x0=338911, y0=5100980),
    "near": dict(ortho="near_ortho.jpg", file=os.environ.get("NEAR_DEM", "near_2m.bin"), glacier="glacier_near_none.bin", size=int(os.environ.get("NEAR_N", 1250)), cell=float(os.environ.get("NEAR_CELL", 2)), x0=341661, y0=5099980),
    "backdrop": dict(ortho="back_ortho.jpg", file="backdrop_20m.bin", glacier="glacier_back_20m.bin", size=1800, cell=20, x0=322911, y0=5109980),
}

# Cameras: position in local meters (x east, y north from the pass), eye height above ground,
# heading (degrees clockwise from north), tilt (degrees up), lens (mm, 36 mm wide sensor).
CAMERAS = json.load(open(os.path.join(HERE, os.environ.get("CAMS", "cameras_near.json"))))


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
    me.attributes.new("near", "FLOAT", "POINT")
    uvl = me.uv_layers.new(name="UVMap")
    u = ((np.arange(n) + .5) / n)[None, :].repeat(n, 0); v = (1 - (np.arange(n) + .5) / n)[:, None].repeat(n, 1)
    uv_per_vert = np.stack([u.ravel(), v.ravel()], 1).astype(np.float32)
    uvl.data.foreach_set("uv", uv_per_vert[quads.ravel()].ravel())
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    ob.data.materials.append(make_material(os.path.join(ORTHO, g["ortho"])))
    return ob, verts, a, X, Y


def make_material(photo):
    m = bpy.data.materials.new("ground_photo")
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
    tex = nt.nodes.new("ShaderNodeTexImage"); tex.image = bpy.data.images.load(photo); tex.interpolation = "Cubic"
    tex.extension = "EXTEND"
    # where the photo is black (no coverage), use the painted look instead
    # aerial photos are flat and grey from above; lift saturation and contrast a little for viewing from the side
    hsv = nt.nodes.new("ShaderNodeHueSaturation"); hsv.inputs["Saturation"].default_value = 1.45; hsv.inputs["Value"].default_value = 1.1
    nt.links.new(tex.outputs["Color"], hsv.inputs["Color"])
    bc = nt.nodes.new("ShaderNodeBrightContrast"); bc.inputs["Contrast"].default_value = 0.15
    nt.links.new(hsv.outputs["Color"], bc.inputs["Color"])
    lum = nt.nodes.new("ShaderNodeRGBToBW"); nt.links.new(tex.outputs["Color"], lum.inputs[0])
    gate = nt.nodes.new("ShaderNodeMath"); gate.operation = "GREATER_THAN"; gate.inputs[1].default_value = 0.004
    nt.links.new(lum.outputs[0], gate.inputs[0])
    pick = nt.nodes.new("ShaderNodeMix"); pick.data_type = "RGBA"
    nt.links.new(gate.outputs[0], pick.inputs[0])
    nt.links.new(colattr.outputs["Color"], pick.inputs[6]); nt.links.new(bc.outputs["Color"], pick.inputs[7])
    # close-up detail: grass tufts and stones from noise, only near the camera ("near" attribute)
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 5.0; nz.inputs["Detail"].default_value = 10
    nt.links.new(geo.outputs["Position"], nz.inputs["Vector"])
    vor = nt.nodes.new("ShaderNodeTexVoronoi"); vor.inputs["Scale"].default_value = 1.6
    nt.links.new(geo.outputs["Position"], vor.inputs["Vector"])
    stone = nt.nodes.new("ShaderNodeMath"); stone.operation = "LESS_THAN"; stone.inputs[1].default_value = 0.07
    nt.links.new(vor.outputs["Distance"], stone.inputs[0])
    tuft = nt.nodes.new("ShaderNodeMix"); tuft.data_type = "RGBA"; tuft.blend_type = "MULTIPLY"
    tuft.inputs[0].default_value = 0.9
    nt.links.new(pick.outputs[2], tuft.inputs[6])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    # under the grass: dark turf, moss and a little bare soil, not the pale smear of the aerial photo
    ramp.color_ramp.elements[0].color = (0.16, 0.19, 0.07, 1); ramp.color_ramp.elements[1].color = (0.62, 0.55, 0.32, 1)
    soil = ramp.color_ramp.elements.new(0.62); soil.color = (0.42, 0.33, 0.2, 1)
    nt.links.new(nz.outputs["Fac"], ramp.inputs[0]); nt.links.new(ramp.outputs[0], tuft.inputs[7])
    st = nt.nodes.new("ShaderNodeMix"); st.data_type = "RGBA"
    st.inputs[7].default_value = (0.5, 0.49, 0.46, 1)
    nt.links.new(stone.outputs[0], st.inputs[0]); nt.links.new(tuft.outputs[2], st.inputs[6])
    nearattr = nt.nodes.new("ShaderNodeAttribute"); nearattr.attribute_name = "near"
    detail = nt.nodes.new("ShaderNodeMix"); detail.data_type = "RGBA"
    nt.links.new(nearattr.outputs["Fac"], detail.inputs[0])
    nt.links.new(pick.outputs[2], detail.inputs[6]); nt.links.new(st.outputs[2], detail.inputs[7])
    nt.links.new(detail.outputs[2], mix.inputs[6])
    bump = nt.nodes.new("ShaderNodeBump"); bump.inputs["Distance"].default_value = 0.05
    bm = nt.nodes.new("ShaderNodeMath"); bm.operation = "MULTIPLY"
    nt.links.new(nz.outputs["Fac"], bm.inputs[0]); nt.links.new(nearattr.outputs["Fac"], bm.inputs[1])
    bm2 = nt.nodes.new("ShaderNodeMath"); bm2.operation = "ADD"
    nt.links.new(bm.outputs[0], bm2.inputs[0]); nt.links.new(stone.outputs[0], bm2.inputs[1])
    nt.links.new(bm2.outputs[0], bump.inputs["Height"]); nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])
    # haze also glows a little, so far slopes in shadow lift toward the sky color like real air
    em = nt.nodes.new("ShaderNodeMath"); em.operation = "MULTIPLY"; em.inputs[1].default_value = 0.3
    nt.links.new(haze.outputs["Fac"], em.inputs[0])
    bsdf.inputs["Emission Color"].default_value = (*HAZE, 1)
    nt.links.new(em.outputs[0], bsdf.inputs["Emission Strength"])
    nt.links.new(bsdf.outputs[0], out.inputs[0])
    return m


HAZE = tuple(srgb((170, 196, 228)))

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
cg, bg = GRIDS["core"], GRIDS["backdrop"]
cx0 = cg["x0"] - OX; cy1 = cg["y0"] - OY
core_box = (cx0, cx0 + cg["size"] * cg["cell"], cy1 - cg["size"] * cg["cell"], cy1)
ng = GRIDS["near"]
nx0 = ng["x0"] - OX; ny1 = ng["y0"] - OY
near_box = (nx0, nx0 + ng["size"] * ng["cell"], ny1 - ng["size"] * ng["cell"], ny1)
near_ob, near_v, near_a, _, _ = build("terrain_near", ng)
core_ob, core_v, core_a, _, _ = build("terrain_core", cg, drop_box=near_box)
back_ob, back_v, back_a, _, _ = build("terrain_backdrop", bg, drop_box=core_box)


def ground(x, y):
    for g, a in ((ng, near_a), (cg, core_a), (bg, back_a)):
        c = (x + OX - g["x0"]) / g["cell"] - .5; r = (g["y0"] - (y + OY)) / g["cell"] - .5
        if 0 <= c < g["size"] - 1 and 0 <= r < g["size"] - 1:
            c0, r0 = int(c), int(r); fc, fr = c - c0, r - r0  # bilinear, so a low camera never ends up under the ground
            top = a[r0, c0] * (1 - fc) + a[r0, c0 + 1] * fc; bot = a[r0 + 1, c0] * (1 - fc) + a[r0 + 1, c0 + 1] * fc
            return float(top * (1 - fr) + bot * fr)


# Sun: low morning light from the east-south-east, like the September reference photos.
sun_data = bpy.data.lights.new("sun", "SUN")
sun_data.energy = 7.5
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
bgn.inputs[1].default_value = 0.55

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
    h = 0.38 * (1 - np.exp(-d / 40000.0))
    ob.data.attributes["haze"].data.foreach_set("value", h.astype(np.float32))



# ---- close-up 3D detail for bird's-eye cameras: real geometry for grass blades and stones ----
# A LOOK only: blade and stone counts, sizes and colors are invented for the preview, not measured.
def _blade_strip(verts, faces, x0, y0, angle, height, width, bend, segs=6):
    """One tapered, curved grass blade made of segs quads; appended to verts/faces."""
    ca, sa = math.cos(angle), math.sin(angle)
    base = len(verts)
    for k in range(segs + 1):
        t = k / segs
        w = width * (1 - t) ** 0.8 + 0.0002                  # tapers to a fine tip
        lean = bend * t * t                                  # curves over more toward the tip
        z = height * t * (1 - 0.15 * t)
        for side in (-1, 1):
            px, py = side * w, lean
            verts.append((x0 + px * ca - py * sa, y0 + px * sa + py * ca, z))
    for k in range(segs):
        a = base + 2 * k
        faces.append((a, a + 1, a + 3, a + 2))


def grass_material(name, colors, translucent=0.08):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]; out = nt.nodes["Material Output"]
    oi = nt.nodes.new("ShaderNodeObjectInfo"); ramp = nt.nodes.new("ShaderNodeValToRGB")
    els = ramp.color_ramp.elements
    els[0].position, els[0].color = 0.0, (*srgb(colors[0]), 1)
    els[1].position, els[1].color = 1.0, (*srgb(colors[-1]), 1)
    for i, c in enumerate(colors[1:-1], 1):
        e = els.new(i / (len(colors) - 1)); e.color = (*srgb(c), 1)
    nt.links.new(oi.outputs["Random"], ramp.inputs[0])
    tint = nt.nodes.new("ShaderNodeAttribute"); tint.attribute_type = "INSTANCER"; tint.attribute_name = "tint"
    mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MIX"; mx.inputs[0].default_value = 0.12
    nt.links.new(ramp.outputs[0], mx.inputs[6])
    gain = nt.nodes.new("ShaderNodeMix"); gain.data_type = "RGBA"; gain.blend_type = "MULTIPLY"; gain.inputs[0].default_value = 1.0
    gain.inputs[7].default_value = (1.8, 1.8, 1.8, 1)
    nt.links.new(tint.outputs["Color"], gain.inputs[6]); nt.links.new(gain.outputs[2], mx.inputs[7])
    # darker toward the root, where blades shade each other
    tc = nt.nodes.new("ShaderNodeTexCoord"); sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], sep.inputs[0])
    rmap = nt.nodes.new("ShaderNodeMapRange"); rmap.inputs["From Max"].default_value = 0.06
    rmap.inputs["To Min"].default_value = 0.45; rmap.inputs["To Max"].default_value = 1.0
    nt.links.new(sep.outputs["Z"], rmap.inputs["Value"])
    root = nt.nodes.new("ShaderNodeMix"); root.data_type = "RGBA"; root.blend_type = "MULTIPLY"; root.inputs[0].default_value = 1.0
    nt.links.new(mx.outputs[2], root.inputs[6]); comb = nt.nodes.new("ShaderNodeCombineColor")
    for ch in ("Red", "Green", "Blue"):
        nt.links.new(rmap.outputs["Result"], comb.inputs[ch])
    nt.links.new(comb.outputs[0], root.inputs[7])
    nt.links.new(root.outputs[2], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.6
    # some sunlight passes through thin blades
    tl = nt.nodes.new("ShaderNodeBsdfTranslucent"); nt.links.new(root.outputs[2], tl.inputs["Color"])
    ms = nt.nodes.new("ShaderNodeMixShader"); ms.inputs[0].default_value = translucent
    nt.links.new(b.outputs[0], ms.inputs[1]); nt.links.new(tl.outputs[0], ms.inputs[2])
    nt.links.new(ms.outputs[0], out.inputs["Surface"])
    return m


def blade_mesh():
    """A tuft: 16 thin curved blades, 3 to 8 cm tall, like grazed alpine turf."""
    import random
    random.seed(11)
    verts, faces = [], []
    for _ in range(16):
        r = 0.02 * random.random() ** 0.5; a = random.random() * 6.283
        _blade_strip(verts, faces, r * math.cos(a), r * math.sin(a), random.random() * 6.283,
                     0.03 + 0.05 * random.random(), 0.0007 + 0.0005 * random.random(), 0.01 + 0.03 * random.random(), segs=4)
    me = bpy.data.meshes.new("tuft"); me.from_pydata(verts, [], faces)
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    ob = bpy.data.objects.new("tuft", me)
    me.materials.append(grass_material("tuft_mat", [(92, 122, 34), (128, 146, 44), (166, 156, 66), (200, 178, 100)]))
    return ob


def carpet_mesh():
    """A 12 cm square of very short fine grass (1 to 2.5 cm), instanced edge to edge to hide the soil."""
    import random
    random.seed(23)
    verts, faces = [], []
    for _ in range(70):
        _blade_strip(verts, faces, random.uniform(-0.06, 0.06), random.uniform(-0.06, 0.06), random.random() * 6.283,
                     0.01 + 0.015 * random.random(), 0.00045, 0.004 * random.random(), segs=2)
    me = bpy.data.meshes.new("carpet"); me.from_pydata(verts, [], faces)
    ob = bpy.data.objects.new("carpet", me)
    me.materials.append(grass_material("carpet_mat", [(70, 96, 30), (104, 124, 40), (150, 140, 70)], 0.05))
    return ob


def seedhead_mesh():
    """A taller dry stalk with a small seed head."""
    verts, faces = [], []
    _blade_strip(verts, faces, 0, 0, 0, 0.13, 0.0008, 0.015, segs=5)
    _blade_strip(verts, faces, 0, 0.004, 1.57, 0.13, 0.0008, 0.015, segs=5)
    me = bpy.data.meshes.new("seed"); me.from_pydata(verts, [], faces)
    ob = bpy.data.objects.new("seed", me)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=8, ring_count=6, radius=1, location=(0, 0.015, 0.125))
    head = bpy.context.active_object; head.scale = (0.0035, 0.0035, 0.012)
    bpy.ops.object.transform_apply(scale=True, location=False)
    hm = head.data; ob_me = ob.data
    import bmesh
    bm = bmesh.new(); bm.from_mesh(ob_me); bm.from_mesh(hm); bm.to_mesh(ob_me); bm.free()
    bpy.data.objects.remove(head)
    ob_me.materials.append(grass_material("seed_mat", [(150, 128, 82), (186, 164, 118)], 0.2))
    return ob


def _mat(name, rgb, rough=0.6, trans=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*srgb(rgb), 1); b.inputs["Roughness"].default_value = rough
    if trans:
        tl = nt.nodes.new("ShaderNodeBsdfTranslucent"); tl.inputs["Color"].default_value = (*srgb(rgb), 1)
        ms = nt.nodes.new("ShaderNodeMixShader"); ms.inputs[0].default_value = trans
        nt.links.new(b.outputs[0], ms.inputs[1]); nt.links.new(tl.outputs[0], ms.inputs[2])
        nt.links.new(ms.outputs[0], nt.nodes["Material Output"].inputs["Surface"])
    return m


def flower_mesh(kind):
    """Detailed little alpine-style flowers (a LOOK, not a species survey). Kinds:
    aster: violet ray petals, yellow centre, about 3 cm; avens: five round yellow petals;
    gentian: deep blue trumpet low on a leaf rosette; star: small white five-petal stars."""
    import random
    random.seed(sum(map(ord, kind)))  # same shapes every run
    V, F, M = [], [], []          # vertices, faces, material index per face
    def quad(a, b, c, d, mi):
        F.append((a, b, c, d)); M.append(mi)
    def add(v):
        V.append(v); return len(V) - 1
    def stem(h, bend=0.006):
        n0 = len(V); _blade_strip(V, F, 0, 0, 0, h, 0.0009, bend, segs=4); M.extend([0] * (len(F) - len(M)))
        for side, zf in ((1, 0.35), (-1, 0.6)):        # two small leaves up the stem
            z = h * zf; i = [add((0, 0, z)), add((side * 0.006, 0.002, z + 0.004)), add((side * 0.016, 0.004, z + 0.012)),
                             add((side * 0.006, -0.002, z + 0.006))]
            quad(i[0], i[1], i[2], i[3], 0)
    def petals(z, n, length, width, cup, mi, y0=0.0, tilt=0.15):
        for k in range(n):
            a = k / n * 6.283 + random.uniform(-0.08, 0.08)
            ca, sa = math.cos(a), math.sin(a)
            def p(r, w, dz):
                return (r * ca - w * sa, y0 + r * sa + w * ca, z + dz)
            i0 = add(p(0.001, -width * 0.25, 0)); i1 = add(p(0.001, width * 0.25, 0))
            i2 = add(p(length * 0.55, width * 0.5, length * tilt)); i3 = add(p(length * 0.55, -width * 0.5, length * tilt))
            i4 = add(p(length, width * 0.35, length * (tilt + cup))); i5 = add(p(length, -width * 0.35, length * (tilt + cup)))
            quad(i0, i1, i2, i3, mi); quad(i3, i2, i4, i5, mi)
    def disc(z, r, mi, y0=0.0, n=10, dome=0.002):
        c = add((0, y0, z + dome)); ring = [add((r * math.cos(k / n * 6.283), y0 + r * math.sin(k / n * 6.283), z)) for k in range(n)]
        for k in range(n):
            F.append((c, ring[k], ring[(k + 1) % n])); M.append(mi)
    mats = [_mat("fl_stem", (70, 110, 40), 0.7, 0.2)]
    if kind == "aster":
        h = 0.08; stem(h); mats += [_mat("fl_aster", (150, 110, 210), 0.5, 0.25), _mat("fl_yel", (240, 190, 40), 0.6)]
        petals(h, 18, 0.015, 0.003, 0.05, 1, 0.006, 0.05); disc(h + 0.001, 0.005, 2, 0.006)
    elif kind == "avens":
        h = 0.06; stem(h); mats += [_mat("fl_avens", (250, 205, 40), 0.45, 0.25), _mat("fl_ctr", (200, 150, 40), 0.6)]
        petals(h, 5, 0.012, 0.011, 0.25, 1, 0.006, 0.2); disc(h + 0.002, 0.004, 2, 0.006)
    elif kind == "gentian":
        mats += [_mat("fl_gent", (30, 60, 200), 0.4, 0.2), _mat("fl_gent_in", (60, 120, 90), 0.6)]
        for k in range(6):                          # leaf rosette on the ground
            a = k / 6 * 6.283; ca, sa = math.cos(a), math.sin(a)
            i = [add((0, 0, 0.002)), add((0.012 * ca - 0.004 * sa, 0.012 * sa + 0.004 * ca, 0.004)),
                 add((0.022 * ca, 0.022 * sa, 0.006)), add((0.012 * ca + 0.004 * sa, 0.012 * sa - 0.004 * ca, 0.004))]
            quad(i[0], i[1], i[2], i[3], 0)
        n = 10; rings = []                          # trumpet: narrow base flaring to five lobes
        for j, (z, r) in enumerate(((0.006, 0.003), (0.018, 0.006), (0.03, 0.009), (0.036, 0.013))):
            rings.append([add(((r * (1.15 if (k % 2 == 0 and j == 3) else 1)) * math.cos(k / n * 6.283),
                               (r * (1.15 if (k % 2 == 0 and j == 3) else 1)) * math.sin(k / n * 6.283), z)) for k in range(n)])
        for j in range(3):
            for k in range(n):
                quad(rings[j][k], rings[j][(k + 1) % n], rings[j + 1][(k + 1) % n], rings[j + 1][k], 1)
        disc(0.02, 0.006, 2, 0.0, n, 0)
    else:  # star
        h = 0.035; stem(h, 0.003); mats += [_mat("fl_star", (245, 245, 238), 0.5, 0.3), _mat("fl_sc", (220, 210, 120), 0.6)]
        petals(h, 5, 0.007, 0.004, 0.1, 1, 0.003, 0.1); disc(h + 0.0008, 0.0015, 2, 0.003, 8)
    me = bpy.data.meshes.new("flower_" + kind); me.from_pydata(V, [], F)
    for mt in mats:
        me.materials.append(mt)
    me.polygons.foreach_set("material_index", M)
    me.polygons.foreach_set("use_smooth", [True] * len(F))
    return bpy.data.objects.new("flower_" + kind, me)


def stone_material():
    """Granite-grey boulder with crusts of lichen on the upper, sunlit faces (a LOOK).
    Map lichen (yellow-green), grey-green foliose patches and a little orange, as is common on alpine rock."""
    m = bpy.data.materials.new("stone_mat"); m.use_nodes = True
    nt = m.node_tree; bs = nt.nodes["Principled BSDF"]; L = nt.links
    tc = nt.nodes.new("ShaderNodeTexCoord")
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 5; nz.inputs["Detail"].default_value = 14
    L.new(tc.outputs["Object"], nz.inputs["Vector"])
    rp = nt.nodes.new("ShaderNodeValToRGB")
    rp.color_ramp.elements[0].color = (*srgb((70, 69, 68)), 1); rp.color_ramp.elements[1].color = (*srgb((160, 156, 148)), 1)
    L.new(nz.outputs["Fac"], rp.inputs[0])
    speck = nt.nodes.new("ShaderNodeTexNoise"); speck.inputs["Scale"].default_value = 260; speck.inputs["Detail"].default_value = 2
    L.new(tc.outputs["Object"], speck.inputs["Vector"])
    spk = nt.nodes.new("ShaderNodeMix"); spk.data_type = "RGBA"; spk.blend_type = "OVERLAY"; spk.inputs[0].default_value = 0.35
    L.new(rp.outputs[0], spk.inputs[6]); L.new(speck.outputs["Color"], spk.inputs[7])
    # where lichen grows: upward-facing surfaces, in blotchy patches
    geo = nt.nodes.new("ShaderNodeNewGeometry"); sepn = nt.nodes.new("ShaderNodeSeparateXYZ")
    L.new(geo.outputs["Normal"], sepn.inputs[0])
    up = nt.nodes.new("ShaderNodeMapRange"); up.inputs["From Min"].default_value = 0.0; up.inputs["From Max"].default_value = 0.6
    L.new(sepn.outputs["Z"], up.inputs["Value"])
    blot = nt.nodes.new("ShaderNodeTexNoise"); blot.inputs["Scale"].default_value = 3.5; blot.inputs["Detail"].default_value = 8
    blot.inputs["Roughness"].default_value = 0.7
    L.new(tc.outputs["Object"], blot.inputs["Vector"])
    bl = nt.nodes.new("ShaderNodeMapRange"); bl.inputs["From Min"].default_value = 0.47; bl.inputs["From Max"].default_value = 0.53
    L.new(blot.outputs["Fac"], bl.inputs["Value"])
    mask = nt.nodes.new("ShaderNodeMath"); mask.operation = "MULTIPLY"
    L.new(up.outputs["Result"], mask.inputs[0]); L.new(bl.outputs["Result"], mask.inputs[1])
    # which lichen: colour picked by a coarse voronoi cell
    vo = nt.nodes.new("ShaderNodeTexVoronoi"); vo.inputs["Scale"].default_value = 2.2
    L.new(tc.outputs["Object"], vo.inputs["Vector"])
    lr = nt.nodes.new("ShaderNodeValToRGB"); lr.color_ramp.interpolation = "CONSTANT"
    e = lr.color_ramp.elements
    e[0].position, e[0].color = 0.0, (*srgb((196, 204, 92)), 1)      # map lichen
    e[1].position, e[1].color = 0.9, (*srgb((222, 128, 44)), 1)      # orange, rarer
    g = e.new(0.45); g.color = (*srgb((168, 176, 148)), 1)            # grey-green
    L.new(vo.outputs["Color"], nt.nodes.new("ShaderNodeSeparateColor").inputs[0])
    sepc = [n for n in nt.nodes if n.bl_idname == "ShaderNodeSeparateColor"][0]
    L.new(sepc.outputs[0], lr.inputs[0])
    # lichen texture: fine cracked crust
    crust = nt.nodes.new("ShaderNodeTexVoronoi"); crust.inputs["Scale"].default_value = 140; crust.feature = "DISTANCE_TO_EDGE"
    L.new(tc.outputs["Object"], crust.inputs["Vector"])
    cr = nt.nodes.new("ShaderNodeMapRange"); cr.inputs["From Max"].default_value = 0.06; cr.inputs["To Min"].default_value = 0.55
    L.new(crust.outputs["Distance"], cr.inputs["Value"])
    lt = nt.nodes.new("ShaderNodeMix"); lt.data_type = "RGBA"; lt.blend_type = "MULTIPLY"; lt.inputs[0].default_value = 1.0
    L.new(lr.outputs[0], lt.inputs[6])
    cc = nt.nodes.new("ShaderNodeCombineColor")
    for ch in ("Red", "Green", "Blue"):
        L.new(cr.outputs["Result"], cc.inputs[ch])
    L.new(cc.outputs[0], lt.inputs[7])
    final = nt.nodes.new("ShaderNodeMix"); final.data_type = "RGBA"
    L.new(mask.outputs[0], final.inputs[0]); L.new(spk.outputs[2], final.inputs[6]); L.new(lt.outputs[2], final.inputs[7])
    L.new(final.outputs[2], bs.inputs["Base Color"])
    bs.inputs["Roughness"].default_value = 0.9
    # surface relief: pits and grain, plus the lichen crust standing slightly proud
    fine = nt.nodes.new("ShaderNodeTexNoise"); fine.inputs["Scale"].default_value = 60; fine.inputs["Detail"].default_value = 15
    L.new(tc.outputs["Object"], fine.inputs["Vector"])
    hsum = nt.nodes.new("ShaderNodeMath"); hsum.operation = "MULTIPLY_ADD"; hsum.inputs[2].default_value = 0
    L.new(mask.outputs[0], hsum.inputs[0]); hsum.inputs[1].default_value = 0.4
    hadd = nt.nodes.new("ShaderNodeMath"); hadd.operation = "ADD"
    L.new(fine.outputs["Fac"], hadd.inputs[0]); L.new(hsum.outputs[0], hadd.inputs[1])
    bump = nt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.8; bump.inputs["Distance"].default_value = 0.01
    L.new(hadd.outputs[0], bump.inputs["Height"]); L.new(bump.outputs["Normal"], bs.inputs["Normal"])
    return m


STONE_MAT = None


def stone_mesh(seed=4, squash=(1, 0.8, 0.5)):
    """A weathered boulder: dense sphere pushed out by noise, flattened, with its base sunk below the turf."""
    global STONE_MAT
    if STONE_MAT is None:
        STONE_MAT = stone_material()
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=5, radius=1)
    ob = bpy.context.active_object; ob.name = f"stone{seed}"
    tex = bpy.data.textures.new(f"stone_noise{seed}", "CLOUDS"); tex.noise_scale = 0.55; tex.noise_depth = 4
    tex2 = bpy.data.textures.new(f"stone_vor{seed}", "VORONOI"); tex2.noise_scale = 0.8
    tex3 = bpy.data.textures.new(f"stone_fine{seed}", "DISTORTED_NOISE"); tex3.noise_scale = 0.12; tex3.distortion = 1.2
    for t, strength in ((tex, 0.45), (tex2, 0.18), (tex3, 0.05)):
        d = ob.modifiers.new("disp", "DISPLACE"); d.texture = t; d.strength = strength; d.mid_level = 0.5
        d.texture_coords = "LOCAL"
        ob.location = (seed * 3.1, seed * 1.7, 0)  # shifts the noise pattern so each variant differs
        bpy.ops.object.modifier_apply(modifier=d.name)
    ob.location = (0, 0, 0)
    ob.scale = squash; bpy.ops.object.transform_apply(scale=True)
    for v in ob.data.vertices:          # flat-ish underside, then sink about a third into the ground
        if v.co.z < -0.15:
            v.co.z = -0.15 + (v.co.z + 0.15) * 0.2
        v.co.z -= 0.18
    bpy.ops.object.shade_smooth()
    ob.data.materials.append(STONE_MAT)
    return ob


def scatter_tree(blade, stones, seed, flowers, carpet=None):
    ng = bpy.data.node_groups.new("scatter", "GeometryNodeTree")
    ng.interface.new_socket(name="Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket(name="Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    N = ng.nodes; L = ng.links
    gi = N.new("NodeGroupInput"); go = N.new("NodeGroupOutput")
    join = N.new("GeometryNodeJoinGeometry")
    def layer(obj, density, smin, smax, seed, attr="dens"):
        d = N.new("GeometryNodeDistributePointsOnFaces"); d.inputs["Density"].default_value = density
        d.inputs["Seed"].default_value = seed
        L.new(gi.outputs[0], d.inputs["Mesh"])
        na = N.new("GeometryNodeInputNamedAttribute"); na.data_type = "FLOAT"; na.inputs["Name"].default_value = attr
        mul = N.new("ShaderNodeMath"); mul.operation = "MULTIPLY"; mul.inputs[1].default_value = density
        L.new(na.outputs["Attribute"], mul.inputs[0]); L.new(mul.outputs[0], d.inputs["Density"])
        oi = N.new("GeometryNodeObjectInfo"); oi.inputs["Object"].default_value = obj
        inst = N.new("GeometryNodeInstanceOnPoints")
        def sock(node, name, kind, io="inputs"):
            return next(x for x in getattr(node, io) if x.name == name and x.type == kind and x.enabled)
        rr = N.new("FunctionNodeRandomValue"); rr.data_type = "FLOAT_VECTOR"
        sock(rr, "Max", "VECTOR").default_value = (0.25, 0.25, 6.283)
        rs = N.new("FunctionNodeRandomValue"); rs.data_type = "FLOAT"
        sock(rs, "Min", "VALUE").default_value = smin; sock(rs, "Max", "VALUE").default_value = smax
        L.new(d.outputs["Points"], inst.inputs["Points"]); L.new(oi.outputs["Geometry"], inst.inputs["Instance"])
        L.new(sock(rr, "Value", "VECTOR", "outputs"), inst.inputs["Rotation"]); L.new(sock(rs, "Value", "VALUE", "outputs"), inst.inputs["Scale"])
        L.new(inst.outputs[0], join.inputs[0])
    if carpet is not None:
        layer(carpet, 70, 0.8, 1.2, 5)
    layer(blade, 330, 0.7, 1.3, 1)
    layer(seed, 10, 0.6, 1.2, 3)
    for i, fl in enumerate(flowers):
        layer(fl, (34, 26, 14, 44)[i], 1.2, 1.7, 10 + i, attr=f"fdens{i}")
    for i, st in enumerate(stones):
        layer(st, 0.18, 0.03, 0.32, 20 + i)
    # only the grass and stones are output; the helper patch itself is not drawn
    L.new(join.outputs[0], go.inputs[0])
    return ng


BLADE = blade_mesh(); SEED = seedhead_mesh(); CARPET = carpet_mesh()
STONES = [stone_mesh(1, (1, 0.8, 0.5)), stone_mesh(2, (1, 0.9, 0.7)), stone_mesh(3, (1, 0.6, 0.4))]
FLOWERS = [flower_mesh(k) for k in ("aster", "avens", "gentian", "star")]
for o in (BLADE, SEED, CARPET, *STONES, *FLOWERS):
    o.hide_render = True
    if o.name not in scene.collection.objects:
        scene.collection.objects.link(o)
SCATTER = scatter_tree(BLADE, STONES, SEED, FLOWERS, CARPET)


def _near_photo():
    img = bpy.data.images.load(os.path.join(ORTHO, "near_ortho.jpg"))
    w, h = img.size
    px = np.empty(w * h * 4, np.float32); img.pixels.foreach_get(px)
    return px.reshape(h, w, 4)[::-1], w  # top row first


NEAR_PX, NEAR_W = _near_photo()


def photo_at(x, y):
    g = GRIDS["near"]
    span = g["size"] * g["cell"]
    u = (x + OX - g["x0"]) / span; v = (g["y0"] - (y + OY)) / span
    i = int(np.clip(v * NEAR_W, 0, NEAR_W - 1)); j = int(np.clip(u * NEAR_W, 0, NEAR_W - 1))
    return NEAR_PX[i, j, :3]


def detail_patch(name, cx, cy, radius=34.0, cell=0.5, cam=(0, 0)):
    n = int(2 * radius / cell) + 1
    xs = cx - radius + np.arange(n) * cell; ys = cy - radius + np.arange(n) * cell
    verts = [(x, y, ground(x, y) + 0.01) for y in ys for x in xs]
    faces = [(j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i) for j in range(n - 1) for i in range(n - 1)]
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces)
    cols = np.array([photo_at(x, y) for (x, y, _) in verts], np.float32)
    lum = cols.mean(1); sat = cols.max(1) - cols.min(1)
    bare = (lum > 0.5) & (sat < 0.05)            # pale grey pixels in the photo: track, scree, snow
    d = np.hypot(np.array([v[0] for v in verts]) - cam[0], np.array([v[1] for v in verts]) - cam[1])
    dc = np.hypot(np.array([v[0] for v in verts]) - cx, np.array([v[1] for v in verts]) - cy)
    edge = np.clip((radius - dc) / 14.0, 0, 1) ** 1.5                 # soft, round edge
    noise = 0.9 + 0.1 * np.sin(np.array([v[0] for v in verts]) * 0.9) * np.cos(np.array([v[1] for v in verts]) * 0.7)
    dens = np.clip(1.4 - d / 30.0, 0, 1) * edge * noise * (~bare)
    me.attributes.new("dens", "FLOAT", "POINT").data.foreach_set("value", dens.astype(np.float32))
    # wildflowers grow in loose clumps: one wavy pattern per kind, kept only where it peaks
    X = np.array([v[0] for v in verts]); Y = np.array([v[1] for v in verts])
    for i, (fx, fy, ph) in enumerate(((0.31, 0.23, 0.0), (0.19, 0.37, 1.7), (0.43, 0.29, 3.1), (0.27, 0.17, 4.4))):
        wave = np.sin(X * fx + ph) * np.cos(Y * fy - ph) + 0.5 * np.sin((X + Y) * fx * 2.3 + ph)
        clump = np.clip((wave - 0.55) / 0.6, 0, 1)
        me.attributes.new(f"fdens{i}", "FLOAT", "POINT").data.foreach_set("value", (clump * dens).astype(np.float32))
    me.attributes.new("tint", "FLOAT_COLOR", "POINT").data.foreach_set("color", np.concatenate([cols, np.ones((len(cols), 1), np.float32)], 1).ravel())
    ob = bpy.data.objects.new(name, me); scene.collection.objects.link(ob)
    hide = bpy.data.materials.new("hidden_base"); hide.use_nodes = True
    nt = hide.node_tree
    for nd in list(nt.nodes):
        nt.nodes.remove(nd)
    o = nt.nodes.new("ShaderNodeOutputMaterial"); tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    nt.links.new(tr.outputs[0], o.inputs[0])
    me.materials.append(hide)  # the patch itself is invisible; only the blades and stones on it show
    mod = ob.modifiers.new("scatter", "NODES"); mod.node_group = SCATTER
    return ob


PATCHES = {}
for name, c in CAMERAS.items():
    if c.get("eye", 1.6) < 1.0:
        yaw = math.radians(c["yaw"])
        PATCHES[name] = detail_patch("detail_" + name, c["x"] + 18 * math.sin(yaw), c["y"] + 18 * math.cos(yaw), cam=(c["x"], c["y"]))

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
    for pn, po in PATCHES.items():
        po.hide_render = (pn != name)
    set_haze(core_ob, core_v, pos); set_haze(back_ob, back_v, pos); set_haze(near_ob, near_v, pos)
    for ob, vv in ((near_ob, near_v), (core_ob, core_v)):
        dn = np.linalg.norm(vv - np.array(pos, np.float32), axis=1)
        ob.data.attributes["near"].data.foreach_set("value", np.clip(1.2 - dn / 70.0, 0, 1).astype(np.float32))
    scene.render.filepath = os.path.join(OUT, name + ".png")
    bpy.ops.render.render(write_still=True)
    print("RENDERED", name, pos)
print("LOOK DONE")

# A seamless tiling limestone texture set for the rock faces, made from scratch in Blender (procedural nodes, no photos,
# so no licence questions). Based on the Col de Balme limestone in research/reviews/geology-2026-12-01.md, 12c:
# pale to mid grey, beds about 10 to 30 cm thick, vertical joints, dark weathering streaks running down, sparse lichen.
# A LOOK, not survey data.
#
# One tile is 3 x 3 m of rock face in the game (the texture repeats every 3 m): u runs along the face, v runs up it. Seamless because every pattern is periodic over
# the tile: noise and cells are taken on a "doughnut" (cos and sin of u and v, fed to 4D noise), and the bed lines repeat
# a whole number of times per tile.
#
# Controls (change them in the "Controls" frame of the material in limestone_tile.blend, then bake again):
#   Rock colour light / Rock colour dark   the two greys the face is mixed from
#   Beds per tile                          beds across one 3 m tile (10 = 30 cm beds); whole numbers keep it seamless
#   Crack depth                            how deep and dark the bed lines and joints are (0 to 1)
#   Streaks                                how strong the dark weathering streaks are (0 to 1)
#   Lichen                                 how much lichen (0 to 1)
#
# Make the .blend and bake:
#   /Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --python world/source/rocks/textures/make_limestone.py
# Bake again after changing controls in the .blend (keeps your changes):
#   /Applications/Blender.app/Contents/MacOS/Blender -b world/source/rocks/textures/limestone_tile.blend --python world/source/rocks/textures/make_limestone.py -- bake
# Writes world/exports/rocks/textures/limestone_{basecolor,normal,roughness,ao}.png (2048 px) and a preview render.

import bpy, math, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
OUT = os.path.join(ROOT, "world", "exports", "rocks", "textures")
BLEND = os.path.join(HERE, "limestone_tile.blend")
SIZE = 2048
BAKE_ONLY = "bake" in sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else False
os.makedirs(OUT, exist_ok=True)


def srgb(c):
    return (*[(v / 255) ** 2.2 for v in c], 1.0)


def build():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.mesh.primitive_plane_add(size=2.0)
    tile = bpy.context.active_object
    tile.name = "limestone_tile"
    mat = bpy.data.materials.new("limestone")
    mat.use_nodes = True
    tile.data.materials.append(mat)
    nt = mat.node_tree
    N, L = nt.nodes, nt.links
    for n in list(N):
        if n.type != "OUTPUT_MATERIAL":
            N.remove(n)
    out = next(n for n in N if n.type == "OUTPUT_MATERIAL")
    x = [-2400]

    def node(kind, **kw):
        n = N.new(kind)
        n.location = (x[0], kw.pop("y", 0))
        for k, v in kw.items():
            setattr(n, k, v)
        return n

    def math_(op, a, b=None, y=0):
        n = node("ShaderNodeMath", operation=op, y=y)
        for i, v in enumerate((a, b)):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                n.inputs[i].default_value = v
            else:
                L.new(v, n.inputs[i])
        return n.outputs[0]

    def value(name, v, y):
        n = node("ShaderNodeValue", y=y)
        n.label = n.name = name
        n.outputs[0].default_value = v
        return n.outputs[0]

    def rgb(name, c, y):
        n = node("ShaderNodeRGB", y=y)
        n.label = n.name = name
        n.outputs[0].default_value = srgb(c)
        return n.outputs[0]

    # Controls.
    frame = N.new("NodeFrame")
    frame.label = "Controls"
    ctl = {
        "light": rgb("Rock colour light", (168, 165, 158), 400),
        "dark": rgb("Rock colour dark", (92, 92, 90), 200),
        "beds": value("Beds per tile", 10.0, 0),
        "crack": value("Crack depth", 0.6, -150),
        "streak": value("Streaks", 0.7, -300),
        "lichen": value("Lichen", 0.25, -450),
    }
    for s in ctl.values():
        s.node.parent = frame

    # u, v (0 to 1) and the doughnut coordinates.
    x[0] += 300
    tc = node("ShaderNodeTexCoord", y=0)
    sep = node("ShaderNodeSeparateXYZ", y=0)
    L.new(tc.outputs["UV"], sep.inputs[0])
    u, v = sep.outputs[0], sep.outputs[1]
    x[0] += 200
    tau = 2 * math.pi
    cu = math_("COSINE", math_("MULTIPLY", u, tau)); su = math_("SINE", math_("MULTIPLY", u, tau))
    cv = math_("COSINE", math_("MULTIPLY", v, tau)); sv = math_("SINE", math_("MULTIPLY", v, tau))
    x[0] += 200

    def torus(au, av, off, y):
        # 4D point (cos u, sin u, cos v) * scales + offset, and W = sin v: periodic over the tile in u and v.
        comb = node("ShaderNodeCombineXYZ", y=y)
        L.new(math_("ADD", math_("MULTIPLY", cu, au), off), comb.inputs[0])
        L.new(math_("MULTIPLY", su, au), comb.inputs[1])
        L.new(math_("MULTIPLY", cv, av), comb.inputs[2])
        return comb.outputs[0], math_("ADD", math_("MULTIPLY", sv, av), off)

    def noise4(au, av, off, scale, detail, y):
        vec, w = torus(au, av, off, y)
        n = node("ShaderNodeTexNoise", noise_dimensions="4D", y=y)
        L.new(vec, n.inputs["Vector"]); L.new(w, n.inputs["W"])
        n.inputs["Scale"].default_value = scale
        n.inputs["Detail"].default_value = detail
        return n.outputs["Fac"]

    x[0] += 300
    base = noise4(1.0, 1.0, 0.0, 1.1, 10.0, 300)            # broad mottling of the face
    fine = noise4(1.0, 1.0, 7.0, 9.0, 4.0, 150)            # grain
    wob = noise4(1.0, 1.0, 13.0, 1.2, 2.0, 0)              # bends the bed lines
    streakN = noise4(3.0, 0.4, 21.0, 2.0, 3.0, -150)       # stretched up the face: weathering streaks
    lichN = noise4(1.0, 1.0, 31.0, 3.5, 5.0, -300)         # lichen patches
    bandN = noise4(0.0, 1.0, 71.0, 7.0, 2.0, -750)          # varies only up the face: each bed a slightly different grey
    # Vertical joints: a few near-straight cracks up the face (3 per 2 m tile, wobbling a little), each open only over
    # part of its height, where a slow noise is high.
    jwob = noise4(1.0, 1.0, 51.0, 1.0, 2.0, -450)
    jopen = noise4(1.0, 1.0, 61.0, 1.4, 2.0, -600)
    x[0] += 300
    jf = math_("FRACT", math_("ADD", math_("MULTIPLY", u, 3.0), math_("MULTIPLY", jwob, 0.35)), y=-450)
    jdist = math_("MINIMUM", jf, math_("SUBTRACT", 1.0, jf), y=-450)
    jmask = math_("MINIMUM", math_("MAXIMUM", math_("MULTIPLY", math_("SUBTRACT", jopen, 0.45), 6.0), 0.0), 1.0, y=-600)
    # Bed lines: whole number of beds per tile; line where the bed fraction is near 0.
    bedf = math_("FRACT", math_("ADD", math_("MULTIPLY", v, ctl["beds"]), math_("MULTIPLY", wob, 0.6)), y=0)
    bedLine = math_("SUBTRACT", 1.0, math_("MINIMUM", math_("DIVIDE", bedf, 0.1), 1.0), y=0)
    # Not every bed boundary is an open crack: some are strong, many faint.
    bedLine = math_("MULTIPLY", bedLine, math_("ADD", 0.15, math_("MULTIPLY", math_("MAXIMUM", math_("SUBTRACT", streakN, 0.35), 0.0), 2.5)), y=0)
    joint = math_("MULTIPLY", math_("SUBTRACT", 1.0, math_("MINIMUM", math_("DIVIDE", jdist, 0.008), 1.0)), jmask, y=-450)
    crack = math_("MINIMUM", math_("ADD", bedLine, joint), 1.0, y=-200)
    x[0] += 300
    # Height for the normal map: mottling plus grain, minus the cracks; each bed slightly rounded.
    h = math_("ADD", math_("MULTIPLY", base, 0.5), math_("MULTIPLY", fine, 0.15), y=200)
    h = math_("ADD", h, math_("MULTIPLY", bedf, 0.12), y=200)
    h = math_("SUBTRACT", h, math_("MULTIPLY", crack, ctl["crack"]), y=200)
    # Colour: mix the two greys by mottling, darken in cracks and streaks, then lichen.
    mixc = node("ShaderNodeMix", data_type="RGBA", y=0)
    L.new(base, mixc.inputs[0]); L.new(ctl["dark"], mixc.inputs[6]); L.new(ctl["light"], mixc.inputs[7])
    x[0] += 300
    darkCrack = math_("SUBTRACT", 1.0, math_("MULTIPLY", crack, math_("MULTIPLY", ctl["crack"], 1.1)), y=-100)
    streak = math_("MULTIPLY", math_("MAXIMUM", math_("SUBTRACT", streakN, 0.55), 0.0), math_("MULTIPLY", ctl["streak"], 2.5), y=-250)
    darken = math_("MULTIPLY", darkCrack, math_("SUBTRACT", 1.0, math_("MINIMUM", streak, 0.6)), y=-150)
    grainShade = math_("ADD", 0.85, math_("MULTIPLY", fine, 0.3), y=-350)
    shade = math_("MULTIPLY", math_("MULTIPLY", darken, grainShade, y=-200), math_("ADD", 0.75, math_("MULTIPLY", bandN, 0.5)), y=-200)
    col = node("ShaderNodeMix", data_type="RGBA", blend_type="MULTIPLY", y=0)
    col.inputs[0].default_value = 1.0
    L.new(mixc.outputs[2], col.inputs[6])
    shadeRGB = node("ShaderNodeCombineColor", y=-200)
    for i in range(3):
        L.new(shade, shadeRGB.inputs[i])
    L.new(shadeRGB.outputs[0], col.inputs[7])
    x[0] += 300
    lich = math_("MULTIPLY", math_("MAXIMUM", math_("SUBTRACT", lichN, math_("SUBTRACT", 0.72, math_("MULTIPLY", ctl["lichen"], 0.2))), 0.0), 8.0, y=-400)
    lich = math_("MULTIPLY", math_("MINIMUM", lich, 1.0), math_("SUBTRACT", 1.0, crack), y=-400)
    final = node("ShaderNodeMix", data_type="RGBA", y=0)
    L.new(lich, final.inputs[0]); L.new(col.outputs[2], final.inputs[6])
    final.inputs[7].default_value = srgb((128, 132, 70))
    final.name = final.label = "BaseColor"
    rough = math_("ADD", 0.82, math_("MULTIPLY", fine, 0.15), y=-600)
    rough.node.name = rough.node.label = "Roughness"
    x[0] += 300
    bump = node("ShaderNodeBump", y=-200)
    bump.inputs["Strength"].default_value = 1.0
    bump.inputs["Distance"].default_value = 0.02
    L.new(h, bump.inputs["Height"])
    bump.name = bump.label = "Normal"
    aoN = math_("ADD", 0.6, math_("MULTIPLY", math_("SUBTRACT", 1.0, crack), 0.4), y=-700)
    aoN.node.name = aoN.node.label = "AO"
    x[0] += 300
    bsdf = node("ShaderNodeBsdfPrincipled", y=0)
    L.new(final.outputs[2], bsdf.inputs["Base Color"])
    L.new(rough, bsdf.inputs["Roughness"])
    L.new(bump.outputs[0], bsdf.inputs["Normal"])
    out.location = (x[0] + 300, 0)
    L.new(bsdf.outputs[0], out.inputs["Surface"])
    bpy.ops.wm.save_as_mainfile(filepath=BLEND)


def bake():
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 4
    tile = bpy.data.objects["limestone_tile"]
    bpy.context.view_layer.objects.active = tile
    tile.select_set(True)
    nt = tile.active_material.node_tree
    N, L = nt.nodes, nt.links
    bsdf = next(n for n in N if n.type == "BSDF_PRINCIPLED")
    out = next(n for n in N if n.type == "OUTPUT_MATERIAL")

    def target(name, colour):
        img = bpy.data.images.new(name, SIZE, SIZE, alpha=False, float_buffer=False)
        img.colorspace_settings.name = "sRGB" if colour else "Non-Color"
        t = N.new("ShaderNodeTexImage")
        t.image = img
        N.active = t
        return img, t

    def emit_bake(socket, name, colour):
        img, t = target(name, colour)
        em = N.new("ShaderNodeEmission")
        L.new(socket, em.inputs["Color"])
        L.new(em.outputs[0], out.inputs["Surface"])
        bpy.ops.object.bake(type="EMIT")
        img.filepath_raw = os.path.join(OUT, f"limestone_{name}.png")
        img.file_format = "PNG"
        img.save()
        N.remove(em)
        N.remove(t)

    emit_bake(N["BaseColor"].outputs[2], "basecolor", True)
    emit_bake(N["Roughness"].outputs[0], "roughness", False)
    emit_bake(N["AO"].outputs[0], "ao", False)
    L.new(bsdf.outputs[0], out.inputs["Surface"])
    img, t = target("normal", False)
    scene.render.bake.normal_space = "TANGENT"
    bpy.ops.object.bake(type="NORMAL")
    img.filepath_raw = os.path.join(OUT, "limestone_normal.png")
    img.file_format = "PNG"
    img.save()
    N.remove(t)
    print("baked to", OUT)


def preview():
    # A 3 x 2 grid of tiles lit from the side, to check the pattern repeats without seams.
    scene = bpy.context.scene
    for o in list(bpy.data.objects):
        if o.name != "limestone_tile":
            bpy.data.objects.remove(o)
    bpy.data.objects["limestone_tile"].hide_render = True
    mat = bpy.data.materials.new("preview")
    mat.use_nodes = True
    N, L = mat.node_tree.nodes, mat.node_tree.links
    bsdf = N["Principled BSDF"]
    def tex(name, colour):
        t = N.new("ShaderNodeTexImage")
        t.image = bpy.data.images.load(os.path.join(OUT, f"limestone_{name}.png"))
        t.image.colorspace_settings.name = "sRGB" if colour else "Non-Color"
        return t
    L.new(tex("basecolor", True).outputs[0], bsdf.inputs["Base Color"])
    L.new(tex("roughness", False).outputs[0], bsdf.inputs["Roughness"])
    nm = N.new("ShaderNodeNormalMap")
    L.new(tex("normal", False).outputs[0], nm.inputs["Color"])
    L.new(nm.outputs[0], bsdf.inputs["Normal"])
    for i in range(3):
        for j in range(2):
            bpy.ops.mesh.primitive_plane_add(size=2.0, location=(i * 2 - 2, 0, j * 2 + 1), rotation=(math.pi / 2, 0, 0))
            bpy.context.active_object.data.materials.append(mat)
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.energy = 4
    sun.rotation_euler = (math.radians(70), 0, math.radians(-60))
    scene.collection.objects.link(sun)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    cam.location = (0, -7.5, 2.0)
    cam.rotation_euler = (math.radians(90), 0, 0)
    cam.data.lens = 32
    scene.collection.objects.link(cam)
    scene.camera = cam
    w = bpy.data.worlds.new("w"); w.use_nodes = True
    w.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.4
    scene.world = w
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 32
    scene.render.resolution_x, scene.render.resolution_y = 1500, 1000
    scene.render.filepath = os.path.join(HERE, "limestone_preview.png")
    bpy.ops.render.render(write_still=True)


if not BAKE_ONLY:
    build()
bake()
if not BAKE_ONLY:
    bpy.ops.wm.save_as_mainfile(filepath=BLEND)
preview()

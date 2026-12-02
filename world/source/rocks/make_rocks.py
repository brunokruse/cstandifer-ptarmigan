# Draft rocks for Col de Balme, made by script (AI draft) for Caitlin to refine by hand in Blender.
# Six high-detail rocks, two per rock type, following the geology review (research/reviews/geology-2026-12-01.md,
# sections 3, 10 and 11b, sources S176, S187, S188):
#   schist    dark micaceous schist (l9, west and north-west of the col): thin layered plates, brown-black
#   limestone dark platy Lias limestone (l1-3, at the col): platy slabs with bedding lines, bluish dark grey
#   granite   granite and gneiss (south-east and the Trient side): chunky angular blocks with fracture faces, pale grey
# Shapes and colours are a LOOK built from those descriptions, not measured rocks. Sizes are about 1 m across;
# the game scales them.
#
# Each rock is a fine sphere (about 10,000 points) pushed into shape: cut by flat fracture planes, then given
# layers, bedding grooves or pitting, then a little noise. Seeded, so running it again gives the same rocks.
#
# Run headless from the project folder:
#   /Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --python world/source/rocks/make_rocks.py
# Writes world/source/rocks/rocks_draft.blend and rocks_draft_preview.png.
# Next steps (after Caitlin's refinements): bake normal and shadow maps onto a light version, export GLB to
# world/exports/rocks/.

import bpy, bmesh, math, os, random
from mathutils import Vector, noise

HERE = os.path.dirname(os.path.abspath(__file__))


def srgb(c):
    return tuple((v / 255) ** 2.2 for v in c) + (1.0,)


# Colours are a look, from the geology review's descriptions (brown-black schist, bluish dark limestone,
# pale grey granite).
TYPES = {
    "schist": dict(colour=(52, 44, 36), colour2=(84, 70, 56), rough=0.75),
    "limestone": dict(colour=(66, 70, 76), colour2=(110, 112, 114), rough=0.85),
    "granite": dict(colour=(112, 108, 100), colour2=(158, 154, 144), rough=0.9),
}


def cut(v, planes):
    # Flatten the point onto every fracture plane it sticks out past.
    for n, d in planes:
        s = v.dot(n) - d
        if s > 0:
            v = v - n * s
    return v


def make_rock(name, kind, seed, location):
    rnd = random.Random(seed)
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=5, radius=1.0)

    if kind == "schist":
        scale = Vector((1.25, 0.95, 0.32))
        cuts = 6
    elif kind == "limestone":
        scale = Vector((1.15, 0.85, 0.4))
        cuts = 7
    else:
        scale = Vector((0.95, 0.85, 0.75))
        cuts = 10
    planes = []
    for _ in range(cuts):
        n = Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-0.6, 0.6) if kind != "granite" else rnd.uniform(-1, 1))).normalized()
        planes.append((n, rnd.uniform(0.5, 0.8) if kind == "granite" else rnd.uniform(0.5, 0.85)))
    off = Vector((rnd.uniform(0, 100), rnd.uniform(0, 100), rnd.uniform(0, 100)))
    layer_shift = [Vector((rnd.uniform(-0.06, 0.06), rnd.uniform(-0.06, 0.06), 0)) for _ in range(40)]
    layer_shrink = [rnd.uniform(0.82, 1.0) for _ in range(40)]

    for v in bm.verts:
        p = v.co.copy()
        # Lumpy base shape.
        p *= 1.0 + 0.12 * noise.noise(p * 1.3 + off)
        p = cut(p, planes)
        if kind == "schist":
            # Thin plates: points grouped into layers about 3 cm thick (on the final rock), each layer shifted and
            # trimmed a little, so the edges step like split flakes.
            k = int((p.z + 1.0) / 0.1)
            p.x = p.x * layer_shrink[k % 40] + layer_shift[k % 40].x
            p.y = p.y * layer_shrink[k % 40] + layer_shift[k % 40].y
            p += p.normalized() * 0.02 * noise.noise(p * 9 + off)
        elif kind == "limestone":
            # Bedding: shallow grooves where the slab's layers meet.
            k = int((p.z + 1.0) / 0.3)
            p.x = p.x * (0.9 + 0.1 * layer_shrink[k % 40]) + layer_shift[k % 40].x * 0.5
            p.y = p.y * (0.9 + 0.1 * layer_shrink[k % 40]) + layer_shift[k % 40].y * 0.5
            band = abs(((p.z + 1.0) / 0.3) % 1.0 - 0.5)
            if band < 0.07:
                p -= Vector((p.x, p.y, 0)).normalized() * 0.05
            p += p.normalized() * 0.015 * noise.noise(p * 7 + off)
        else:
            # Granite: coarse grain and small pits.
            p += p.normalized() * (0.02 * noise.noise(p * 14 + off) + 0.03 * noise.noise(p * 4 + off) - 0.03 * max(0.0, noise.noise(p * 5 + off) - 0.4))
        v.co = Vector((p.x * scale.x, p.y * scale.y, p.z * scale.z))

    # Sit the rock on the ground: lowest point at z = 0.
    zmin = min(v.co.z for v in bm.verts)
    for v in bm.verts:
        v.co.z -= zmin
    bm.to_mesh(mesh)
    bm.free()
    for poly in mesh.polygons:
        poly.use_smooth = True
    obj = bpy.data.objects.new(name, mesh)
    obj.location = location
    obj.rotation_euler.z = rnd.uniform(0, math.tau)
    bpy.context.collection.objects.link(obj)

    # A simple preview material (look only): two tones mixed by noise. Replaced by baked maps later.
    t = TYPES[kind]
    mat = bpy.data.materials.new(name + "_mat")
    mat.use_nodes = True
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    bsdf = nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = t["rough"]
    tex = nodes.new("ShaderNodeTexNoise")
    tex.inputs["Scale"].default_value = 6.0
    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = srgb(t["colour"])
    ramp.color_ramp.elements[1].color = srgb(t["colour2"])
    links.new(tex.outputs["Fac"], ramp.inputs["Fac"])
    links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    obj.data.materials.append(mat)
    return obj


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    rocks = [
        ("schist_plate_1", "schist", 11), ("schist_plate_2", "schist", 12),
        ("limestone_slab_1", "limestone", 21), ("limestone_slab_2", "limestone", 22),
        ("granite_block_1", "granite", 31), ("granite_block_2", "granite", 32),
    ]
    for i, (name, kind, seed) in enumerate(rocks):
        make_rock(name, kind, seed, Vector(((i - 2.5) * 2.6, 0, 0)))

    # Ground, light and camera for the preview sheet.
    bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 0, 0))
    ground = bpy.context.active_object
    gmat = bpy.data.materials.new("ground_mat")
    gmat.use_nodes = True
    gmat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = srgb((120, 112, 98))
    ground.data.materials.append(gmat)
    sun = bpy.data.lights.new("sun", "SUN")
    sun.energy = 3.0
    sun_obj = bpy.data.objects.new("sun", sun)
    sun_obj.rotation_euler = (math.radians(50), 0, math.radians(35))
    bpy.context.collection.objects.link(sun_obj)
    world = bpy.data.worlds.new("world")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = srgb((170, 195, 227))
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.8
    bpy.context.scene.world = world
    cam = bpy.data.cameras.new("cam")
    cam.lens = 24
    cam_obj = bpy.data.objects.new("cam", cam)
    cam_obj.location = (0, -9.5, 4.0)
    cam_obj.rotation_euler = (math.radians(68), 0, 0)
    bpy.context.collection.objects.link(cam_obj)
    scene = bpy.context.scene
    scene.camera = cam_obj
    for engine in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE", "CYCLES"):
        try:
            scene.render.engine = engine
            break
        except TypeError:
            continue
    scene.render.resolution_x, scene.render.resolution_y = 1800, 700
    scene.render.filepath = os.path.join(HERE, "rocks_draft_preview.png")
    bpy.ops.render.render(write_still=True)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "rocks_draft.blend"))
    print("rocks drafted:", [r[0] for r in rocks])


main()

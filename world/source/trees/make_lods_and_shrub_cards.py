# Mid-distance trees and far cards for the shrubs (2026-12-02). AI draft for Caitlin to judge; credit shared.
#
# Run from the project folder, after prep_tree_textures.py and make_realistic_trees.py (it reads trees_realistic.blend):
#   /Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --python world/source/trees/make_lods_and_shrub_cards.py
#   python3 world/source/trees/prep_tree_textures.py --cards
#
# 1. Tree LOD1: world/exports/trees/conifer_lod1.glb and larch_lod1.glb (meshes conifer_lod1_1, larch_lod1_1), about
#    2,000 to 3,000 triangles. Same height, origin, materials and textures as the full trees. How:
#      foliage  the needle cards are separate little pieces. Keep about one in four, chosen at random but favouring
#               big cards on the outside of the crown, and enlarge each kept card about its own centre so the crown
#               keeps most of its cover.
#      bark     Blender's Decimate (collapse) down to a few hundred triangles.
#      textures half size (_lod1 copies made by prep_tree_textures.py), so the mid trees cost less memory.
#    The full trees (conifer.glb, larch.glb) are not touched.
# 2. Shrub far cards in world/exports/trees/cards/, two side-on pictures like the tree cards, same soft card light:
#    green_alder_card(_90).png, rhododendron_card(_90).png, juniper_card(_90).png, rendered from variant _1. The
#    juniper mat also gets juniper_card_top.png, a view from straight above for a flat quad on the ground.
#    cards.json gets the sizes.

import bpy, bmesh, json, math, os, random
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.abspath(os.path.join(HERE, "..", "..", "exports", "trees"))
CARDS = os.path.join(OUT, "cards")
STATS = {}

bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, "trees_realistic.blend"))
sc = bpy.context.scene
for o in list(sc.objects):
    o.hide_render = True

# (tree, foliage triangles to keep, bark triangles to keep, largest enlargement of a kept card)
LOD = {"conifer_1": ("conifer", 1900, 450, 1.7), "larch_1": ("larch", 1700, 650, 1.5)}


def tri_count(me):
    return sum(len(p.vertices) - 2 for p in me.polygons)


def make_lod(src_name, kind, keep_fol, keep_bark, max_grow):
    src = bpy.data.objects[src_name]
    rng = random.Random(5)
    me = src.data.copy()
    me.name = f"{kind}_lod1_1"
    fol_index = [i for i, m in enumerate(me.materials) if "foliage" in m.name][0]

    # Foliage: find the separate cards (linked pieces).
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.faces.ensure_lookup_table()
    seen, islands = set(), []
    for f in bm.faces:
        if f.material_index != fol_index or f.index in seen:
            continue
        stack, comp = [f], []
        seen.add(f.index)
        while stack:
            g = stack.pop()
            comp.append(g)
            for e in g.edges:
                for h in e.link_faces:
                    if h.index not in seen and h.material_index == fol_index:
                        seen.add(h.index)
                        stack.append(h)
        islands.append(comp)
    H = max(v.co.z for v in bm.verts)
    total_area = sum(f.calc_area() for comp in islands for f in comp)
    total_tris = sum(len(f.verts) - 2 for comp in islands for f in comp)

    def weight(comp):
        area = sum(f.calc_area() for f in comp)
        c = sum((f.calc_center_median() for f in comp), Vector()) / len(comp)
        r = math.hypot(c.x, c.y) / (0.35 * H)  # outer cards make the silhouette
        return area * (0.35 + min(r, 1.5)) * rng.uniform(0.5, 1.5)

    # The cards at the very top always stay, so the LOD keeps the full tree's height and tip.
    def top_of(comp):
        return max(v.co.z for f in comp for v in f.verts)
    order = sorted(islands, key=weight, reverse=True)
    tops = sorted(islands, key=top_of, reverse=True)[:3]
    order = tops + [c for c in order if not any(c is t for t in tops)]
    kept, n = [], 0
    for comp in order:
        t = sum(len(f.verts) - 2 for f in comp)
        if n + t > keep_fol:
            continue
        kept.append(comp)
        n += t
    kept_area = sum(f.calc_area() for comp in kept for f in comp)
    grow = min(max_grow, math.sqrt(total_area / kept_area) * 0.8)
    kept_faces = {f for comp in kept for f in comp}
    drop = [f for comp in islands for f in comp if f not in kept_faces]
    for comp in kept:
        verts = {v for f in comp for v in f.verts}
        c = sum((v.co for v in verts), Vector()) / len(verts)
        top = max(v.co.z for v in verts)
        # Never let an enlarged card rise above the tree's top: the height must match the full tree.
        g = grow if top <= c.z + 1e-6 else min(grow, max(1.0, (H - c.z) / (top - c.z)))
        for v in verts:
            v.co = c + (v.co - c) * g
    bmesh.ops.delete(bm, geom=drop, context="FACES")
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    bm.to_mesh(me)
    bm.free()

    # Half-size pictures for the mid distance: copies of the materials pointing at the _lod1 textures.
    for i, m in enumerate(me.materials):
        m2 = m.copy()
        m2.name = m.name + "_lod1"
        for nd in m2.node_tree.nodes:
            if nd.type == "TEX_IMAGE" and nd.image:
                stem, ext = os.path.splitext(os.path.basename(nd.image.filepath))
                nd.image = bpy.data.images.load(os.path.join(HERE, "textures", "trees", f"{stem}_lod1{ext}"))
        me.materials[i] = m2
    ob = bpy.data.objects.new(f"{kind}_lod1_1", me)
    sc.collection.objects.link(ob)
    # Bark: split it off, decimate it (collapse), join it back. Foliage is untouched by the decimation.
    bark_tris = sum(len(p.vertices) - 2 for p in me.polygons if p.material_index != fol_index)
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="DESELECT")
    bpy.ops.object.mode_set(mode="OBJECT")
    for p in ob.data.polygons:
        p.select = p.material_index != fol_index
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.separate(type="SELECTED")
    bpy.ops.object.mode_set(mode="OBJECT")
    bark_ob = [o for o in bpy.context.selected_objects if o is not ob][0]
    mod = bark_ob.modifiers.new("dec", "DECIMATE")
    mod.decimate_type = "COLLAPSE"
    mod.ratio = min(1.0, keep_bark / bark_tris)
    mod.use_collapse_triangulate = True
    bpy.context.view_layer.objects.active = bark_ob
    bpy.ops.object.modifier_apply(modifier="dec")
    bpy.ops.object.select_all(action="DESELECT")
    bark_ob.select_set(True)
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.join()
    ob.data.name = ob.name

    path = os.path.join(OUT, f"{kind}_lod1.glb")
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True, export_apply=True,
                              export_yup=True, export_image_format="AUTO")
    STATS[f"{kind}_lod1"] = {
        "triangles": tri_count(ob.data),
        "foliage_cards_kept": f"{len(kept)} of {len(islands)}",
        "foliage_triangles": f"{n} of {total_tris}",
        "bark_triangles_before": bark_tris,
        "card_enlargement": round(grow, 2),
        "height_m": round(max(v.co.z for v in ob.data.vertices), 2),
        "glb_KB": round(os.path.getsize(path) / 1024),
        "full_tree_triangles": tri_count(src.data),
    }
    ob.hide_render = True
    return ob


lods = [make_lod(n, *LOD[n]) for n in LOD]

# ---------------------------------------------------------------- shrub far cards
# Same card light as make_realistic_trees.py: soft sky plus a weak sun from the camera side.
sc.render.engine = "BLENDER_EEVEE"
sc.render.film_transparent = True
sc.view_settings.view_transform = "Standard"
world = sc.world
bg = world.node_tree.nodes["Background"]
bg.inputs["Color"].default_value = (0.75, 0.8, 0.9, 1)
bg.inputs["Strength"].default_value = 1.0
for o in sc.objects:
    if o.type == "LIGHT":
        o.hide_render = True
sun = bpy.data.objects.new("card_sun", bpy.data.lights.new("card_sun", "SUN"))
sc.collection.objects.link(sun)
sun.data.energy = 1.5
cam = sc.camera
cam.data.type = "ORTHO"
sc.render.image_settings.file_format = "PNG"
sc.render.image_settings.color_mode = "RGBA"

cards_path = os.path.join(CARDS, "cards.json")
cards = json.load(open(cards_path))
cards["note_shrubs"] = ("Shrub cards are rendered from variant _1 of each species (green_alder_1, rhododendron_1, "
                        "juniper_1); scale them with the variant they stand in for. Same two side-on pictures as "
                        "the trees, drawn as one camera-facing card. juniper also has file_top: a view from straight "
                        "above, for one flat quad lying on the ground (top_width_m along local x, top_depth_m along "
                        "local z), centred on the ground point and raised top_lift_m. Used for juniper, whose side "
                        "view is a thin strip.")

PX = 256  # long side of a shrub card in pixels: they are small on screen at 90 to 150 m
for species in ("green_alder", "rhododendron", "juniper"):
    src = bpy.data.objects[f"{species}_1"]
    tmp = bpy.data.objects.new(f"{species}_card_tmp", src.data)
    sc.collection.objects.link(tmp)
    vs = [v.co for v in src.data.vertices]
    zmin = min(v.z for v in vs)
    zmax = max(v.z for v in vs)
    half = max(max(abs(v.x) for v in vs), max(abs(v.y) for v in vs)) * 1.03
    base = round(max(0.03, -zmin + 0.01), 2)
    Hc = zmax + base + 0.03
    Wc = 2 * half
    if Wc >= Hc:
        px_w, px_h = PX, max(16, int(round(PX * Hc / Wc / 8)) * 8)
    else:
        px_h, px_w = PX, max(16, int(round(PX * Wc / Hc / 8)) * 8)
    Wc, Hc = (px_w * Hc / px_h, Hc) if Wc < Hc else (Wc, px_h * Wc / px_w)
    cam.data.ortho_scale = max(Wc, Hc)
    sc.render.resolution_x, sc.render.resolution_y = px_w, px_h
    files = []
    for label, loc, rot, sun_rot in (
            ("", (0, -40, Hc / 2 - base), (math.radians(90), 0, 0), (math.radians(50), 0, math.radians(-20))),
            ("_90", (40, 0, Hc / 2 - base), (math.radians(90), 0, math.radians(90)), (math.radians(50), 0, math.radians(70)))):
        cam.location, cam.rotation_euler, sun.rotation_euler = loc, rot, sun_rot
        f = f"{species}_card{label}.png"
        sc.render.filepath = os.path.join(CARDS, f)
        bpy.ops.render.render(write_still=True)
        files.append(f)
    entry = {"file": files[0], "file_90": files[1], "height_m": round(Hc, 2), "width_m": round(Wc, 2),
             "base_at_bottom_m": base, "pixels": [px_w, px_h], "from_variant": f"{species}_1"}
    if species == "juniper":
        xs = [v.x for v in vs]
        ys = [v.y for v in vs]
        wx = 2 * max(abs(min(xs)), abs(max(xs))) * 1.03
        wy = 2 * max(abs(min(ys)), abs(max(ys))) * 1.03
        tw, th = PX, max(16, int(round(PX * wy / wx / 8)) * 8)
        wy = th * wx / tw
        cam.data.ortho_scale = wx
        sc.render.resolution_x, sc.render.resolution_y = tw, th
        cam.location, cam.rotation_euler = (0, 0, 20), (0, 0, 0)  # looking straight down, image up = Blender +y
        sun.rotation_euler = (math.radians(25), 0, math.radians(-20))
        sc.render.filepath = os.path.join(CARDS, "juniper_card_top.png")
        bpy.ops.render.render(write_still=True)
        # Image up is Blender +y, which is glTF -z (north). Width runs along glTF +x.
        entry.update({"file_top": "juniper_card_top.png", "top_width_m": round(wx, 2), "top_depth_m": round(wy, 2),
                      "top_lift_m": 0.05, "top_pixels": [tw, th],
                      "top_orientation": "image top toward local -z (glTF), image right toward local +x"})
    cards["cards"][species] = entry
    bpy.data.objects.remove(tmp)

with open(cards_path, "w") as fh:
    json.dump(cards, fh, indent=2)

# ---------------------------------------------------------------- side-by-side check render (scratch, not kept)
print("LOD_STATS " + json.dumps(STATS))
with open(os.path.join(HERE, "lod_stats.json"), "w") as fh:
    json.dump(STATS, fh, indent=1)

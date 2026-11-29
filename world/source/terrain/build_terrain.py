# Builds world/exports/terrain.glb from the cleaned real ground (option A, Caitlin 2026-11-29).
# Run headless:
#   /Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --python world/source/terrain/build_terrain.py
#
# Three detail levels, each a separate object in the glb:
#   terrain_near  2.5 x 2.5 km around the pass, 2 m grid, IGN LiDAR HD + swissALTI3D 0.5 m, cleaned photo texture
#   terrain_core  8 x 8 km, 10 m grid, IGN RGE ALTI 5 m + swissALTI3D 2 m, cleaned photo texture
#   terrain_far   36 x 36 km, 40 m grid, IGN 5 m + Copernicus GLO-30, raw aerial photo (today), for the far mountains
# Near the home range, trails, tracks, buildings and lift pads are removed from the shape and the photo
# (clean_ground.sh); they come back as year-by-year layers. Units: 1 m. Origin: Col de Balme pass
# (UTM 32N 342911 E, 5098980 N). Heights are real metres above sea level. Blender X = east, Y = north, Z = up;
# the glTF exporter turns that into glTF's Y-up (glTF -Z = north).

import bpy, json, os
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
B = os.path.join(HERE, "..", "dem-raw", "build")
OUT = os.path.join(HERE, "..", "..", "exports", "terrain.glb")
OX, OY = 342911, 5098980

LEVELS = [
    # name, height grid, texture, cells per side, cell size, top-left corner (UTM), how far to tuck it under the finer level
    ("terrain_near", "near_2m.bin", "near_tex.jpg", 1250, 2, (341661, 5099980), None),
    ("terrain_core", "core_10m.bin", "core_tex.jpg", 800, 10, (338911, 5100980), ("terrain_near", 10.0)),
    ("terrain_far", "far_40m.bin", "far_tex.jpg", 900, 40, (322911, 5109980), ("terrain_core", 40.0)),
]


def box_of(level):
    _, _, _, n, cell, (x0, y0), _ = level
    return (x0 - OX, x0 - OX + n * cell, y0 - OY - n * cell, y0 - OY)


def build(level):
    name, hfile, tex, n, cell, (x0, y0), tuck = level
    a = np.fromfile(os.path.join(B, hfile), "<f4").reshape(n, n)
    xs = x0 - OX + (np.arange(n) + .5) * cell
    ys = y0 - OY - (np.arange(n) + .5) * cell
    X, Y = np.meshgrid(xs, ys)
    Z = a.copy()
    if tuck:  # where a finer level covers this one, drop this one just below it so the two never fight
        finer = next(l for l in LEVELS if l[0] == tuck[0])
        bx0, bx1, by0, by1 = box_of(finer)
        inside = (X > bx0 + cell) & (X < bx1 - cell) & (Y > by0 + cell) & (Y < by1 - cell)
        Z[inside] -= tuck[1]
    verts = np.column_stack([X.ravel(), Y.ravel(), Z.ravel()]).astype(np.float32)
    idx = np.arange(n * n).reshape(n, n)
    quads = np.column_stack([idx[:-1, :-1].ravel(), idx[1:, :-1].ravel(), idx[1:, 1:].ravel(), idx[:-1, 1:].ravel()])
    if tuck:
        # Cut out this level's faces wherever the finer level fully covers them (keeping a 3-cell overlap at the
        # edge), so a coarse surface can never poke up through the detailed one (gate 3 check, 2026-11-29).
        cx = X.ravel()[quads].mean(1); cy = Y.ravel()[quads].mean(1)
        keep = ~((cx > bx0 + 3 * cell) & (cx < bx1 - 3 * cell) & (cy > by0 + 3 * cell) & (cy < by1 - 3 * cell))
        quads = quads[keep]
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(verts)); me.vertices.foreach_set("co", verts.ravel())
    me.loops.add(quads.size); me.loops.foreach_set("vertex_index", quads.ravel().astype(np.int32))
    me.polygons.add(len(quads))
    me.polygons.foreach_set("loop_start", np.arange(0, quads.size, 4, dtype=np.int32))
    me.polygons.foreach_set("loop_total", np.full(len(quads), 4, dtype=np.int32))
    me.update(calc_edges=True)
    me.polygons.foreach_set("use_smooth", np.ones(len(quads), dtype=bool))
    uv = me.uv_layers.new(name="UVMap")
    u = ((np.arange(n) + .5) / n)[None, :].repeat(n, 0); v = (1 - (np.arange(n) + .5) / n)[:, None].repeat(n, 1)
    per_vert = np.stack([u.ravel(), v.ravel()], 1).astype(np.float32)
    uv.data.foreach_set("uv", per_vert[quads.ravel()].ravel())
    m = bpy.data.materials.new(name + "_mat"); m.use_nodes = True
    bs = m.node_tree.nodes["Principled BSDF"]; bs.inputs["Roughness"].default_value = 0.95
    t = m.node_tree.nodes.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(os.path.join(B, tex))
    t.extension = "EXTEND"
    m.node_tree.links.new(t.outputs["Color"], bs.inputs["Base Color"])
    me.materials.append(m)
    ob = bpy.data.objects.new(name, me)
    ob["grid_cell_m"] = cell
    ob["utm32n_top_left"] = [x0, y0]
    bpy.context.scene.collection.objects.link(ob)
    return ob


bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.unit_settings.system = "METRIC"; scene.unit_settings.scale_length = 1.0
for lv in LEVELS:
    build(lv)
scene["origin"] = "Col de Balme pass, UTM 32N (EPSG:32632) 342911 E 5098980 N; heights in metres above sea level"
scene["sources"] = json.dumps({
    "near": "IGN LiDAR HD MNT + swisstopo swissALTI3D 0.5 m; photo IGN BD ORTHO 20 cm + swisstopo SWISSIMAGE",
    "core": "IGN RGE ALTI 5 m + swisstopo swissALTI3D 2 m; photo IGN BD ORTHO + SWISSIMAGE",
    "far": "IGN RGE ALTI 5 m + Copernicus GLO-30; photo IGN BD ORTHO + SWISSIMAGE",
    "cleaning": "today's human features removed near home using an OpenStreetMap mask; see world/source/terrain/clean_ground.sh",
    "neutral": ("near and core photo: mapped glaciers, forest and scrub painted neutral from the land's shape (option 1, 2026-11-29); the Glacier du Tour, Trient and other glaciers reaching the core are neutral in full, on the far level too; "
                "far photo shows today's glaciers and forest (photo flights 2023 and 2025); the no-data strip over Italy is painted neutral"),
    "photo_dates": "IGN BD ORTHO at the pass: 22-24 Aug 2023 and 25 Jun 2025; SWISSIMAGE tiles 2017 to 2023"})
# Required credits, kept word for word (credits.json): Copernicus licence Art. 6 needs the full notice and the liability sentence.
scene["credits"] = json.dumps(json.load(open(os.path.join(HERE, "credits.json"))), ensure_ascii=False)
os.makedirs(os.path.dirname(OUT), exist_ok=True)
bpy.ops.export_scene.gltf(filepath=OUT, export_format="GLB", export_yup=True, export_apply=True,
                          export_draco_mesh_compression_enable=True, export_draco_mesh_compression_level=6,
                          export_draco_position_quantization=16, export_draco_texcoord_quantization=14,
                          export_extras=True, export_image_format="JPEG", export_jpeg_quality=88)
print("EXPORTED", OUT, os.path.getsize(OUT))

# Writes the height grids the bird walks on, next to terrain.glb, so the engine never has to raycast the mesh.
# Output: world/exports/terrain_heights/{near_1m,core_10m,far_40m}.u16 and info.json
# Each .u16 file is little-endian unsigned 16-bit, rows from north to south, columns west to east.
# Height in metres = min_m + value * (max_m - min_m) / 65535  (about 4 cm steps near the pass).
# Positions: the first sample sits at the centre of the top-left cell; x east and y north in metres from the pass.
# Run: python3 world/source/terrain/export_heights.py
import json, os
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
B = os.path.join(HERE, "..", "dem-raw", "build")
OUT = os.path.join(HERE, "..", "..", "exports", "terrain_heights")
OX, OY = 342911, 5098980
GRIDS = [("near_1m", 2500, 1, (341661, 5099980)), ("core_10m", 800, 10, (338911, 5100980)), ("far_40m", 900, 40, (322911, 5109980))]

os.makedirs(OUT, exist_ok=True)
info = {"origin": "Col de Balme pass, UTM 32N (EPSG:32632) 342911 E, 5098980 N",
        "units": "metres; heights above sea level", "axes": "x east, y north (glTF: +x east, -z north, +y up)",
        "use": "sample the finest grid that covers a point (near, then core, then far), bilinear",
        "cleaned": ("near and core have today's tracks, pads and building terraces removed and the ground refilled "
                    "(option A, 2026-11-29). Filled ground is an estimate, not measured: see changes_near_1m.u8 and "
                    "changes_core_10m.u8 (0 untouched, 1 human feature removed, 2 glacier painted neutral, 3 forest painted neutral, 4 scrub painted neutral; "
                    "only value 1 also changes the height)."),
        "data_editions": {"IGN RGE ALTI": "edition 2020-10-15", "IGN LiDAR HD MNT": "2021 to 2026 programme, fetched 2026-11-29",
                          "swissALTI3D": "2024 tiles", "Copernicus GLO-30": "2011 to 2015 acquisitions",
                          "aerial photo": "IGN BD ORTHO flights at the pass 22-24 Aug 2023 and 25 Jun 2025; SWISSIMAGE 2017 to 2023 tiles"},
        "grids": [],
        "credits": json.load(open(os.path.join(HERE, "credits.json")))}
for name, n, cell, (x0, y0) in GRIDS:
    a = np.fromfile(os.path.join(B, name + ".bin"), "<f4").reshape(n, n)
    lo, hi = float(a.min()), float(a.max())
    q = np.round((a - lo) / (hi - lo) * 65535).astype("<u2")
    q.tofile(os.path.join(OUT, name + ".u16"))
    info["grids"].append({"name": name, "file": name + ".u16", "cells": n, "cell_m": cell,
                          "x_min_m": x0 - OX, "y_max_m": y0 - OY, "min_m": round(lo, 3), "max_m": round(hi, 3)})
# Maps of what was changed, on the near and core grids (from clean_ground.sh)
import subprocess
for name, src in (("changes_near_1m", "changes_near_1m.tif"), ("changes_core_10m", "changes_core_10m.tif")):
    subprocess.run(["gdal_translate", "-q", "-of", "ENVI", os.path.join(HERE, "..", "dem-raw", "clean", src),
                    os.path.join(OUT, name + ".u8")], check=True)
    for extra in (".hdr", ".u8.aux.xml"):
        p = os.path.join(OUT, name + extra)
        if os.path.exists(p):
            os.remove(p)
json.dump(info, open(os.path.join(OUT, "info.json"), "w"), indent=1, ensure_ascii=False)
print(json.dumps(info["grids"], indent=1))

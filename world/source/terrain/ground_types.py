# Builds the ground-type map for the near area (2.5 x 2.5 km around the pass, 1 m cells, same grid as near_1m.u16):
# which spots are meadow, scree, rock, shrubs and so on, from two official land-cover maps.
#   Swiss side: swisstopo swissTLM3D 2026-02, layer TLM_BODENBEDECKUNG (sources log S182). Ground it does not map is
#     meadow by default.
#   French side: IGN OCS GE 2.0, Haute-Savoie, 2023 (S183). It has one class for all bare ground ("Sols nus"), so
#     here bare ground is split by slope: steeper than ROCK_SLOPE_DEG is rock, gentler is scree. That split is OUR
#     RULE (a look choice), not mapped data, and the scene must say so.
# The French map covers all of France, so a cell with a French class is French and every other cell is Swiss.
#
# Input: world/source/dem-raw/landcover/ch_near.gpkg and fr_near.gpkg (cut-outs, git-ignored; see
# research/findings/2026-11-30-pbr-rendering.md). Output: world/exports/terrain_heights/ground_near_1m.png
# (one byte per cell, values in GROUND below) and ground_near_1m.json (the legend).
# Run from the project folder: python3 world/source/terrain/ground_types.py
import json
import subprocess
import tempfile
import numpy as np
from PIL import Image

RAW = "world/source/dem-raw/landcover"
OUT = "world/exports/terrain_heights"
ROCK_SLOPE_DEG = 40  # our rule for the French side only (look choice)

# Value, name, where it comes from.
GROUND = [
    (0, "meadow", "default: no land-cover class (Swiss side) or herbaceous CS2.2.1 (French side)"),
    (1, "scree", "swissTLM3D Lockergestein"),
    (2, "sparse scree", "swissTLM3D Lockergestein locker"),
    (3, "rock", "swissTLM3D Fels"),
    (4, "sparse rock", "swissTLM3D Fels locker"),
    (5, "scree (our rule)", f"OCS GE CS1.2.1 bare ground, slope under {ROCK_SLOPE_DEG} degrees"),
    (6, "rock (our rule)", f"OCS GE CS1.2.1 bare ground, slope {ROCK_SLOPE_DEG} degrees or more"),
    (7, "shrubs", "swissTLM3D Gebueschwald, Gehoelzflaeche; OCS GE CS2.1.2"),
    (8, "trees", "swissTLM3D Wald; OCS GE CS2.1.1.x"),
    (9, "water", "swissTLM3D Stehende Gewaesser; OCS GE CS1.2.2"),
    (10, "wetland", "swissTLM3D Feuchtgebiet"),
    (11, "built or track", "OCS GE CS1.1.x"),
    (12, "snow or glacier", "OCS GE CS1.2.3; swissTLM3D Gletscher"),
]
FRENCH_BARE = 250  # temporary value before the slope split

CH_SQL = """SELECT geom, CASE OBJEKTART
  WHEN 'Lockergestein' THEN 1 WHEN 'Lockergestein locker' THEN 2 WHEN 'Fels' THEN 3 WHEN 'Fels locker' THEN 4
  WHEN 'Gebueschwald' THEN 7 WHEN 'Gehoelzflaeche' THEN 7 WHEN 'Wald' THEN 8 WHEN 'Wald offen' THEN 8
  WHEN 'Stehende Gewaesser' THEN 9 WHEN 'Fliessgewaesser' THEN 9 WHEN 'Feuchtgebiet' THEN 10
  WHEN 'Gletscher' THEN 12 ELSE 0 END AS v FROM ch_near"""
FR_SQL = f"""SELECT the_geom, CASE
  WHEN code_cs = 'CS1.2.1' THEN {FRENCH_BARE} WHEN code_cs LIKE 'CS1.1%' THEN 11 WHEN code_cs = 'CS1.2.2' THEN 9
  WHEN code_cs = 'CS1.2.3' THEN 12 WHEN code_cs = 'CS2.1.2' THEN 7 WHEN code_cs LIKE 'CS2.1.1%' THEN 8
  ELSE 0 END AS v FROM fr_near"""

# Same box and cells as near_1m (info.json: x_min -1250, y_max 1000 around the pass at 342911 E, 5098980 N).
BOX = ["-te", "341661", "5097480", "344161", "5099980", "-tr", "1", "1"]
CELLS = 2500


def rasterize(gpkg, sql, nodata):
    with tempfile.NamedTemporaryFile(suffix=".tif") as f:
        subprocess.run(["gdal_rasterize", "-q", "-dialect", "SQLite", "-sql", sql, "-a", "v", *BOX,
                        "-ot", "Byte", "-a_nodata", str(nodata), "-init", str(nodata), gpkg, f.name], check=True)
        subprocess.run(["gdal_translate", "-q", "-of", "ENVI", f.name, f.name + ".bin"], check=True)
        return np.fromfile(f.name + ".bin", np.uint8).reshape(CELLS, CELLS)


ch = rasterize(f"{RAW}/ch_near.gpkg", CH_SQL, 255)
fr = rasterize(f"{RAW}/fr_near.gpkg", FR_SQL, 255)
ground = np.where(fr != 255, fr, np.where(ch != 255, ch, 0)).astype(np.uint8)

# Slope from the near heights (same grid), for the French bare-ground split.
info = json.load(open(f"{OUT}/info.json"))
near = next(g for g in info["grids"] if g["name"] == "near_1m")
raw = np.fromfile(f"{OUT}/{near['file']}", np.uint16).reshape(CELLS, CELLS).astype(np.float64)
height = near["min_m"] + raw / 65535 * (near["max_m"] - near["min_m"])
gy, gx = np.gradient(height, near["cell_m"])
slope = np.degrees(np.arctan(np.hypot(gx, gy)))
bare = ground == FRENCH_BARE
ground[bare & (slope < ROCK_SLOPE_DEG)] = 5
ground[bare & (slope >= ROCK_SLOPE_DEG)] = 6

Image.fromarray(ground).save(f"{OUT}/ground_near_1m.png", optimize=True)
legend = {
    "file": "ground_near_1m.png",
    "grid": "same cells as near_1m (2500 x 2500, 1 m, row 0 = north edge)",
    "sources": {"swiss": "swissTLM3D 2026-02 TLM_BODENBEDECKUNG, (c)swisstopo (S182)",
                "french": "IGN OCS GE 2.0 Haute-Savoie 2023 (S183)"},
    "our_rule": f"French bare ground split by slope at {ROCK_SLOPE_DEG} degrees (values 5 and 6). A look choice, not data.",
    "values": {str(v): {"name": n, "from": src} for v, n, src in GROUND},
}
json.dump(legend, open(f"{OUT}/ground_near_1m.json", "w"), indent=1)
counts = np.bincount(ground.ravel(), minlength=13)
for v, n, _ in GROUND:
    print(f"{v:2d} {n:18s} {counts[v] / 1e4:7.1f} ha")

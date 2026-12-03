"""Natural upper timberline, past and projected (BAFU), as masks for the engine. Swiss side only.

Source: FOEN/BAFU "Upper timberline" (ch.bafu.wald-obere_waldgrenze), data status 2021-01-01 (S293, layer
description S260). A model of where climate would allow forest: no people, no delay for trees to arrive,
shrub forest not considered. It is not where trees stand or will stand.

The raster has five classes. We matched each value to the publisher's legend colour by rendering the
publisher's own WMS over the same box (2026-12-02):
  5 yellow  1961-1990       4 orange  1981-2010
  3 red     2070-2099 RCP2.6 (DMI_HIRHAM_ECEARTH_EUR11)
  2 dark red 2070-2099 RCP4.5 (SMHI-RCA_MPIESM_EUR44)
  1 purple  2070-2099 RCP8.5 (CLMCOM-CCLM5_HADGEM_EUR44)
Our reading (not stated by BAFU in what we read): the classes are nested bands, each the extra ground below
that period's limit. In the box their median heights step up 5 < 4 < 3 < 2 < 1 (about 1,780, 2,060, 2,180,
2,290, 2,420 m), which fits that reading. So "below the limit for period P" = all classes of P and earlier.

Outputs (world/exports/vegetation/): timberline_<period>_<grid>.png, 255 = below that period's natural
limit, 0 = above it or outside Switzerland. The raster has no value above the highest (RCP8.5) limit, so
its no-data area is not a coverage mask: use side_ch_<grid>.png for "Swiss side".
Adds a "timberline_potential" block to manifest.json.
Run order (data/methods.md): after vegetation_layers.py, which writes manifest.json and the grids this reads.
Run: python3 world/source/terrain/timberline_potential.py <scratch dir>   (reads only the box from the
publisher's cloud-optimised GeoTIFF; nothing large is downloaded)
"""
import json, os, subprocess, sys
import numpy as np
from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../.."))
OUT = os.path.join(ROOT, "world/exports/vegetation")
SRC = ("/vsicurl/https://data.geo.admin.ch/ch.bafu.wald-obere_waldgrenze/"
       "wald-obere_waldgrenze/wald-obere_waldgrenze_2056.tif")
GRIDS = {"core_10m": (800, 10, 338911, 5100980), "near_1m": (2500, 1, 341661, 5099980)}
NODATA = 15
# period name -> raster classes below that period's limit (nested, see docstring)
PERIODS = {
    "1961-1990": [5],
    "1981-2010": [5, 4],
    "2070-2099_rcp26": [5, 4, 3],
    "2070-2099_rcp45": [5, 4, 3, 2],
    "2070-2099_rcp85": [5, 4, 3, 2, 1],
}
if len(sys.argv) < 2:
    sys.exit("usage: timberline_potential.py <scratch dir>")
TMP = os.path.abspath(sys.argv[1])
os.makedirs(TMP, exist_ok=True)


def read(grid):
    n, cell, x0, y0 = GRIDS[grid]
    tif, raw = os.path.join(TMP, f"tl_{grid}.tif"), os.path.join(TMP, f"tl_{grid}.bin")
    # Nearest neighbour keeps the classes intact; cell centres decide, like the forest masks.
    subprocess.run(["gdalwarp", "-q", "-overwrite", "-t_srs", "EPSG:32632", "-r", "near",
                    "-te", str(x0), str(y0 - n * cell), str(x0 + n * cell), str(y0),
                    "-ts", str(n), str(n), "-dstnodata", str(NODATA), SRC, tif], check=True)
    subprocess.run(["gdal_translate", "-q", "-of", "ENVI", tif, raw], check=True)
    return np.fromfile(raw, dtype=np.uint8).reshape(n, n)


def save(mask, name):
    Image.fromarray(np.where(mask, 255, 0).astype(np.uint8)).save(os.path.join(OUT, name), optimize=True)


summary = {}
for grid in GRIDS:
    a = read(grid)
    for period, classes in PERIODS.items():
        save(np.isin(a, classes), f"timberline_{period}_{grid}.png")
    if grid == "core_10m":
        summary = {p: round(float(np.isin(a, c).sum()) * 100 / 10000, 1) for p, c in PERIODS.items()}

man_path = os.path.join(OUT, "manifest.json")
man = json.load(open(man_path))
man["timberline_potential"] = {
    "what": "Natural upper timberline (FOEN/BAFU), Swiss side only: where climate would allow forest, with no "
            "people, no delay and no shrub forest. Not where trees stand.",
    "made_by": "world/source/terrain/timberline_potential.py",
    "sources": ["S293", "S260"],
    "files": "timberline_<period>_<grid>.png (255 = below that period's natural limit); "
             "use side_ch_<grid>.png for the Swiss side; the raster has no value above the RCP8.5 limit or in France",
    "periods": {
        "1961-1990": {"status": "reconstructed", "note": "BAFU model for past climate"},
        "1981-2010": {"status": "reconstructed", "note": "BAFU model for past climate"},
        "2070-2099_rcp26": {"status": "projected", "pathway": "RCP2.6", "model": "DMI_HIRHAM_ECEARTH_EUR11"},
        "2070-2099_rcp45": {"status": "projected", "pathway": "RCP4.5", "model": "SMHI-RCA_MPIESM_EUR44"},
        "2070-2099_rcp85": {"status": "projected", "pathway": "RCP8.5", "model": "CLMCOM-CCLM5_HADGEM_EUR44"},
    },
    "class_reading": "Value to legend colour matched on the publisher's WMS (2026-12-02). Nested bands is our "
                     "reading, supported by the heights; not stated by BAFU in what we read.",
    "area_below_limit_core_box_ha": summary,
}
json.dump(man, open(man_path, "w"), indent=1, ensure_ascii=False)
print(json.dumps(summary, indent=1))

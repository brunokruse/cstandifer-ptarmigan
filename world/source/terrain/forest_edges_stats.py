"""Highest mapped forest and scrub, 1863 vs today, on the core box around Col de Balme.

Runs after forest_edges.sh. Burns each publisher outline onto the core_10m DEM grid
(10 m cells, UTM 32N) and reports elevation percentiles of the cells inside it.
Our computation on their outlines (Caitlin's OK, 2026-12-02); no tracing.
Writes research/findings/2026-12-02-forest-edges-stats.json and a draft map PNG.
"""
import json, subprocess, os, sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../.."))
LC = os.path.join(ROOT, "world/source/dem-raw/landcover")
GPKG = os.path.join(LC, "forest_core.gpkg")
DEM = os.path.join(ROOT, "world/source/dem-raw/build/core_10m.tif")
if len(sys.argv) < 2:
    sys.exit("usage: forest_edges_stats.py <scratch dir for temporary rasters>")
TMP = sys.argv[1]
N, X0, Y0, CELL = 800, 338911, 5100980, 10
COL = (342911, 5098980)

def grid(name, src_args):
    out = os.path.join(TMP, name + ".bin")
    subprocess.run(["gdal_translate", "-q", "-of", "ENVI", "-ot", "Float32", *src_args, out], check=True)
    return np.fromfile(out, dtype=np.float32).reshape(N, N)

def mask(layer, where):
    tif = os.path.join(TMP, "m.tif")
    subprocess.run(["gdal_rasterize", "-q", "-burn", "1", "-init", "0", "-ot", "Byte",
                    "-te", str(X0), str(Y0 - N * CELL), str(X0 + N * CELL), str(Y0),
                    "-tr", str(CELL), str(CELL), "-l", layer, "-where", where, GPKG, tif], check=True)
    return grid("m", [tif]) > 0

dem = grid("dem", [DEM])
dem[dem < -1000] = np.nan

classes = {
    "1863 forest, French side (BD CARTO Etat-major EM9.1)": ("em1863", "THEME LIKE 'EM9.%'"),
    "2023 trees, French side (OCS GE CS2.1.1.x)": ("ocs2023", "code_cs LIKE 'CS2.1.1%'"),
    "2023 shrubs, French side (OCS GE CS2.1.2)": ("ocs2023", "code_cs = 'CS2.1.2'"),
    "2023 forest, Swiss side (swissTLM3D 2026-02 release, revised 2023: Wald + Wald offen)": ("tlm2026", "OBJEKTART IN ('Wald','Wald offen')"),
    "2023 shrub forest, Swiss side (swissTLM3D 2026-02 release, revised 2023: Gebueschwald)": ("tlm2026", "OBJEKTART = 'Gebueschwald'"),
}
stats, masks = {}, {}
for label, (layer, where) in classes.items():
    m = mask(layer, where)
    z = dem[m & ~np.isnan(dem)]
    masks[label] = m
    stats[label] = {
        "cells_10m": int(z.size),
        "area_ha": round(z.size * CELL * CELL / 10000, 1),
        "max_m": round(float(z.max()), 0),
        "p99_m": round(float(np.percentile(z, 99)), 0),
        "p95_m": round(float(np.percentile(z, 95)), 0),
        "median_m": round(float(np.median(z)), 0),
    }

# Where today's French trees and shrubs sit on the 1863 map (all 1863 classes, labels unconfirmed except EM9).
EM = os.path.join(LC, "fr_em")
em_shp = subprocess.run(["find", EM, "-path", "*NIVEAU4*", "-name", "C_1_1_OCS_ANCIEN.shp"],
                        capture_output=True, text=True, check=True).stdout.strip()
em_all = os.path.join(TMP, "em_all.gpkg")
subprocess.run(["ogr2ogr", "-f", "GPKG", "-overwrite", em_all, em_shp, "-nln", "em", "-t_srs", "EPSG:32632",
                "-clipdst", str(X0), str(Y0 - N * CELL), str(X0 + N * CELL), str(Y0), "-nlt", "MULTIPOLYGON"],
               check=True, capture_output=True)
def mask_from(src, layer, where):
    tif = os.path.join(TMP, "m2.tif")
    subprocess.run(["gdal_rasterize", "-q", "-burn", "1", "-init", "0", "-ot", "Byte",
                    "-te", str(X0), str(Y0 - N * CELL), str(X0 + N * CELL), str(Y0),
                    "-tr", str(CELL), str(CELL), "-l", layer, "-where", where, src, tif], check=True)
    return grid("m2", [tif]) > 0
k0 = list(classes)
trees_fr, shrubs_fr, forest_1863 = masks[k0[1]], masks[k0[2]], masks[k0[0]]
ha = lambda m: round(float(m.sum()) * CELL * CELL / 10000, 1)
on_1863 = {}
for th in ["EM1.1", "EM1.2", "EM4.1", "EM7.1", "EM8.1", "EM9.1", "EM10.3", "EM14.1", "EM15.1"]:
    m = mask_from(em_all, "em", f"THEME = '{th}'")
    on_1863[th] = {"class_ha_in_box": ha(m), "trees_2023_ha": ha(m & trees_fr), "shrubs_2023_ha": ha(m & shrubs_fr)}
above = {}
for z in (1800, 1900, 2000, 2100):
    hi = dem >= z
    above[f"{z}_m_and_up"] = {"forest_1863_ha": ha(forest_1863 & hi), "trees_2023_ha": ha(trees_fr & hi),
                              "trees_2023_outside_1863_forest_ha": ha(trees_fr & hi & ~forest_1863)}

out = {
    "what": "Elevation of cells inside each publisher outline, core box 8 x 8 km around Col de Balme",
    "grid": "core_10m.tif (10 m, UTM 32N, box 338911-346911 E, 5092980-5100980 N)",
    "note": "max is sensitive to small mapping errors; p99 and p95 are steadier. Different maps, scales and class rules: compare with care. 1863 covers the French side only.",
    "computed_by": "world/source/terrain/forest_edges_stats.py (our computation on the publishers' outlines)",
    "classes": stats,
    "today_on_1863_classes": on_1863,
    "french_trees_by_height": above,
}
with open(os.path.join(ROOT, "research/findings/2026-12-02-forest-edges-stats.json"), "w") as f:
    json.dump(out, f, indent=1, ensure_ascii=False)
print(json.dumps(stats, indent=1, ensure_ascii=False))

# Draft map: hillshade, today's trees and shrubs filled, 1863 forest edge as a line.
dz_y, dz_x = np.gradient(np.nan_to_num(dem, nan=np.nanmean(dem)), CELL)
slope = np.arctan(np.hypot(dz_x, dz_y))
aspect = np.arctan2(-dz_x, dz_y)
az, alt = np.radians(315), np.radians(45)
shade = np.sin(alt) * np.cos(slope) + np.cos(alt) * np.sin(slope) * np.cos(az - aspect)
ext = [X0, X0 + N * CELL, Y0 - N * CELL, Y0]
k = list(classes)
fig, ax = plt.subplots(figsize=(9, 9), dpi=150)
ax.imshow(shade, cmap="gray", extent=ext, vmin=-0.2, vmax=1.1)
ax.contour(np.flipud(dem), levels=range(1200, 3700, 200), colors="k", linewidths=0.3, alpha=0.4,
           extent=ext, origin="lower")
def fill(m, rgba):
    img = np.zeros((N, N, 4)); img[m] = rgba; ax.imshow(img, extent=ext)
fill(masks[k[1]] | masks[k[3]], (0.13, 0.45, 0.2, 0.55))   # trees today
fill(masks[k[2]] | masks[k[4]], (0.55, 0.75, 0.25, 0.55))  # shrubs today
ax.contour(np.flipud(masks[k[0]].astype(float)), levels=[0.5], colors="#d9480f", linewidths=1.4,
           extent=ext, origin="lower")
ax.plot(*COL, marker="^", color="white", markeredgecolor="k", markersize=10)
ax.annotate("Col de Balme", COL, xytext=(8, 8), textcoords="offset points", fontsize=9,
            color="white", weight="bold")
from matplotlib.patches import Patch
from matplotlib.lines import Line2D
ax.legend(handles=[
    Patch(color=(0.13, 0.45, 0.2, 0.7), label="Trees today (OCS GE 2023, swissTLM3D revised 2023): measured"),
    Patch(color=(0.55, 0.75, 0.25, 0.7), label="Shrubs and shrub forest today (OCS GE 2023, swissTLM3D revised 2023): measured"),
    Line2D([], [], color="#d9480f", lw=1.4, label="Forest edge 1863, French side only (IGN BD CARTO Etat-major): reconstructed"),
], loc="lower left", fontsize=7, framealpha=0.85)
ax.set_title("DRAFT. Forest and scrub, 1863 vs today, 8 x 8 km around Col de Balme\n"
             "Contours every 200 m. No outline exists for the Swiss side in 1863.", fontsize=9)
ax.set_xticks([]); ax.set_yticks([])
fig.tight_layout()
png = os.path.join(ROOT, "research/findings/2026-12-02-forest-edges-draft.png")
fig.savefig(png)
print(png)

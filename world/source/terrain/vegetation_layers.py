"""Forest and scrub layers for each real data year, French and Swiss side, for the engine to show by year.

Method A (Caitlin, 2026-12-02): we only use outlines and points the publishers made. We trace nothing.
Each year and side gets two masks (forest, scrub) on two grids, plus a coverage mask that says where the
source has data at all. Where a side has no data that year it is listed as missing and no mask is written.

Sources (IDs in research/sources-log.md):
  1863 FR  IGN BD CARTO Etat-major (S236), theme EM9.x = forest (S273). No confirmed scrub class.
  1995 FR  IGN BD Foret v1, D074, ANREF 1995 (S276, S277). Lande (40) is left out: IGN defines it only as "terrain en lande".
  2008 FR  IGN BD Foret v2, D074, photos 2008 (S250; year from IGN's D074 summary sheet and the lineage "PVA_2008").
  2020 FR  IGN OCS GE 2.0, D074, edition 2020 (S279). 2023 FR: edition 2023 (S183).
  1982, 1995, 2007, 2016 CH  BFS Arealstatistik NOLC04, 100 m points (S274, S275). Labels read from the publisher's api3.
  2023 CH  swisstopo swissTLM3D 2026-02, every polygon in the box revised 2023 (S182).

Grids (same as export_heights.py), UTM 32N, rows north to south, columns west to east:
  core_10m: 800 x 800 cells of 10 m, top-left corner 338911 E, 5100980 N
  near_1m:  2500 x 2500 cells of 1 m, top-left corner 341661 E, 5099980 N
Mask PNGs are 8-bit greyscale: 255 = mapped as present, 0 = not mapped as present (or no data, see coverage).
A cell counts as inside a polygon when its centre is inside (no "all touched"), so nothing grows.

Outputs: world/exports/vegetation/*.png and manifest.json; research/findings/2026-12-02-vegetation-years.png
Run: python3 world/source/terrain/vegetation_layers.py <scratch dir for temporary files>
Run order (data/methods.md): this script, then timberline_potential.py, then data/scripts/add_vegetation_layers.py.
This script rewrites manifest.json but keeps any block it does not make itself (such as timberline_potential);
rerun timberline_potential.py after it anyway, so that block matches the new grids.
Needs: GDAL command-line tools (ogr2ogr, gdal_rasterize, gdalwarp), numpy, Pillow, matplotlib, and the raw
land-cover downloads in world/source/dem-raw/landcover/ (sources above; gitignored).
"""
import glob, json, os, subprocess, sys
import numpy as np
from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../.."))
LC = os.path.join(ROOT, "world/source/dem-raw/landcover")
DEM = os.path.join(ROOT, "world/source/dem-raw/build/core_10m.tif")
OUT = os.path.join(ROOT, "world/exports/vegetation")
SHEET = os.path.join(ROOT, "research/findings/2026-12-02-vegetation-years.png")
CHANGES = os.path.join(ROOT, "world/exports/terrain_heights")
if len(sys.argv) < 2:
    sys.exit("usage: vegetation_layers.py <scratch dir for temporary files>")
TMP = os.path.abspath(sys.argv[1])
os.makedirs(TMP, exist_ok=True)
os.makedirs(OUT, exist_ok=True)
VEC = os.path.join(TMP, "veg_core.gpkg")  # every source, cut to the core box, in UTM 32N

BOX = (338911, 5092980, 346911, 5100980)            # core box: xmin, ymin, xmax, ymax
BOX_LV95 = (2559500, 1091000, 2568100, 1099700)     # same box in Swiss LV95, rounded outwards (for fast reading)
GRIDS = {"core_10m": (800, 10, 338911, 5100980), "near_1m": (2500, 1, 341661, 5099980)}


def run(*cmd):
    subprocess.run([str(c) for c in cmd], check=True, capture_output=True)


def find(pattern):
    hits = sorted(glob.glob(os.path.join(LC, pattern), recursive=True))
    return hits[0] if hits else None


def extract(archive, folder):
    """Unpack a downloaded .7z into its own folder once (tar reads 7z on macOS)."""
    dst = os.path.join(LC, folder)
    if not os.path.isdir(dst) or not os.listdir(dst):
        os.makedirs(dst, exist_ok=True)
        run("tar", "-xf", os.path.join(LC, archive), "-C", dst)


# 1. Cut every source to the core box in UTM 32N (one layer each) ------------------------------------
extract("fr_bdforet/bdforet_v1_d074.7z", "fr_bdforet/v1")
extract("fr_bdforet/bdforet_v2_d074.7z", "fr_bdforet/v2")
extract("fr_ocs2020/ocsge_2020_d074.7z", "fr_ocs2020/x")
SRC = {
    "em": find("fr_em/**/GEOREF_NIVEAU4/C_ENTITES_SURFACIQUES_OCS/C_1_1_OCS_ANCIEN.shp"),
    "bdf1": find("fr_bdforet/v1/**/FORMATION_VEGETALE_74.shp"),
    "bdf2": find("fr_bdforet/v2/**/FORMATION_VEGETALE.shp"),
    "ocs2020": find("fr_ocs2020/x/**/*D74-2020/OCCUPATION_SOL.gpkg"),
    "ocs2023": find("fr/**/*D74-2023/OCCUPATION_SOL.gpkg"),
    "tlm": os.path.join(LC, "ch/swissTLM3D_TLM_BODENBEDECKUNG_WEST.shp"),
    "areal": os.path.join(LC, "ch_area/arealstatistik-zeitreihe_2056.gpkg"),
}
for k, p in SRC.items():
    if not p or not os.path.exists(p):
        sys.exit(f"missing source for {k}: {p}")

if os.path.exists(VEC):
    os.remove(VEC)
clip = ["-t_srs", "EPSG:32632", "-clipdst", *BOX, "-nlt", "MULTIPOLYGON", "-dim", "XY"]
first = True
for name, key, extra in (("em", "em", []), ("bdf1", "bdf1", ["-oo", "ENCODING=CP1252"]), ("bdf2", "bdf2", []),
                         ("ocs2020", "ocs2020", []), ("ocs2023", "ocs2023", []),
                         ("tlm", "tlm", ["-spat", *BOX_LV95])):
    run("ogr2ogr", "-f", "GPKG", *([] if first else ["-update"]), VEC, SRC[key], "-nln", name, *clip, *extra)
    first = False

# Arealstatistik: read the points in the box, then draw each point as the 100 m square centred on it
# (the ground nearer to that point than to any other point of the grid). Squares are drawn in LV95 and then
# moved to UTM 32N, so they sit about 1 degree off the UTM grid. Fields LCyy_27 are the NOLC04 basic classes;
# FJyy is the aerial photo year of each point.
pts = os.path.join(TMP, "areal_pts.gpkg")
run("ogr2ogr", "-f", "GPKG", "-overwrite", pts, SRC["areal"], "arealstatistik_all", "-nln", "pts", "-spat", *BOX_LV95)
run("ogr2ogr", "-f", "GPKG", "-update", VEC, pts, "-nln", "areal", *clip, "-s_srs", "EPSG:2056", "-dialect", "SQLite", "-sql",
    "SELECT BuildMbr(ST_X(geom)-50, ST_Y(geom)-50, ST_X(geom)+50, ST_Y(geom)+50, 2056) AS geom, RELI, "
    "FJ85, FJ97, FJ09, FJ18, LC85_27, LC97_27, LC09_27, LC18_27 FROM pts")


# 2. Rasterize helpers -----------------------------------------------------------------------------------
def burn(grid, layer, where=None):
    """Boolean mask of the cells whose centre falls inside the selected polygons."""
    n, cell, x0, y0 = GRIDS[grid]
    out = os.path.join(TMP, "burn.bin")
    w = ["-where", where] if where else []
    run("gdal_rasterize", "-of", "ENVI", "-burn", "1", "-init", "0", "-ot", "Byte",
        "-te", x0, y0 - n * cell, x0 + n * cell, y0, "-tr", cell, cell, "-l", layer, *w, VEC, out)
    return np.fromfile(out, dtype=np.uint8).reshape(n, n) > 0


def save_png(mask, name):
    Image.fromarray(np.where(mask, 255, 0).astype(np.uint8), mode="L").save(os.path.join(OUT, name), optimize=True)
    return name


def read_dem():
    out = os.path.join(TMP, "dem.bin")
    run("gdal_translate", "-of", "ENVI", "-ot", "Float32", DEM, out)
    a = np.fromfile(out, dtype=np.float32).reshape(800, 800)
    a[a < -1000] = np.nan
    return a


# Sides. OCS GE covers all of France, so a cell with any OCS GE 2023 polygon is French; every other cell
# in the box is Swiss (the box holds no Italian ground). Same rule as ground_types.py.
SIDE = {g: {"fr": burn(g, "ocs2023")} for g in GRIDS}
for g in GRIDS:
    SIDE[g]["ch"] = ~SIDE[g]["fr"]
for g in GRIDS:
    save_png(SIDE[g]["fr"], f"side_fr_{g}.png")
    save_png(SIDE[g]["ch"], f"side_ch_{g}.png")

# 3. What each year and side uses ------------------------------------------------------------------------
AS_FOREST = (41, 42, 43, 44, 46, 47)
AS_SCRUB = (31, 32, 45)
AS_LABELS = {31: "Shrubs (Gebuesch)", 32: "Brush meadows (Verbuschte Flaechen)", 41: "Closed forest", 42: "Forest edges",
             43: "Forest strips", 44: "Open forest", 45: "Brush forest (Gebueschwaldbestaende)", 46: "Linear woods",
             47: "Clusters of trees"}
AS_NOTE = ("NOLC04 labels read on 2026-12-02 from the publisher's api3 feature service (layer "
           "ch.bfs.arealstatistik-bodenbedeckung, one point per code, survey 2013/18). BFS puts 41 to 47 in its "
           "tree vegetation group (LC_6 = 40, 'Baumvegetation') and 31, 32 in its shrub group (LC_6 = 30, 'Gebuesch und "
           "verbuschte Flaechen'; group names from the legend as read by the researcher, S274). We put 45 Brush forest in "
           "scrub, to match how swissTLM3D Gebueschwald is handled in 2023; the forest ecologist should confirm.")


def areal(yy, year, survey):
    f = f"LC{yy}_27"
    return {
        "year": year, "side": "ch", "source": "BFS Arealstatistik NOLC04, survey " + survey, "sources": ["S274", "S275"],
        "layer": "areal", "coverage": "areal",
        "photo_year_check": f"FJ{yy}",
        "forest": {"where": f"{f} IN {AS_FOREST}", "status": "measured",
                   "classes": {str(c): AS_LABELS[c] for c in AS_FOREST}},
        "scrub": {"where": f"{f} IN {AS_SCRUB}", "status": "measured",
                  "classes": {str(c): AS_LABELS[c] for c in AS_SCRUB}},
        "excluded": {f"{f} = 21": "21 Grass and herb vegetation (not woody)"},
        "class_note": AS_NOTE,
        "min_mapping_unit": "Point sample on a 100 m grid: one class per point, read on aerial photos (S275). Each point is "
                            "drawn as the 100 m square centred on it, so every edge is a 100 m step. Not an outline.",
        "caveats": ["Points, not polygons: a patch smaller than 100 m can be missed or can fill a whole square.",
                    "Each square is centred on its point. BFS's own hectare maps may put the point at a square corner "
                    "instead (not checked); the difference is a 50 m shift.",
                    "Survey " + survey + "; the aerial photo year for every point in the box is " + str(year) + " (field FJ" + yy + ")."],
    }


ENTRIES = [
    {"year": 1863, "side": "fr", "source": "IGN BD CARTO Etat-major, D074 (1:40 000 minutes, IGN digitisation)",
     "sources": ["S236", "S273"], "layer": "em", "coverage": "em",
     "forest": {"where": "THEME LIKE 'EM9.%'", "status": "reconstructed",
                "classes": {"EM9.1": "forest (EM9 family confirmed as forest by S273, figure 4 caption)"}},
     "scrub": {"status": "missing", "reason": "No scrub or heath class confirmed in BD CARTO Etat-major. The labels of the "
               "other EM codes in the box (EM1.1, EM1.2, EM4.1, EM7.1, EM8.1, EM10.3, EM14.1, EM15.1) are not confirmed: "
               "IGN's content spec could not be read."},
     "excluded": {"THEME NOT LIKE 'EM9.%'": "all other EM codes, labels unconfirmed"},
     "min_mapping_unit": "Not read (IGN's content spec could not be opened). Horizontal error RMS 41 to 95 m, mean 60 m, for "
                         "georeferencing level 4 nationally (S273); often worse in mountains.",
     "caveats": ["1863 is the sheet year (MILLESIME in Z_2_FEUILLE, sheets 4EM160TNO and 4EM160TSO); IGN's definition of "
                 "that field has not been read.",
                 "Status reconstructed: IGN's digitisation of a hand-drawn 1860s survey map.",
                 "Coverage is where BD CARTO Etat-major has any polygon on the French side."]},
    areal("85", 1982, "1979/85"),
    {"year": 1995, "side": "fr", "source": "IGN BD Foret v1, D074, cycle 3, reference year (ANREF) 1995",
     "sources": ["S276", "S277"], "layer": "bdf1", "coverage": None,
     "forest": {"where": "TYPN IN ('1','2','3','4','5','6','30')", "status": "measured",
                "classes": {"BF, CQI, DR, MR, QF, SR (TYPN 2, 4, 5, 6)": "high forest, coppice and mixes, wooded cover over 40% for DR and BF",
                            "WR (TYPN 30)": "accrue de coniferes: conifers colonising heath, fallow or uncultivated land, incomplete cover",
                            "XF, XR (TYPN 30)": "autre boisement marginal: other marginal woodland, generally along rivers"},
                "class_note": "Codes and definitions from IGN's nomenclature table shipped with the file "
                              "(BDForet_1-0_Nomenclature.dbf, DEP 74). TYPN 30 is IGN's 'foret ouverte' (open forest)."},
     "scrub": {"status": "missing", "reason": "Class 40 'lande' is defined by IGN only as 'terrain en lande' and sits in the "
               "same group (TYPN 40) as 60 'paturage montagnard ou subalpin'. Whether 40 means woody heath or also "
               "includes grass is not confirmed, so it is left out (area reported under excluded_area_ha)."},
     "excluded": {"TFIFN = '40'": "40 lande (meaning unconfirmed)", "TFIFN = '60'": "60 paturage montagnard ou subalpin (pasture)"},
     "min_mapping_unit": "2.25 ha (S277); photos 1:17 000 to 1:25 000",
     "caveats": ["Areas not mapped as a formation are 'autre' (other cover), so the whole French side counts as covered.",
                 "Different product, rules and minimum area from BD Foret v2 and OCS GE."]},
    areal("97", 1995, "1992/97"),
    areal("09", 2007, "2004/09"),
    {"year": 2008, "side": "fr", "source": "IGN BD Foret v2, D074, edition 2014-04-01, photos 2008",
     "sources": ["S250", "S277", "S278"], "layer": "bdf2", "coverage": None,
     "forest": {"where": "CODE_TFV LIKE 'FF%' OR CODE_TFV LIKE 'FO%'", "status": "measured",
                "classes": {"FF*": "foret fermee (closed forest), all types", "FO1, FO2, FO3": "foret ouverte (open forest)"}},
     "scrub": {"where": "CODE_TFV = 'LA4'", "status": "measured",
               "classes": {"LA4": "Lande; IGN's D074 summary sheet names it 'Lande ligneuse' (woody heath)"}},
     "excluded": {"CODE_TFV = 'LA6'": "LA6 Formation herbacee (grass)"},
     "min_mapping_unit": "0.5 ha, minimum width 20 m, minimum tree height 5 m (S278)",
     "caveats": ["Photo year 2008: IGN's summary sheet for D074 shipped in the file (BDF_2_Synthese_74.pdf, 'Annee de "
                 "reference (photographies aeriennes BD ORTHO): 2008') and the metadata lineage 'PVA_2008'. The decision "
                 "log said 'about 2010'; the file says 2008.",
                 "Areas not mapped as a formation are other cover, so the whole French side counts as covered."]},
    areal("18", 2016, "2013/18"),
    {"year": 2020, "side": "fr", "source": "IGN OCS GE 2.0, D074, edition 2020-01-01, image Ortho Express 2020",
     "sources": ["S279"], "layer": "ocs2020", "coverage": None,
     "forest": {"where": "code_cs LIKE 'CS2.1.1%'", "status": "measured",
                "classes": {"CS2.1.1.1": "Peuplements de feuillus", "CS2.1.1.2": "Peuplements de coniferes",
                            "CS2.1.1.3": "Peuplements mixtes"}},
     "scrub": {"where": "code_cs = 'CS2.1.2'", "status": "measured",
               "classes": {"CS2.1.2": "Formations arbustives et sous-arbrisseaux (may include dwarf shrub heath; not checked)"}},
     "excluded": {"code_cs = 'CS2.1.3'": "CS2.1.3 Autres formations ligneuses (none in the box)"},
     "min_mapping_unit": "Not read from the OCS GE specification",
     "caveats": ["IGN built the woody objects from BD Foret (2008 photos) before photo-interpreting the 2020 image "
                 "(metadata lineage), so 2008 and 2020 are not independent."]},
    {"year": 2023, "side": "fr", "source": "IGN OCS GE 2.0, D074, edition 2023-01-01, image Ortho Express 2023",
     "sources": ["S183"], "layer": "ocs2023", "coverage": None,
     "forest": {"where": "code_cs LIKE 'CS2.1.1%'", "status": "measured",
                "classes": {"CS2.1.1.1": "Peuplements de feuillus", "CS2.1.1.2": "Peuplements de coniferes",
                            "CS2.1.1.3": "Peuplements mixtes"}},
     "scrub": {"where": "code_cs = 'CS2.1.2'", "status": "measured",
               "classes": {"CS2.1.2": "Formations arbustives et sous-arbrisseaux (may include dwarf shrub heath; not checked)"}},
     "excluded": {"code_cs = 'CS2.1.3'": "CS2.1.3 Autres formations ligneuses (none in the box)"},
     "min_mapping_unit": "Not read from the OCS GE specification",
     "caveats": ["IGN built the woody objects from BD Foret (edition 2014, 2008 photos) before photo-interpreting the 2023 "
                 "image (metadata lineage).",
                 "Tree areas in the box are the same as 2020 to 0.1 ha. That reads as an edition updated from 2020, not "
                 "proof that nothing grew."]},
    {"year": 2023, "side": "ch", "source": "swisstopo swissTLM3D 2026-02, TLM_BODENBEDECKUNG; every polygon in the box revised 2023",
     "sources": ["S182"], "layer": "tlm", "coverage": None,
     "forest": {"where": "OBJEKTART IN ('Wald', 'Wald offen')", "status": "measured",
                "classes": {"Wald": "forest", "Wald offen": "open forest"}},
     "scrub": {"where": "OBJEKTART = 'Gebueschwald'", "status": "measured",
               "classes": {"Gebueschwald": "shrub forest ('Bush forest' in swisstopo's English legend, S266)"}},
     "excluded": {"OBJEKTART = 'Gehoelzflaeche'": "Gehoelzflaeche, woody area: trees or shrubs not stated, left out"},
     "min_mapping_unit": "Not read from the swissTLM3D specification",
     "caveats": ["Revision year 2023 for every polygon; source data (HERKUNFT_J) 2010 to 2023.",
                 "Areas with no land-cover polygon (most meadows) count as covered and not woody."]},
]
MISSING = [  # a side with no data that year: listed, never filled
    (1863, "ch", "No forest outline for the Swiss side in the 1860s. Dufour and Siegfried maps are symbols only (method A: no tracing)."),
    (1982, "fr", "No French forest map for this year in hand."),
    (2007, "fr", "No French map for this year; the nearest is BD Foret v2 (2008 photos)."),
    (2008, "ch", "No Swiss map for this year; the nearest is Arealstatistik 2004/09 (2007 photos)."),
    (2016, "fr", "No French map for this year in hand."),
    (2020, "ch", "Arealstatistik 2020/25 is not yet published for this box (fields AS25 are empty)."),
]

# 4. Masks, coverage and stats -------------------------------------------------------------------------
dem = read_dem()
changes = {"core_10m": np.fromfile(os.path.join(CHANGES, "changes_core_10m.u8"), np.uint8).reshape(800, 800),
           "near_1m": np.fromfile(os.path.join(CHANGES, "changes_near_1m.u8"), np.uint8).reshape(2500, 2500)}
ha = lambda m, g: round(float(m.sum()) * GRIDS[g][1] ** 2 / 10000, 1)


def elev(m):
    z = dem[m & ~np.isnan(dem)]
    if z.size == 0:
        return None
    return {"median_m": round(float(np.median(z))), "p95_m": round(float(np.percentile(z, 95))),
            "p99_m": round(float(np.percentile(z, 99))), "max_m": round(float(z.max()))}


masks = {}  # for the contact sheet, core grid only
records = []
for e in ENTRIES:
    y, s, lyr = e["year"], e["side"], e["layer"]
    rec = {k: e[k] for k in ("side", "source", "sources", "min_mapping_unit", "caveats")}
    rec["files"], rec["stats"] = {}, {}
    for g in GRIDS:
        side = SIDE[g][s]
        # coverage: where the source has any polygon or point square (1863, Arealstatistik), else the whole side
        cov = side & burn(g, e["coverage"]) if e["coverage"] else side
        rec["files"][f"coverage_{g}"] = save_png(cov, f"{y}_{s}_coverage_{g}.png")
        for kind in ("forest", "scrub"):
            k = e[kind]
            if k["status"] == "missing":
                rec["files"][f"{kind}_{g}"] = None
                continue
            m = burn(g, lyr, k["where"]) & cov
            rec["files"][f"{kind}_{g}"] = save_png(m, f"{y}_{s}_{kind}_{g}.png")
            st = rec["stats"].setdefault(kind, {})
            st[f"area_ha_{g.split('_')[0]}_box"] = ha(m, g)
            if g == "core_10m":
                st.update(elev(m) or {})
                masks[(y, s, kind)] = m
                # share of this layer that sits on ground the base photo has painted neutral (changes value 3 or 4)
                st["share_on_painted_neutral_ground_core"] = round(float((np.isin(changes[g], (3, 4)) & m).sum()) / max(1, m.sum()), 2)
        if g == "core_10m":
            masks[(y, s, "coverage")] = cov
            rec["stats"]["coverage_ha_core_box"] = ha(cov, g)
    for kind in ("forest", "scrub"):
        k = e[kind]
        rec[kind] = {"status": k["status"]}
        if k["status"] == "missing":
            rec[kind]["reason"] = k["reason"]
        else:
            rec[kind]["class_mapping"] = k["classes"]
            rec[kind]["filter"] = k["where"]
            if "class_note" in k:
                rec[kind]["class_note"] = k["class_note"]
    if "class_note" in e:
        rec["class_note"] = e["class_note"]
    rec["excluded_area_ha_core_box"] = {lab: ha(burn("core_10m", lyr, w) & masks[(y, s, "coverage")], "core_10m")
                                        for w, lab in e["excluded"].items()}
    if lyr == "areal":  # check the photo year of every point in the box, and count points (BFS: 1 point = 1 ha)
        fj = e["photo_year_check"]
        q = subprocess.run(["ogrinfo", "-q", "-ro", VEC, "-sql", f"SELECT DISTINCT {fj} FROM areal"],
                           capture_output=True, text=True, check=True).stdout
        years = sorted({int(t.split("=")[1]) for t in q.splitlines() if f"{fj} (" in t and "=" in t})
        assert years == [y], f"photo years {years} for {y}"
        rec["photo_years_in_box"] = years
    records.append(rec)

manifest = {
    "what": "Forest and scrub masks for each real data year and side, Col de Balme. Method A: publishers' outlines and points only, nothing traced by us.",
    "made_by": "world/source/terrain/vegetation_layers.py",
    "grids": {g: {"cells": n, "cell_m": c, "top_left_utm32n": [x0, y0], "x_min_m_from_pass": x0 - 342911,
                  "y_max_m_from_pass": y0 - 5098980} for g, (n, c, x0, y0) in GRIDS.items()},
    "png": "8-bit greyscale, rows north to south, columns west to east, same grids as world/exports/terrain_heights. "
           "Masks: 255 mapped as present, 0 not. Coverage: 255 where that source has data. A 0 in a mask outside "
           "coverage means unknown, not bare.",
    "sides": {"fr": "side_fr_<grid>.png (cells with any OCS GE 2023 polygon)", "ch": "side_ch_<grid>.png (all other cells in the box)"},
    "how_to_show": [
        "Use a year's mask only inside its coverage mask. Outside coverage that side is missing that year: never borrow "
        "another year's shape to fill it. How 'missing' looks on screen is Caitlin's call.",
        "Between real years, the engine grows or shrinks each plant that differs at a steady rate across the gap, labelled "
        "a placeholder transition (Caitlin, 2026-12-03). No new edge is drawn: every plant sits on one of the two maps. "
        "After a side's last map, the map is held and labelled a placeholder (Caitlin, 2026-12-02).",
        "Arealstatistik squares are 100 m blocks. Softer edges are a look choice for the engine, not data: blur the mask, "
        "then multiply by the original mask, so the edge softens inward only and nothing appears where the data says none. "
        "Label it as a look choice.",
        "Each layer has its own status (measured, reconstructed or missing). The scene shows it to the viewer.",
        "The base photo was painted neutral only inside OpenStreetMap forest and scrub outlines (changes_*.u8 values 3 and 4). "
        "share_on_painted_neutral_ground_core says how much of each layer falls there. Where it is low (most scrub layers), "
        "today's shrubs may still show in the photo in years that map none.",
    ],
    "scene_scale_flags": [],  # filled below from the stats
    "stats_warning": "Cross-product comparison. Each year uses a different product, class list, minimum area and method "
                     "(polygons vs 100 m points). Differences between years can be method, not trees. Areas and heights are our "
                     "computation on the publishers' data (Caitlin's OK, 2026-12-02), on the core_10m DEM. None of them is a treeline.",
    "years": [],
}
# Changes too small to see at the scene's scale, worked out from the stats above
R = {(e["year"], e["side"]): r["stats"] for e, r in zip(ENTRIES, records)}
f20, f23 = R[(2020, "fr")], R[(2023, "fr")]
manifest["scene_scale_flags"] = [
    f"French side 2020 to 2023 (same product): forest {f20['forest']['area_ha_core_box']} to {f23['forest']['area_ha_core_box']} ha, "
    f"scrub {f20['scrub']['area_ha_core_box']} to {f23['scrub']['area_ha_core_box']} ha in the core box. Nothing to see.",
    f"French side 1863 vs 2023: forest 95th percentile height {R[(1863, 'fr')]['forest']['p95_m']} vs {f23['forest']['p95_m']} m, "
    "small next to the 1863 map's horizontal error (RMS 41 to 95 m, S273); on a steep slope that error alone can move an "
    "edge by tens of metres in height (our reasoning, not a sourced figure). Too small to show as a rise.",
    "Swiss side, Arealstatistik (same product and points each survey): forest in the core box "
    + ", ".join(f"{y} {R[(y, 'ch')]['forest']['area_ha_core_box']} ha" for y in (1982, 1995, 2007, 2016))
    + "; forest in the near box (2.5 km around the pass) "
    + ", ".join(f"{y} {R[(y, 'ch')]['forest']['area_ha_near_box']} ha" for y in (1982, 1995, 2007, 2016))
    + "; scrub in the near box "
    + ", ".join(f"{y} {R[(y, 'ch')]['scrub']['area_ha_near_box']} ha" for y in (1982, 1995, 2007, 2016))
    + ". Forest change is out of sight from the col; scrub is the change on the bird's ground.",
]
for y in sorted({e["year"] for e in ENTRIES} | {m[0] for m in MISSING}):
    sides = {}
    for e, r in zip(ENTRIES, records):
        if e["year"] == y:
            sides[e["side"]] = r
    for my, ms, why in MISSING:
        if my == y:
            sides[ms] = {"status": "missing", "reason": why, "files": None}
    manifest["years"].append({"year": y, "sides": dict(sorted(sides.items()))})
# Keep blocks other scripts added to the old manifest (timberline_potential.py adds "timberline_potential"),
# so a rerun of this script does not quietly drop them.
old_path = os.path.join(OUT, "manifest.json")
if os.path.exists(old_path):
    for key, block in json.load(open(old_path)).items():
        manifest.setdefault(key, block)
json.dump(manifest, open(old_path, "w"), indent=1, ensure_ascii=False)

# 5. Contact sheet ------------------------------------------------------------------------------------------
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch

dz_y, dz_x = np.gradient(np.nan_to_num(dem, nan=np.nanmean(dem)), 10)
slope = np.arctan(np.hypot(dz_x, dz_y))
aspect = np.arctan2(-dz_x, dz_y)
shade = np.sin(np.radians(45)) * np.cos(slope) + np.cos(np.radians(45)) * np.sin(slope) * np.cos(np.radians(315) - aspect)
years = [y["year"] for y in manifest["years"]]
fig, axs = plt.subplots(2, 4, figsize=(16, 10.6), dpi=110)
ext = [0, 800, 800, 0]
for ax, yr in zip(axs.flat, manifest["years"]):
    y = yr["year"]
    ax.imshow(shade, cmap="gray", vmin=-0.2, vmax=1.1, extent=ext)
    img = np.zeros((800, 800, 4))
    nodata = np.ones((800, 800), bool)
    lines = [str(y)]
    for s in ("fr", "ch"):
        r = yr["sides"].get(s)
        if (y, s, "coverage") in masks:
            nodata &= ~masks[(y, s, "coverage")]
        if (y, s, "scrub") in masks:
            img[masks[(y, s, "scrub")]] = (0.62, 0.82, 0.30, 0.85)
        if (y, s, "forest") in masks:
            img[masks[(y, s, "forest")]] = (0.05, 0.33, 0.12, 0.9)
        if r.get("files") is None:
            lines.append(f"{s.upper()}: missing")
        else:
            lines.append(f"{s.upper()}: {', '.join(r['sources'])}; forest {r['forest']['status']}, scrub {r['scrub']['status']}")
    grey = np.zeros((800, 800, 4)); grey[nodata] = (0.55, 0.55, 0.55, 0.75)
    ax.imshow(grey, extent=ext)
    ax.contourf(np.arange(800), np.arange(800), nodata.astype(float), levels=[0.5, 1.5], hatches=["////"], colors="none")
    ax.imshow(img, extent=ext)
    ax.plot(400, 200, marker="^", color="white", markeredgecolor="k", markersize=7)
    ax.set_title("\n".join(lines), fontsize=8, loc="left")
    ax.set_xticks([]); ax.set_yticks([])
fig.legend(handles=[Patch(color=(0.05, 0.33, 0.12), label="forest"), Patch(color=(0.62, 0.82, 0.30), label="scrub"),
                    Patch(facecolor=(0.55, 0.55, 0.55), hatch="////", label="no data for that side and year (missing)")],
           loc="lower center", ncol=3, fontsize=9)
fig.suptitle("Forest and scrub by data year, 8 x 8 km core box around Col de Balme (triangle). Publishers' maps only, nothing traced.\n"
             "Different products each year: differences can be method, not trees. 1995 FR and 1863 FR: scrub missing (no confirmed class).",
             fontsize=10)
fig.subplots_adjust(left=0.01, right=0.99, bottom=0.06, top=0.86, wspace=0.04, hspace=0.22)
fig.savefig(SHEET)
for yr in manifest["years"]:
    for s, r in yr["sides"].items():
        st = r.get("stats") or {}
        print(yr["year"], s, {k: (v.get("area_ha_core_box"), v.get("p95_m")) for k, v in st.items() if isinstance(v, dict)})
print("wrote", OUT, "and", SHEET)

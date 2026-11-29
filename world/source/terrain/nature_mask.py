# Option 1 (Caitlin, 2026-11-29): glaciers and forest change by year, so they are painted neutral in the base
# photo near home and come back as layers. This builds the mask from mapped outlines (OpenStreetMap, ODbL):
#   glaciers: natural=glacier, buffered 40 m so ice the outline misses is still covered (judgement)
#   forest:   natural=wood and landuse=forest, buffered 10 m to take in the tree edge and shadows (judgement)
#   scrub:    natural=scrub and natural=heath, buffered 5 m (judgement). Scrub spread after grazing stopped, so it is a
#             layer that can grow by era (Caitlin, 2026-11-29)
# OSM outlines have no survey date. Output: dem-raw/work/nature_mask.geojson (UTM 32N)
# Inputs: dem-raw/work/glaciers_massif.json, forest_osm.json, scrub_osm.json (Overpass downloads, see README)
# Run: python3 world/source/terrain/nature_mask.py
import json, os, subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
WORK = os.path.join(HERE, "..", "dem-raw", "work")
BUF = {"glacier": 40, "forest": 10, "scrub": 5}

lines = []
for fname, kind in (("glaciers_massif.json", "glacier"), ("forest_osm.json", "forest"), ("scrub_osm.json", "scrub")):
    for e in json.load(open(os.path.join(WORK, fname)))["elements"]:
        if e["type"] == "way":
            rings = [e.get("geometry", [])]
        else:
            rings = [m["geometry"] for m in e.get("members", []) if m.get("role") in ("outer", "") and "geometry" in m]
        for r in rings:
            if len(r) > 1:
                lines.append({"type": "Feature", "properties": {"eid": f"{kind}{e['type']}{e['id']}", "kind": kind, "buf": BUF[kind]},
                              "geometry": {"type": "LineString", "coordinates": [[p["lon"], p["lat"]] for p in r]}})
src = os.path.join(WORK, "nature_lines.geojson")
json.dump({"type": "FeatureCollection", "features": lines}, open(src, "w"))
utm = os.path.join(WORK, "nature_utm.geojson"); out = os.path.join(WORK, "nature_mask.geojson")
for p in (utm, out):
    if os.path.exists(p):
        os.remove(p)
subprocess.run(["ogr2ogr", "-f", "GeoJSON", "-t_srs", "EPSG:32632", "-nln", "nature_utm", utm, src, "-dialect", "SQLite", "-sql",
                "SELECT eid, kind, buf, ST_BuildArea(ST_Union(geometry)) AS geometry FROM nature_lines GROUP BY eid"], check=True)
subprocess.run(["ogr2ogr", "-f", "GeoJSON", out, utm, "-dialect", "SQLite", "-sql",
                "SELECT kind, ST_Buffer(geometry, buf) AS geometry FROM nature_utm WHERE geometry IS NOT NULL"], check=True)
# Home glaciers: every mapped glacier that reaches into the core box is painted neutral in full, on the far level too,
# so old or future ice never meets today's ice along the straight edge of a box (Caitlin, 2026-11-29).
home = os.path.join(WORK, "home_glaciers.geojson")
if os.path.exists(home):
    os.remove(home)
subprocess.run(["ogr2ogr", "-f", "GeoJSON", home, out, "-dialect", "SQLite", "-sql",
                "SELECT kind, geometry FROM nature_utm WHERE kind = 'glacier' AND "
                "ST_Intersects(geometry, BuildMbr(338911, 5092980, 346911, 5100980))"], check=True)
print("wrote", out, "and", home)

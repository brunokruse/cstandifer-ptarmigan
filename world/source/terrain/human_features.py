# Turns today's mapped human features (OpenStreetMap) around Balme into:
#  1. world/source/terrain/layers/human_features_today.geojson  (lines and outlines, local meters from the pass)
#  2. a buffered mask used to clean those features out of the base ground and photos (option A, 2026-11-29)
# These are TODAY's features only. Dating them (when each appeared) is separate work; see
# research/findings/2026-11-29-balme-trails-aerial.md and research/findings/2026-11-29-balme-timeline.md.
# Run: python3 world/source/terrain/human_features.py   (needs GDAL/OGR on the PATH)
import json, os, subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
WORK = os.path.join(HERE, "..", "dem-raw", "work")
OX, OY = 342911, 5098980

# How far each kind of feature disturbs the ground on either side of its centre line, in meters.
# A judgement for the mask, not a measurement: tracks include their cut and fill banks.
BUFFER = {"track": 12, "service": 12, "unclassified": 10, "residential": 6, "tertiary": 7, "secondary": 8,
          "living_street": 5, "pedestrian": 4, "path": 1.5, "footway": 1.5, "steps": 2, "platform": 4,
          "building": 3, "station": 12}

d = json.load(open(os.path.join(WORK, "human_osm.json")))
feats = []
for e in d["elements"]:
    t = e.get("tags", {})
    if e["type"] == "node":
        if t.get("aerialway") == "station":
            feats.append(dict(kind="lift_station", buf=BUFFER["station"], geom={"type": "Point", "coordinates": [e["lon"], e["lat"]]}, tags=t))
        continue
    pts = [[p["lon"], p["lat"]] for p in e.get("geometry", [])]
    if len(pts) < 2:
        continue
    if "building" in t:
        kind, buf = "building", BUFFER["building"]
        geom = {"type": "Polygon", "coordinates": [pts]} if pts[0] == pts[-1] else {"type": "LineString", "coordinates": pts}
    elif "highway" in t and t["highway"] in BUFFER:
        kind, buf = "way_" + t["highway"], BUFFER[t["highway"]]
        geom = {"type": "LineString", "coordinates": pts}
    elif t.get("aerialway") == "station":
        kind, buf = "lift_station", BUFFER["station"]     # station buildings and their levelled pads
        geom = {"type": "Polygon", "coordinates": [pts]} if pts[0] == pts[-1] else {"type": "LineString", "coordinates": pts}
    elif "aerialway" in t:
        kind, buf = "lift_" + t["aerialway"], 0          # cable lines: pylons only, ground mostly untouched
        geom = {"type": "LineString", "coordinates": pts}
    elif "piste:type" in t:
        kind, buf = "piste", 0                            # pistes recorded as a layer, not removed from the ground
        geom = {"type": "Polygon", "coordinates": [pts]} if pts[0] == pts[-1] else {"type": "LineString", "coordinates": pts}
    else:
        continue
    feats.append(dict(kind=kind, buf=buf, geom=geom, tags=t))

fc = {"type": "FeatureCollection", "features": [
    {"type": "Feature", "properties": {"kind": f["kind"], "buffer_m": f["buf"], "name": f["tags"].get("name", ""),
                                       "osm": json.dumps({k: v for k, v in f["tags"].items() if k in ("highway", "building", "aerialway", "piste:type", "piste:difficulty", "tracktype", "sac_scale", "surface")})},
     "geometry": f["geom"]} for f in feats]}
raw = os.path.join(WORK, "human_wgs84.geojson")
json.dump(fc, open(raw, "w"))
utm = os.path.join(WORK, "human_utm.geojson")
for p in (utm, os.path.join(WORK, "human_mask.geojson")):
    if os.path.exists(p):
        os.remove(p)
subprocess.run(["ogr2ogr", "-f", "GeoJSON", "-t_srs", "EPSG:32632", "-nln", "human_utm", utm, raw], check=True)
subprocess.run(["ogr2ogr", "-f", "GeoJSON", os.path.join(WORK, "human_mask.geojson"), utm, "-dialect", "SQLite", "-sql",
                "SELECT kind, ST_Buffer(geometry, buffer_m) AS geometry FROM human_utm WHERE buffer_m > 0"], check=True)
# Hand-drawn extras: levelled pads and terraces the map doesn't show (layers/extra_mask_points.geojson).
extra = os.path.join(WORK, "extra_mask.geojson")
if os.path.exists(extra):
    os.remove(extra)
subprocess.run(["ogr2ogr", "-f", "GeoJSON", extra, os.path.join(HERE, "layers", "extra_mask_points.geojson"),
                "-dialect", "SQLite", "-sql", "SELECT kind, ST_Buffer(geometry, r) AS geometry FROM extra_mask"], check=True)

# Layer file in local meters (x east, y north from the pass), for the engine.
u = json.load(open(utm))
def shift(c):
    if isinstance(c[0], (int, float)):
        return [round(c[0] - OX, 2), round(c[1] - OY, 2)]
    return [shift(x) for x in c]
for f in u["features"]:
    f["geometry"]["coordinates"] = shift(f["geometry"]["coordinates"])
u["note"] = ("Human features around Col de Balme as mapped TODAY in OpenStreetMap (fetched 2026-11-29). "
             "Coordinates: meters from the pass, x east, y north (UTM 32N grid). Not dated by year yet. "
             "Data (c) OpenStreetMap contributors, ODbL.")
u.pop("crs", None); u.pop("name", None)
json.dump(u, open(os.path.join(HERE, "layers", "human_features_today.geojson"), "w"))
print(len(u["features"]), "features written")

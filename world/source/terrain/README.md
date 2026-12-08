# Col de Balme terrain pipeline

How the real ground in `world/exports/terrain.glb` is made. Built 29 Nov 2026 on branch `world-balme`.

Decisions behind it (all in `docs/decisions.md`): real elevation data built in Blender (route A), today's human features removed near home (option A), glaciers and forest painted neutral near home so they can change by year (option 1).

## What comes out

| File | What it is |
|---|---|
| `world/exports/terrain.glb` | Three meshes: `terrain_near` (2.5 km around the pass, 2 m), `terrain_core` (8 km, 10 m), `terrain_far` (36 km, 40 m). Draco compressed. 1 unit = 1 m, origin at the Col de Balme pass marker, real heights above sea level. Credits and photo dates are in the scene extras |
| `world/exports/terrain_heights/` | Height grids for walking (`near_1m`, `core_10m`, `far_40m`, 16-bit), maps of what was changed (`changes_*.u8`) and `info.json`, which explains the format and holds the credits |
| `world/source/terrain/layers/human_features_today.geojson` | Today's tracks, paths, buildings, lifts and pistes from OpenStreetMap, in metres from the pass. Not dated by year yet |

## Run order

Raw downloads and all in-between files live in `world/source/dem-raw/`, which git ignores (it is about 5 GB).

| Step | Run | Makes |
|---|---|---|
| 1. Download | See "Downloads" below (done by hand, once) | `dem-raw/ign`, `swiss`, `copernicus`, `lidar`, `ortho`, `work/*.json` |
| 2. Stitch elevation | `sh world/source/terrain/build_dem.sh` | `work/core_5m.tif`, `core_10m`, `backdrop_20m.tif` |
| 3. Join aerial photos by country | `sh world/source/terrain/merge_ortho.sh` | `ortho/core_rgb.tif`, `back_rgb.tif` (and `near_rgb.tif`, see Downloads) |
| 4. Masks | `python3 world/source/terrain/human_features.py` then `python3 world/source/terrain/nature_mask.py` | `work/human_mask.geojson`, `extra_mask.geojson`, `nature_mask.geojson`, the layers file |
| 5. Clean the ground | `sh world/source/terrain/clean_ground.sh` | `clean/*.tif`, including the changes maps |
| 6. Prepare build inputs | `sh world/source/terrain/prepare_build.sh` | `build/*.bin` and `build/*_tex.jpg` |
| 7. Build the glb | `/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --python world/source/terrain/build_terrain.py` | `world/exports/terrain.glb` |
| 8. Height files | `python3 world/source/terrain/export_heights.py` | `world/exports/terrain_heights/` |
| 9. Snow patches (needs scipy) | `python3 world/source/terrain/snow_patches.py` | `terrain_heights/snow_near_1m.png`, `snow_fill_near_1m.jpg`, `snow_core_4m.png`, `snow_fill_core_4m.jpg` |

Tools: GDAL 3.13 (Homebrew), Blender 5.3, Python 3 with numpy and Pillow.

## Downloads (step 1)

| Data | Where | Saved as |
|---|---|---|
| IGN RGE ALTI 5 m, Haute-Savoie | `https://data.geopf.fr/telechargement/download/RGEALTI/RGEALTI_2-0_5M_ASC_LAMB93-IGN69_D074_2020-10-15/RGEALTI_2-0_5M_ASC_LAMB93-IGN69_D074_2020-10-15.7z`, then unpack tiles 0985 to 1010 / 6530 to 6570 with `tar -xf` | `dem-raw/ign/` |
| swissALTI3D 2024, 2 m (38 tiles) and 0.5 m (3 tiles) | `https://data.geo.admin.ch/ch.swisstopo.swissalti3d/swissalti3d_2024_<E>-<N>/...` (tile list from the swisstopo STAC search) | `dem-raw/swiss/` |
| Copernicus GLO-30, tiles N45/N46 E006/E007 | `https://copernicus-dem-30m.s3.amazonaws.com/` | `dem-raw/copernicus/` |
| IGN LiDAR HD 50 cm | WMS `data.geopf.fr/wms-r`, layer `IGNF_LIDAR-HD_MNT_ELEVATION.ELEVATIONGRIDCOVERAGE.LAMB93`, `FORMAT=image/geotiff`, 1 km tiles, then stacked with swissALTI3D 0.5 m and IGN 5 m into `lidar/near_50cm.tif` | `dem-raw/lidar/` |
| Aerial photos | GDAL WMS files `ortho/ign.xml` (BD ORTHO) and `ortho/swiss.xml` (SWISSIMAGE), warped with `gdalwarp` to 2 m (core), 10 m (far) and 25 cm (near) | `dem-raw/ortho/` |
| OpenStreetMap | Overpass API queries for glaciers, forest and human features | `work/glaciers_massif.json`, `forest_osm.json`, `human_osm.json` |

Steps 1 and part of 3 were run by hand on 29 Nov 2026. Saving them as scripts is still to do.

## Numbers that are judgement, not data

| Where | Number | Why |
|---|---|---|
| `human_features.py` `BUFFER` | 1.5 to 12 m either side of a mapped line | How wide each kind of feature disturbs the ground, including the banks of tracks |
| `layers/extra_mask_points.geojson` | Three circles, 22 to 65 m | Levelled pads and terraces OpenStreetMap doesn't show, drawn from the photo and hillshade. Unchecked |
| `nature_mask.py` | Glaciers +40 m, forest +10 m | Covers ice and tree edges the outlines miss |
| `neutral_paint.py` | Colours and the 2,100 to 2,600 m and 32 to 44 degree blends | A quiet base for the year layers. A look, not land cover |
| `build_terrain.py` | Coarser levels cut out under finer ones, with a 3-cell overlap tucked 10 m (core) and 40 m (far) below | Stops a coarse level poking through or flickering where levels overlap |
| `clean_ground.sh` | Coarse fill sizes 4, 20, 10 m | How smooth the filled ground is before natural relief is added back |
| `snow_patches.py` (and `GROUND_KNEE` in `web/src/terrain.js`) | Snow = photo brightness over 0.82 with little colour; near the col kept at or above 2,300 m, farther out painted out below 2,700 m; pale ground darkened above brightness 0.36 at 0.3 of the slope, only under 30 to 38 degrees and below 2,600 to 2,750 m; pale blotches on meadow (brightness over 0.48, colourfulness under 0.10, at least 40 m², under 28 degrees, below 2,300 m) painted with the grass around them; the paint is sampled only from ground darker than 0.42 (`FILL_MAX_LUM`) | Tells snow from pale ground by colour (the land-cover maps have no seasonal snow). Caitlin chose "just above the col" and "removing the white" on the ground, not the mountains (2026-12-05) |

## Preview scripts (not part of the build)

`preview_blender.py` (round 1, grey), `preview_look.py` (round 2, painted), `preview_photo.py` (round 3, photo draped), `preview_near.py` (round 4, sharp patch, grass, flowers and rocks), `match_camera.py` (fits cameras to reference photos), `annotate_preview.py` (labels). Renders go to `dem-raw/work/preview/`. These share copied code; they were made for the checkpoint and can be retired once the game draws the terrain.

## Known limits

- The pass marker (0, 0) reads 2,202 m. The lowest point of the saddle is about 2,191 m, about 150 m north. Don't label 2,191 m at the origin.
- IGN's elevation reads narrow summits low (Mont Blanc about 27 m, Verte about 45 m).
- The far level still shows today's glaciers and forest from the 2023 and 2025 photos.
- Filled ground (changes value 1) is an estimate, not measured.

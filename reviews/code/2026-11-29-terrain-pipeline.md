# Code review: terrain pipeline, 2026-11-29

Branch: `world-balme`. Folder: `world/source/terrain/`. Reviewed for readability by a designer and by future agents. No code was changed.

## Overall read

Each file on its own is mostly easy to follow. Most open with a plain header that says what the script does, how to run it and where the output goes, and the honesty labels are good ("a LOOK, not data", "a judgement, not a measurement").

The folder as a whole is hard to follow. There is no README, so nobody can tell the run order. Several steps that the later scripts depend on are not in the folder at all (see "Missing steps" below). A newcomer would get stuck after `clean_ground.sh`, because nothing turns the cleaned `.tif` files into the `.bin` grids and `.jpg` textures that `build_terrain.py` reads.

The three Blender preview scripts are mostly copies of each other: about 150 identical lines, and two of the headers were copied without being updated. The same origin and box corners are typed by hand in nine files.

## Run order as far as I can work it out

| Step | Script | Reads | Writes | In this folder? |
|---|---|---|---|---|
| 0 | Downloads: IGN RGE ALTI, swissALTI3D, Copernicus, IGN LiDAR HD, aerial photo tiles (WMS), OpenStreetMap (human features, glaciers) | internet | `dem-raw/ign/`, `swiss/`, `copernicus/`, `lidar/near_50cm.tif`, `ortho/*_ign_*.tif`, `ortho/*_swiss_*.tif`, `ortho/near_rgb.tif`, `work/human_osm.json`, `work/glaciers_osm.json` | **No** |
| 1 | `build_dem.sh` | raw elevation tiles | `work/core_5m.tif`, `core_10m.tif`, `backdrop_20m.tif`, `core_ign.tif`, `back_ign.tif`, `core_source.tif` | Yes |
| 2 | `merge_ortho.sh` | step 0 photos, `work/core_ign.tif`, `work/back_ign.tif` | `ortho/core_rgb.tif`, `back_rgb.tif`, `*_ortho.jpg` | Yes |
| 3 | `human_features.py` | `work/human_osm.json`, `layers/extra_mask_points.geojson` | `layers/human_features_today.geojson`, `work/human_mask.geojson`, `work/extra_mask.geojson` | Yes |
| 4 | `clean_ground.sh` (calls `fill_dem.py`, `fill_photo.py`) | steps 1 to 3, `lidar/near_50cm.tif`, `ortho/near_rgb.tif` | `clean/*.tif` | Yes |
| 5 | Convert `clean/*.tif` to `build/near_2m.bin`, `near_1m.bin`, `core_10m.bin`, `far_40m.bin` and `near_tex.jpg`, `core_tex.jpg`, `far_tex.jpg` | `clean/` | `dem-raw/build/` | **No** |
| 6 | `build_terrain.py` (Blender) | `build/` | `world/exports/terrain.glb` | Yes |
| 7 | `export_heights.py` | `build/` | `world/exports/terrain_heights/` | Yes |
| Preview | `preview_blender.py` then `annotate_preview.py` | `work/core_10m.bin`, `work/backdrop_60m.bin`, `landmarks_local.csv` | `work/preview/` | Yes, but its inputs are not made by any script here |
| Preview | `preview_look.py`, `preview_photo.py`, `preview_near.py` | `work/*.bin`, `work/glacier_*.bin`, `ortho/*_ortho.jpg`, `cameras*.json` | `work/preview/look/`, `photo/`, `near/` | Same: the `.bin` and glacier inputs are not made here |
| Helper | `match_camera.py A` or `B` | `work/core_10m.bin`, `work/backdrop_20m.bin` | prints a camera for `cameras.json` | Yes |

### Missing steps

| What is missing | Who needs it |
|---|---|
| The download step: URLs, tile lists, the Overpass query for `human_osm.json` and `glaciers_osm.json`, the WMS requests for the photos | everything |
| `.tif` to `.bin` export (`core_5m.bin`, `core_10m.bin`, `backdrop_20m.bin`, `backdrop_60m.bin`, `near_2m.bin`, `near_1m.bin`, `far_40m.bin`) | `build_terrain.py`, `export_heights.py`, all previews, `match_camera.py` |
| Texture export (`near_tex.jpg`, `core_tex.jpg`, `far_tex.jpg`, `near_ortho.jpg`) | `build_terrain.py`, `preview_near.py` |
| Glacier masks (`glacier_core_5m.bin`, `glacier_back_20m.bin`, `glacier_near_none.bin`) | the three look previews |
| `landmarks.csv` (lat, lon) to `landmarks_local.csv` (meters from the pass) | `preview_blender.py` |

If these were done by hand or in chat, the commands should be saved as a script, or at least written into the README.

## Issues

### Whole folder

| File and line | Issue | Suggested change | Priority |
|---|---|---|---|
| folder | No README. Run order, tools needed and inputs and outputs are only findable by reading every file. | Add `world/source/terrain/README.md` with the run order table above, one line per file saying what it does, what to install (GDAL command-line tools, Python 3 with numpy and Pillow, Blender 4.x) and which outputs are final (`terrain.glb`, `terrain_heights/`) versus scratch (`dem-raw/`). | should fix |
| folder | Steps 0 and 5 and the glacier and landmark conversions are not scripted (see "Missing steps"). The pipeline cannot be rerun by someone new. | Save the missing commands as scripts, for example `fetch_sources.sh` and `export_grids.sh`, or list them in the README. | should fix |
| `.gitignore`; `clean_ground.sh:6`, `preview_blender.py:5`, `preview_look.py:8` | The comments say outputs are "git-ignored", but `.gitignore` has no rule for `world/source/dem-raw/`. Git status shows the whole folder as untracked, so one `git add .` would commit gigabytes of raw data, some of it under third-party licenses. | Add `world/source/dem-raw/` to `.gitignore` (Caitlin's OK first), or change the comments so they do not promise something that is not true. | should fix |
| 9 files | The origin `342911, 5098980` is typed by hand in every script. The box corners (`338911 5100980`, `341661 5099980`, `322911 5109980`) and grid sizes are repeated in `build_dem.sh`, `merge_ortho.sh`, `clean_ground.sh`, `build_terrain.py`, `export_heights.py`, the previews and `match_camera.py`. If one changes, the others go quietly wrong. | Keep them in one small file, for example `terrain/grids.json` (origin, plus each grid's corner, cell size and cell count). Python scripts read it; the shell scripts can read `work/origin.txt`, which `build_dem.sh` already writes, or at least carry a comment naming the one place to update. | should fix |
| all `.py` | Many short names: `d`, `t`, `e`, `u`, `a`, `c`, `g`, `l`, `hf`, `hf_s`, `sh`, `cg`, `bg`, `ng`, `bm2`. Hard for a designer to read back. | Use the long name the first time it matters: `osm_data`, `tags`, `element`, `heights`, `fine_relief`, `shift_cells`, `core_grid`, `backdrop_grid`. | nice to have |
| all `.py` | Several statements on one line joined with `;`, and lines over 150 characters (worst in `preview_near.py`). Formatting is not the same from file to file. | One statement per line. Run a formatter such as `black` once on the folder so all files look alike. | nice to have |

### build_dem.sh

| File and line | Issue | Suggested change | Priority |
|---|---|---|---|
| `build_dem.sh:3` | Header lists only `core_10m.tif` and `backdrop_20m.tif`, but later steps also need `core_5m.tif`, `core_ign.tif` and `back_ign.tif` from this script. | List every output another script uses. | should fix |
| `build_dem.sh:36` | `A>-1000` is the way to test "has data". Not obvious why. | One comment: "no-data is -32768, so anything above -1000 is a real height." Same in `merge_ortho.sh:15`. | nice to have |
| `build_dem.sh:41` | Repeats all of `$W` by hand just to swap `-r bilinear` for `-r average`. | Fine to keep; add "same as $W but averaging" so a reader does not hunt for a difference. | nice to have |

### merge_ortho.sh

| File and line | Issue | Suggested change | Priority |
|---|---|---|---|
| `merge_ortho.sh:4` | "Inputs come from the WMS fetch ... (see sources in the preview page)": no file names, no link, and "the preview page" is not a file a reader can find. | Name the input files (`core_ign_2m.tif`, `core_swiss_2m.tif`, `back_ign_10m.tif`, `back_swiss_10m.tif`) and point at the sources findings file. Say it must run after `build_dem.sh`. | should fix |
| `merge_ortho.sh:17-19` | `2>/dev/null ||` hides any error from `gdal_merge.py`, then quietly falls back to a VRT. If the merge fails for a real reason, nobody sees it. | Say in a comment why the fallback exists (some GDAL installs lack `gdal_merge.py`), and keep the error visible. | nice to have |
| `merge_ortho.sh:9-10` | Box corners repeated from `build_dem.sh`. | See the shared grid file above. | nice to have |

### human_features.py

| File and line | Issue | Suggested change | Priority |
|---|---|---|---|
| `human_features.py:19` | Reads `work/human_osm.json` with no word on where it came from. | Save the Overpass query next to the script (for example `layers/human_osm_query.txt`) and name it in the header, with the fetch date. | should fix |
| `human_features.py:13-17` | Good: buffers are labeled as judgement. | Keep. | |
| `human_features.py:63-64` | `FROM extra_mask` only works because the GeoJSON's `name` field is `extra_mask`. Easy to break by renaming. | One comment saying where the table name comes from. | nice to have |
| `human_features.py:19-49` | The whole script runs at top level in one long block. | Split into three short functions: `read_osm_features`, `write_mask`, `write_local_layer`. | nice to have |

### clean_ground.sh, fill_dem.py, fill_photo.py

| File and line | Issue | Suggested change | Priority |
|---|---|---|---|
| `clean_ground.sh:5` | Inputs `lidar/near_50cm.tif` and `ortho/near_rgb.tif` are made by no script. | Name where they come from (see Missing steps). | should fix |
| `clean_ground.sh:13-25` | `clean_dem` and `clean_rgb` are the same function apart from the temp file name and which fill script runs. | One function with the fill script as an argument, or a comment saying they are kept apart on purpose. | nice to have |
| `clean_ground.sh:29-32` | The last number on each line (4, 20, 2, 10) is the "coarse" fill size in meters, but nothing says so or why those values. | Comment: "coarse = size in m of the smooth fill; about 8 times the cell, chosen by eye on 2026-11-29." (Whatever the real reason was.) | should fix |
| `fill_photo.py:42-43` | The "ground about 20 m away" is a shift of 80 rows and 60 pixels. That is 20 m by 15 m on the 25 cm near photo, but 160 m by 120 m on the 2 m core photo, so the header is only true for one of the two runs. `fill_dem.py:51` does this in meters; `fill_photo.py` does it in pixels. | Work out the shift from the pixel size, like `fill_dem.py` does, or change the comment to say "80 by 60 pixels". | should fix |
| `fill_photo.py:21, 41` | Blur sizes 4 and 6 are in pixels too, so they also change meaning between near and core. | Same as above: meters, or say "pixels". | nice to have |
| `fill_dem.py:31`, `fill_photo.py:36` | `-md 80 -si 3` and `-md 60 -si 2` (how far to search and how many smoothing passes) with no label. | Comment: what they mean and that they are judgement. | nice to have |
| `fill_dem.py:54` | Borrowed relief is clipped to plus or minus 1 m. A judgement, not labeled. | Comment: "keep borrowed bumps under 1 m so the fill never invents a ridge (judgement)." | nice to have |
| `fill_dem.py:52`, `fill_photo.py:42` | `np.roll` wraps around, so near the edge the "nearby" ground comes from the opposite side of the grid. | A one-line comment saying this is known and harmless at the edges, or check it. | nice to have |
| `fill_photo.py:31` | `maximum(A,1)` is the trick that stops real black pixels from being read as holes. Clever and invisible. | One comment saying why. | nice to have |
| `fill_dem.py:9`, `fill_photo.py:10` | `tempfile.mkdtemp()` is never deleted. On the 50 cm grid that leaves large files in the system temp folder every run. | Delete the folder at the end (`shutil.rmtree`). | nice to have |
| `fill_dem.py:11-22`, `fill_photo.py:12-17, 56-58` | Both files parse `gdalinfo` text and round-trip through ENVI files the same way. | Fine as is for two files. If a third appears, move `read_grid` and `write_grid` into one helper file. | nice to have |
| `fill_dem.py:32` | `cox, coy` are read and never used. | Drop them. | nice to have |

### build_terrain.py and export_heights.py

| File and line | Issue | Suggested change | Priority |
|---|---|---|---|
| `build_terrain.py:18, 24-26` | Reads `dem-raw/build/*.bin` and `*_tex.jpg`, which no script makes. | See Missing steps; name the script that makes them in the header. | should fix |
| `build_terrain.py:24-26` | `LEVELS` is a 7-item tuple; a reader has to count positions to know which number is which. The preview scripts use named dicts for the same thing. | Use a dict per level (`name=`, `heights=`, `texture=`, `cells=`, `cell_m=`, `top_left=`, `tuck_under=`), like the previews. | nice to have |
| `build_terrain.py:25-26` | Tuck depths 1.5 m and 6.0 m are judgement, unlabeled. | Comment: "just deeper than the biggest height step between the two levels, found by eye." | should fix |
| `build_terrain.py:35-72` | `build` makes the mesh, the UVs, the material and the object in one 37-line function. | Split into `make_grid_mesh`, `add_uvs`, `make_photo_material`. The same split would let the previews share it. | nice to have |
| `export_heights.py:4` | "About 4 cm steps near the pass." From `info.json` the steps are about 1.6 cm (near), 3.7 cm (core) and 6.6 cm (far). | Fix the number or say "1 to 7 cm depending on the grid". | nice to have |
| `export_heights.py:14` | Near is 1 m here and 2 m in `build_terrain.py`. Correct, but a reader will wonder. | Comment: "walking needs a finer grid than drawing." | nice to have |

### Preview scripts

| File and line | Issue | Suggested change | Priority |
|---|---|---|---|
| `preview_photo.py:8-9`, `preview_near.py:11-12` | Copied headers are wrong: both say to run `preview_look.py` and that output goes to `preview/look/`. They really write to `preview/photo/` and `preview/near/`. | Fix the run line and output folder in each. | should fix |
| `preview_near.py:1-12` | Header stacks round 4 notes on top of round 3 notes ("Round 3 notes follow"). | Write one header that says what this script does now. History can go in the README. | nice to have |
| `preview_look.py`, `preview_photo.py`, `preview_near.py` | About 150 lines are the same in all three: `srgb`, `COL`, `ground_colors`, the mesh part of `build`, `ground`, sun, sky, render settings, camera setup, `set_haze`, the render loop. A fix in one is easily missed in the others (the haze and sun values already differ). | Two choices for Caitlin: (a) keep only the newest preview and note the earlier rounds in the README, or (b) move the shared parts into `preview_common.py` and keep each round to what is new. | should fix |
| `preview_blender.py:24` | Reads `backdrop_60m.bin`. No script makes it, and `build_dem.sh` now makes a 20 m backdrop. Looks stale. | Point it at the current backdrop, or mark this script as round 1 and retired. | should fix |
| `preview_blender.py:4` | "Reads the height grids made by build_dem.sh", but `build_dem.sh` makes `.tif` files, not `.bin`. | Name the step that makes the `.bin` files. | nice to have |
| `preview_blender.py:9` | `math` is imported and never used. | Remove. | nice to have |
| `preview_blender.py:155-161` | `back=(0, 0)` is set on every view and never read. | Remove. | nice to have |
| `preview_blender.py:164` | `depsgraph` is set before the loop, then set again inside it. | Keep only the one inside the loop. | nice to have |
| `preview_blender.py:85-87, 94-97` | The bird's elevation bands (2,000, 2,450, 2,500 m) are decision values (2026-11-25). Fine in a preview, but they are typed in. | If they go into `data/data.json`, read them from there so the preview and the game can never disagree. | nice to have |
| `preview_look.py:50`, same in photo and near | Forest is painted below 1,900 m. That is a treeline in all but name. The header labels the painting as a look, which is good. | Keep the label. If any painted look ever reaches `terrain.glb` or `web/`, the treeline must come from `data/data.json` with its status. | nice to have |
| `preview_look.py:88`, `preview_photo.py:94`, `preview_near.py:99` | `build` returns `X, Y` and every caller throws them away. | Return only what is used. | nice to have |
| `preview_look.py:157-162` and copies | `try: ... except Exception: pass` hides any error in the render settings. | Comment why (setting names differ between Blender versions), and catch only `AttributeError`. | nice to have |
| `preview_look.py:116`, copies | `HAZE` is defined below `make_material`, which uses it. It works but reads backwards. | Move it up with the other colors. | nice to have |
| `preview_photo.py:113-114`, `preview_near.py:118-119` | Two comments stacked together; the first ("where the photo is black") describes code six lines lower. | Move it down next to `gate`. | nice to have |
| `preview_near.py:27, 33` | Environment variables `NEAR_DEM`, `NEAR_N`, `NEAR_CELL` and `CAMS` change what the script does, and the header does not mention them. | List them in the header with their defaults. | should fix |
| `preview_near.py:356` | `random.seed(hash(kind) % 1000)`: Python gives strings a different `hash` in every run, so the flowers change shape each time. The other meshes use fixed seeds. | Use a fixed number per kind, for example `{"aster": 1, "avens": 2, ...}`. | should fix |
| `preview_near.py:509, 516, 537` | In `scatter_tree`, `seed` is the seed-head object, and inside `layer` the parameter `seed` is a random seed. Same name, two meanings, one call apart. | Rename to `seedhead` and `random_seed`. | should fix |
| `preview_near.py:517, 522` | Density is set as a default and then overwritten by a link. | Drop the first one. | nice to have |
| `preview_near.py:450-451` | Makes a Separate Color node inline, then finds it again by scanning every node. | Keep the node in a variable when it is made. | nice to have |
| `preview_near.py:293, 309, 332, 355` | `import random` and `import bmesh` inside functions. | Move to the top with the other imports. | nice to have |
| `preview_near.py` many lines | `6.283` written by hand. | `math.tau`. | nice to have |
| `preview_near.py:237-606` | 370 lines of grass, flower and stone geometry in the same file as the camera and render setup. | Move to `preview_ground_detail.py` and import it. The render script gets short and readable. | nice to have |
| `preview_look.py:128`, copies | `ground()` returns nothing outside all grids, and the caller then adds eye height to `None` and crashes with an unclear error. | Raise a clear error: "camera x, y is outside every grid." | nice to have |
| `preview_look.py:189` and copies | All three print "LOOK DONE". | Print the script's own name. | nice to have |

### match_camera.py and annotate_preview.py

| File and line | Issue | Suggested change | Priority |
|---|---|---|---|
| `match_camera.py:2-3` | Header says heading, tilt and lens are searched. The lens is fixed from the photo's EXIF (`f` has one value), so `lens_mm` in the output only echoes the input. | Say "heading and tilt are searched; lens comes from EXIF". | should fix |
| `match_camera.py:11-20` | Grid sizes and corners typed in again (`800`, `1800`, `338911`, `5100980`, `322911`, `5109980`). | Read from the shared grid file. | nice to have |
| `match_camera.py:49, 83` | `6371000` and `0.13` are Earth's radius and the usual refraction factor. Standard values, but not named. | Name them: `EARTH_RADIUS_M`, `REFRACTION`. | nice to have |
| `match_camera.py:66` | The heading search only covers 150 to 260 degrees (south-west). Right for these two photos, wrong for any new one. | Comment it, or move it into each `PHOTOS` entry. | nice to have |
| `match_camera.py:41` | `margin` is never set by any caller. | Remove, or say what it is for. | nice to have |
| `match_camera.py:28, 55-59` | `"Chamonix": None` is filled in later by `setup_places` through a shell call. | Write the coordinates in directly like the other places, with "(OSM)" in a comment. | nice to have |
| `annotate_preview.py:23` | Loop variable `l` looks like `1`. | `label`. | nice to have |
| `annotate_preview.py:29, 34-36` | Pixel spacings 90, 40, 34 with no label. | One comment: "label sits 90 px above the point; step up 40 px if it would overlap." | nice to have |
| `annotate_preview.py:1` | Only works on `preview_blender.py` output (needs `labels.json`). | Say so in the header. | nice to have |

## Done well

- **Honest labels in the code itself.** `human_features.py:13-14` says the buffers are "a judgement for the mask, not a measurement". The previews say the painting "is a LOOK ... not data and not any particular year". `extra_mask_points.geojson` records who drew each pad, from what and when. A future agent can tell measured from invented without asking.
- **Comments that explain why.** `build_dem.sh:26-28` explains why IGN goes on top, with the evidence (a hillshade) and the date checked. The finished outputs describe themselves: `terrain_heights/info.json` holds its own format, and `terrain.glb` carries its sources and origin in the scene extras.

# web: the playable scene

Updated 2026-12-03. The scene stands on the real Col de Balme ground (`world/exports/terrain.glb` and `terrain_heights/`, made by `world/source/terrain/`). 1 scene unit = 1 metre; the origin is the Col de Balme pass marker. The bird is still a stand-in. Every number in the scene comes from `data/data.json`. The panel numbers (treeline, snow, habitat band) are still placeholders; forest and scrub follow real maps by year, tree heights are measured, and the projected forest limit is a sourced projection, each labelled with its status on screen.

## Run it on your Mac

The page loads `data/data.json`, so it has to be served, not opened as a file.

1. Open Terminal.
2. Run:
   ```
   cd ~/Desktop/ptarmigan
   python3 -m http.server 8000
   ```
3. Open http://localhost:8000/web/ in Chrome or Safari.
4. To stop, go back to Terminal and press Control and C.

Needs an internet connection each time it loads (Three.js and its Draco decoder come from a CDN). The first load pulls about 50 MB of terrain from `world/exports/`.

## Controls

| Key | Does |
|---|---|
| Up / W | Walk forward |
| Down / S | Walk back |
| Left, Right / A, D | Turn |
| Shift | Run |
| Escape | Close the About drawer |
| B or "Show habitat band" | Keep the habitat band visible close up too |
| Space | Pause or play the clock (hidden demo key) |
| Scroll, trackpad or Z | Zoom out to the whole range and back in |
| Year controls (in the About drawer) | For demos: jump to any year. The clock keeps running from there. |

The scene opens on a wide view over Balme toward Mont Blanc, then glides down to the bird at the pass. The clock starts when it lands. The clock runs at 5 years per minute (set in `src/config.js`). At 2026 the clock stops and asks for a future: strong climate action or business as usual. If nobody answers in 30 seconds it picks one, alternating each loop. Dragging back before 2026 clears the choice. At 2100 it loops back to 1850.

## What you see

| On screen | Means |
|---|---|
| Ground and far mountains | Real elevation (IGN, swisstopo, Copernicus) with real aerial photos |
| Trees and shrubs | Where the real forest and scrub maps put them for the driving years (see "Forest and scrub" below). A side with no map that year is bare |
| Top right, Forest and Scrub lines | Which map each side shows this year, with its status in words (reconstructed, measured, missing, placeholder transition) |
| Plain neutral patches near home | Where glaciers, forest and scrub are today. Left neutral on purpose; they return as layers that change by year |
| Amber tint, with an amber line at its bottom (when zoomed out, or always with the B key or button) | The bird's habitat band (placeholder numbers) |
| Dark box near the bottom of the screen | A dated history event from `data.json`, shown as the clock passes its year; "Read more" opens it in the drawer with its sources |
| Top-left corner | The year and the bird's height above sea level |
| "About this scene" (bottom left) | Drawer with what is real, this year's numbers and their status, history so far with sources, demo year controls and credits |

Not drawn yet: snow, trails, buildings. The old dark green treeline tint is retired (2026-12-02): it drew forest below a placeholder height, which disagreed with the maps. Its code stays in `terrain.js`, unused. The old stand-in versions were removed from the scene with the move to real ground.

## Files

| File | Job |
|---|---|
| `index.html` | Page markup: corner, key, bottom line, About drawer, future dialog; Three.js import map (pinned to 0.160.0) |
| `style.css` | Layout and look, ordered by where things sit on screen |
| `src/main.js` | Starts everything and runs the loop |
| `src/config.js` | Design settings: clock pace, file locations, bird size and speed, camera views, which map years drive the forest and scrub, plant density and distance bands, the forest limit line's look. Not facts. |
| `src/terrain.js` | Loads the real terrain and its height grids; finds the ground height anywhere; draws the year tints (habitat band; the treeline tint is kept but no longer called) |
| `src/vegetation-layers.js` | Reads which forest and scrub maps exist (`data.json` vegetation_layers, `world/exports/vegetation/manifest.json`), loads the masks, answers "is this spot in that map?" and "what does each side show this year?" |
| `src/plant-models.js` | Loads any tree or shrub GLB whose variants are named `<name>_1`, `<name>_2`, ..., the lighter `<name>_lod1.glb` for the trees, and the far cards. Generic, so new models with the same names drop in |
| `src/plant-cards.js` | Builds the far cards from `world/exports/trees/cards/cards.json`: an upright card that shows the side picture closest to the view, or a flat card lying on the slope (juniper) |
| `src/plant-lighting.js` | The cheaper plant light (Lambert plus a fixed sky light measured once from the scene's sky); switched by `vegetation.simpleLighting` |
| `src/vegetation.js` | Places every plant once (seeded by its cell), sorts each species into distance bands (full model, LOD1, far card) and refills the close bands as the camera moves |
| `src/vegetation-shader.js` | On the graphics card: how big each plant is this year (exact on data years, a steady linear change between them), the dithered swap between bands, and the facing upright card |
| `src/tree-heights.js` | How tall a full-grown tree stands for the ground under it, from `data.json` (tree_heights_m), sliding smoothly between ground bands |
| `src/timberline.js` | After today: the projected natural forest limit on the chosen pathway, as a faint dashed line on the Swiss side with an on-screen label |
| `src/data.js` | Loads `data.json` and blends values between listed years |
| `src/slope.js`, `trees.js`, `trail.js`, `traces.js`, `massif.js` | The old stand-in world. No longer loaded; kept until Caitlin decides whether to delete them |
| `src/bird.js` | Stand-in bird (40 cm) and keyboard walking on the real ground |
| `src/camera.js` | Third-person camera |
| `src/clock.js` | Year clock, future choice, stop at the end |
| `src/hud.js` | Corner, drawer numbers, history notes, clock text, the Forest and Scrub status lines and the projected forest limit line |

## Tested

2026-11-29 on the real terrain, headless Chrome: loads in about 1.4 s from a local server (about 49 MB), no script errors, the bird follows the ground and stops at the edges, clock, slider, future choice, history markers and zoom work. Check report: `reviews/checks/2026-11-29-web-terrain.md`.


2026-11-23 in headless Chromium: loads with no console errors, the bird walks and follows the ground, dragging past 2026 stops at 2026 and asks for a future, choosing one runs on to 2100, values and status tags update. Not yet tested on Caitlin's Mac or in Safari.

## Credits

All of these are also in the About drawer (`index.html`, Credits), where visitors see them. Licences as recorded in `research/sources-log.md`.

- Three.js 0.160.0 (MIT license), https://threejs.org
- Terrain: IGN (Licence Ouverte 2.0), swisstopo, Copernicus WorldDEM-30, OpenStreetMap (ODbL). Full credits in `world/source/terrain/credits.json`, shown on screen.
- Forest and scrub maps: IGN BD CARTO État-major (S236) and BD Forêt v1 and v2 (S276, S250; Licence Ouverte 2.0, S277), IGN OCS GE (S183, S279); ©swisstopo swissTLM3D (S182); Swiss Federal Statistical Office (BFS), Arealstatistik (S274, S275).
- Projected natural forest limit and tree heights: Swiss Federal Office for the Environment (FOEN/BAFU), upper timberline model (S293) and NFI vegetation height model, lidar (S294); opendata.swiss open use with source credit.
- Tree models, CC BY 4.0, modified (slimmed, rescaled, some foliage pictures replaced or left out, rendered to far cards): "Larch tree" by Georgeous (intice184), https://sketchfab.com/3d-models/larch-tree-d027dae8c92544d79b946edcea98deca (S288); "Realistic HD Norway spruce (1/43)" by PlantCatalog, https://sketchfab.com/3d-models/realistic-hd-norway-spruce-143-74b108c677bc4f3ea1dbe071a4ec40de (S289). Licence: http://creativecommons.org/licenses/by/4.0/. Exact credit lines: `world/source/trees/SKETCHFAB_CREDITS.md`.
- Shrub leaf and bark textures: ambientCG Leaf Set 024, Leaf Set 022, Bark 005 (CC0 1.0; S290 to S292).
- Panel numbers (treeline, snow, habitat band) are still placeholders.
- Code written with AI help (Claude), directed and reviewed by Caitlin.

## Publish

Not set up. For the prototype, the folder can go on GitHub Pages or Netlify as plain files, no build step.

## Forest and scrub (added 2026-12-02)

**Data, not code.** Where plants grow comes from the masks in `world/exports/vegetation/`, listed in `data/data.json` (vegetation_layers) with each layer's status. Which years drive the scene is Caitlin's story choice, set in `src/config.js` as `vegetation.drivingYears` (one list for both sides, or `{ fr: [...], ch: [...] }` when the sides differ):

| Layer | French side | Swiss side |
|---|---|---|
| Forest | 1863 (reconstructed), 2023 (measured) | 1982, 1995, 2007, 2016 (measured, BFS Arealstatistik; Caitlin, 2026-12-03) |
| Scrub | 2023 only (measured; earlier years missing) | 1982, 1995, 2007, 2016 (measured, BFS Arealstatistik; Caitlin, 2026-12-02) |

In `config.js`: `forest: { fr: [1863, 2023], ch: [1982, 1995, 2007, 2016] }`, `scrub: { fr: [2023], ch: [1982, 1995, 2007, 2016] }`. The Swiss side stays on one method (Arealstatistik) for both layers and does not switch to swissTLM3D 2023, which is in `data.json` but made a different way.

After a side's last map, that map is held and labelled placeholder (`holdAfterLast: true`, Caitlin, 2026-12-02). The held labels (`hud.js`):
- Before the newest map year of any layer (2017 to 2023 on the Swiss side): "2016 map held; the 2023 map uses a different method and is not used". The later map is found in `data.json` (`laterUnusedMap` in `vegetation-layers.js`); "uses a different method" is said when its sources differ from the held map's. With no later map in `data.json` it reads "later years not mapped".
- After the newest map year: "2023 map held, future not mapped" (or "2016 map held, future not mapped").

**How a year is drawn.**
- On a data year (the whole calendar year, so 2023.0 to 2023.99) each side matches its map exactly.
- Between two maps, each plant that differs grows in or shrinks away at a steady rate across the whole gap (Caitlin, 2026-12-03). Its size is the share of the gap that has passed: a tree that is on the 2023 map but not the 1863 one is about a quarter grown in 1900, half grown around 1943 and full size in 2023. Plants that are on both maps stay full size. No setting: the rate follows from the two map years. Labelled "placeholder transition, years between not mapped". Works the same in every distance band.
- Tested 2026-12-03 with `?debug`, French forest close up (1863, 1900, 1950, 1995, 2022, 2023) and Swiss scrub (1982, 1985, 1989, 1995, 2020, 2023): exact on map years, smooth between. Young trees read as saplings, not litter, in those views. Watch: on long gaps every new plant is the same size in a given year, so a stand looks even-aged; on the Swiss snowy slope a few half-grown shrub cards show around 2020. Screenshot: `research/findings/2026-12-03-vegetation-linear-growth.png`.
- The French forest grows between two maps made by different methods (1863 BD CARTO État-major, position error RMS 41 to 95 m, S273; 2023 OCS GE), so part of the change may be the mapping, not the trees. The About drawer says so, and that the change is part people leaving the pastures, part warming.
- Before a side's first map there is no data, so that side is bare and labelled "no data". After its last map: bare with `holdAfterLast: false`, or the last map held and labelled as a placeholder with `holdAfterLast: true`.

**Distance bands (added 2026-12-02, for the frame rate inside the forest).** Each band fades into the next with a screen-door dither: the band going out keeps the low half of a fixed pixel pattern, the band coming in the high half, so every pixel is drawn exactly once and there is no see-through gap.

| | Full model | LOD1 (`*_lod1.glb`, about 2,350 triangles) | Far card |
|---|---|---|---|
| Trees | to 30 m, dither to 40 m | 40 to 110 m, dither to 140 m | from 140 m |
| Shrubs | to 60 m, dither to 90 m | none | from 90 m |

- Far cards: one upright quad turned toward the camera, showing whichever of the two side pictures (`file` from local +z, `file_90` from local +x) was taken closest to the view, mirrored from behind. Scaled with the variant it stands in for (cards are drawn from variant _1). The world builder suggested a fixed two-quad cross; it was built and measured, and on the M3 Pro it cost far more than it gave (wide view 47 fps against 60, because hundreds of thousands of far plants doubled their triangles), so the facing card is used. The cross can return for close cards only if Caitlin prefers its look.
- Juniper: the flat top card (`file_top`), lying on the slope and raised 5 cm, set by `shrubs.flatCards`. Its side view is a 0.4 m dark strip.
- Shrub cushions are gone wherever a species has a card (all three now). The cushion stays as a fallback for a species without one.

**Plant light (look choice, `vegetation.simpleLighting: true`).** The plants' foliage shading was most of the frame inside the forest at Retina pixels. With it on, plants use Lambert shading plus the sky's light as a fixed colour from above and below, measured once from the scene's sky, and a sky sheen on leaves seen edge-on worked out like the full shading. Side by side the result is within a few percent in brightness; the sun's glint on leaves is gone and leaves read a little flatter. `false` brings the old shading back.

**Projected natural forest limit (added 2026-12-02, Caitlin approved).** After today, on the chosen future only, a faint pale dashed line on the ground along the top edge of the FOEN model's "forest possible" area for 2070-2099 (strong action: RCP2.6, model DMI_HIRHAM_ECEARTH_EUR11; business as usual: RCP8.5, CLMCOM-CCLM5_HADGEM_EUR44), Swiss side only. Period, pathway, model, status and sources come from `data.json` (`timberline_projections`). Never colour alone: the line carries an on-screen label ("Projected natural forest limit, RCP2.6") and the top right line reads "Projected natural forest limit 2070-2099, RCP2.6 (FOEN model ...), Swiss side: where climate would allow forest, with people and shrub forest left out of the model; not where trees stand [projected]". The model leaves out people (grazing, cutting) and shrub forest (S260), so the line cannot be read as what climate alone did to the forest we show. It fades in from today to 2070; that timing is a placeholder and is labelled "placeholder timing". Trees do not move. Width, dashes, colour and opacity: `config.timberline` (look choices). The edge follows the 10 m mask, smoothed by a 3 x 3 average; edges along the French border are left out. Which raster classes count as "forest possible" for a period (that period's class and every earlier one) rests on reading the classes as nested bands: our reading, supported by their heights, not stated by BAFU in what we read (`data/methods.md`).

**Tree heights (added 2026-12-03, Caitlin approved).** Each tree's full-grown height comes from measured Swiss canopy heights by ground height (`data.json` tree_heights_m, FOEN forest lidar 2021, S294, status measured). The French side borrows the Swiss numbers; the About drawer says so.

| Ground under the tree | Middle half (p25 to p75) | Median |
|---|---|---|
| Below 1,700 m | 17.0 to 32.8 m | 26.4 m |
| 1,700 to 1,900 m | 17.4 to 27.9 m | 22.6 m |
| 1,900 to 2,100 m | 13.3 to 20.2 m | 16.5 m |
| Above 2,100 m | 9.0 to 14.0 m | 11.5 m |

(Copied here for reading; the engine reads `data.json`.) Each tree picks its height inside its band's middle half with its own seeded random number (the same one that set its old size). The range slides smoothly between band centres (1,600, 1,800, 2,000 and 2,200 m: an open band is centred as far past its edge as its neighbour's half width), so there is no step at 1,700, 1,900 or 2,100 m. Year growth still multiplies it: size = share of the gap grown x full height. The model is scaled to the height (the conifer and larch models are 12 m), so far cards, which stretch with the tree, follow. Code: `src/tree-heights.js`; `scale` is no longer a tree setting.

Tested 2026-12-03 (headless Chrome, 1440 x 900 at 2x pixels, `?debug`, year 2023): the height curve has no step at the band edges (for example, middle-of-range height 23.8 m at both 1,699 and 1,701 m, 19.7 m at 1,899 and 1,901 m, 14.1 to 14.2 m at 2,099 and 2,101 m). In the wide Swiss valley view low forest reads as tall, coarse crowns and the trees thin and shorten toward the upper edge. Far cards stretch with each tree; in still shots they blend with the close models with no visible seam. Not yet checked while walking through a band swap. Watch: at the closest zoom the camera (about 2 to 3 m up) is now inside a 20 to 30 m forest, so a bird under the trees mostly sees trunks and low branches. Frame rate with the taller trees is not measured yet: the Mac was busy with system indexing during the run (the wide view, which has no close trees, fell from 60 to 17 fps), so those numbers mean nothing. The close tree counts are about the same as before (full and LOD1), but each tall tree covers more of the screen inside the forest. Re-measure on a quiet machine. Screenshot: `research/findings/2026-12-03-tree-heights-build.png`.

**Look choices (not data).**

| Setting (`config.js`) | Value | Note |
|---|---|---|
| Trees per 10 m square of mapped forest | 2 (about 200 a hectare) | |
| Tree species split | 60% conifer, 40% larch, the same everywhere | Maps name no species |
| Tree size | Data, not a look: see "Tree heights" below. Base sunk 0.3 m | |
| Shrubs | 1 per 5 m square of mapped scrub | |
| Shrub split | 50% green alder, 30% rhododendron, 20% juniper, the same everywhere | Higher, drier ground for juniper and rhododendron is not sourced in the forest review, so no height rule |
| Shrub size | 0.8 to 1.2 times the model | Alder turned so its +z points down the slope |
| Distance bands | trees: full to 30 m, LOD1 40 to 110 m, cards from 140 m; shrubs: models to 60 m, cards from 90 m; dithered between | See "Distance bands" above |
| Plant light | simple (Lambert plus measured sky light) | See "Plant light" above |

**Instance counts** (all plants that appear in any driving map): conifer 201,147, larch 133,314, green alder 196,256, rhododendron 117,635, juniper 77,888. Inside the forest about 140 full trees, 600 to 700 LOD1 trees and 250 shrub models are near the camera. Add `?fps` to the address to see the counts live (all / full+LOD1).

**Tested 2026-12-02, first build** (headless Chrome on an Apple M3 Pro, 1400 x 900): plants placed in about 1 to 2 s after the terrain; no script errors; 60 fps (vsync cap) in every view at 1x pixels. At 2x (Retina) pixels the forest ran at 33 fps.

**Tested 2026-12-02, distance bands, far cards and simple plant light.** Headless Chrome 158 (Metal) on the same M3 Pro, viewport 1440 x 900 at deviceScaleFactor 2 (2880 x 1800 pixels, renderer pixel ratio 2), the `?debug` hooks to place the bird, clock paused after the opening shot. Frame rate is vsync-capped over 4 s, twice; GPU time is the median per frame from `EXT_disjoint_timer_query_webgl2` (it reads high in absolute terms, so compare it only between rows). "Before" is a copy of the earlier engine run side by side from another local port, same data and same camera.

| View (bird position, zoom, year) | Before | After | Without plants |
|---|---|---|---|
| Forest edge (-1150, 950, zoom 0.12, 2023) | 34 fps, GPU 57.6 ms | 50 fps, GPU 38.6 ms | 60 fps, GPU 9.5 ms |
| Inside the forest (-1150, 950, zoom 0, 2023) | 37 fps, GPU 52.7 ms | 52 fps, GPU 36.8 ms | 60 fps, GPU 10.9 ms |
| Above dense scrub (990, -790, zoom 0.12, 2016) | 48 fps, GPU 37.4 ms | 50 fps, GPU 35.4 ms | 60 fps, GPU 13.6 ms |
| Wide view (2016) | 60 fps, GPU 15.6 ms | 60 fps, GPU 14.9 ms | 60 fps, GPU 11.5 ms |

What bought the gain, measured in the forest view: the simple plant light about 15 ms of GPU time; the three tree bands a few ms (it helps more in the vertex work than in pixels: the forest is pixel-bound, about 3.7 times cheaper at 1x pixels). Headless numbers differ from a real window on Caitlin's Mac; other programs using the GPU at the same time halved them in one run, so check on her Mac with `?fps`. Screenshots: `research/findings/2026-12-02-vegetation-build-lod-forest.png`, `-lod-far-shrubs.png`, `-timberline.png`.

**Test handle:** `?debug` puts the scene objects on `window.ptarmigan` (clock, bird, view, vegetation, renderer) for checks from the browser console.

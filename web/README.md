# web: the playable scene

Updated 2026-12-08. The scene stands on the real Col de Balme ground (`world/exports/terrain.glb` and `terrain_heights/`, made by `world/source/terrain/`). 1 scene unit = 1 metre; the origin is the Col de Balme pass marker. The bird is still a stand-in. Every number in the scene comes from `data/data.json`. The panel numbers (treeline, snow, habitat band) are still placeholders; forest and scrub follow real maps by year, tree heights are measured, and the projected forest limit is a sourced projection, each labelled with its status on screen. After today, young trees climb above the forest edge shown today (a possible future), under two forest limit lines: the Swiss projection, dashed, and a French limit we derived ourselves, dotted. The map (M) picks where the bird goes and shows forest, scrub, young trees, the border and where there is no map.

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
| M or "Map" | Open the map to pick where the bird goes (explore mode only, see "The map" below) |
| In the map: click, or arrows then Enter | Drop the bird on that spot. Shift with an arrow takes bigger steps |
| In the map: Escape or M | Close the map without moving |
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
| Trees and shrubs | Where the real forest and scrub maps put them for the driving years; in years with no map, a labelled assumption (see "Forest and scrub" and "Every year, 1850 to 2100" below), including the Swiss forest before 1982, derived by us |
| Top right, Forest and Scrub lines | Which map each side shows this year, with its status in words (reconstructed, measured, missing, placeholder transition) |
| Plain neutral patches near home | Where glaciers, forest and scrub are today. Left neutral on purpose; they return as layers that change by year |
| Amber tint, with an amber line at its bottom (when zoomed out, or always with the B key or button) | The bird's habitat band (placeholder numbers) |
| Dark box near the bottom of the screen | A dated history event from `data.json`, shown as the clock passes its year; "Read more" opens it in the drawer with its sources. Shown only while the year is at most `eventWindowYears` (config.js, 2) past the event, so a jump clears it |
| Top-left corner | The year and the bird's height above sea level |
| "About this scene" (bottom left) | Drawer with what is real, this year's numbers and their status, history so far with sources, demo year controls and credits |

Not drawn yet: snow, trails, buildings. The old dark green treeline tint is retired (2026-12-02): it drew forest below a placeholder height, which disagreed with the maps. Its code stays in `terrain.js`, unused. The old stand-in versions were removed from the scene with the move to real ground.

## Files

| File | Job |
|---|---|
| `index.html` | Page markup: corner, key (with the young-trees and forest limit lines), bottom line, About drawer (with the young trees' pace paragraph), the map dialog and its legend, future dialog, the box for the forest limit tags; Three.js import map (pinned to 0.160.0) |
| `style.css` | Layout and look, ordered by where things sit on screen |
| `src/main.js` | Starts everything and runs the loop |
| `src/config.js` | Design settings: clock pace, how long after its year an event card may show (`eventWindowYears`), file locations, bird size and speed, camera views, which map years drive the forest and scrub, plant density and distance bands, the forest limit lines' look (dashed and dotted), play mode, the map, the young trees' look (`vegetation.climb`). Not facts. |
| `src/terrain.js` | Loads the real terrain and its height grids; finds the ground height anywhere; draws the year tints (habitat band; the treeline tint is kept but no longer called) |
| `src/masks.js` | Reads a greyscale mask picture (bytes or 0 to 1 values) and finds cells on a manifest grid. Shared by `vegetation-layers.js`, `timberline.js` and `tree-climb.js` |
| `src/vegetation-layers.js` | Reads which forest and scrub maps exist (`data.json` vegetation_layers, maps derived by us in `<layer>_timeline.derived_map`, `world/exports/vegetation/manifest.json`) and the rules before the first map and after the last (`data.json` scrub_timeline, `config.js` holdBeforeFirst and holdAfterLast), loads the masks and rasters, answers "how much of a plant stands on this spot this year?" (the shader's rule, for the map and the close models) and "what does each side show this year?" |
| `src/plant-models.js` | Loads any tree or shrub GLB whose variants are named `<name>_1`, `<name>_2`, ..., the lighter `<name>_lod1.glb` for the trees, and the far cards. Generic, so new models with the same names drop in |
| `src/plant-cards.js` | Builds the far cards from `world/exports/trees/cards/cards.json`: an upright card that shows the side picture closest to the view, or a flat card lying on the slope (juniper) |
| `src/plant-lighting.js` | The cheaper plant light (Lambert plus a fixed sky light measured once from the scene's sky); switched by `vegetation.simpleLighting` |
| `src/vegetation.js` | Places every plant once (seeded by its cell), sorts each species into distance bands (full model, LOD1, far card) and refills the close bands as the camera moves |
| `src/vegetation-shader.js` | On the graphics card: how big each plant is this year (exact on data years, a steady linear change between them, and the held maps or assumptions before the first map and after the last), the dithered swap between bands, and the facing upright card |
| `src/tree-heights.js` | How tall a full-grown tree stands for the ground under it, from `data.json` (tree_heights_m), sliding smoothly between ground bands |
| `src/timberline.js` | After today: the forest limit on the chosen pathway, as faint lines on the ground, each with an on-screen tag: the FOEN projection on the Swiss side (dashed), our derived limit on the French side (dotted). Picks where each tag goes |
| `src/tree-climb.js` | After today: where the young trees above today's forest stand and the year each appears (see "Young trees climbing" below) |
| `src/data.js` | Loads `data.json` and blends values between listed years |
| `src/slope.js`, `trees.js`, `trail.js`, `traces.js`, `massif.js` | The old stand-in world. No longer loaded; kept until Caitlin decides whether to delete them |
| `src/bird.js` | Stand-in bird (40 cm) and keyboard walking on the real ground |
| `src/camera.js` | Third-person camera; `GROUND_CLEARANCE_M`, the height it keeps above the ground (also used by `camera-glide.js`) |
| `src/clock.js` | Year clock, future choice, stop at the end |
| `src/map-pick.js` | The map dialog: opens and closes it, the cursor, mouse and keys, drops the bird; asks `main.js` to pause the clock and move the camera |
| `src/map-picture.js` | Paints the map: shaded relief and contours from the terrain heights, this year's forest and scrub from the same masks as the scene, the young climbing trees after today, grey hatching where a side has no map this year, and the border, with a pattern for each. Forest held back or held on from the nearest real map (`forestHeld`) is lighter with lines slanting the other way, so it reads apart from forest mapped that year |
| `src/camera-glide.js` | After a drop, flies the camera from the old view down to the bird; a plain cut with reduced motion |
| `src/hud.js` | Corner, drawer numbers, history notes, clock text, the Forest and Scrub status lines, the young-trees line, the forest limit lines, the forest limit tags' words and the About paragraphs on the young trees' pace, scrub and the Swiss forest before 1982 (derived maps are named by their own words, never "map"), and the map legend's derived-forest line (`fillMapLegend`). All of its words with numbers or source IDs are read from `data.json` |
| `src/ground-types.js` | What the ground is made of near the pass; also `NEAR_BOX` and `inNearBox`, the 2.5 km box that has the 1 m ground map |

## The map (added 2026-12-04, Caitlin approved)

Explore mode only. `config.js` has `play: { mode: 'explore' }`; the map exists only when the mode is `'explore'` ("map jump just for explore", Caitlin, 2026-12-04). A habitat mode, with ptarmigan tasks inside realistic habitat boundaries, comes later and will not have the map. With any other mode the Map button is hidden and M does nothing. Default is `'explore'`.

| What | How |
|---|---|
| Area | Exactly the walkable bounds the bird is kept inside (`terrain.bounds`: the core grid less the 50 m edge margin, about 7.9 km square). North up. Clicks cannot fall outside it; `dropAt` clamps any point to the edge anyway |
| Base | Shaded relief worked out from the terrain heights (lit from the north-west), tinted by height, contours every 100 m and darker every 500 m. Not the aerial photo: the photo has today's forest painted out near home, and the relief reads calmer |
| Forest and scrub | Redrawn each time it opens, for the clock's year, from the same masks and the same rules as the scene (`vegetation-layers.js`). Between two map years a spot shows once its plants are at least half grown (the scene grows them steadily, from the end of the earlier map's year). Forest has diagonal lines, scrub dots, and the legend names both, so nothing rests on colour |
| No map this year (added 2026-12-07) | Where a side has no forest map for the year (data.json says missing, or the year is before that side's first map): grey with a cross-hatch. No scrub map: grey with level lines. The legend and the note under the map say this means not mapped, not no forest. In 1900 the whole Swiss side is cross-hatched and both sides carry the scrub lines |
| Border (added 2026-12-07) | A dark dashed line between France and Switzerland, from the side masks, with each country's name at the middle of its part of the map |
| Marks | "You" (red ring, with a line for the way the bird faces), Col de Balme (the scene's origin), a 1 km scale bar, N arrow, a cursor with its height read out below the map |
| Drop | The bird goes to the spot at the terrain height there, keeping its heading. The map closes, the camera zooms in and flies from the old view down to the bird in 3.5 s, rising in an arc to clear the ridges. With prefers-reduced-motion: a cut |
| Clock | Pauses while the map is open; on close it plays again only if it was playing. Already paused stays paused |
| Opening shot | The map can open during it. That ends the opening shot: the clock stays paused while the map is open and starts when it closes |
| Future question | The map does not open while the future question is up, so the choice and its 30 second wait are not disturbed |
| Keys | Keys pressed inside the map stay there: the bird does not walk and Space, Z and B do nothing behind it |

Look settings in `config.js` under `map` (grid size, contour steps, scale bar length, cursor steps, flight time and arc). Opening the map takes about 35 to 90 ms on the M3 Pro (the relief is worked out on the first open only).

Tested 2026-12-04, headless Chrome on the M3 Pro, 1440 x 900, `?debug`, port 8831:
- M during the opening shot opens the map, the clock stays paused for 3 s, Escape closes it and the clock starts.
- Year 2023, Map button: the clock held its year while the map was open. Clicked a forest-edge spot on the French side (open ground, forest within 40 m, aimed at x -1120, z 740, 1,858 m; landed at x -1132, z 739, 1,865 m: one screen pixel on the map is about 13 m). Bird height equals the ground height there. The clock played again on close. After 5 s the flight was over, zoom 0, camera 3.1 m from the bird and 0.4 m above the slope.
- Space to pause, M, arrows and Shift+arrow, Enter: the bird moved 100 m east and 250 m south, the clock stayed paused. With reduced motion emulated there was no flight, the camera was at the bird at once.
- A drop far outside the map clamps to the corner of the walkable area.
- At 2027 with the future question up, M does not open the map.
- No script errors (one 404 for favicon.ico).
- Screenshots: `research/findings/2026-12-04-map-pick-open.png`, `research/findings/2026-12-04-map-pick-after.png`.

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
| Forest | 1863 (reconstructed), 2023 (measured) | 1863 derived by us (placeholder; Caitlin, 2026-12-08), then 1982, 1995, 2007, 2016 (measured, BFS Arealstatistik; Caitlin, 2026-12-03) |
| Scrub | 2023 only (measured; earlier years missing) | 1982, 1995, 2007, 2016 (measured, BFS Arealstatistik; Caitlin, 2026-12-02) |

In `config.js`: `forest: { fr: [1863, 2023], ch: [1863, 1982, 1995, 2007, 2016] }`, `scrub: { fr: [2023], ch: [1982, 1995, 2007, 2016] }`. The Swiss side stays on one method (Arealstatistik) for both layers and does not switch to swissTLM3D 2023, which is in `data.json` but made a different way.

After a side's last map, that map is held and labelled placeholder (`holdAfterLast: true`, Caitlin, 2026-12-02). The held labels (`hud.js`):
- Before the newest map year of any layer (2017 to 2023 on the Swiss side): "2016 map held; the 2023 map uses a different method and is not used". The later map is found in `data.json` (`laterUnusedMap` in `vegetation-layers.js`); "uses a different method" is said when its sources differ from the held map's. With no later map in `data.json` it reads "later years not mapped".
- After the newest map year: "2023 map held, future not mapped" (or "2016 map held, future not mapped").

**How a year is drawn.**
- On a data year (the whole calendar year, so 2023.0 to 2023.99) each side matches its map exactly.
- Between two maps, each plant that differs grows in or shrinks away at a steady rate across the whole gap (Caitlin, 2026-12-03). Its size is the share of the gap that has passed: a tree that is on the 2023 map but not the 1863 one is about a quarter grown in 1900, half grown around 1943 and full size in 2023. Plants that are on both maps stay full size. No setting: the rate follows from the two map years. Labelled "placeholder transition, years between not mapped". Works the same in every distance band.
- Tested 2026-12-03 with `?debug`, French forest close up (1863, 1900, 1950, 1995, 2022, 2023) and Swiss scrub (1982, 1985, 1989, 1995, 2020, 2023): exact on map years, smooth between. Young trees read as saplings, not litter, in those views. Watch: on long gaps every new plant is the same size in a given year, so a stand looks even-aged; on the Swiss snowy slope a few half-grown shrub cards show around 2020. Screenshot: `research/findings/2026-12-03-vegetation-linear-growth.png`.
- The French forest grows between two maps made by different methods (1863 BD CARTO État-major, position error RMS 41 to 95 m, S273; 2023 OCS GE), so part of the change may be the mapping, not the trees. The About drawer says so, and that the change is part people leaving the pastures, part warming.
- Before a side's first map and after its last, each track has a rule (`vegetation-layers.js`): bare ("no data"), the map held (`holdBeforeFirst`, `holdAfterLast` in `config.js`), or an assumption from `data.json` (`scrub_timeline`). See "Every year, 1850 to 2100" below.

## Every year, 1850 to 2100 (added 2026-12-07)

Caitlin (2026-12-07): the land changes every year on both sides. Real maps where they exist; labelled assumptions elsewhere; gradual change between. What each side shows (the top-right key says the same in words, with the status):

| Years | Forest, French | Forest, Swiss | Scrub, French | Scrub, Swiss |
|---|---|---|---|---|
| 1850 to 1862 | 1863 map held back (placeholder) | 1863 forest derived by us, held back (placeholder) | 2023 map scaled by the Swiss curve, "derived from the Swiss series" (placeholder) | held at about 87% of the 1982 map, 53% near the col (placeholder) |
| 1863 to 1959 | 1863 map, then growing to 2023 (placeholder transition) | 1863 forest derived by us, then changing to the 1982 map (placeholder transition) | as above | as above |
| 1960 to 1981 | as above | as above | as above | growing to the 1982 map (placeholder) |
| 1982 to 2016 | as above | maps, growing between | as above | maps, growing between |
| 2017 to 2022 | as above | 2016 map held | as above | growing from the 2016 map (placeholder) |
| 2023 | 2023 map | 2016 map held | 2023 map | growing (placeholder) |
| 2024 to 2026 | 2023 map held | 2016 map held | growing from the 2023 map (placeholder) | growing (placeholder) |
| 2027 to 2100 | held, plus young trees (a possible future) | held, plus young trees | growing, the same in both futures (a possible future) | growing, the same in both futures (a possible future) |

- The rules and every number are in `data.json` (`scrub_timeline`) and `data/methods.md`; the rasters (`world/exports/vegetation/scrub_<side>_<before|after>_<grid>.png`) say the year each cell's scrub is full grown. Made by `data/scripts/scrub_timeline.py`.
- Each plant carries four numbers for the shader: its map bits, its side, its full-grown year before the first map and after the last. It grows over `vegetation.assumedGrowYears` (5, a look choice) up to that year, so a data year still matches its map exactly.
- In new scrub above 2,300 m (`scrub_timeline.caps.alder_dense_max_m`) no green alder is drawn (`shrubs.denseOnlyBelowCap`); rhododendron or juniper instead.
- Young climbing trees skip spots where new scrub grows (`tree-climb.js`).
- The map shows assumed scrub with rings, mapped scrub with dots, and hides legend lines for fills not used that year. The grey "no scrub map" and "no forest map" hatchings no longer appear in any year (kept in the code for a side with no map and no assumption). Swiss forest before 1982 is drawn lighter with broken lines (`forestDerived`).
- The About drawer's scrub paragraph (`#scrub-about`, `hud.js` renderScrubAbout) is filled from `data.json`.
- The Swiss forest before 1982: see "Swiss forest before 1982, derived by us" below.
- Tested 2026-12-07 headless (Chrome, Metal, 1400 x 900 at device scale 2, `?debug`): labels for every listed year on both futures, screenshots at 1850, 1900, 1950, 2000, 2050 and 2100 and the map at 1850 and 2100 in `research/findings/2026-12-07-land-1850-2100/`. Shrubs placed: 507,243, of which 121,503 (24%) only from the growth after the last map; scrub placing takes about 0.5 s. Frame rate at the test view 49 to 60 fps headless (not an integrated-graphics number; check on the crit laptop with `?fps`).

**Distance bands (added 2026-12-02, for the frame rate inside the forest).** Each band fades into the next with a screen-door dither: the band going out keeps the low half of a fixed pixel pattern, the band coming in the high half, so every pixel is drawn exactly once and there is no see-through gap.

| | Full model | LOD1 (`*_lod1.glb`, about 2,350 triangles) | Far card |
|---|---|---|---|
| Trees | to 30 m, dither to 40 m | 40 to 110 m, dither to 140 m | from 140 m |
| Shrubs | to 60 m, dither to 90 m | none | from 90 m |

- Far cards: one upright quad turned toward the camera, showing whichever of the two side pictures (`file` from local +z, `file_90` from local +x) was taken closest to the view, mirrored from behind. Scaled with the variant it stands in for (cards are drawn from variant _1). The world builder suggested a fixed two-quad cross; it was built and measured, and on the M3 Pro it cost far more than it gave (wide view 47 fps against 60, because hundreds of thousands of far plants doubled their triangles), so the facing card is used. The cross can return for close cards only if Caitlin prefers its look.
- Juniper: the flat top card (`file_top`), lying on the slope and raised 5 cm, set by `shrubs.flatCards`. Its side view is a 0.4 m dark strip.
- Shrub cushions are gone wherever a species has a card (all three now). The cushion stays as a fallback for a species without one.

**Plant light (look choice, `vegetation.simpleLighting: true`).** The plants' foliage shading was most of the frame inside the forest at Retina pixels. With it on, plants use Lambert shading plus the sky's light as a fixed colour from above and below, measured once from the scene's sky, and a sky sheen on leaves seen edge-on worked out like the full shading. Side by side the result is within a few percent in brightness; the sun's glint on leaves is gone and leaves read a little flatter. `false` brings the old shading back.

**Projected natural forest limit (added 2026-12-02, Caitlin approved).** After today, on the chosen future only, a faint pale dashed line on the ground along the top edge of the FOEN model's "forest possible" area for 2070-2099 (strong action: RCP2.6, model DMI_HIRHAM_ECEARTH_EUR11; business as usual: RCP8.5, CLMCOM-CCLM5_HADGEM_EUR44), Swiss side only. Period, pathway, model, status and sources come from `data.json` (`timberline_projections`). Never colour alone: the line carries an on-screen label ("Projected natural forest limit, RCP2.6") and the top right line reads "Projected natural forest limit 2070-2099, RCP2.6 (FOEN model ...), Swiss side: where climate would allow forest, with people and shrub forest left out of the model; not where trees stand [projected]". The model leaves out people (grazing, cutting) and shrub forest (S260), so the line cannot be read as what climate alone did to the forest we show. It fades in from today to 2070; that timing is a placeholder and is labelled "placeholder timing". Trees do not move. Line width, pattern, colour and opacity: `config.timberline` (look choices; since 2026-12-08 a thin line, not a 10 m band). The edge follows the 10 m mask, smoothed by a 3 x 3 average; edges along the French border are left out. Which raster classes count as "forest possible" for a period (that period's class and every earlier one) rests on reading the classes as nested bands: our reading, supported by their heights, not stated by BAFU in what we read (`data/methods.md`).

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

## Swiss forest before 1982, derived by us (added 2026-12-08)

Caitlin (2026-12-08, option A): the Swiss forest before 1982 is built from the French change since 1863, run backwards from the Swiss 1982 map by height and slope direction, plus every spot the 1879 Siegfried map shows as forest. Labelled "derived by us", status placeholder. Method and numbers: `data/methods.md`; data: `data.json` `forest_timeline`; masks `world/exports/vegetation/forest_ch_derived_1863_<grid>.png` (made by `data/scripts/swiss_forest_before_1982.py`).

**Route.** The derived map is a driving map for 1863 on the Swiss forest track: `drivingYears.forest.ch` starts with 1863 and `holdBeforeFirst.forest` includes `'ch'`. `data.json` has no real Swiss map for 1863 (`vegetation_layers` keeps listing only real data years), so `vegetation-layers.js` takes the map from `forest_timeline.sides.ch.derived_map` instead and marks the step `derived: true` with its `words`. A small code change (about ten lines): the earlier note said a driving year or a timeline block would need none, but a driving year needs a real `vegetation_layers` entry, and the `grow` rule can only remove cells of the first map, never add the Siegfried-only forest. Everything else (bits, shader, gradual change, held back) works unchanged.

**What the visitor reads** (top right, `hud.js`; draft words for Caitlin):

| Years | Swiss forest line |
|---|---|
| 1850 to 1862 | "1863 forest derived by us from the French 1863 to 2023 change, plus forest the 1879 Swiss map shows, held back; earlier years not mapped [placeholder]" |
| 1863 | "1863 forest derived by us from the French 1863 to 2023 change, plus forest the 1879 Swiss map shows [placeholder]" |
| 1864 to 1981 | "changing from the 1863 forest derived by us from the French 1863 to 2023 change, plus forest the 1879 Swiss map shows [placeholder] to the 1982 map [measured]; years between not mapped [placeholder transition]" |

The map draws that forest lighter with broken lines and its legend line says what it is. The About drawer has a paragraph (`#forest-about`, `renderForestAbout`) filled from `forest_timeline`. Credits add "Siegfried map, ©swisstopo" (licence for this layer still to confirm; manifest `forest_derived_ch.licence_note`).

**Tested 2026-12-08** (headless Chrome 158 over CDP, Metal, 1400 x 900 at device scale 2, `?debug`, port 8794, stopped after): no script errors; HUD lines for 1850, 1862, 1863, 1864, 1900, 1950, 1981, 1982, 1983, 2000 as in the table above; the About paragraph fills; the map legend at 1850 and 1950 shows the derived forest line and no grey "no forest map" hatching. Screenshots in `research/findings/2026-12-08-swiss-forest-before-1982/`: the fixed view of `2026-12-07-land-1850-2100` (`scene-<year>.png`: 1850, 1900, 1950, 1982, 2000; it looks into the French valley, so the Swiss forest is out of sight there), a Swiss view (`scene-<year>-swiss-close.png`, bird at x 2700, z -1500, zoom 0.15: 1850, 1900, 1950, 1982), `map-1850.png`, `map-1950.png`, and `compare.png` (1982 forest kept in green, removed in orange, Siegfried forest in blue). Area by year with the engine's rule: 200.8 ha to 1864, then steadily to 213.9 ha in 1982, no jump; on the map (half-grown rule) the changing trees all flip together around 1923, as on the French side.

## Young trees climbing (added 2026-12-07, Caitlin approved)

After today, on the future the visitor chose, scattered young trees appear above today's forest edge and creep uphill. Status **scenario**, shown as "a possible future". The pace, start year, end year and the limit masks that cap the climb all come from `data/data.json` (`treeline_climb_scenario`: 10 m per decade from 2023, S16 with S51 and S200). Nothing in the code holds those numbers.

**The rule** (`src/tree-climb.js`, on the 10 m grid):
1. The start edge is the forest the scene shows in the start year (2023): the French 2023 map (IGN OCS GE), and on the Swiss side the 2016 Arealstatistik map held to 2023 (Caitlin, 2026-12-07). `data.json` `start_from` says this per side, and the gap check in `data/methods.md` now uses the same Swiss 2016 edge. The held map is read with `config.js` `vegetation.holdAfterLast`, the same rule the scene draws the forest by.
2. Each open cell finds its nearest start-forest cell and how far it stands above it.
3. Young trees can grow there if the cell is 0 to (pace x years to the end year) metres above that forest, no mapped forest stands higher within `openUphillM` (clearings and villages below the forest stay open), it is below the chosen future's forest limit on its side (Swiss: BAFU masks; French: derived masks), and its ground is allowed.
4. A tree appears in the year the front reaches its height (start year + height above the forest / pace), but never before today (`meta.today_year`): a tree the front passed between 2023 and today starts from nothing just after today. Then it grows steadily to its full young size over `growYears`. Before today, or with no future chosen, none are drawn. One rule in `main.js` (`climbFuture`) decides this for the scene, the HUD and the map.
5. Ground kept free: today's glaciers and removed human features (`changes_core_10m`, values 2 and 1) and slopes over `maxSlopeDeg` everywhere; near the pass also scree, rock, water, built ground and snow or glacier from `ground_near_1m`. Outside the near box there is no rock, scree or water map, so only the slope limit stands in for rock there.

The held 2023 forest is unchanged. Same species split and distance bands as the forest. Drawn by `vegetation.js` as a third layer named `climb` (shown as "young conifer", "young larch" in `?fps`), with its own size rule in the shader (`CLIMB_GLSL`). Names: `climb` in code, "young trees" in words on screen.

`createTreeClimb` runs the steps above as short functions: `loadCapsAndChanges`, `readStartForest`, `nearestSeed` and `maxWithin`, `placeYoungTrees`, `makeShownAt`.

**Look choices** (`config.js`, `vegetation.climb`):

| Setting | Value | Note |
|---|---|---|
| `edgeDensity` | 0.5 per 10 m square (about 50 a hectare) | Forest is 2 per square |
| `frontDensity` | 0.1 per 10 m square | Thins steadily from the edge to the highest the front gets |
| `patchM`, `patchCut` | 60 m blobs; cut-off 0.45 on a 0 to 1 noise | Patchy, not a wall. Higher leaves more ground open; the noise bunches near the middle, so the open share is not exactly 45% |
| `maxReachM` | 400 m | Only this close to the forest they climb from |
| `openUphillM` | 60 m | No young trees where mapped forest stands higher this close |
| `maxSlopeDeg` | 40 degrees | Matches the French rock rule |
| `youngShare` | 0.45 of the top ground band's measured heights (`tree_heights_m`, above 2,100 m) | Full young height about 4 to 6 m |
| `growYears` | 50 | Seedling to full young height |

**Counts:** 8,526 young trees in all (4,381 conifer, 4,145 larch). Strong action: 6,138 French side, 2,115 Swiss side. Business as usual: 6,138 French, 2,388 Swiss. Unchanged on 2026-12-07 (the scene already started from the Swiss 2016 map). The French count is the same in both futures because no young tree there gets near either derived limit by 2100, as the data scientist found; on the Swiss side the RCP2.6 limit stops some trees. Placed in about 120 to 150 ms.

**The two forest limit lines** (`src/timberline.js`, look in `config.js` `timberline`):

| Line | Look | Tag on the line | Status word |
|---|---|---|---|
| Swiss side, FOEN projection (`timberline_projections`) | Dashes, 3 to 2 dash to gap, repeating about every 34 screen pixels (`projected`) | "Projected natural forest limit, Swiss side, RCP2.6 (dashed)" | `projected` |
| French side, derived by us (`treeline_climb_scenario.caps.<future>.fr`) | Round dots 2.2 to 3.5 px across, repeating about every 15 screen pixels, drawn 1.4 times stronger (`derived`) | "Forest limit, French side, RCP2.6 (dotted): derived by us from the Swiss model; not published" | `scenario` (from data.json; the manifest still marks it as awaiting Caitlin) |

Same pale colour and fade-in timing for both. Both are thin lines draped on the ground (see "Ground line fix" and "Polish round" below). The pattern sizes in metres are halved or doubled as needed so the pattern repeats about every `patternPx` on screen at any distance. The French entry's mask, period, first year, pathway, model and status are read as named fields from `data.json` (written by `data/scripts/treeline_climb.py`); nothing is read out of a file name.

**Tags.** One per line shown. Each sits on the part of its line nearest the bird **that is in view** (every segment is checked, every 10 frames), so a tag shows whenever any part of its line is on screen; before, the nearest part was often behind the camera and the tag stayed hidden. Fully readable once the line is a third faded in (`TAG_FADE_SPEED`). Since 2026-12-08 a tag never covers the HUD (corner, key, event card, bottom line) or the other tag: it moves down past them by up to `TAG_MAX_SHIFT_PX` (70 px), and is hidden when that is not enough, when its point is within `TAG_EDGE_PX` (40 px) of the window's edge, or when its point is under the HUD (`tagSpot` in `main.js`). The status word is in each tag. Since 2026-12-08 the in-view points are tried nearest the bird first, and a point is skipped when the ground rises above the sight line from the camera to it (`hiddenByGround`, 24 samples, 1.5 m margin), so a tag no longer floats over a hillside with no line in sight.

**About drawer.** A paragraph filled from `data.json` (`hud.js`, `renderClimbAbout`): the pace study (`rate_study`, S16), our chosen low and high, 3.5 to 15 m per decade (`range_is`, `range_studies`, S296 and S51), the faster published paces we do not use and why (`faster_published`: S302, S16, S297; `faster_not_used_because`), the French side caveat (`french_side_caveat`, S200: the forest line fell 69 m on average across Haute-Savoie from 1994 to 2007, a regional average, and the study says tourism may be the cause), and that dashed is the Swiss projection and dotted the French limit derived by us. No number or source ID is typed in `hud.js` or `index.html`; they come from `data.json`. The young-trees line top right names the pace study too.

**The map** shows young trees after today on the chosen future, by the same half-grown rule as forest and scrub, as pale green flecks with small triangles. The young trees are sparse, so the map marks a 10 m square when a grown young tree stands in it or next to it. At the map's scale the triangles only read on larger patches.

**Tested 2026-12-07** (headless Chrome 158, Metal, Apple M3 Pro, 1440 x 900, `?debug`, port 8843):
- Loads with no script errors (only the favicon 404).
- Swiss spot (x 61, z -1671, about 2,050 m) and French spot (x -1316, z -503, about 2,060 m), years 2023, 2030, 2060, 2100, both futures. Within 250 m: none in 2023; about 22 in 2030 at under 1 m; about 150 in 2060 at about 2 m on average (up to 4.6 m); about 195 in 2100 at about 4.5 m (up to 6.2 m). A higher Swiss spot (x 2120, z 103) shows 60 of 93 trees under strong action and all 93 under business as usual: the cap works.
- HUD lines, the limit tags and both futures read correctly; the young-trees line is hidden before today.
- Map at 2023 (none), 2060 and 2100 on both futures; the clock stays paused while it is open.
- Frame rate at 1x pixels: 60 fps in the Swiss views, 47 to 60 in the French scrub view. At 2x pixels, the same camera with and without young trees: wide view 28 and 27 fps, Swiss edge 60 and 60, French edge 35 and 35. The young trees cost nothing measurable; the low wide-view number at 2x was there before them and should be checked on Caitlin's Mac.
- Screenshots, 2023 left and 2100 right: `research/findings/2026-12-07-climbing-trees-swiss.png`, `research/findings/2026-12-07-climbing-trees-french.png`.

**Tested 2026-12-07, after Caitlin's corrections** (headless Chrome through playwright-core, Metal, Apple M3 Pro, 1400 x 900, `?debug`, port 8847, stopped after):
- Loads in about 4 s with no script errors (only the favicon 404). Young trees placed in about 150 ms, counts as above. The earliest young tree appears at 2026 (today), so none is partly grown at today.
- 2060 and 2100, both futures, bird 120 m before the Swiss line and 120 m before the French line near the pass: the young-trees line names Frei et al. 2023 and S16; the forest limit line names dashed (Swiss, `projected`) and dotted (French, `scenario`); both tags show with opacity 1 and their status word, placed clear of each other and of the key. At 2026.5 the lines are almost invisible and the tags faint, by the fade.
- Lines seen from a placed camera: the French line draws as round dots, the Swiss line as dashes; they meet at the border and look different at a glance.
- Map at 1900 (no future), 2100 strong action and 2100 business as usual: in 1900 the Swiss side is grey cross-hatched (no forest map) and both sides carry the grey scrub lines; the border is a dark dashed line with France and Switzerland named; young trees only in 2100. The clock stayed paused while the map was open.
- The About drawer paragraph reads from `data.json`: the pace study, the 3.5 to 15 m per decade range with S296 and S51, the French caveat with S200, and dashed versus dotted.
- Not tested this round: frame rate, reduced motion, screen reader.

**Ground line fix (2026-12-08).** Caitlin saw pale cream flat squares on the ground at the col in 2050 and 2100. Cause, found by hiding layers one at a time with `?debug`: the forest limit lines themselves. Each was a 10 m wide unlit pale strip, cut into 24 m dashes or 8 m dots, laid as loose 10 m pieces with the pattern restarting on every piece, so close up it drew as flat pale tiles and squares (small closed loops of the edge became squares). Hiding only `timberline.group` removed every patch. Fix in `src/timberline.js`:
- The edge pieces are joined into long lines first, so dashes and dots run on evenly along them.
- The line is drawn in the shader as a thin line in the middle of a 16 m strip (`footprintM`) laid on the ground every 2 m (`stepM`), 0.3 m up (`liftM`): `lineM` metres wide close up, never thinner than `linePx` screen pixels far away, never wider than `maxLineM` plus `maxLinePerKmM` per km of distance.
- Dashes 3 m with 2 m gaps, dots 0.4 m across 1.4 m apart; further away the pattern doubles until it is at least `patternPx` long on screen (26 px for dashes, 12 px for dots, set per line in `config.js`, so a dash is always several times longer than a dot). Since 2026-12-08 each dot is drawn round on screen: the shader turns the ground offset into screen pixels (from how the ground position changes from pixel to pixel), so a dot on a slope seen side on no longer smears into a short dash. Its radius stays between `dotRadiusPx` (1.6 and 4.5 px).
- Where a pixel covers more than the line (ground seen almost edge on) the line is dimmed rather than spread, and where the ground is seen nearly edge on (over a crest) it fades out (`edgeOnFade`), so it never smears into a long pale shape.
- Colour `#ece8da` at opacity 0.6, a little less bright than before. Tags, statuses and fade timing are unchanged.

Not fixed, separate: a pale ground-detail tile on cliff faces near the French line at about x 611, z 742. It is there in 2000 too and goes when ground detail is hidden, so it is not the forest limit.

**Tested 2026-12-08** (headless Chrome through playwright-core, Metal, Apple M3 Pro, 1400 x 900 at device scale 2, `?debug`, port 8792 for after and 8793 for before, both stopped after): the fixed view at the col heading south-west at 2050 and 2100, both futures; close-ups at 2100 business as usual near a Swiss line (x -621, z -660, from the bird and from a little higher) and a French line (x 84, z 2279, from below and from 8 m up). No script errors (only the favicon 404); 57 fps at the last close-up. Before and after shots: `research/findings/2026-12-08-ground-line-fix/` (`scene-<year>-<future>-before.png` / `-after.png`, `close-<spot>-2100-usual-before.png` / `-after.png`).

**Polish round (2026-12-08, Caitlin approved three fixes).**

| Problem | Cause | Fix |
|---|---|---|
| Close up, the Swiss dashed line read as a solid line | Dash sizes were in metres and only grew with distance. A line 8 m from a low camera puts one 3 m dash across most of the picture, so a single dash looked like a solid line. | The shader now picks the pattern size from how many metres one pixel covers along the line (`pxAlong`), halving or doubling the metre sizes until the pattern repeats about every `patternPx` on screen (34 px dashes, 15 px dots). Between two sizes it blends over a short range, so there is no hard seam (`markAt` in `timberline.js`). |
| The French dots were faint and few | Same cause (dots 1.8 m apart, so only one or two in a close view), plus small dots (1.6 px radius) at the same opacity as the dashes, and grass blades in front hid them. | Dots repeat every 15 px, radius 2.2 to 3.5 px, drawn 1.4 times stronger (`strength`). The line is at least `linePx` wide on screen measured across it, so at a low angle it stays a line. For hiding only, the line counts as `throughGrassM` (0.8 m) nearer the camera, so short grass in front no longer hides it; hills still do. Still capped at `maxLineM`, so no tiles. |
| A tag sat over the year and height | Tags only kept clear of the key and each other, and a point at the very edge of the picture still got a tag, clamped into the window. | See "Tags" above. |
| An old event card stayed after a jump | Each frame showed the latest event passed since the last frame. A jump from 1900 to 2100 passes every event, so the 2027 card showed at 2100 and stayed for 7 s. | Only events within `eventWindowYears` of the current year are shown, and a card from outside that window is cleared (`hideEvent` in `hud.js`). Loops back to 1850 clear it too. |

**Tested 2026-12-08, polish round** (headless Chrome through playwright-core, Metal, 1400 x 900 at device scale 2, `?debug`, port 8851, stopped after; opening shot left to finish before setting years). No script errors (only the favicon 404). 2100 business as usual: Swiss line close (bird x -621, z -665) and mid (20% zoom), French line close (bird x 218.3, z 212.2) and mid (bird x 89.7, z 2273.3, 12% zoom); the col view at 2050 and 2100 shows no pale tiles. In the French close-up the Swiss tag is now hidden (its point was under the corner); before it sat at 55, 70 over the year. Jump 1900 to 2100: card empty after (before: "2027 French TMB towns plan..."). Playing across 2027 at normal pace still shows the 2027 card. Grass still partly hides the line when the bird stands in tall grass and looks across it at a low angle. Shots: `research/findings/2026-12-08-polish/` (`line-<side>-<close|mid>-2100-usual-before.png` / `-after.png`, `tags-french-close-2100-usual-*.png`, `jump-1900-to-2100-*.png`, `check-col-<year>-usual-after.png`).

**How visible it is.** On the Swiss side, seen across an open slope, a thin scatter of small dark conifers appears on bare ground by 2100. On the French side the band above the forest is mostly green alder scrub, so the 4 to 6 m young trees poke out of the scrub and are hard to tell apart from it. From the wide view they are not visible. The two futures look the same in the trees almost everywhere; the difference is in the limit lines.

**Fix round (2026-12-08, after the checker and code review of `land-1850-2100`).**
- About and HUD wording now comes from `data.json`: our pace range against faster published paces, the regional and hedged French caveat, the borrowed 1960 start year (Swiss dates missing, Balme still grazed), "the one study we found" (S308) and the Siegfried tracing spill caveat.
- Map dialog: wider (`min(1180px, 96vw)`), the legend sits beside the map from 1000 px wide, so nothing is cut off at 1400 x 900. New legend line and pattern for held forest (`forestHeld`). The derived-forest legend line (`#legend-forest-derived`) is filled from `forest_timeline` by `fillMapLegend`.
- `ground-types.js` uses `loadMaskBytes` from `masks.js` and named near-box constants.
- Tag placement skips points hidden by the ground (above). Dots drawn round on screen (above).

**Tested 2026-12-08** (headless Chrome through playwright-core, Metal, 1400 x 900 at device scale 2, `?debug`, port 8813, stopped after): no script errors (only the favicon 404). Each limit line drawn alone (the other hidden) at 2100, both futures: the Swiss line reads as long dashes close up (bird at x -621, z -665) and from 20% zoom; the French line reads as separate round dots close up (bird at x 218, z 212) and as a row of dots from 12% zoom (bird at x 90, z 2273). The map dialog fits at 1400 x 900 (no scroll) in 1850, 1950 and 2100. Shots: `research/findings/2026-12-08-final/`.


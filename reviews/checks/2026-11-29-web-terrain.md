# Check: web scene on the real Col de Balme terrain (gate 3)

**Result: FAIL** (1 blocker, 8 should fix, 9 minor)

Branch `world-balme`, uncommitted changes in `web/` plus new `web/src/terrain.js`. Checked 29 Nov 2026 against the files only. Nothing was changed in the repo.

The scene loads fast, has no script errors, the clock, slider, future dialog, history markers and Z zoom all work, and the HUD height matches the height grid. Every number in the panel carries its status tag. The blocker: past about 1.25 km from the pass, the coarse far mesh pokes up through the walkable ground, so the bird walks inside the hill in about 1 spot in 8.

## Findings

| # | Item | File and line | Problem | Severity |
|---|---|---|---|---|
| 1 | Bird inside the visible ground away from home | `world/exports/terrain.glb` (`terrain_far`), `web/src/terrain.js` 87-95 (bounds) | The bird may walk anywhere in the 8 km core grid. Outside the 2.5 km near patch, `terrain_far` (40 m cells, tucked only 6 m under the core) shows above `terrain_core` in 42 of 364 test spots, by up to 26 m (worst near x 2850, z -1150). The bird follows the core height, which is right, so it ends up under the drawn surface. Example: x 2950, z 25, ground 1,959 m, far mesh drawn at 1,981 m. Inside the near patch the bird sits on the mesh (median 3 cm, max 30 cm). Fix belongs either in the glb (cut the far mesh where core covers it) or in the bounds (keep the bird inside the near patch) | blocker |
| 2 | "In the trees" with no trees drawn | `web/src/hud.js` 41 | The bird line still compares against the placeholder treeline, but trees are no longer drawn. Seen on screen: "You are at 1,923 m. In the trees. Not your ground." on open ground, and at 2100 business as usual "You are at 2,211 m. In the trees." at the pass. The screen claims a forest the scene does not show | should fix |
| 3 | Panel shows treeline and snowline numbers that the world no longer draws | `web/src/hud.js` 4-10, `web/src/main.js` 122-123 | Treeline and Snowline rows are labelled placeholder, which is honest, but nothing in the scene matches them and the legend no longer explains them. A viewer cannot tell they are not drawn | should fix |
| 4 | Banner understates what is placeholder | `web/index.html` 24 | "Habitat band and future numbers are placeholders" reads as if past treeline, snowline and trail are real. Every value in `data/data.json` `years` is a placeholder, past and future | should fix |
| 5 | Banner photo dates incomplete | `web/index.html` 24 | "The far mountains show the 2023 and 2025 photos." Per `world/exports/terrain_heights/info.json` `data_editions`, 22-24 Aug 2023 and 25 Jun 2025 are the IGN flights at the pass; the Swiss side uses SWISSIMAGE 2017 to 2023 tiles. The far range is not dated by flights at the pass. It also does not say plainly that this is today's ice and forest shown in every year, including 1850 (decision 2026-11-29 asks for photo dates on the far mountains) | should fix |
| 6 | IGN credit missing the update date | `web/index.html` 57 | Licence Ouverte 2.0 requires the source and "the date of the most recent update of the reused Information" (licence text, read 29 Nov 2026). On screen: "IGN (Licence Ouverte 2.0)" with no product or date. `credits.json` has them (RGE ALTI edition 2020-10-15, BD ORTHO 2023 and 2025) | should fix |
| 7 | OpenStreetMap credit missing the ODbL | `web/index.html` 57 | OSMF attribution guidelines: the credit must make clear the data is under the Open Database License, with a way to reach licence details. On screen: "Map data © OpenStreetMap contributors." No ODbL, no link. `credits.json` says ODbL. "Map data" is also loose: OSM is only used for the masks and the pass location | should fix |
| 8 | Banner hidden by panel and credits on smaller screens | `web/style.css` 6-14, 66, 71-75 | At 1024 x 768 the panel and credits cover both ends of the banner, cutting off "placeholders". At 1280 x 720 the panel covers 36 px of it. The banner is the main honesty label | should fix |
| 9 | Height grids load without a check | `web/src/terrain.js` 20-23, 65 | `loadGrid` does not check `response.ok`. A missing `.u16` file would be read as an HTML error page and give wrong heights with no warning. If any load fails, the loading message stays up forever with no error text | should fix |
| 10 | Bird height has no status | `web/src/hud.js` 35, 39 | "You are at 2,202 m" is shown with the band's status tag only. The height comes from IGN/swisstopo elevation (measured), except where today's tracks were removed and the ground refilled, which `info.json` calls "an estimate, not measured" (changes value 1). The code comment calls it "real" without that caveat | minor |
| 11 | Credits text too small | `web/style.css` 73 | 10 px text. Contrast is fine (about 8:1 over the scene), but 10 px is hard to read; 12 px is a common floor | minor |
| 12 | Credits hard-coded, not read from the data | `web/index.html` 57, `web/src/terrain.js` 101 | `terrain.credits` is returned from `info.json` and never used; the same text is typed into the HTML, so the two can drift | minor |
| 13 | Bird size is an unsourced fact in `web/` | `web/src/config.js` 14, 16 | "A rock ptarmigan is about 35 cm long". Research has 31 to 35 cm (S72) or 38 cm (S74), not re-checked, avian review says use a range. Not shown to the viewer, but it is a fact without a source in code | minor |
| 14 | Habitat band tint covers the whole 36 km world | `web/src/terrain.js` 72-74 | The amber band is painted on every slope between 2,100 and 3,200 m out to the far range (Swiss and Italian slopes, glaciers). It is placeholder-labelled, but it reads as if the bird's ground is everywhere at that height | minor |
| 15 | Unused files and import | `web/src/slope.js`, `trees.js`, `massif.js`, `trail.js`, `traces.js`; `web/src/main.js` 5 (`metaNumber`); `web/src/data.js` 45-49 | None of the five files is imported any more. `metaNumber` is imported and never called | minor |
| 16 | Unused and stale data fields | `data/data.json` 4, 8-17, 28; `data/README.md` 12, 59; `data/methods.md` 14 | `meta.elevation_offset_m` and `meta.slope_top_m` (stand-in slope) are no longer read. `meta.notes` still says "SPIKE MODE ... round stand-ins", `meta.updated` is 2026-11-23 | minor |
| 17 | `web/README.md` out of date | `web/README.md` whole file | Still describes the stand-in slope, trees, white snow, brown trail, `slope.js` and friends, "every number there is a placeholder", and old test notes. Credits section has no terrain data credits | minor |
| 18 | Older gaps against the decision log (not new in this change) | `web/src/clock.js` 2, `web/index.html` 6, 41-46 | Clock comment says "never loops" (decision: loops to 1850). Year slider is visible (decision: hidden demo key). No 30 second auto choice at 2026. Page title still "Ptarmigan spike". Event for 1821 is before 1850 and never shows. `favicon.ico` 404 is the only console error | minor |

## Honesty check

| Question | Finding |
|---|---|
| Single weather event used as evidence? | No |
| Overstated certainty? | Yes, in two places: "In the trees" on ground with no trees (item 2), and the banner implying past numbers are real (item 4) |
| Regional mixed with local without saying so? | The far range shows today's ice and forest in every year; the banner says photo dates but not "today's, in every year" (item 5). Band tint spreads a local placeholder over the whole region (item 14) |
| Projections name their study? | No study yet; the dialog says "Both futures use placeholder numbers. No study is linked yet." and the pathway reads "(not yet sourced)". Honest |
| Placeholders visible as placeholders? | Yes in the panel: every row and the bird line carry a dashed PLACEHOLDER tag. "A possible future" shows for the restored trail scenario |
| 2,191 m vs 2,202 m | The HUD reads 2,202 m at the start, which matches the grid at the pass marker. Nothing in `web/` labels 2,191 m at the origin. Correct per the terrain README |

## Credits against the licences

| Provider | Requirement (source, read 29 Nov 2026) | On screen | Result |
|---|---|---|---|
| Copernicus GLO-30 | Modified data: "produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA; all rights reserved" (Copernicus Data Space COP-DEM page) | Exact match, plus the liability line | Pass. The liability line was not found on that page; the ESA licence PDF could not be opened (connection refused), so whether it is required is unverified. Keeping it does no harm |
| IGN | Licence Ouverte 2.0: source and date of most recent update | "IGN (Licence Ouverte 2.0)" | Fail, no date (item 6) |
| swisstopo | One of the listed references, "©swisstopo" accepted (swisstopo terms of use page) | "©swisstopo" | Pass |
| OpenStreetMap | Credit "OpenStreetMap", make clear it is ODbL, way to reach licence info (OSMF attribution guidelines) | "Map data © OpenStreetMap contributors." | Fail, no ODbL (item 7) |
| Draco decoder, Three.js | Loaded from jsDelivr; Three.js credited in `web/README.md` only | Not on screen | Not checked further; no on-screen need found |

## Build test results

| Test | Result |
|---|---|
| Load | Loading message shows, then hides. 49.3 MB transferred (glb 33.6 MB plus height grids 15.4 MB), matching "about 50 MB". 1.4 s from the local server; over the internet this will be much longer |
| Console | One error: `favicon.ico` 404. No script errors or warnings |
| Bird on ground, near patch | 91 spots: median 3 cm, max 30 cm from the drawn mesh. Pass |
| Bird on ground, core | 106 spots on the core mesh: median 6 cm; max 7.5 m at a level seam. Grid and core mesh agree exactly where core is on top |
| Bird on ground, far mesh on top | Fail, see item 1. 42 of 364 area samples, up to 26 m |
| Bounds edge | Pushed 1,000 km past each side: clamped to x ±3,950, z -1,950 / 5,950, height still on the grid. Pass |
| Camera under ground | 120 checks (5 bird spots, 4 headings, 6 zoom levels): 1 touching (within 10 cm) at x 1500, z -1500, close zoom, where the far mesh sits above the core. Close to wide glide at the pass: lowest clearance 1.3 m. Walking: camera 0.6 to 1.9 m above the ground |
| HUD height vs grid | 12 readings while running: HUD equals the grid height rounded to the metre every time. My own Python decode of `near_1m.u16` at the pass gives 2,201.8 m, the HUD shows 2,202 m. Pass |
| Clock | Runs about 0.25 years in 3 s (5 years a minute). Pass |
| Year slider | 1902, 2010, 2100 change the values and the band tint. Pass |
| Future dialog | Dragging to 2040 stops at 2026 and opens the dialog; Escape keeps it open; each button sets the future and pathway label; dragging back before 2026 asks again. Pass |
| History markers | Passing 1901 shows "The railway reaches Chamonix DOCUMENTED, Sources: S36"; 2027 shows PLANNED with S22, S23. Pass |
| Z zoom | Close to wide (zoom 0 to 0.998) and back (0.002) in 4 s each. Pass |
| Viewports | 1400 x 900 fine; 1280 x 720 and 1024 x 768 overlap (item 8) |

## What I did not check

- Event wording against sources S22 to S36: unchanged since the 2026-11-23 check and not re-opened this round.
- Safari, a real Mac GPU, slow networks, reduced motion.
- Whether the near-home neutral paint really hides every glacier, forest and building (that is the gate 2 terrain check).

## How I tested

- Read `CLAUDE.md`, `docs/decisions.md`, `world/source/terrain/README.md`, `credits.json`, `info.json`, `git diff web/` and every file in `web/src/`.
- Headless Chrome (puppeteer-core) on http://127.0.0.1:8790/web/index.html at 1400 x 900. For the test only, the browser was served a copy of `main.js` with one added line exposing the scene objects; the repo file was not changed.
- Ground check: rays cast straight down onto each terrain mesh, compared with the bird's height, at a 9 x 9 grid over the walkable bounds, near-patch edges and 80 random points, plus a 400 m grid comparing the far and core meshes.
- Camera check: same downward rays at the camera position after it settled, across spots, headings and zoom levels, and frame by frame through the opening glide.
- Real key presses (Shift+W, A, Z) for walking and zoom; slider set by script with an input event; dialog buttons clicked.
- Licence wording read from the Copernicus Data Space COP-DEM page, the OSMF attribution guidelines, the swisstopo terms of use page and the Licence Ouverte 2.0 PDF (data.gouv.fr).
- Screenshots and scripts are in the session scratchpad, not the repo.

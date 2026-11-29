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

---

## Re-check, 29 Nov 2026 (later): quiet screen, band toggle, map key, treeline tint

**Result: FAIL** (1 blocker, 2 should fix, 6 minor)

On `main` at `83b1269`, uncommitted changes in `web/` (`README.md`, `index.html`, `src/main.js`, `src/terrain.js`, `style.css`). Checked against the files only. Nothing in the repo was changed.

The quiet screen works: corner shows only year, height and (after today) the future with "(not yet sourced)". Every number is one click away in the drawer with a PLACEHOLDER tag. The B key and the button toggle the band and the band key. Treeline tint values follow `data.json` year by year. Credits now come from `info.json` and include the IGN dates and the ODbL link. No script errors. The blocker: the forest tint is drawn on the far mountains too, while the screen says "near home only", and whether it shows at all depends on which shader Three.js happens to compile first.

### Findings

| # | Item | File and line | Problem | Severity |
|---|---|---|---|---|
| R1 | Forest tint drawn on all three meshes, not near and core only | `web/src/terrain.js` 65-94, 106; shown as wrong on screen at `web/index.html` 62, also `web/README.md` 40 | `drawTreeline` only changes the shader text inside the `onBeforeCompile` closure. Three.js reuses a compiled shader when `customProgramCacheKey()` matches, and by default that key is the function's source text, which is the same for all three materials. Tested in the browser: `terrain_core`, `terrain_far` and `terrain_near` all use program 0 and its fragment code contains the forest lines. A render with the treeline set to 3,500 m against no treeline changes pixels out to the horizon, far range included. So the far photo (today's forest and ice) gets dark green below the line, and the drawer legend "near home only" is false. If the far material ever compiles first, no level gets forest at all | blocker |
| R2 | Every surface below the line is painted as forest | `web/src/terrain.js` 80-85; key text `web/index.html` 32 | The tint covers valley floors, villages, rivers, cliffs and scree below the treeline value, and once the line rises it paints over the neutral home-glacier patches too (2100 business as usual: 2,398 m, above parts of the Glacier du Tour and Trient patches). "Dark green: forest below this year's treeline" reads as continuous forest everywhere below the line. Numbers are labelled placeholder, but the picture makes a stronger claim than any treeline value can. Needs either a "could hold forest" mask or key wording that says the tint marks the height of the treeline, not where trees stand | should fix |
| R3 | Straight seam once R1 is fixed | `web/src/terrain.js` 19 (`TREELINE_LEVELS`) | The core grid edge is a 8 km square. Sampled every 50 m from the far grid: 57% of its 32 km edge is below 2,000 m (1850 placeholder), 71% below 2,398 m (2100 business as usual). Where the tint stops at the core edge, a ruled line will run across those slopes. Caitlin asked for no straight seams on the glaciers (decision 2026-11-29); the same probably applies here, but that is her call | should fix |
| R4 | Band key wording stronger than the data | `web/index.html` 33 | "the heights where you, a rock ptarmigan, can live this year" states a habitat fact; the band is a placeholder pair of heights. "(placeholder numbers)" is there, which is honest, but "your habitat band this year" would not overstate | minor |
| R5 | Drawn treeline is not the data value | `web/src/terrain.js` 82-83; `web/src/hud.js` 45 | The edge wanders by up to 25 m (18 + 7) and fades from 12 m below to 6 m above, so forest is drawn anywhere from about 37 m below to 31 m above the value. The bird line compares against the exact value, so the bird can stand on green ground and read "Inside your habitat band", or on bare ground and read "Below the treeline". A look choice, fine for now, but the gap is as big as real decade-scale treeline change, so it matters once real values arrive | minor |
| R6 | Key swatches do not match the ground | `web/index.html` 32-33, 62-63; `web/src/terrain.js` 17-18, 22-23 | Swatch colours are typed into the HTML as pure `#2f4a2b` and `#e0a23a`; on the ground they are mixed into the photo at 60% and 22%, so the amber reads brown. The colours also live in two places and can drift | minor |
| R7 | OSM credit wording typed in, not read from the data | `web/src/main.js` 49 | Rest of the credits come from `info.json`; OSM is hard-coded as "Map data", while `info.json` `credits.openstreetmap` says "Mask of today's human features and the pass location". ODbL and the link are now there, so the licence is met | minor |
| R8 | Keyboard rough edges | `web/src/main.js` 103-107; `web/style.css` 42-48; `web/src/hud.js` 69-73 | Works by keyboard: Tab reaches About and the band toggle, Enter opens the drawer, Escape closes it and returns focus, the dialog opens with focus on the first future and Tab plus Enter picks one, B works when a button has focus. Rough edges: opening the drawer leaves focus on About (drawer content comes after the band button in tab order); the event box "Read more" stays in the tab order after the box fades to opacity 0, an invisible focus stop | minor |
| R9 | Small overlaps | `web/style.css` 95, 216-220 | At 1024 x 768 the event box (x 327-697) and the band key (x 688-1008) overlap by 9 px. At 1280 x 720 the open drawer covers the end of the keys line. Nothing labelled as placeholder is hidden | minor |

### Still open from the first check

| First check # | State now |
|---|---|
| 1 Far mesh above the walkable ground | Fixed. 39 test spots across the core outside the near patch hit the far mesh at all (it is cut where core covers), and none sits above the bird's ground by more than 0.5 m |
| 2, 3, 4, 5, 6, 7, 8, 9, 11, 12, 13 | Fixed: "Below the treeline" wording; drawer says snow is not drawn; "Placeholder numbers, stand-in bird" plus "Every number here is a placeholder"; photo dates and "today's ice and forest in every year, 1850 included"; IGN products and dates; ODbL with link; notice no longer cut at 1024 x 768; `fetchOk` and size check on the grids; credits 12 px in the drawer, read from `info.json`; bird size comment now 31 to 38 cm with S72, S74 |
| 10 Bird height has no status | Still open (corner "2,202 m" has no tag; the drawer line carries the band's status) | 
| 14 Band tint over the whole 36 km world | Still open, now only when zoomed out or toggled |
| 15, 16, 17 | Unused `slope.js`, `trees.js`, `massif.js`, `trail.js`, `traces.js`, `metaNumber` still in place; `data.json` meta still says SPIKE MODE, `updated` 2026-11-23; `web/README.md` now current apart from R1 |
| 18 | Clock loops and the 30 s auto choice now work (measured 29.5 s, alternates by loop: loop 1 picked business as usual). Still open: page title "Ptarmigan spike" (`web/index.html` 6), the 1821 event never shows, `favicon.ico` 404 |

### Honesty check

| Question | Finding |
|---|---|
| Single weather event used as evidence? | No |
| Overstated certainty? | Yes, mildly: the forest tint fills every surface below the line (R2) and the band key says "can live" (R4). Both are labelled placeholder |
| Regional mixed with local without saying so? | Yes through R1: a local placeholder treeline is painted over the far range's real photo of today's forest and ice, and the legend says it is near home only |
| Projections name their study? | No study yet; corner and dialog say "(not yet sourced)" and "No study is linked yet". Honest |
| Placeholders visible as placeholders? | Yes. Notice line, key ("placeholder numbers" on both rows), drawer note and a PLACEHOLDER tag on every value; the trail scenario shows as "a possible future" |
| Treeline tint claims real data? | No. Key and drawer both say placeholder numbers. Treeline change is not credited to any cause on screen |

### Treeline tint against data.json

| Year (future) | `data.json` | Tint uniform read in the browser |
|---|---|---|
| 1850, 1900, 1950 | 2,000 | 2,000 |
| 2003 | 2,000 | 2,000 |
| 2026 | 2,100 | 2,100 |
| 2040 (usual) | 2,100 to 2,200, blended | 2,158 |
| 2050 (usual) | 2,200 | 2,200 |
| 2075 (usual) | 2,200 to 2,400, blended | 2,300 |
| 2099.5 (usual) | 2,400 at 2100 | 2,398 |
| After the loop | 2,000 | 2,000 |

### How I tested

- Read `CLAUDE.md`, `docs/decisions.md` (including today's uncommitted rows), `git diff web/`, every file in `web/src/` in use, `data/data.json`, `world/exports/terrain_heights/info.json` and the node, mesh and material names inside `terrain.glb`.
- Headless Chrome (puppeteer-core) on http://127.0.0.1:8790/web/index.html at 1280 x 720 and 1024 x 768. For the test only, the browser was served copies of `main.js` and `terrain.js` with one line each exposing the scene objects and the treeline and band uniforms; the repo files were not changed. Each reading waited two animation frames so the render had caught up.
- Real key presses for B, Z, Tab, Enter and Escape; the band button clicked; years set through the clock's own `setYear`.
- Shader check: for each terrain mesh, read the program the renderer had bound and searched its fragment source for the forest code.
- Seam check: renders with the treeline forced to none, 2,000, 2,398 and 3,500 m, compared pixel by pixel; core edge heights sampled from `far_40m.u16` in Python.
- Far mesh check (first blocker): downward rays onto `terrain_far` on a 400 m grid over the walkable bounds outside the near patch, compared with the bird's ground height.
- Screenshots and scripts are in the session scratchpad, not the repo. Console: only the `favicon.ico` 404.

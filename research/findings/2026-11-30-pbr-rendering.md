# PBR rendering for the terrain: research log

Started 2026-11-30 (US Eastern evening; 2026-12-01 UTC). Mode: research-first. Branch: none, this file sits uncommitted on `main` until Caitlin says yes.

## The ask
| | |
|---|---|
| Where the idea came from | Caitlin's teacher introduced PBR in class (mesh, texturing, lighting, shaders) |
| What Caitlin asked | Look into bringing PBR rendering to the terrain |
| Approved scope | Research only. No code, no commits. Read the current scene, check real docs, compare 2 or 3 approaches, propose one small test at Col de Balme for her to choose |
| Caitlin's reasons | _(Caitlin to add)_ |

## What the scene uses today (read from the files, 2026-12-01)
| Piece | What it is | Where |
|---|---|---|
| Three.js | r160, loaded from jsDelivr | `web/index.html` |
| Terrain meshes | 3 levels in `world/exports/terrain.glb` (33 MB, Draco compressed): near 2.5 x 2.5 km (about 1.56 M vertices), core 8 x 8 km (about 0.58 M), far 36 x 36 km (about 0.77 M). Each has position, normal and one UV set | `world/exports/terrain.glb` |
| Terrain textures | One aerial photo per level, JPEG: near 8192 px (about 16 MB), core 4096 px (about 3.4 MB), far 4096 px (about 4.9 MB) | inside `terrain.glb` |
| Terrain material | Already glTF PBR (metallic-roughness), so Three.js builds `MeshStandardMaterial`: base colour = the aerial photo, metalness 0, roughness 0.95, double sided. No normal map, no roughness map, no ambient-occlusion map | `terrain.glb` materials |
| Shader edits | `onBeforeCompile` adds the treeline tint (near and core only) and the habitat band tint on top of the photo colour | `web/src/terrain.js` |
| Lights | One hemisphere light (sky `#dfeaf7`, ground `#5a5448`, 1.0) and one directional sun (`#fff3e3`, 2.2) from azimuth 125, elevation 33 degrees. No environment map, no shadows | `web/src/main.js` |
| Renderer | Antialias, logarithmic depth buffer, pixel ratio up to 2. Tone mapping not set (Three.js default: none) | `web/src/main.js` |
| Sky and haze | Flat sky colour `#a9c3e3`, linear fog 4 to 70 km | `web/src/main.js` |
| Other objects | Bird, trail, trees, huts, old slope and massif use `MeshLambertMaterial` (not PBR) | `web/src/*.js` |
| Walking heights | Separate height grids (near 1 m, core 10 m, far 40 m), plus change masks (human feature, glacier, forest, scrub painted neutral) | `world/exports/terrain_heights/` |

What this means in plain terms: the terrain is already on a PBR material, but only one of its inputs is used (colour). The photo carries the light and shadow of the day it was flown, so the scene's sun lights a picture that already has shadows in it. The parts PBR adds (surface detail from normal maps, roughness, image-based light from an environment, tone mapping) are not used yet.

## Sources checked (2026-12-01)
| Source | What it says that matters here |
|---|---|
| [three.js MeshStandardMaterial](https://threejs.org/docs/pages/MeshStandardMaterial.html) | Inputs: map, normalMap (+ normalScale), roughnessMap, aoMap ("requires a second set of UVs"), envMap, envMapIntensity, displacementMap and others. "For best results you should always specify an environment map." Environment maps are pre-processed with PMREMGenerator. Colour maps are sRGB; normal, roughness and AO maps are non-colour data |
| [three.js RoomEnvironment](https://threejs.org/docs/pages/RoomEnvironment.html) | A ready-made indoor room scene turned into an environment with `PMREMGenerator.fromScene` and assigned to `scene.environment`. Indoor, so not a match for an alpine sky (our judgement) |
| [three.js TSL](https://threejs.org/docs/TSL.html) | Node-based shader language. Builds WGSL for WebGPU and GLSL for WebGL2. Presented as the cleaner replacement for `onBeforeCompile` edits; has a `triplanarTexture` node. Uses imports from `three/tsl` and `three/webgpu`, so it needs a newer three.js than our r160 pin (version not yet checked) |
| [ambientCG license](https://docs.ambientcg.com/license) | CC0 1.0. No credit required (credit suggested). Raw files may be included in a project such as a game |
| [Poly Haven license](https://polyhaven.com/license) | HDRIs, textures and models are CC0. No credit required (appreciated). Redistribution allowed. Site logos, renders and text are not CC0 |

Credit plan if any of these are used: list each asset by name and link in `research/sources-log.md` and the About drawer anyway, even though CC0 does not require it.

## Approaches compared
| | A. Light it properly | B. A, plus close-up detail maps | C. Full material shader or TSL |
|---|---|---|---|
| What changes | Tone mapping (AgX or ACES Filmic), an outdoor sky as image-based light (three.js Sky addon through PMREM, or a CC0 Poly Haven HDRI), weaker sun so the photo's own shadows are not lit twice, sky gradient and bluer far haze | Tiled CC0 ambientCG normal + roughness maps (turf and rock by slope; ice for the returning glacier layer) blended in only near the camera, fading out so the photo still rules from afar. Added in the existing `onBeforeCompile` | Drop the photo near home and paint ground from height, slope and per-year masks with PBR materials, or move to TSL node materials on WebGPURenderer |
| Look | Fixes the yellow-brown cast and grey snow on every frame. Does not add grain at bird height | Adds surface at bird height (the close view is a smooth smear today) | Can look rich, but it is a painted guess, not the photo-matched place |
| Build time (guess) | About an hour for a test | 1 to 2 days | A week or more; three.js upgrade from r160 and rewriting the tints |
| Added load (guess) | About zero (Sky addon is a small script) | About 3 to 8 MB on top of about 50 MB | Depends; could replace the photo |
| Per-year layers | Untouched. Light must stay the same in every year so 1850 and 2100 can be compared | Fits well: the glacier and scrub layers could carry their own material, so the eye goes to what changes | Fits in principle; most work |
| Summer only | Fine | Summer turf, rock and the lingering snow patch only | Fine |
| Risks | Every colour shifts, so the treeline and band tints, set by eye, may need retuning | Honesty: a tiled ground cover on 1850 slopes states something no source shows; a crisp ice material can make a reconstructed glacier edge look measured. Materials must carry their layer's status | Breaks the 2026-11-29 decision for a faithful photo-matched terrain; high deadline risk |

## Agent reviews (advisory personas, 2026-12-01)
| Seat | Verdict | Main points |
|---|---|---|
| visual-designer | Do A now; a small B only if time before Dec 7; skip C | Ground lit twice, flat colour, no air between you and the far peaks. Spend any detail on what changes by year (ice, scrub). Leans Sky addon and AgX. Raised: what the neutral areas should look like before their layers return; band as fill or thin line |
| skeptic | NOT YET. B and C are slop before Dec 14; only a one-hour slice of A | Baked photo shadows plus normal maps shade slopes twice. PBR does not serve the key interaction; daily tasks and ending are still undesigned. Tone mapping shifts every colour and the tints. Keep A only if screenshots match reference photos better |

Unverified: whether `AgXToneMapping` is in our pinned r160 (it was added to three.js around r160; to check in the pinned file before any test). `ACESFilmicToneMapping` is long-standing.

## Proposed test at Col de Balme
Caitlin chose "Lighting test (A)" on 2026-12-01 (decision card). Branch `pbr-light-test` created from `main` at b09c0df.

| | |
|---|---|
| Input | `web/src/main.js` only: tone mapping on, Sky addon as the environment light, sun and hemisphere turned down. Nothing else changes |
| Check | Same 3 fixed camera spots (opening wide view, mid view, close behind the bird), screenshots before and after, side by side with the aerial photo and reference photos. Run once with AgX and once with ACES Filmic |
| Expected | Less yellow-brown cast, whiter snow, cooler shadow sides, no doubled shadows |
| Must stay the same | `terrain.glb` and its size, the camera (no bob), the clock, the treeline and band tints still visible, every label |
| Keep it if | The after shots look closer to the real place than the before shots. If not, PBR stops here and we note why |
| Not tested | Detail maps (B), the neutral-area colour, the band style |

## What happened (2026-12-01)
| | |
|---|---|
| Branch | `pbr-light-test`. Nothing committed yet |
| Files changed | `web/src/main.js` only (uncommitted) |
| How shots were taken | Headless Chromium (software WebGL) on a copy of the scene, year held at 1900, the same 3 camera zoom levels (wide 1, mid 0.35, close 0) at the bird's start. Three.js r160 served from a local copy of the npm package, same version as the CDN pin. A test-only hook was added to the copy, not to the repo |
| Checked | `AgXToneMapping` exists in r160 (constant 6 in `three.module.js`); so does the Sky addon |
| Reference | The same shots with the terrain drawn unlit (the aerial photo as it is), tints off |
| Settings tried | 7 combinations of tone mapping, sky light strength, sun and hemisphere. Kept: AgX, exposure 1.0, sky light 0.5, sun 1.0 (was 2.2), hemisphere 0.3 (was 1.0), Sky turbidity 2, rayleigh 1 |
| Measure (wide view, tints off) | Average colour difference from the unlit photo, 0 to 255 scale: before 24.9, after with AgX 12.7, after with ACES 18.5 (ACES at an earlier setting). Share of near-black pixels: before 14.6 %, after AgX 7.6 %, photo 6.8 % |
| Seen | Shadow sides are no longer crushed (the doubled shadows are mostly gone). Snow reads a little whiter. AgX turns the whole scene slightly blue-grey and less green than the photo; ACES is punchier and more saturated but also bluish. The stand-in bird is darker, because it is not a PBR material and lost most of the hemisphere light |
| Surprise | At the wide view, most of the brown-orange cast is the amber habitat band tint, not the lighting. With the tints off, the before view is dark and greenish, not brown |
| Stayed the same | `terrain.glb`, load size (the Sky addon is a small script from the same CDN), camera, clock, labels, tints still drawn |
| Not tested | Frame rate on a real GPU, the Mac browser, other years, the bird's look in detail |
| Sheet | `2026-12-01-lighting-test-sheet.jpg` in the project files |
| Caitlin's verdict and reasons | _(Caitlin to add)_ |

## Next ask: PBR for the close-up grass, rocks and wildflowers (2026-12-01)
Caitlin: "ok so i mean for this to apply to the grass, rocks, and flowers we talked about". Those were look-only Blender renders (`world/source/terrain/preview_near.py`: grass blades, lichen-crusted stones, gentian, avens, aster, white star; sheets `balme_grass_v*.jpg`, `balme_flowers_lichen.jpg`). A plan of 6 steps was proposed in the thread; nothing built yet. Waiting for her yes.

### Plan approved and built (2026-12-01)
Caitlin: "yes let's get it as close as possible" (to her Blender renders); presenting on her MacBook, M3 Pro, 18 GB. ambientCG was blocked from Claude's network; she chose "make them in code" ("it would be nice to see land that doesn't repeat itself so much").

| | |
|---|---|
| Branch | `pbr-close-ground`, made from `pbr-light-test` (carries the lighting test). Nothing committed |
| New files | `web/src/ground-detail.js`; `world/exports/terrain_heights/changes_near_1m.png` (67 KB) and `changes_core_10m.png` (41 KB), lossless copies of the existing masks; `world/source/terrain/export_mask_png.py` that writes them |
| Changed files | `web/src/main.js` (adds the close ground and a `?fps` frame counter), `web/src/terrain.js` (dark turf and small bumps within about 40 m of the camera, near and core levels), `web/index.html` (one About line) |
| What is drawn | 3D grass tufts (22 blades, 3 to 9 cm), seed heads, gentian, avens, aster and white star flowers, and lichen-crusted stones, within 24 m (grass), 16 m (flowers) and 55 m (stones) of the bird. Shapes and colours follow `preview_near.py`. All PBR (MeshStandardMaterial), lit by the sky light and sun |
| Where | Only on untouched ground (mask 0). Grass where the aerial photo is green, stones where it is grey; less grass above about 2,350 m and on steep ground. Same in every year by design: nothing reads the year |
| Added download | About 0.1 MB (the two mask PNGs). Rock, lichen and turf surfaces are made from noise in the shader |
| Counts at the test spot | About 70,000 tufts, 1,100 seed heads, 8,600 flowers, 330 stones (about 9 million triangles, mostly grass) |
| Frame rate | Not measured. The test browser uses software graphics, so its speed means nothing. Caitlin to check on her Mac with `?fps` |
| Checks | `node checks/check.mjs`: 6 of 6 pass. Wide view unchanged (close ground hidden when zoomed out) |
| Seen | Grass, flowers and lichen stones read as alpine turf at bird height. Still paler and less dense than the Blender renders. ACES colour looks closer to the renders than AgX, which greys the greens |
| Sheet | `2026-12-01-close-ground-sheet.jpg` in the project files |
| Open | AgX or ACES; frame rate on the Mac; species not checked for Balme; grazed turf in 1877 to 1950 is not shown |
| Caitlin's verdict and reasons | _(Caitlin to add)_ |

### Round 2: feedback, choices and the grass rim (2026-12-01)
Caitlin's feedback (11 PM ET, Nov 30 and after): the grass "glitches" every time more renders; edges are square; big grass patches next to bare green ground; grass short and sparse inside patches; the grey and white areas are rock, "not a field of grass for SURE"; not every rock should be lichen-covered; rocks scattered at random look unnatural, they should gather by landform ("alluvial fans and stuff"); new grass visibly appears ahead; grass missing behind rocks.

| Choice | Caitlin's words | Date |
|---|---|---|
| Tone mapping | "ACES is better" | 2026-12-01 |
| Season | "summer only" (no autumn red patches from reference photo 3) | 2026-12-01 |
| How to tell rock from grass | Option B, real land-cover maps: "if B gives a more accurate depiction I say do that". Then "B1 yes download" | 2026-12-01 |
| Geology | Add a geologist agent and "lean on the geology expert to know what rock formations we are dealing with" | 2026-12-01 |
| Reasons | _(Caitlin to add)_ | |

| Step | What happened |
|---|---|
| Stutter | Caitlin: "stutter is better" after tile streaming |
| ACES | `web/src/main.js` now uses ACESFilmicToneMapping. Loads with no console errors |
| Stray file | `research/findings/.x` deleted with her OK. It was an older partial copy of this log, fully contained in it |
| Geologist | `.claude/agents/geologist.md` written. First review running, to `research/reviews/geology-2026-12-01.md` |
| Grass rim fix | `web/src/ground-detail.js`: close ground now centred 12 m ahead of the bird in the camera's direction; grass to 34 m from there in three tiers (dense, thinner, sparse wide tufts); stones only inside the grass range (was 55 m); tiles built 10 m before they show, still shrunk to nothing; plants grow up over the outer 40% of their range. `web/src/terrain.js`: dark turf now to 60 m from the camera (was 40). Not seen yet: Claude's preview window is hidden and runs at 1 fps, so look and speed need Caitlin's screen |

#### Land-cover data (option B1), fetched 2026-12-01
Both kept in `world/source/dem-raw/landcover/` (git-ignored). Cut-outs for the 2.5 km box around the pass (UTM 32N 341661 to 344161 E, 5097480 to 5099980 N): `ch_near.gpkg`, `fr_near.gpkg`.

| | Swiss side | French side |
|---|---|---|
| Dataset | swissTLM3D 2026-02, layer TLM_BODENBEDECKUNG (west part), swisstopo | OCS GE 2.0, Haute-Savoie (D074), edition 2023-01-01, IGN, layer OCCUPATION_SOL |
| Link | https://data.geo.admin.ch/ch.swisstopo.swisstlm3d/swisstlm3d_2026-02/ (only the land-cover files were pulled from the 3.6 GB shapefile zip, about 435 MB) | https://data.geopf.fr/telechargement/resource/OCSGE/OCS-GE_2-0__GPKG_LAMB93_D074_2023-01-01 (168 MB, MD5 checked) |
| Licence | Free geodata, source credit "©swisstopo" (swisstopo terms of use) | Metadata says "Aucune contrainte"; IGN says most products are Licence Ouverte. The exact licence line for this product was not found in the files |
| Revision | All 144 polygons in the box revised 2023 | Edition 2023 |
| Classes in the box | Lockergestein (loose rock, scree) 55.2 ha; Fels (rock) 36.8 ha; Gebueschwald (shrub forest) 8.0 ha; Lockergestein locker (sparse loose rock) 6.2 ha; Fels locker (sparse rock) 5.7 ha; Stehende Gewaesser (standing water) 0.8 ha; Wald 0.2 ha; Gehoelzflaeche 0.1 ha; Feuchtgebiet (wetland) 0.1 ha. Ground with no polygon is not classed (meadow by default) | CS2.2.1 Formations herbacees 295.1 ha; CS2.1.2 shrubs 36.1 ha; CS1.2.1 Sols nus (bare ground) 18.9 ha; CS2.1.1.1 broadleaf 10.7 ha; CS1.1.2.1 mineral surfaces (tracks) 3.3 ha; CS1.1.1.1 built 0.3 ha |
| Smallest patch | 68 m2 | 201 m2 |
| Limit | Swiss side only | No split between scree and solid rock: the national 2.0 list stops at "Sols nus" (the CNIG extended list has Pierres and Rochers, but this product does not use it) |

Side finding, not used: IGN WFS serves `BDCARTO_ETAT-MAJOR` land cover traced from the 1820 to 1866 Etat-major map (`c_1_1_ocs_ancien`), a possible source for the 1850 ground. Licence and accuracy not checked. BD CARTO V5 `occupation_du_sol` also has a "Rocher, eboulis" class (7 polygons in the box, 1:50 000 scale).

#### Floating grass (2026-12-01)
Caitlin's screenshot: grass and a rock floating against the sky beyond a straight-edged slope, while running down the Swiss (Trient) side, not zooming.

| | |
|---|---|
| Test setup | Headless Google Chrome on Caitlin's Mac (ANGLE Metal, Apple M3 Pro), driven by a small DevTools script in Claude's scratch folder; screenshots while walking, running downhill and turning |
| Cause found | The walking heights came from the 1 m height grids, but the drawn ground is a 2 m mesh (near) and 10 m mesh (core). Measured at 32,165 triangle centres of the near mesh: mean difference 0.06 m, but up to 1.69 m above and 1.51 m below the walking heights on steep or rough ground. Grass, stones and the bird sat on the walking heights, and the camera is only kept 0.4 m above them, so on such slopes the camera could end up under the drawn ground. The ground is drawn from both sides, which matches the floating look |
| Fix | `web/src/terrain.js`: `heightAt` now reads the drawn near and core meshes directly (same triangles), and falls back to the grids elsewhere. After: mean 0.003 m, at most 0.07 m (Draco rounding). This also moves the bird and camera onto the drawn ground |
| Seen after | No floating found on a run around the pass and a downhill run on the Trient side (x 320 to 378, z -600). Frame rate in headless Chrome 50 to 60 (capped at 60); up to about 220,000 tufts in grassy spots |
| Not tested | Caitlin's exact spot (unknown); her own screen |

#### Step 3: ground-type map (2026-12-01)
Caitlin said "yes" (12:00 AM ET) to renumbering the new sources (now S176 to S183) and to step 3.

| | |
|---|---|
| Script | `world/source/terrain/ground_types.py`: rasterizes swissTLM3D land cover (S182) and OCS GE (S183) onto the near 1 m grid. A cell with a French class is French; every other cell is Swiss, and unmapped Swiss ground is meadow |
| Our rule | French "Sols nus" (bare ground) split by slope: under 40 degrees scree, 40 or more rock. A look choice, not data, labelled as "our rule" in the output and the check view |
| Output | `world/exports/terrain_heights/ground_near_1m.png` (89 KB, one byte per cell) and `ground_near_1m.json` (legend) |
| Areas in the box (625 ha) | meadow 444.4; scree 55.2; sparse scree 6.2; rock 35.2; sparse rock 5.6; scree (our rule) 16.8; rock (our rule) 2.1; shrubs 44.2; trees 10.9; water 0.7; wetland 0.1; built or track 3.6 ha |
| Check view | `web/src/ground-view.js`, loaded only with `?ground`: a tinted copy of the near ground and a key. Checked against the aerial photo: Swiss rock and scree sit on the grey areas; French bare patches on the pale gullies |
| Seen | Headless Chrome screenshots at the pass, on the Trient side (x 320, z -600) and on the French slope (x -450, z 650). Frame rate 43 to 60 |
| Not yet | The game's grass and stones do not read this map yet (next step, needs Caitlin's OK). The geology (scree tongues and till from BRGM sheet 680, review section 10) is not in the map |

#### Step 4: grass and stones follow the ground map (2026-12-01)
Caitlin: "ok - and i assume its not going to be that green? The different zones are squared off - don't make the zones that shape, make it more naturally shapped".

| | |
|---|---|
| Why square | The land-cover maps are polygons with straight edges, copied cell by cell, and the check view drew them with nearest-pixel sampling |
| Natural edges (look, not data) | `web/src/ground-types.js`: the lookup point wanders with noise at about 7, 2.5 and 0.8 m; leans uphill by 0 to 9 m so scree spills down in tongues; five nearby lookups averaged so types fade over a few metres. Mapped patches stay put; edges move by up to about 10 m |
| Grass | Meadow and shrubs carry grass; scree and rock only small green cushions where a slow noise is high. Photo greenness now only trims meadow (0.6 to 1), not removes it |
| Stones | Big blocks: few on meadow (till at the col), more on scree, most on rock. New layer of small angular scree stones (0.4 m cells, 4 to 26 cm, bigger toward gentler ground) out to 26 m |
| Rock type (rough) | Dark brownish schist west and north-west of the col, light grey granite and gneiss toward the south-east and east, the line wandering about 60 m. From the geology review, approximate |
| Lichen (guessed shares, review) | Big blocks: 5% on dark rock up to 70% on light rock, only on blocks over about 15 to 50 cm. Scree stones: up to 10% on light rock |
| Ground colour | `web/src/terrain.js`: grey gravel instead of dark turf where the map is stony, within 60 m of the camera, edges wandered in the shader |
| Check view | `?ground` now shows what the game uses (four kinds, soft edges); `?ground=raw` shows the map cell by cell |
| Seen | Headless Chrome: Swiss scree (521, 333) about 16,000 to 18,000 stones at 57 to 60 fps; French scree (31, 307) about 5,000 to 6,000 stones at 60 fps; lush meadow (-450, 650) 40 fps with about 220,000 tufts |
| Open | Lush meadow frame rate (40 in headless); gravel colour still a little pale and blue in shade; scree and rock outside the 2.5 km box not covered; no shrub shapes yet (shrubs carry grass) |

#### Frame rate and turning fix (2026-12-01 morning)
Caitlin: "fps is bad its like 30ish. If the bird turns, too the grass rerenders as it turns which isn't good". She chose, "lets try it": centre on the bird, cheaper far grass, A (thin out with distance) and B (grassy-looking ground past the blades).

| | |
|---|---|
| Cause | The close ground's centre followed the camera 12 m ahead, so turning moved it; and up to about 220,000 tufts with 20 blades near the bird |
| Changes | `ground-detail.js`: centre on the bird; dense ring 8 m (was 10), near tufts 14 blades (was 20) at 0.09 m cells (was 0.08); middle ring to 20 m with 7 wider blades, outer ring to 30 m (was 34) with 5, both with 2 bends instead of 3; each plant and stone sinks away at its own random distance between 40% and 100% of its range (thinning). `terrain.js`: past about 10 to 30 m from the camera, meadow ground takes a grass-top colour with fine green and straw streaks |
| Measured | Headless Chrome on Caitlin's Mac at 2x pixel density (1512 x 945 window), capped at 60: lush meadow standing 56 to 58 fps (was 25 to 40), turning 47 to 59 (was 25), running 58 to 59 (was 26); pass, Trient side and Swiss scree 57 to 60 |
| Not yet | Caitlin's own counter on her full-screen window |

#### Grass in blocks (2026-12-01 morning)
Caitlin: "the grass still renders in blocks in the distance"; and (via the thread) grass disappearing at the bottom of the screen when running.

| | |
|---|---|
| Cause | Each 8 m tile was built at one of three densities chosen by its distance from the bird (cells 0.09, 0.14, 0.25 m), so neighbouring tiles could differ about threefold in density and showed as squares; as the bird ran, tiles behind it (bottom of the screen) switched to a thinner tier |
| Fix | `ground-detail.js`: one smooth density curve around the bird, keep(d) = 1 within 4 m, then 1 / (1 + ((d - 4) / 6)^2), gone by 30 m, run on the graphics card per tuft. Tiles only choose shapes and how many candidates to build (each tier at least as dense as the curve anywhere in it), and the card shows exactly keep(d), so tile edges cannot show as density steps |
| Measured | Headless Chrome at 2x: lush meadow standing, running and turning 60 fps (capped), about 150,000 to 160,000 tufts built |
| Not seen | A clear "disappearing at the bottom" in a 150 ms screenshot sequence while running; needs Caitlin's screen |

#### Grass per tuft, and the rock rebuild (2026-12-01 morning)
Caitlin: "i can still see blocks rendering when the bird runs. the grow effect is helpful though"; then "yeah. go on rock plan" (the 5-step plan from geology review section 11), with "rocks growing out of the ground looks weird".

| | |
|---|---|
| Grass | One 14-blade tuft everywhere. Each tuft carries a fixed random rank (blue of its instance colour) and shows while rank < keep(d); blades fold away one by one from 6 to 20 m. Tiles hold nested sets of tufts (levels 1, 0.5, 0.25, 0.12, 0.06), planned 6 m early, so swapping tiles changes nothing on screen. 60 fps at 2x, standing, running, turning |
| Stony ground (terrain.js) | Within 60 m of the camera, where the ground map says scree or rock: packed stones drawn in the shader (squared Voronoi cells, two fixed sizes 0.13 and 0.3 m mixed, more big ones toward gentle ground), grit in shaded gaps, colour from dark brown schist to pale granite by the rock-type map, relief by bump. Bedrock share shows as big cracked slabs with steps every 2.5 m of height |
| Bug found | Dividing world positions by a size that changes per pixel turned the pattern into noise; sizes are now fixed numbers |
| 3D blocks (ground-detail.js) | About a tenth as many; 0.3 to 1.3 m; angular on scree and rock (plates for schist, slabs, chunky granite), rounded only on meadow (till); tilted 9 to 29 degrees and sunk; clustered and more at the foot of slopes; out to 70 m; no grow, they dissolve pixel by pixel over the last 15 m. The small scree-stone layer is removed |
| Lichen and shine | Lichen only on blocks over 0.5 m of pale rock (65% of light rock); roughness 0.97, less sky reflection |
| Sources | S184 to S188 copied into the sources log |
| Seen (2x, headless) | Swiss scree 60 fps, French scree 60, col 59 to 60, bedrock patch 50 to 52, Trient side 60 |
| Open | Still reads a little like paving in places; few 3D blocks in view at the test spots; bedrock looks dark and busy; colour slightly cool in shade |
| Caitlin's verdict | "This is your best fix yet" (2026-12-01, 8:49 AM ET). Reasons: _(Caitlin to add)_ |

#### Stone ground PBR, close up (2026-12-01 morning)
Caitlin: "for the new rock ground though - afar looks alright but it might need some of the pbr steps - it looks flat when you get close to it"; chose "1-3" (per-stone normals, roughness, shading in the gaps; no parallax or displacement yet). Also, from her screenshot via the thread: grass cleared in a band around a big block, and a near-black schist block.

| | |
|---|---|
| Normals | Each stone gets its own surface shape in metres for lighting: a narrow bevel at the edge, a nearly flat face with its own random tilt, and fine grain; bedrock slabs get a rise from their cracks. A second bump on top of the turf bump, faded out by 60 m |
| Shade and roughness | Gaps darkened to 30% (were reading as light grout), stone faces darken slightly toward their edges; stone faces roughness 0.9 to 0.97 of the ground's, grit unchanged |
| Colour | Stones a little warmer and brighter (pale granite 0.46, 0.41, 0.34 linear) |
| Blocks | Grass cleared only under a block (70% of its size, was 90%), lightly shaded to 105% (was 160%). Schist blocks brown-grey instead of near black |
| Speed | Not reliable this round: headless runs swung between 60 and about 30 fps at the same spots, likely because Caitlin's own browser was running the game on the same graphics card at the time |
| Open | Bare band across the meadow in her screenshot is probably a removed track (changes mask 1), where grass is not grown; asked her whether grass should grow there |

#### Rebuild: gravel ground and packed 3D stones (2026-12-01 morning)
Caitlin, after the stone-cell PBR pass: "Is this supposed to be better? I did a hard refresh." It still read as paving. She chose (decision card, 9:06 AM ET) "Rebuild: gravel + packed 3D stones".

| | |
|---|---|
| Ground (terrain.js) | Stone cells removed. Scree and rock ground is rough gravel and grit: lumps and pebbles at several sizes, darker in hollows, matte, no outlines, coloured from dark brown schist to pale granite grit. Bedrock: rough faces with faint fine cracks. Relief in metres drives the surface normals, faded out by 60 m |
| Small 3D stones (ground-detail.js) | New layer: one candidate every 0.23 m, on scree (most) and rock, in clusters; 5 to 43 cm, weighted to the small end; six blunt sharp-edged shapes; flat for schist, chunky for granite; tilted up to about 40 degrees and sunk 40% of their height. All shown within 7 m of the bird, thinning to none by 24 m; each switches on or off by its own rank, none grows |
| Big blocks | Pale rock slightly warmer; both block kinds take less sky light so grey rock does not turn blue in shade |
| Reference check | Compared by eye with Caitlin's private reference photos (ref-4 scree beside a track, ref-1 ridge with dirt and fine rock): real scree there is denser and its stones larger and lighter than ours; ours is closer than the cell version but still sparser |
| Speed (2x, headless) | Swiss scree about 33,000 small stones, 45 to 46 fps; French scree 48; bedrock 49; col and meadow 60. Possibly lowered by Caitlin's browser running at the same time |
| Open | Scree fps below 60; stones still sparser than ref-4; bedrock patches still busy |

#### Stone shapes (2026-12-01 morning)
Caitlin: "seems better other than the fact that rocks are polygonal".

| | |
|---|---|
| Change | `ground-detail.js`: blocks and small stones are now made as a lumpy ball cut by several random flat planes (fracture faces), with vertices shared so shading runs smoothly over the corners. Blocks: finer ball, 9 cuts; small stones: coarser ball, 6 cuts. Replaces the faceted low-poly shapes |
| Tried | Shallow cuts (5 to 7) read as round, potato-like boulders; deeper cuts (0.4 to 0.75 of the radius) keep broken faces with soft edges |
| Speed (2x, headless) | Trient scree 40, French scree 42, bedrock 46, col and meadow 60 (was 45 to 49 on scree with the low-poly shapes) |

#### Blender rocks, step 1: drafts (2026-12-01 morning)
Caitlin chose "Blender PBR rocks" (9:20 AM ET) over more code fixes, and "Claude drafts, she refines" (9:21 AM ET). Rock code in the game is paused as it stands.

| | |
|---|---|
| Script | `world/source/rocks/make_rocks.py` (Blender Python, seeded, reproducible). Six rocks of about 1 m: two schist plates (stepped thin layers, brown-black), two limestone slabs (thick beds with grooves, bluish dark grey), two granite blocks (chunky, ten fracture planes, grain and pits, pale grey). Each a fine sphere of about 10,000 points pushed into shape; preview colours are a look from the geology review's descriptions |
| Files | `world/source/rocks/rocks_draft.blend` (each rock its own named object, side by side), `rocks_draft_preview.png` |
| Credit | Shapes drafted by script (AI); refinements by Caitlin in Blender; credit shared |
| Next (after Caitlin says the shapes are done) | Bake normal and shadow maps onto a light version, decimate keeping UVs, export GLB to `world/exports/rocks/`, load for the big blocks (and mid stones if frame rate allows), screenshots and fps |

#### Stones in heaps (2026-12-01 morning)
Caitlin: "the rocks are pretty big in those fields of rocks. I think to me the issue is how homogenous their spread is. In real like there's piles of rocks. not just single rocks scattered on a field." Then "ok give it a go".

| | |
|---|---|
| Change | `ground-detail.js`: heap centres on a jittered 5 m grid where the ground is stony (chance 85% of scree weight, 50% of rock); each heap 0.6 to 1.6 m across, stretched 1.4 to 2.2 times down the slope, outline wobbled. Inside a heap, stones are packed (candidates every 0.14 m) and lifted up to a quarter of the heap's radius in the middle; between heaps only about 2.5% of spots get a stone |
| Sizes | Mostly 5 to 27 cm; up to nearly double at a heap's downhill foot; a third smaller near the top |
| Big blocks | On scree mostly at the foot of slopes (chance scaled by 0.3 + 4 x foot); on rock as before |
| Speed (2x, headless) | Trient scree 48 fps (about 27,000 small stones), French scree 55, bedrock 51, col and meadow 60 |
| Not checked | Against Caitlin's own screen; heaps beyond 24 m from the bird are not drawn |

#### Ideas for later (not approved)
| | |
|---|---|
| Trails by year | Caitlin (10:50 AM ET): trails are "more narrow early and gets wider", linked in her words to cattle or wildlife trails as possible causes of pale streaks. Claude's addition, not hers: hiker trails such as the TMB widen and braid with traffic; cattle trails would peak in the grazing years (1877 to 1950) and fade after. For the trails-by-year layer; not approved |
| Pale streaks in the meadow | Pending her OK: check them as trail, snow or rock (photo date, contour alignment, land-cover overlap, her references) |

#### Boulder heaps (2026-12-01 late morning)
Caitlin: "ok sort of. But I mean like boulders." Then "yeah. The contours of this might be even bigger in places."

| | |
|---|---|
| Heap fields | `ground-detail.js` heapField(): heap centres on a jittered grid where the ground is stony, stretched down the slope with a two-scale wobbly outline. Small-stone heaps every 5 m (0.6 to 1.6 m); boulder groups every 12 m (1.5 to 5 m across, more likely at the foot of slopes and on rock); boulder fields every 45 m (5 to 12 m across, stretched 1.6 to 2.5 times: about 16 to 60 m long) |
| Boulders | One candidate per 1 m cell; 40 cm to 2.5 m, mostly at the small end, up to 1.5 times at a heap's downhill foot; tilted up to about 35 degrees in heaps; some lifted onto the blocks below in a heap's middle. Between heaps 0.6% of stony cells get a lone block; meadow 0.8% |
| Small stones | Now mostly rubble among the boulders (50% of spots inside a boulder heap), small heaps at 40%, 2% elsewhere |
| Speed work | Grass-around-rocks check now uses a per-tile list of nearby blocks; boulder heap lookups remembered on a half-metre grid; stony ground uses three-layer noise instead of five; turf bump skipped on all-stone ground; bedrock crack lines removed (they read as squiggles) |
| Speed (2x, headless, after settling) | Trient scree 44 to 54, French scree 50 to 60, bedrock 47 to 50, col 60. Just after jumping to a new place the frame rate dips while tiles are built |
| Open | Boulder fields not clearly visible from my test spots; still the code-made shapes until Caitlin's Blender rocks |

#### Bigger, denser boulders (2026-12-01 afternoon)
Caitlin (11:06 AM ET): "boulders are better. but bigger! denser!" Resumed at 2:00 PM ET after the Mac went offline ("try again").

| | |
|---|---|
| Boulders | 60 cm to about 3 m, about 1 in 25 a giant up to 5 m; one candidate per 1.7 m cell; 55 to 95% of cells inside a heap get one, 3% between heaps |
| Heaps | Boulder groups every 8 m (4 to 12 m across, more likely at the foot of slopes); boulder fields every 30 m (12 to 30 m across, about 20 to 75 m long) |
| Small stones | Fewer: 10% among boulders, 25% in small heaps, 1.5% elsewhere |
| Gravel | Fine layers turned and stretched so they no longer line up into a repeating squiggle; their relief halved |
| Lichen | Big pale blocks 35% (was 65%), smaller patches |
| Speed | First try (1 m cells, rubble at 50%) built about 57,000 stones and ran at 12 to 15 fps. Now about 13,000 on the Trient scree. Stone shading uses three-layer noise. Headless readings at 2x: Trient scree 38 to 42 fps, French scree 44, col 60, but unreliable this round (a lower-resolution test read slower than full resolution, so something else was using the graphics card) |
| Open | Caitlin's own fps reading on the scree; Blender rocks to replace the code-made shapes |

#### Rock formations (2026-12-01 afternoon)
Caitlin: "Bigger for where it makes sense. Make them more like formations. ask the geologist about what that means." Geologist: review section 12 (sources S189 to S195, now logged). Caitlin approved steps 1 to 4 and 6 ("yes, go"); step 5 (moraine blocks, Les Herbagères slump, cargneule knobs) not approved.

| | |
|---|---|
| Below-rock map | `world/source/terrain/below_rock.py` writes `below_rock_near_2m.png`: metres downhill from the nearest rock cell (map 3, 4, 6) or ground of 40 degrees or more, up to 200 m, 2 m cells. Rock or steep sources cover 23% of the near area |
| Limestone zone | `ground-types.js`: the Quinten limestone box north of the col (review 12d, GeoCover bounding box, edges wandered about 40 m) is its own rock kind, mid-grey |
| Outcrops | `ground-detail.js` buildOutcropTile: where the map says rock, one piece per 3 m cell (90%), laid along the slope and sunk 40 to 55%: schist sheets 4 to 7 m wide and 1 to 2 m thick, limestone slabs with a second step below, granite chunky blocks; taller at 40 degrees or more. Out to 250 m, dissolving over the last 50 m |
| Loose blocks | Sorted down the scree by the below-rock distance: up to 0.5 m near rock, about 1 m mid-slope, 2 m at the toe (scree here, turf 6 m downhill); 2 to 5 m blocks at 8% of toe blocks, never on schist; schist capped at 0.5 m. Boulder groups and fields removed (not mapped, review 12a) |
| Col floor | Single blocks 0.5 to 2 m, about one per 1,000 m2, often pale granite, half buried |
| Seen (2x, headless) | Outcrops read as rock coming out of the slope on the limestone patch north of the col; on other mapped rock patches they were hard to see from my test spots. 46 to 60 fps |
| Open | Outcrops are still built from the same broken-stone shapes, so up close they read as stacked slabs; sculpted outcrop pieces from Blender would help |

#### Rock ledges, option A (2026-12-01 evening)
Caitlin chose option C (ground ledges plus sculpted Blender shelves later), starting with A ("ok go"). A separate scree big-block change was started by mistake and undone before this work, at her request; the scree is as after the formations pass.

| | |
|---|---|
| Ledge map | `world/source/terrain/outcrop_ledges.py` writes `outcrop_ledges_near_2m.png` (8 bit, 2 m cells, 135 KB) and `.json`. Where the map says solid rock (values 3, 4, 6), the smoothed height is snapped to treads with short risers; step height 1.5, 3.5 or 7 m blended by slope so treads stay about 6 m wide; raised 0.8 m; faded to 0 over about 6 m at the rock edge through a wobbly mask. Offsets -3 to +0.8 m over 7.6% of the near area. A look on real placement |
| Game | `terrain.js`: the offset is added to the near mesh once at load (faded to 0 over the last 40 m of the near mesh, so it meets the core level), before the height lookups are built, so bird, camera, grass and stones follow it. Steep faces inside rock get bare rock colour. `?ground=ledges` shows the offset |
| Stone-piece outcrops | Switched off by default (they covered the ledges and cost frame rate); `?outcrops` shows them |
| Seen (2x, headless) | Limestone outcrop north of the col 54 to 58 fps; Swiss rock 46; meadow 53 (the meadow reading varied between 53 and 60 across runs). The rock reads as bare rock faces, but the steps themselves are soft: on the 2 m mesh a 1.5 to 3.5 m step spans only one or two cells, so the treads and risers blur into a rough slope. Left for Caitlin to decide (finer mesh near the bird, larger steps, or the Blender shelves) |
| Caitlin's reasons | _(Caitlin to add)_ |

#### No loose stones on the ledges (2026-12-02, late evening 2026-12-01 ET)
Caitlin: "the outcrop/edges probably don't need the random rocks like the ground - that looks weird. I want you to focus on the formations and the realism on that". `ground-detail.js`: loose blocks and small stones fade out where the ground-type weight for rock passes 0.1 to 0.4, so the ledges are bare rock; stones stay on the scree below. Headless at 2x: limestone outcrop 60 fps, Swiss rock 55

#### Rock faces by rock type, and turf on ledge tops (2026-12-02, evening 2026-12-01 ET)
Caitlin on the rock-face plan: "you are spot on with how that type of rock should look". She approved steps 1 and 2 ("send it on this part").

| | |
|---|---|
| Rock faces (terrain.js) | Patterns worked out in 3D from each point's position (east, height, north), not projected from above, so steep faces do not smear. Limestone: beds about 22 cm (fade out with distance) and step lines about every 1.6 m of height, vertical joints, mid grey, darker streaks down the faces. Schist: thin wavy brownish layering about 6 cm, flaky. Granite and gneiss: two near-straight joint sets at right angles (about 2.5 and 1.7 m apart) and sheeting about every 1.4 m, pale, lichen on upward-facing surfaces. Cracks darker and given depth through the bump. Rock kind from a limestone flag added to the ground texture (alpha) and the existing light-or-dark map. A look following geology review 12c, not survey data |
| Ledge tops | Grass grows on rock only where the stepped ground is flatter than about 20 to 30 degrees, in patches; never on the faces. The shader gives thin turf colour on flat treads only |
| First try | Fine beds and curvy joints turned into a contour-map and squiggle pattern at a distance; fixed with straight joint sets and beds that fade once smaller than a few pixels |
| Seen (2x, headless) | Limestone outcrop 60 fps (two views), Swiss rock 50, meadow 60. The limestone reads as layered rock with steps; beds and joints together still look a little like a regular grid in places; the 2 m ground keeps ledge edges soft |
| Caitlin's reasons | _(Caitlin to add)_ |

#### Undo, then a Blender limestone texture (2026-12-02, evening 2026-12-01 ET)
Caitlin on the rock-face pattern in the game: "yup that looks pretty bad". She chose "Undo, then a Blender rock texture".

| | |
|---|---|
| Undo | Rock-type face pattern (beds, joints, rectangles, turf tint on rock) removed from `terrain.js`; rock back to the plain grey. Ledge stepping off by default (`?ledges` shows it). Loose stones stay cleared off the rock. Grass on rock only under about 10 to 15 degrees |
| Dark slope | Not reproduced at the limestone outcrop (meadow there is normal green with ledges on or off). Leading guess: shadow baked into the aerial photo, which also thins the grass because grass follows photo greenness. Location asked |
| Texture | `world/source/rocks/textures/make_limestone.py` builds `limestone_tile.blend` (procedural nodes, no photos) and bakes 2048 px base colour, normal, roughness and AO to `world/exports/rocks/textures/`. Seamless: patterns taken on a doughnut in 4D noise, beds a whole number per tile. Controls in a "Controls" frame: two greys, beds per tile (10), crack depth, streaks, lichen. Based on review 12c (pale to mid grey, beds, vertical joints, dark streaks, sparse lichen); a look, not data |
| Tries | First bakes had a crocodile-skin grid of joints and lens-shaped cracks (cell pattern on stretched doughnut coordinates); joints replaced by three near-straight vertical cracks per tile, open over part of their height; beds made bolder with a slightly different grey per bed |
| Game (draft) | `terrain.js`: base colour and AO projected from three sides (3 m tile, blended by surface direction) on limestone rock only, where the ground-type texture's limestone flag is set. Normal map not used yet (AO drives the bump). Download adds about 3.8 MB of PNG |
| Seen (2x, headless) | Limestone outcrop 59 to 60 fps, Swiss rock 56, meadow 60. Bedding lines are visible but faint at walking distance; the face is still pale and flat-looking |
| Caitlin's reasons | _(Caitlin to add)_ |

#### The near-black slope (2026-12-02, evening 2026-12-01 ET)
Caitlin: "1861 on the swiss side" (elevation about 1,861 m), and that some of the black could be trees.

| | |
|---|---|
| Found | At about 1,858 m on the Swiss side (x 870, z -699) the ground is near-black green with very few grass tufts (about 21,000 drawn versus about 229,000 in open meadow at the same height nearby) |
| Cause | The raw land-cover view shows that patch is swissTLM3D Gebueschwald (shrub forest, class 7). In the aerial photo it is dark canopy flattened onto the ground; the game draws no shrubs yet, so it shows as dark turf. The placeholder treeline tint (forest colour below 2,000 m in these years) darkens it further. Open meadow at 1,861 m nearby looks normal green |
| Not a photo shadow | No separate shadowed open ground was found at this height on the Swiss side |
| Fix | None applied: it is forest or shrub, a future layer, not something to brighten into meadow |

#### Limestone normal map in the game (2026-12-02, evening 2026-12-01 ET)
Caitlin: "yes go" (the normal map; the shrub clumps are on hold).

| | |
|---|---|
| Change | `terrain.js`: the limestone normal and roughness maps are projected the same three ways as the colour (3 m tile, weights from the ground's direction), turned into world directions with a "whiteout" blend, and mixed into the lighting normal on limestone rock within the close range (60 m). Strength 4 times the baked normals (`LIME_NORMAL_STRENGTH`, a look), since as baked they barely showed. Roughness scales the material's roughness. The AO-driven bump on limestone is reduced to a third, so the relief isn't doubled. Download adds the normal (5.6 MB) and roughness (1.5 MB) PNGs |
| Seen (2x, headless) | The bed lines and joints now catch the light as fine relief at close range; at walking distance the face still reads fairly flat and the regular bed spacing can look like siding. Limestone outcrop 56 to 60 fps, Swiss rock 60, meadow 60 |
| Not done | A low-sun check (the sun is fixed in the scene); shrinking the texture files |
| Caitlin's reasons | _(Caitlin to add)_ |

#### Steep striation and rock fins (2026-12-02)
Caitlin sent private reference photos of the Balme ridges and the ENS DahUlm page, then chose "Fins from Blender + new texture" (replacing the finer-ground plan).

| | |
|---|---|
| Geology | Review section 13: no strike or dip measured within 1.25 km of the col (missing). Nearest Swiss points (S196) and the BRGM notes (S176) bound it: strike 030 (015 to 045), dip 80 (70 to 90) toward 120 for the Chamonix-zone rocks; sheared gneiss 022 / about 80 toward 112. A guess, tightly bounded. Sources S196 to S199 logged (S198 credits the ENS DahUlm students, Marck, Rizet and Dubois) |
| Textures | `world/source/rocks/textures/make_striation.py` (grew from make_limestone.py) bakes limestone, schist and gneiss sets at 1024 px with layering grouped into packets of strong tone (Band contrast control). `.blend` per rock with Controls. Only colour and normal are loaded in the game (about 3 MB for schist and gneiss; the earlier 2K limestone set is still used) |
| Game | `terrain.js`: rock texture chosen per pixel (limestone flag, else schist or gneiss by rock lightness), laid along the layer planes from strike 030, dip 80 to 120 (`LAYER_STRIKE_DEG` and friends); stripes follow the real layering wherever the ground cuts it |
| Fins | `world/source/rocks/make_fins.py` drafts 8 fin, rib and blade shapes (stacked leaning sheets with blocky broken tops) into `fins_draft.blend` and `world/exports/rocks/fins.glb` (197 KB). `ground-detail.js` places them in rows along the strike (rows about 2.6 m apart, broken into runs) on mapped rock and ridge crests, up to about 35 degrees, 0.3 to 2 m tall, leaning with the dip, out to 70 m |
| Seen (2x, headless) | Limestone faces now show clear steep banding. Fins appear on crests and rock but read as flat grey slabs or walls rather than weathered layered rock; they lack texture and lichen variety and are too regular. 53 to 60 fps at crests, limestone and Swiss rock |
| Caitlin's reasons | _(Caitlin to add)_ |

#### Fin pass: wedges with depth (2026-12-02 morning)
Caitlin: "yes" to the fin pass; then (via the thread) the fins looked like tombstones or rock crystal and need ledges behind them, and from above or end-on they were paper-thin sheets.

| | |
|---|---|
| Shapes (`make_fins.py`) | Each piece is now a wedge of 10 to 20 sheets of uneven thickness, about 1.8 to 3.2 times its front height deep: the front sheets tallest with ragged, broken tops, the rest stepping down into the turf; ends broken off and tapering into the ground; layers lean; base sunk 45 cm. Two of the eight are mostly low ledge with a short raised edge. Preview renders from the side, end and above (`fins_preview_*.png`) to check none read as thin plates. `fins.glb` 466 KB |
| Game (`ground-detail.js`) | Fins get banding across their layers and paler weathered tops in the shader; lichen on about 70% of pale-rock fins and 30% of others, bigger patches. The ramp points down the dip (120). Shorter on grassy crests (about 0.25 to 0.75 m) and fewer there; on mapped rock up to 2 m. Range 50 m |
| Seen (2x, headless) | Shapes read as solid stepped wedges in Blender from all three views. In the game they are now small and sparse on the grassy crests tested and hard to judge; the limestone faces keep their banding |
| Speed | Not measurable this round: every spot, including empty meadow that read 60 before, held at about 24 to 37 fps, so something else on the Mac was using the graphics card |
| Caitlin's reasons | _(Caitlin to add)_ |

#### Fins fused into solid rock (2026-12-02 morning)
Caitlin: the wedge fins looked "like cardboard layers stacked against each other" and need to "smooth into each other". (An earlier "I don't see it changed" was a slow load on her side; the fin and rock texture URLs now carry a version tag so a stale copy can't show.)

| | |
|---|---|
| Fix (`make_fins.py`) | Each piece's sheets (now closed boxes) are fused into one body with a voxel remesh (3.5 cm), smoothed to round the box edges, given shallow grooves (about 2 to 3 cm) where the old sheets met, lumped with noise at two scales, then decimated to about 4,000 triangles. Ramps raised so the back of each wedge stays above the grass (back lip about a fifth of the front height) |
| Not done | Baking normal and AO maps from the dense version onto the light one: the fins share one instanced material in the game, so each shape would need its own maps; next step if wanted |
| Game | `fins.glb` 682 KB. Crest fins a little denser and taller again (0.4 to 1 m) |
| Seen (2x, headless) | From low on the crests the fins read as solid, layered rock outcrops with a broken front and a body falling away, lichen on top; some still have pointed tops. 43 to 60 fps at the crests (54 and 60 with fins in view; one 43) |
| Caitlin's reasons | _(Caitlin to add)_ |

#### Straight layers, baked fin maps, rock breakup (2026-12-02 midday)
Caitlin: "Better. If we can get rid of the wavy lines from a side view that would be good." Plus the thread's brief on the ground striation: no worm squiggles, no uniform bright hairlines, break the rock up, keep the bands on the real strike and dip.

| | |
|---|---|
| Fins, lines | The fin shader's layer bands no longer wobble with noise: they run straight across the layering (`ground-detail.js`, fin branch) |
| Fins, baked maps | `make_fins.py` keeps the dense remeshed rock and bakes its detail (normal, tangent space) and its crevice shadow (AO) onto each simplified fin, 512 px each: `world/exports/rocks/fins/fin_1..8_{normal,ao}.png` (about 250 to 380 KB each). The game gives each fin shape its own material with its maps; UVs and normals stay as exported. `fins.glb` 1.1 MB |
| Striation textures | `make_striation.py`: layer waviness cut (limestone 0.6 to 0.12, schist 1.6 to 0.25, gneiss 1.0 to 0.2), joints down to 1 or 2 per tile and nearly straight (wobble 0.35 to 0.03), thin bed lines at 30% strength so the tone packets carry the layering. All three sets rebaked |
| Ground shader | `terrain.js`: the noise seams on bedrock (the likely worm squiggles) replaced by straight joints square to the strike, about 2.3 m apart, stepping at each 0.9 m packet and open only over short stretches. Darker weathered patches on the rock, and on the flatter rock patches of gravel and turf a few metres across. Bands still laid along strike 030, dip 80 to 120 |
| Seen (2x, headless) | Fin side view: no wavy lines; crevices darker from the AO, faces a little smoother; layering on fins is now subtle. Ground rock: no squiggles or hairline grid, banding reads as packets with darker patches. The steep faces are still one large banded sheet, since turf and gravel breakup is kept to the flatter parts |
| Speed | 23 to 56 fps across the test spots (meadow 42), lower than the morning's 43 to 60; not a clean reading, the earlier rounds showed other load on the Mac |
| Caitlin's reasons | _(Caitlin to add)_ |

#### No drawn lines on rock (2026-12-02 late morning)
Caitlin, on the fins and then the ground: "it's the vertical lines where the layers get smoothed together. They need to blend and just create the shape, not look like a layercake", "same issue on the ground shot", and straight cracks are unnatural unless the pieces really separate in 3D.

| | |
|---|---|
| Test | With the baked fin maps switched off the vertical lines stayed, so they came from the fin shape (sheet seams and the grooves cut along them) and the fin shader's layer bands, not the bake |
| Fins (`make_fins.py`) | Grooves removed. The sheets now share one ragged ledge outline and change smoothly from one to the next, so they fuse into one body; block heights kept close (no tall pillars). Bigger voxels (5 cm) and lighter smoothing. Rebaked with large UV pieces, 128 samples, a 16 px margin and short-range AO |
| Fins (game) | Layer bands removed from the fin shader; soft patches of tone only |
| Textures (`make_striation.py`) | Bed lines, joints, thin bands, per-layer ridges and vertical streaks all switched off; tone varies only in soft irregular patches. All three sets rebaked |
| Ground (`terrain.js`) | Painted joints removed: no drawn cracks at all |
| Seen (2x, headless) | No lines on the fins or the ground rock from her angles. The fins now read as rounded, fairly smooth boulders: the layered, stepped character is mostly gone. The ground rock is plain mottled grey |
| Speed | 26 to 60 fps across the test spots (meadow 60, rock 39 to 54, fin crest 26 to 27) |
| Caitlin's reasons | _(Caitlin to add)_ |

Caitlin's verdict on the pass above: "better!" and "I think they are great and you did not swing too far." Shapes and rock look kept as they are.

# Code review: real terrain in the web scene

Date: 2026-11-29
Branch: world-balme (uncommitted changes)
Scope: `web/src/terrain.js` (new), `main.js`, `bird.js`, `camera.js`, `config.js`, `hud.js`, `index.html`, `style.css`, `web/README.md`, and the old stand-in files.
Reviewer: code-reviewer agent. No code was changed.

Note on method: I had no shell, so I could not run `git diff`. I read every file in `web/` in full and checked comments against `world/exports/terrain_heights/info.json`. Some issues below may be older than this change. They are listed because a new reader meets them now.

## Overall read

Mostly easy to follow. The scene now has a clear shape: `main.js` sets up the stage, `terrain.js` loads the ground, `bird.js` walks on it, `camera.js` follows. The top-of-file comments are good, and `config.js` keeps its promise of "design settings, not facts".

Three things make it harder for a designer to pick up:

1. **The README still describes the old spike.** It lists five files that are no longer used and explains trees, snow and trail colors that are not drawn.
2. **The shader part of `terrain.js` has no explanation of how it works.** Someone new to Three.js will not know why text is being swapped inside the shader, or what `vHeight` is.
3. **Some numbers have no label.** You can't tell whether they are looks, game feel or data: the 50 m walk margin, the 2 m soft band edge, the marker ring size, the zoom speed.

## Issues

### Should fix

| File and line | Issue | Suggested change |
|---|---|---|
| `web/README.md` whole file | Still says "Spike version, 2026-11-23. Stand-in slope". The Files table lists `slope.js`, `trees.js`, `trail.js`, `traces.js`, `massif.js` and has no `terrain.js`. The "What you see" table describes green ground, cone trees, a treeline line, white snow and a brown path, and none of these are drawn now. Credits say "No research sources yet". It does not mention the roughly 50 MB load or the `world/exports/` files the page needs. | Rewrite for the terrain build. Add `terrain.js` and the two inputs (`terrain.glb`, `terrain_heights/`). Cut the "What you see" table down to what is on screen today (amber band, ring and "You" label, event box, status tags). Add IGN, swisstopo, Copernicus and OSM to the credits, and note that the Draco decoder also loads from a CDN. |
| `web/src/slope.js`, `trees.js`, `trail.js`, `traces.js`, `massif.js` | Nothing imports these files any more. A new reader will think they are part of the scene. | Delete them in their own commit, and say in the README that the stand-ins are in git history (commit `a29bcff` and earlier) in case the trail or hut logic is useful for the year layers. Or move them to `web/old/` with a one-line note. Caitlin's call. |
| `web/src/terrain.js` 42-62 | The shader injection works but has no explanation. Nothing tells a reader that Three.js builds its shaders from named chunks (`#include <common>`, `<begin_vertex>`, `<map_fragment>`), that this code adds lines right after those chunks, or that `vHeight` is the real height in metres handed from the vertex step to the color step. | Add a short plain comment block above `addBandTint`, for example: "Three.js writes the shader for us. Just before it compiles, we add a few lines after three named chunks: one passes each point's real height (vHeight) along, one tints the color when that height is inside the band, and one draws a darker line at the bottom of the band." Then add one comment per `.replace`. |
| `web/src/terrain.js` 55, 58 | Unlabeled numbers inside the shader: `2.0` (soft edge of the band, in metres), `0.7` (how much darker the line is), `0.8` (line strength). | Make them named constants next to `BAND_STRENGTH`, for example `BAND_SOFT_EDGE_M = 2`, `LINE_DARKEN = 0.7`, `LINE_STRENGTH = 0.8`, all under the existing "A look choice, not data" comment. |
| `web/src/terrain.js` 54, 71, 103-104 | `-1` is used to mean "no band", and the shader checks `bandLow > 0.0`. A reader has to guess this. | Add a comment where `band` is created: "-1 means no band this year (the value is missing), so the shader skips the tint." |
| `web/src/terrain.js` 89 | `const margin = 50;` has no label. Is it data or design? | Move it to `config.js` as `walkEdgeMarginM: 50`, with a comment like: "Keeps the bird this many metres inside the detailed core ground, so it never walks to the edge. A game choice." |
| `web/src/hud.js` 34 | The comment says "The bird's height is real (read off the terrain)". `info.json` says that near and core ground where tracks, pads and terraces were removed is "an estimate, not measured". So the comment is not quite true everywhere. | Change it to something like: "The bird's height comes from the terrain. It is measured ground, except where today's human features were removed and the ground was refilled (see changes_*.u8)." Flag this to the checker too, in case the panel should say so. |
| `web/src/main.js` 1 | Says "Starts the spike ... builds the stand-in world". | "Starts the scene: loads the data and the real Col de Balme terrain, places the bird and camera, and runs the loop." |
| `web/src/main.js` 5 | `metaNumber` is imported but never used. Nothing else uses it either (`data.js` 45-49). | Remove the import. Remove `metaNumber` from `data.js` too, unless a planned layer needs it. |
| `web/src/terrain.js` 101 | `credits: info.credits` is returned but never used. The credits are typed out by hand in `index.html` 57. There are now two copies that can drift apart. | Pick one. Either fill `#credits` from `terrain.credits` in `main.js`, or drop `credits` from the return value and add a comment in `index.html` saying the text must match `info.json`. |

### Nice to have

| File and line | Issue | Suggested change |
|---|---|---|
| `web/src/terrain.js` 25-40 | `sample` uses one-letter names (`n`, `v`, `fc`, `fr`, `c0`, `r0`), and three things are unexplained: the `- 0.5` (each value sits in the middle of its cell), the `/ 65535` (heights are stored as whole numbers from 0 to 65535, stretched between `min_m` and `max_m`) and the blending between four neighbors. The comment "at a grid point" undersells it, since it works at any point. | Rename to `size`, `heightOf`, `colFraction`, `rowFraction`, `leftCol`, `topRow`. Rewrite the comment as: "Height in metres at any spot, blended from the four nearest grid values. Each value sits in the middle of its cell (hence the 0.5). Stored heights are 0 to 65535, stretched between the grid's min_m and max_m. Returns null outside this grid." |
| `web/src/terrain.js` 20-23 | `loadGrid` does not check `response.ok`, while `data.js` 5 does. If a file is missing, the page sits on "Loading..." with an unclear error. | Copy the `if (!response.ok) throw new Error(...)` line from `data.js`. In `main.js`, show a plain message in `#loading` if loading fails. |
| `web/src/terrain.js` 76-85 | "Near, then core, then far" only works if `info.json` lists the grids in that order. The code never sorts them. `return 0` outside every grid quietly puts the bird at sea level. | Add to the comment: "Relies on info.json listing grids finest first." Add a comment on `return 0` saying why it is safe (the bird is clamped inside the core, so it never gets there). |
| `web/src/terrain.js` 88-95 | The bounds math with minus signs (`-(core.y_max_m - core.cells * core.cell_m) - margin`) is correct but hard to follow. | Name the edges first: `coreWest`, `coreEast`, `coreNorth`, `coreSouth` in metres. Then turn north into z in one commented line ("z is south, so z = -north"). |
| `web/src/terrain.js` 13 | The Draco URL pins `0.160.0`, and so does the import map in `index.html` 11-12. If one changes without the other, models fail to decode. | Comment: "Must match the Three.js version in index.html." |
| `web/src/terrain.js` 16, `index.html` 35, `slope.js` 12 | The band amber `#e0a23a` is written in more than one place. | Comment in both spots saying they must match, or set the legend swatch color from `BAND_COLOR` in code. |
| `web/src/terrain.js` 47, 56-57 | Band color goes in as a uniform, but strength and line width are pasted into the shader text with `toFixed`. Two ways of doing the same job. | Either pass all of them as uniforms, or add a comment saying the fixed ones are baked in at compile time and need a reload to change. |
| `web/src/terrain.js` 71-74 | It's not obvious that every mesh shares the same `band` object, so one `setBand` call updates all three meshes at once. That's a good design, and it deserves a comment. | "All meshes share these two values, so setBand repaints every mesh at once." |
| `web/src/main.js` 17 | `logarithmicDepthBuffer: true` has no reason given. | "The world runs from 5 cm in front of the camera to 80 km away; this keeps far ridges from flickering." |
| `web/src/main.js` 22, 24 | Sky color `#a9c3e3` appears twice. | One constant, `SKY_COLOR`, labeled as a look choice. |
| `web/src/main.js` 26 | "as in the photo-matched previews" does not say where those previews are. | Add the file path. |
| `web/src/main.js` 44, 54-55, 61, 68, 154-155 | Design numbers spread through `main.js`: ring size `0.6, 0.8`, ring growth `250`, the wide-view camera positions, `openingHoldSeconds`, scroll sensitivity `0.0015`. | Move them into `config.js` under "Camera and opening" and "Bird marker" headings, so every feel setting lives in one place. Keep the comments. |
| `web/src/main.js` 107-124 | The treeline, snowline and trail are still read and shown in the panel but not drawn. The comment on 122 says so, which is good. But `hud.js` 41 tells the player "In the trees" when no trees are on screen. | Not a code fault. Flag to Caitlin and the checker as a possible confusing moment until the treeline layer is back. |
| `web/src/config.js` 19, 22 | `birdTurnSpeed` and `heading` have no units, and the comments don't say which way heading 0 faces. | "Radians per second" and "radians; 0 faces south, negative turns toward west". |
| `web/src/camera.js` 18-19, 34, 37 | `ease` and `zoomEase` don't say what a bigger number does. `0.4` (camera stays above the ground) and `0.25` (look point above the bird) are unlabeled. | "Higher catches up faster." Name `minCameraClearance = 0.4` and `lookHeight = 0.25`. |
| `web/src/camera.js` 27-31, 49-53 | The "behind the bird" position is worked out twice. | A small `behindBird(bird, heading, out)` helper used by both. |
| `web/src/bird.js` 66-67 | Bob numbers `0.8`, `6`, `0.03` are unlabeled. | "A look choice: about 3 cm bob, six steps per ..." or named constants. |
| `web/index.html` 6 | Title is still "Ptarmigan spike". | "Ptarmigan: Col de Balme" or whatever Caitlin prefers. |
| `web/style.css` 6/66 and 33/42 | `#standin-banner` and `#clock { bottom }` are each set in two places. | Merge each into one rule. |
| Across files | "metres" in `terrain.js`, `config.js`, `main.js`, "meters" in `hud.js`, `data.js`. | Pick one spelling for comments. |
| `clock.js` 2, README 32 | Both say the clock "never loops". `docs/decisions.md` (2026-11-23) says it loops back to 1850 and picks a future after about 30 seconds. Outside this change. | Note for the engine developer and Caitlin. The code and README agree with each other but not with the decision log. |

## Done well

- **The header comment in `terrain.js` (lines 1-7).** In seven lines it says where the ground comes from, what the units are, where the origin is, which way each axis points, and why there are two files (one to look at, one to walk on). This is the kind of comment a designer can learn from.
- **The honesty comments.** `config.js` opens by splitting design choices from facts, and `main.js` 122 says plainly what is not drawn yet. The banner in `index.html` 24 tells visitors the same thing in plain words.

---

## Follow-up review: quiet screen, About drawer, band toggle, treeline tint, smoothed camera

Date: 2026-11-29 (second pass)
Branch: main (uncommitted changes, after the world-balme merge)
Scope: `web/src/terrain.js`, `main.js`, `camera.js`, `hud.js`, `config.js`, `index.html`, `style.css`, `web/README.md`, all read in full. `bird.js` was not reread.
Reviewer: code-reviewer agent. No code was changed. Line numbers below are for the current files.

### Overall read

The JavaScript got easier to follow. Most of the first pass was fixed: the shader now has a plain explanation above it, the `-1` meaning is written down, design numbers moved into `config.js` with units, credits come from one place, and missing files give a clear message. The new camera comment and the drawer code in `main.js` are short and readable.

Two parts got harder:

1. **`style.css` is now two layouts stacked on top of each other.** The old panel layout is still at the top, and the new "quiet screen" layout sits under a divider at line 78 and overrides it. A designer reading top to bottom meets rules for things that no longer exist (`#standin-banner`, `#panel`, `#year-row`), and has to read both halves to know what `#event`, `#keys` or `#credits` actually look like.
2. **The shader grew a second job without growing clearer.** `addBandTint` now also paints the treeline, with about ten bare numbers in one line, and the GLSL declarations are packed into single long strings.

### Status of first-pass items

| First-pass item | Now |
|---|---|
| README describes old spike | Mostly fixed. A few stale lines remain (see table) |
| Stand-in files unused | Still there; README says it is Caitlin's call. Fine as long as she decides |
| Shader has no explanation | Fixed (`terrain.js` 58-64) |
| Band numbers `2.0`, `0.7`, `0.8` unnamed | Still open (`terrain.js` 87, 90) |
| `-1` means no band | Fixed (comment at 62, 135) |
| Walk margin unlabeled | Fixed (`config.js` 27-28) |
| hud.js "height is real" | Fixed (`hud.js` 36-37) |
| main.js header, `metaNumber` import | Fixed in `main.js`. `metaNumber` is still exported and unused in `data.js` 46 |
| Credits in two copies | Fixed (`main.js` 45-49) |
| `response.ok` on grids | Fixed (`fetchOk`) |
| `sample` names, grid order, bounds math, Draco pin | Still open |
| Colors in more than one place | Worse: forest green and band amber are now each in three places |
| Sky color, log depth buffer, previews path | Still open |
| Units on turn speed and heading | Fixed |
| Camera `ease`, `0.4`, `0.25`, repeated "behind" math | Still open |
| Title "Ptarmigan spike" | Still open |
| Clock loop vs decision log | Fixed: `clock.js` 1 and README now say it loops |

### Should fix

| File and line | Issue | Suggested change | Priority |
|---|---|---|---|
| `web/style.css` 6-10, 12-16, 64-65 | Rules for elements that no longer exist in `index.html`: `#standin-banner` (twice), `#panel`, `#year-row`. The comment at 64 explains placement of a banner that is gone. | Delete them. | Should fix |
| `web/style.css` 17-18 vs 83-85; 40 vs 93; 42-47 vs 95; 71-75 vs 110; 33 vs 111; 86-89 vs 91 | The same element styled twice, with the second rule undoing the first. `#credits` is set to `position: fixed` in a corner and then reset to `static` inside the drawer; it only ever lives in the drawer now. `#event` sets `pointer-events: none` then `auto`, and `bottom: 48px` twice. | Merge into one rule per element, keeping the values that win today. Then remove the divider comment at 78, since there is only one layout. |
| `web/style.css` 49-50 | `#event .status` and `#event small` style things the event box no longer contains (`hud.js` 69 writes only `<strong>`, text and a button). | Delete. |
| `web/style.css` 32 | Comment says year controls "live folded inside the panel". They are in the drawer now. | "Year controls are folded inside the About drawer: the clock runs on its own; scrubbing is for demos only." |
| `web/style.css` whole file | Once merged, the order is hard to scan. | Order by place on screen with a one-line heading comment each: page, top-left corner, map key, notice bar, event box, drawer, future dialog, helpers. |
| `web/src/terrain.js` 65 | `addBandTint` now adds the treeline tint too. The name hides half of what it does. | Rename to `addYearTints`, or split into `addTreelineTint` and `addBandTint` that each add their own lines. Splitting is easier to read. |
| `web/src/terrain.js` 82-83 | The treeline edge is about ten bare numbers: `18.0`, `0.011`, `0.013`, `7.0`, `0.047`, `0.031` (the wiggle) and `-12.0`, `+6.0` (how far the forest fades below and above the line). The comment says "about 25 m", which a reader has to work out is 18 + 7. | Name them next to `FOREST_COLOR` under the "look choice, not data" comment, for example `TREELINE_WANDER_M = 18`, `TREELINE_WANDER_SMALL_M = 7`, `FOREST_FADE_BELOW_M = 12`, `FOREST_FADE_ABOVE_M = 6`, with one line: "Two slow waves across the map so the edge looks natural. The wave sizes are invented, not mapped forest." Leave the four wave frequencies inline but say they are "waves roughly every 500 m and 150 m". |
| `web/src/terrain.js` 87, 90 | Still open from the first pass: `2.0`, `0.7`, `0.8`. | Same as before: `BAND_SOFT_EDGE_M`, `BAND_LINE_DARKEN`, `BAND_LINE_STRENGTH`. |
| `web/src/terrain.js` 74-77 | Each block of GLSL declarations is one long line with `\n` inside, and the order is mixed (`vGround` sits between band uniforms and treeline uniforms). This is the hardest part of the file to read. | Write each as a template string with one declaration per line, grouped: "passed from vertex to fragment" (`vHeight`, `vGround`), "band" uniforms, "treeline" uniforms. Same output, much easier to read. |
| `web/src/terrain.js` 16 | "(option 1)" means nothing without the decision log. | "(decision 2026-11-29, terrain photo option 1, in docs/decisions.md)". |
| `web/src/terrain.js` 17, `index.html` 32, 62 and `terrain.js` 22, `index.html` 33, 63 | Forest green and band amber each appear three times as hex codes. Change the look in `terrain.js` and the key silently goes wrong. | Set the swatch colors from `FOREST_COLOR` and `BAND_COLOR` in code (export them, or have `terrain.js` return them), or at minimum a comment at each spot: "must match terrain.js". |
| `web/index.html` 32-33, 41, 58, 92 | "placeholder numbers" is typed into the page by hand in five places. When `data.json` gets real sourced values, these lines will keep saying placeholder, or worse, a later edit will change some and not others. The forest key also stays on screen when the treeline is `missing` and no forest is drawn. | Fill the key's status words from the data (`values.treeline.status`, `values.bandLow.status`), the same way the drawer rows already do. Hide the forest key when the treeline value is null, like the band key. Flag to the checker: labels must follow the data. |
| `web/src/main.js` 207, 214, 216, 223, 80, 56 | Feel numbers still loose in `main.js`: the `+ 6` second fallback for the opening, the band fade-in range `0.15` to `0.6`, the `0.05` key threshold, the `0.2` "You" label threshold, scroll `0.0015`, ring `0.6, 0.8`. | Move to `config.js` under "Camera and opening" and "Bird marker" (it already has `markerGrowth`), each with a short line on what a bigger number does. |
| `web/README.md` 3, 31, 53-54, 63 | Stale bits: says "on branch `world-balme`" (it is merged to main). "Year controls (folded in the panel)" (now in the drawer). Files table: `index.html` "Page, panel and clock markup", `style.css` "Panel, clock and banner styles", `hud.js` "Panel and clock text". There is no panel or banner now. `terrain.js` row does not mention the treeline tint. | Update the three file jobs: `index.html` "Corner year and height, map key, notice bar, About drawer, future dialog, import map"; `style.css` "Layout of those pieces"; `hud.js` "Corner text, drawer numbers and status, history list". Add "and the treeline tint" to `terrain.js`. Add Escape (closes the drawer) to Controls. |
| `web/src/hud.js` 44 | Comment says "Trees aren't drawn yet". The treeline tint is drawn now. | "Only a tint is drawn, no tree models, so this says 'below the treeline' rather than 'in the trees'." |

### Nice to have

| File and line | Issue | Suggested change | Priority |
|---|---|---|---|
| `web/src/main.js` 82-84, 96-98, 115, 160-162 | Four separate `keydown` listeners spread through the file, with two different ways of ignoring typing (`tagName !== 'INPUT'` and `target === document.body`). | One "Keyboard" section with one listener and a short table-like comment: Z zoom, B band, Escape drawer, Space clock. Use the same guard for all. | Nice to have |
| `web/src/main.js` 199-246 | `frame()` now does six jobs: clock, bird, camera, opening, band fade, marker and label, history, panel. | Pull out `updateBandAndMarker(zoom)` and `updateHistory(year, future)`. Each gets a name that says what it does, and `frame()` becomes a readable list. | Nice to have |
| `web/src/main.js` 205-206 | The comment is one sentence split by a full stop: "...landed on the bird. (or a few seconds after...". | Join into one sentence. | Nice to have |
| `web/src/main.js` 46 | `const c = terrain.credits;` one-letter name. | `credits`. | Nice to have |
| `web/src/main.js` 73, 122; `terrain.js` 122 | Local copies that only rename a config value (`openingHoldSeconds`, `autoChoiceSeconds`, `margin`). Not wrong, but one more name to track. | Use `config.openingHoldSeconds` and `edgeMargin` directly. | Nice to have |
| `web/src/hud.js` 51 | `renderClock` takes `first` and `last` and never uses them. | Remove from the signature and from the call in `main.js` 242. | Nice to have |
| `web/src/hud.js` 18 | `meters()` also formats the trail state (a word, not a height). | Rename to `formatValue`, with a comment: "Heights get 'm'; words like the trail state pass through." | Nice to have |
| `web/src/hud.js` 65 | `tagFor` turns `measured` into "documented" and `projected` into "planned" for history events, with no reason given. A reader may think the status rules are being bent. | One line: "For dated events, 'measured' reads as 'documented' and 'projected' as 'planned' (a planned date, not a climate projection)." Check the wording with the checker. | Nice to have |
| `web/src/hud.js` 29-38 | The drawer list is rebuilt with `innerHTML` every frame, even when the drawer is closed. Works, but a reader may copy the pattern. | Only render the drawer rows when the year's values change (`main.js` already has `lastPainted` for this). | Nice to have |
| `web/src/main.js` 103-112, `index.html` 47 | Opening the drawer does not move keyboard focus into it, though closing moves focus back. | Focus the Close button on open. Pass to the accessibility seat. | Nice to have |
| `web/src/camera.js` 18-19, 42, 45 | Still open: what a bigger `ease` does, and the bare `0.4` and `0.25`. The new `heightEase` (23) has the same gap. | "Higher catches up faster", and named `minClearance`, `lookHeight`. | Nice to have |
| Comments citing "(Caitlin, 2026-11-29)" in `terrain.js` 64 and `camera.js` 22 | The quiet screen, band-on-zoom and smoothed camera choices are not in `docs/decisions.md`. A future agent following the comment finds nothing. | Ask the scribe to log them, then point the comments at the log. | Nice to have |
| `web/index.html` 53 | "What is real" is one long paragraph. | A short list: real ground and photos (with dates), left out on purpose, far mountains show today, what is drawn as a tint, stand-in bird. | Nice to have |
| `web/index.html` 95-96, `web/README.md` 68-69 | Double blank lines. | One blank line. | Nice to have |
| `web/style.css` | Text colors `#7a4b00`, `#4a5560`, `#8a8580` repeat many times. `.drawer-note` and `.dialog-note` are the same style. | CSS variables at the top (`--warning-text`, `--quiet-text`, `--border`), and one shared `.note` class. | Nice to have |

### Done well

- **The camera height comment (`camera.js` 21-25).** It says what the camera follows, why (the bob and small bumps would shake the view), and who chose it. A designer could change `heightEase` after reading those two lines.
- **The shader explanation block (`terrain.js` 58-64).** It turns the hardest idea in the codebase into plain steps, and says that one shared object repaints every level. This fixed the biggest gap from the first pass.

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

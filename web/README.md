# web: the playable scene

Updated 2026-11-29: the scene now stands on the real Col de Balme ground (`world/exports/terrain.glb` and `terrain_heights/`, made by `world/source/terrain/`). 1 scene unit = 1 metre; the origin is the Col de Balme pass marker. The bird is still a stand-in. Every number in the panel comes from `data/data.json`, and right now every number there is a placeholder.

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
| Dark green tint near home | Below this year's treeline height (placeholder numbers from `data.json`); fades out near the edge of the detailed ground |
| Plain neutral patches near home | Where glaciers, forest and scrub are today. Left neutral on purpose; they return as layers that change by year |
| Amber tint, with an amber line at its bottom (when zoomed out, or always with the B key or button) | The bird's habitat band (placeholder numbers) |
| Dark box near the bottom of the screen | A dated history event from `data.json`, shown as the clock passes its year; "Read more" opens it in the drawer with its sources |
| Top-left corner | The year and the bird's height above sea level |
| "About this scene" (bottom left) | Drawer with what is real, this year's numbers and their status, history so far with sources, demo year controls and credits |

Not drawn yet: tree models, snow, trails, buildings. The treeline is a tint for now. The old stand-in versions were removed from the scene with the move to real ground.

## Files

| File | Job |
|---|---|
| `index.html` | Page markup: corner, key, bottom line, About drawer, future dialog; Three.js import map (pinned to 0.160.0) |
| `style.css` | Layout and look, ordered by where things sit on screen |
| `src/main.js` | Starts everything and runs the loop |
| `src/config.js` | Design settings: clock pace, file locations, bird size and speed, camera views. Not facts. |
| `src/terrain.js` | Loads the real terrain and its height grids; finds the ground height anywhere; draws the year tints (habitat band, treeline) |
| `src/data.js` | Loads `data.json` and blends values between listed years |
| `src/slope.js`, `trees.js`, `trail.js`, `traces.js`, `massif.js` | The old stand-in world. No longer loaded; kept until Caitlin decides whether to delete them |
| `src/bird.js` | Stand-in bird (40 cm) and keyboard walking on the real ground |
| `src/camera.js` | Third-person camera |
| `src/clock.js` | Year clock, future choice, stop at the end |
| `src/hud.js` | Corner, drawer numbers, history notes and clock text |

## Tested

2026-11-29 on the real terrain, headless Chrome: loads in about 1.4 s from a local server (about 49 MB), no script errors, the bird follows the ground and stops at the edges, clock, slider, future choice, history markers and zoom work. Check report: `reviews/checks/2026-11-29-web-terrain.md`.


2026-11-23 in headless Chromium: loads with no console errors, the bird walks and follows the ground, dragging past 2026 stops at 2026 and asks for a future, choosing one runs on to 2100, values and status tags update. Not yet tested on Caitlin's Mac or in Safari.

## Credits

- Three.js 0.160.0 (MIT license), https://threejs.org
- Terrain: IGN (Licence Ouverte 2.0), swisstopo, Copernicus WorldDEM-30, OpenStreetMap (ODbL). Full credits in `world/source/terrain/credits.json`, shown on screen.
- Panel numbers are still placeholders.
- Code written with AI help (Claude), directed and reviewed by Caitlin.

## Publish

Not set up. For the prototype, the folder can go on GitHub Pages or Netlify as plain files, no build step.

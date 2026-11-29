# Terrain routes for Col de Balme (2026-11-29)

Research-first, step 1. Caitlin picks the route. Nothing is built or downloaded yet.

Data facts and source IDs: `research/findings/2026-11-29-terrain-data-sources.md` (S92 to S110).
Sizes and hours marked *est.* are agent estimates, not measurements.

## The data problem first

Col de Balme sits on the France and Switzerland border, and no high-res bare-ground model covers both sides.

| Dataset | Covers | Resolution | Surface | Year | License and credit | Download |
|---|---|---|---|---|---|---|
| swissALTI3D | Swiss side only | 0.5 m or 2 m | Bare ground | 2019 and 2024 tiles | swisstopo terms, "©swisstopo" | 1 km tiles, no account |
| IGN RGE ALTI | French side only | 1 m or 5 m | Bare ground | Edition 2020-10-15 | Licence Ouverte 2.0, name IGN and update date | Whole department only: 5 m is 329 MB, 1 m is 7.7 GB |
| Copernicus GLO-30 | Both sides | 30 m | Surface with trees and buildings | 2011 to 2015 | Fixed Copernicus notice, passed on to anyone we share with | 2 tiles, 39 MB and 42 MB, no account |

What this means:
- The core (Balme to the Tour moraines) has to be stitched from swissALTI3D and IGN. Joining two coordinate and height systems needs GDAL, which is not installed.
- GLO-30 is fine for distant peaks, but in the core it would bake trees into the ground, and the engine is meant to place the treeline by year.
- Every dataset shows the glacier in a different year. Past glacier extent has to be a layer the engine draws, not part of the ground.

## Three routes

| | **A. Real data into Blender, export `terrain.glb`** | **B. Real data as a heightmap, built in Three.js** | **C. Hand sculpt in Blender** |
|---|---|---|---|
| What happens | GDAL stitches and clips the data. A script builds the mesh in Blender, it gets simplified, then exported and compressed as glTF. | GDAL stitches and clips the data into a height grid. The browser builds the ground from it, the same way `web/src/slope.js` builds today's slope. | Sculpt by eye from photos, with the real data as a guide. |
| Real elevation | Yes | Yes | No. Heights would have no source, which breaks the honesty rules. |
| File size for web (*est.*) | Core 1.5 to 3 MB, backdrop under 1 MB | Core 1 to 2 MB, backdrop about 0.3 MB | 1 to 3 MB |
| Bird walking on the ground | Needs a raycast or a second height file next to the mesh | Height lookup reads the same grid, so it drops straight into the current `heightAt` | Raycast only |
| Layers by year (treeline, trails, pastures) | Shader or vertex colors on top, nothing baked in | Same, and simpler, because the masks share the height grid | Same as A |
| Effort (*est.*) | 9 to 14 h | 6 to 8 h | 15 to 30 h |
| Main risks | The BlenderGIS add-on is unverified on Blender 5.3 (a plain script avoids it). Simplifying can soften the col. | Browsers read PNGs at 8 bits, which gives about 5 m steps. Fix: ship the heights as a raw binary file or terrain-RGB. Breaks the `terrain.glb` file name in CLAUDE.md unless we also export one. | No source for heights. Slowest. |

## Recommendation

**B, with Blender kept for preview renders, props and an optional far-backdrop `terrain.glb`.** It is the shortest path, it reuses the current slope code, and the bird, the ground and the layers all read one grid, so they cannot drift apart. C is not recommended because the heights would have no source.

Core data: swissALTI3D 2 m plus IGN RGE ALTI 5 m, resampled to one grid. Backdrop: GLO-30.

## Caitlin's calls before the preview

| # | Decision | Notes |
|---|---|---|
| 1 | Route A, B or C | |
| 2 | Install GDAL (Homebrew) | A download, so it needs your OK |
| 3 | Download the data | swissALTI3D 2 m core tiles (about 7 tiles), IGN RGE ALTI 5 m Haute-Savoie (329 MB), GLO-30 (2 tiles, 81 MB) |
| 4 | Keep `world/exports/terrain.glb` as the contract, or allow a heightmap file | Would be a `docs/decisions.md` entry in your words |
| 5 | Scene scale moves to 1 unit = 1 m | Today it is 10 m per unit (`web/src/config.js`). Engine work, after the preview |

## Open gaps

- IGN's own RGE ALTI documentation did not load. Its accuracy figures come from a secondary copy (S94).
- Flight year over the Glacier du Tour, for both IGN and swissALTI3D 2024.
- Whether IGN's 50 cm LiDAR HD ground model is out for Le Tour yet.
- IGN's exact preferred credit line.

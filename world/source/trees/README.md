# Trees and shrubs (draft, 2026-12-02)

Summer look only, same in every year. Where trees and scrub grow, and when, is the engine's job (decision 2026-12-02); nothing year-specific is baked in. AI drafts for Caitlin to judge and refine; credit shared.

| Part | Built by | Status |
|---|---|---|
| Shrubs: green alder, rhododendron, juniper | `make_leaf_cards.py` then `make_shrubs.py` (realistic, photo leaf cards) | **Current.** Test round 1, 2026-12-02, waiting for Caitlin's look check |
| Trees: conifer, larch, far cards | `prep_tree_textures.py` then `make_realistic_trees.py` (Sketchfab scan-style models, CC BY 4.0) | **Current.** Round 1, 2026-12-02, waiting for Caitlin's look check |
| Stylised trees and shrubs (Quaternius stand-ins) | `make_trees.py` | **Retired.** Kept for reference; a rerun now writes only to `retired_stylised/`, never to `world/exports/` |

## Shrubs, realistic test round (2026-12-02)

Run from the project folder (Pillow and numpy for the first, Blender 5.3 for the second):

```
python3 world/source/trees/make_leaf_cards.py
/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --python world/source/trees/make_shrubs.py
```

![realistic shrubs](preview_shrubs_realistic.png)

`preview_shrubs_realistic.png`, rendered in Cycles. Top: standing eye height (1.65 m), about 6 m back. Bottom: ptarmigan eye height, 0.3 m above the ground. Sun at azimuth 125, elevation 33 degrees, as in `web/src/main.js`. Grey figure = 1.8 m. Back row: green alder; middle: rhododendron cushions; front: juniper mats. The ground is a flat grass-coloured stand-in, not the terrain.

### How they are made

| Step | What |
|---|---|
| Leaf cards | One 1024 x 1024 atlas per species (`textures/cards/<species>_atlas.png`): four sprig pictures (512 x 448 px each) above a bark strip (1024 x 128 px). Sprigs are built from photo-scanned leaves with twigs drawn in; juniper needles are drawn procedurally |
| Shrub | A few low-poly woody stems (bark from the strip) carrying many leaf cards. A card is one quad (2 triangles) |
| Transparency | Alpha-tested: glTF `alphaMode: MASK`, cut-off 0.5, `doubleSided: true`. No alpha blending, so no sorting |
| Shading | Card normals bent outward from the shrub's centre, so a shrub lights as one soft volume. Vertex colour `COLOR_0` is a grey shading term (darker deep inside and near the ground); GLTFLoader multiplies it in by itself |
| Material | One material and one texture per species (PNG, 256-colour palette). Roughness 0.6 alder, 0.6 rhododendron, 0.72 juniper (look choices) |

### Files

| File | Meshes | Triangles each | Cards each | Height (m) | Width x depth (m) | File size |
|---|---|---|---|---|---|---|
| `world/exports/trees/green_alder.glb` | green_alder_1, _2, _3 | 4,900 / 4,900 / 4,900 | 1,598 / 1,571 / 1,667 | 2.2 / 1.5 / 3.0 | 5.2 x 3.4 / 3.8 x 2.8 / 6.4 x 4.0 | 1.2 MB |
| `world/exports/trees/rhododendron.glb` | rhododendron_1, _2, _3 | 1,348 / 940 / 2,640 | 467 / 299 / 1,140 | 0.6 / 0.4 / 0.8 | 1.3 x 1.3 / 1.0 x 1.1 / 1.9 x 1.9 | 0.46 MB |
| `world/exports/trees/juniper.glb` | juniper_1, _2, _3 | 1,056 / 600 / 2,288 | 384 / 140 / 984 | 0.3 / 0.2 / 0.4 | 2.0 x 1.4 / 1.4 x 1.0 / 3.1 x 2.2 | 0.50 MB |
| `textures/cards/*_atlas.png` | leaf atlases | | | | | 66 KB alder, 65 KB rhododendron, 178 KB juniper |
| `shrubs_realistic.blend` | all nine variants plus the preview scene | | | | | 1.0 MB |
| `shrub_stats.json` | the numbers above, written by `make_shrubs.py` | | | | | |

All three shrub files: about 2.2 MB. Most of it is vertex data (each card has its own 4 vertices); Draco or meshopt compression in the engine's pipeline would shrink it a lot.

Layout is the same as before: metres, glTF y-up, each variant's origin at the stem base on the ground, variants stacked on the origin and picked by mesh name. Alder stems lie toward local +z: turn +z downslope. Shrubs sink about 4 cm below 0.

### Textures and licences

Full list in `textures/LICENSE.md`. All CC0.

| Species | Picture | Source | Licence |
|---|---|---|---|
| Green alder | Photo-scanned leaves, darkened toward summer green | ambientCG "Leaf Set 024", https://ambientcg.com/view?id=LeafSet024 | CC0 1.0 |
| Rhododendron | Photo-scanned leaves, narrowed, recoloured dark glossy green; about 1 in 12 shows the rusty underside, about 1 in 10 is a lighter new leaf | ambientCG "Leaf Set 022", https://ambientcg.com/view?id=LeafSet022 | CC0 1.0 |
| Juniper | **Procedural** needles (whorls of three, pale band on top, a few old brown needles), drawn by `make_leaf_cards.py` | No suitable CC0 juniper picture found (ambientCG "Leaf Set 019" is a soft cypress-like frond; Poly Haven has no leaf or needle atlas) | ours, CC0 |
| Bark (all three) | Photo-scanned smooth bark, tinted per species | ambientCG "Bark 005", https://ambientcg.com/view?id=Bark005 | CC0 1.0 |

The leaf scans are not of these species: Leaf Set 024 is a broad oval serrated leaf close to alder in shape, Leaf Set 022 an elliptic entire leaf reshaped toward rhododendron. ambientCG does not name the species.

### Sourced or a look choice (shrubs)

| Value | Status | Source |
|---|---|---|
| Alder 1.5 to 3 m tall, many stems lying out then rising | Sourced | S263: stems "prostrate to rising", 0.5 to 3 m, up to 6 m, dense clumps |
| Alder leaf size on the cards, 7 to 10 cm (tip leaves smaller) | Sourced, lower part of the range | S263 gives 7 to 14 cm |
| Alder widths (3.8 to 6.4 m), stem count, lean angles, flat leaf sprays | **Look choice** | Wider than the stylised drafts (2.0 to 3.6 m); narrow the stems' spread in `make_alder` if the engine needs smaller clumps |
| Rhododendron 0.4 to 0.8 m tall, 1.0 to 1.9 m across, leaves 2 to 4 cm in tip rosettes | **Look choice** | The forest review gives no size (S85 names the species only) |
| No flowers on rhododendron | **Look choice** | Summer foliage only; a pink June to July flower version can be made |
| Juniper 0.2 to 0.4 m tall, 1.4 to 3.1 m across, needles 0.7 to 1.2 cm | **Look choice** | Not sourced in the review (S85 names juniper only) |
| All colours | **Look choice** | No source gives colours |

### What still looks fake (honest notes)

- Alder: from close up the crown is airy at the edges and a few sprigs float clear of any branch (fill cards on the crown shell). The leaf sprays all come from 4 pictures, so repeats show if you look for them. Leaves are photo-real but one leaf scan type only, and no leaf shows its paler underside.
- Rhododendron: from standing height it reads as a dark lumpy cushion, which is close to photos, but close up the tip rosettes are too regular (star-shaped) and the gloss gives some whitish glints at grazing angles. The real shrub's rusty underside barely shows.
- Juniper: reads best of the three. The edge of the mat is too regular and spiky (cards radiating outward), and the procedural needles are cleaner and more even than real ones.
- All: cards can be seen edge-on as thin lines from some angles; no translucency (sun through leaves), because glTF has no cheap standard for it; the bird's-eye view shows the hard alpha edge on the nearest leaves. The vertex shading term is a guess at self-shadowing, not baked light.
- Engine: `mainColour()` in `web/src/plant-models.js` now multiplies in the texture's average colour, so far-off tinting works with these textured shrubs.

## Trees, realistic round 1 (2026-12-02)

Run from the project folder (after `make_shrubs.py`, whose .blend the preview borrows):

```
python3 world/source/trees/prep_tree_textures.py
/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --python world/source/trees/make_realistic_trees.py
/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --python world/source/trees/make_lods_and_shrub_cards.py
python3 world/source/trees/prep_tree_textures.py --cards
```

![trees and shrubs](preview_realistic_all.png)

`preview_realistic_all.png`, rendered in Cycles. Top: standing eye height (1.65 m). Bottom: ptarmigan eye height (0.3 m). Sun at azimuth 125, elevation 33 degrees. Six trees behind the realistic shrubs (three conifers, three larches, turned and scaled 0.85 to 1.1 as the engine would), grey figure 1.8 m, flat grass-coloured ground.

### Files

| File | Mesh | Triangles | Height | Width x depth | File size | Based on |
|---|---|---|---|---|---|---|
| `world/exports/trees/conifer.glb` | conifer_1 | 11,304 | 12.0 m | 7.1 x 6.4 m | 1.1 MB | "Realistic HD Norway spruce (1/43)" by PlantCatalog, CC BY 4.0 (S289) |
| `world/exports/trees/larch.glb` | larch_1 | 10,095 | 12.0 m | 7.3 x 7.4 m | 0.65 MB | "Larch tree" by Georgeous, CC BY 4.0 (S288) |
| `world/exports/trees/cards/conifer_card.png`, `conifer_card_90.png` | far cards | 2 quads | 8.03 x 12.24 m | 336 x 512 px | 29 KB, 27 KB | Rendered from conifer_1 |
| `world/exports/trees/cards/larch_card.png`, `larch_card_90.png` | far cards | 2 quads | 7.65 x 12.24 m | 320 x 512 px | 46 KB, 48 KB | Rendered from larch_1 |
| `world/exports/trees/cards/cards.json` | card sizes in metres | | | | | |
| `textures/trees/` | web-sized tree textures and `atlas_rects.json` | | | | | |
| `trees_realistic.blend` | both trees, all shrubs and the preview scene | | | | 1.9 MB | |
| `tree_stats.json`, `lod_stats.json` | the numbers above, written by the scripts | | | | | |

One variant per species (`conifer_1`, `larch_1`): the engine gives variety by turning and scaling each instance (keep scaling uniform, about 0.85 to 1.15). Each tree has two materials: bark (opaque, JPEG) and foliage (`alphaMode: MASK`, cut-off 0.5, double-sided, PNG). No alpha blending. Origin at the trunk base, glTF y-up, metres. Both sink up to 17 cm below 0.

The credit lines are in `SKETCHFAB_CREDITS.md` and must go wherever the work is shared.

### Adaptation (what was changed from the originals, for the CC BY credit)

| | Conifer (spruce) | Larch |
|---|---|---|
| Scale | Modelled 1.64 m tall (a young tree). Scaled x7.34 to 12 m | Modelled 17.3 m tall. Scaled x0.69 to 12 m |
| Geometry | Unchanged (11,304 triangles, already under 15,000). Parts joined into one mesh | Roots cut off below 15 cm under the ground (the model has roots splayed 1.9 m down). 12,201 to 10,095 triangles. Parts joined |
| Foliage | The "dying" (brown) needle strip is not used: its 380 triangles show the healthy strip. Five needle strips and two cut-wood pictures packed into one 1024 x 2048 atlas | The atlas's bare winter twig (with cones) and yellowing sprig were replaced by copies of the two summer sprigs, so every card shows summer needles. 2048 -> 1024 px |
| Bark | 1024 x 4096 -> 256 x 1024 JPEG | 512 x 2048 -> 256 x 1024 JPEG |
| Dropped | All normal maps, extra UV sets. Blend-mode foliage turned into alpha-tested (MASK) | All normal maps, extra UV sets. Hashed alpha turned into MASK |
| Colour | Not changed | Not changed |

Texture size: the spruce needle atlas is 2048 tall, not 1024. The needle strips are very long and thin (up to 256 x 8192). At 2048 the longest strip already keeps a quarter of its pixels along its length; at 1024 the needles smear.

### Far cards: how the engine uses them (updated 2026-12-03)

- Two side-on pictures per tree: `file` is the picture taken from local +z (glTF; the camera looks toward -z), `file_90` the one taken from local +x. Each is `width_m` x `height_m`, bottom edge `base_at_bottom_m` (0.12 m) below the ground point.
- The engine draws **one upright quad that turns about the vertical to face the camera** and shows whichever of the two pictures was taken closest to the view, mirrored when seen from behind (`web/src/plant-cards.js`, `vegetation-shader.js`). The two-quad cross suggested here was built and measured, and set aside: on the M3 Pro its extra triangles (hundreds of thousands of far plants) cost far more than they gave (`web/README.md`).
- Material: `alphaTest: 0.5`, `transparent: false`, `side: DoubleSide`. Soft, even light is baked in (sky plus a weak sun), so keep `envMapIntensity` low.
- Trees swap full model, LOD1 and card at distances set in `web/src/config.js` (`vegetation.trees`), with a screen-door dither. The card is scaled by the same factor as the tree.

### Sourced or a look choice (trees)

| Value | Status | Source |
|---|---|---|
| Height 12 m (`TREE_HEIGHT_M` in `make_realistic_trees.py`) | Sourced for arolla only: top of its 10 to 12 m | S264 (Alps general). Spruce and larch heights are **not sourced** in the forest review: using 12 m for them is a **look choice** |
| Spruce standing in for spruce and arolla | **Look choice** | The game does not name species on screen (decision 2026-12-02). Arolla at Balme is **missing** in the review |
| Crown shapes, colours | From the source models | Not checked against Balme trees |
| Summer only, no autumn larch | Decision | Forest review section 7 |

### What still looks fake (trees)

- **Conifer:** the source is a 1.6 m young spruce blown up 7.3 times. It has a young tree's build (few, long, evenly spaced branch whorls, branches to the ground, a thin top leader), and every needle is 7 times too big. Up close it reads as a giant sapling, not an old treeline spruce or arolla. From tens of metres it passes. A model of a mature tree would fix this.
- **Larch:** the summer crown is right in colour, but dense and soft like a pine. A real larch is more open, with tufted needles and drooping side shoots. With the winter twig swapped out there are no bare inner branches, which real larches have.
- **Both:** one model per species, so a stand repeats once you look (turning and scaling hide some of it). With mipmaps, alpha-tested needles thin out at a distance; `alphaToCoverage` or a slightly lower cut-off for far trees would help. The cards are lit softly, not by the scene sun, and the spruce cards come out a little yellower than the 3D tree.
- **Scale mismatch:** the spruce needle cards are much coarser than the shrubs' leaves next to them.

## Mid-distance trees (LOD1) and shrub far cards (2026-12-02)

Made by `make_lods_and_shrub_cards.py` (run order above). For the frame rate inside the forest (33 fps on Retina with full trees everywhere).

### Tree LOD1

| File | Mesh | Triangles | Full tree | Height | File size |
|---|---|---|---|---|---|
| `world/exports/trees/conifer_lod1.glb` | conifer_lod1_1 | 2,350 | 11,304 | 12.0 m | 325 KB |
| `world/exports/trees/larch_lod1.glb` | larch_lod1_1 | 2,349 | 10,095 | 12.0 m | 178 KB |

Same origin, axes, materials and look as the full trees, which are unchanged. How they were cut:

| | Conifer | Larch |
|---|---|---|
| Needle cards kept | 328 of 2,245 (1,900 of 9,347 triangles) | 113 of 441 (1,699 of 6,711 triangles) |
| Which cards | Random, but favouring big cards on the outside of the crown (they make the silhouette). The topmost cards always stay, so the tip and height match | same |
| Kept cards enlarged | x1.48 about their own centre, to keep most of the crown's cover; never above the tree top | x1.5 |
| Bark | 1,957 triangles, decimated (collapse) to about 450 | 3,384 to about 650 |
| Textures | Half size: `textures/trees/*_lod1.*` (foliage 512 x 1024, bark 128 x 512) | foliage 512 x 512, bark 128 x 512 |

Suggested use (the engine developer's call): full tree near, LOD1 from about 30 to 40 m, far card beyond. Swap with the same dither the engine already uses for near and far.

What shows: the conifer LOD1 is hard to tell apart from the full tree beyond about 40 m. The larch LOD1 is patchier, with visible gaps and bigger needle tufts; fine at mid distance, noticeably thinner up close.

### Shrub far cards

| Species | Files | Card size (width x height) | Pixels | Rendered from |
|---|---|---|---|---|
| Green alder | `green_alder_card.png`, `green_alder_card_90.png` | 5.98 x 2.24 m | 256 x 96 | green_alder_1 |
| Rhododendron | `rhododendron_card.png`, `rhododendron_card_90.png` | 1.46 x 0.73 m | 256 x 128 | rhododendron_1 |
| Juniper | `juniper_card.png`, `juniper_card_90.png` (side), `juniper_card_top.png` (from above) | side 2.11 x 0.40 m; top 2.11 x 1.45 m | 256 x 48; top 256 x 176 | juniper_1 |

All in `world/exports/trees/cards/`, 3 to 12 KB each, sizes in `cards.json`. Same two side-on pictures (drawn as one camera-facing card, like the trees) and the same soft card light as the tree cards. Each card shows variant _1: scale it with the variant it stands in for.

**Juniper: I chose the flat card from above** (`file_top`), one quad lying on the ground, raised `top_lift_m` (5 cm), image top toward local -z, right toward local +x. From the side the mat is a 0.4 m high strip that reads as a dark line; from above it shows its real blue-grey outline. The engine draws it flat for the species in `shrubs.flatCards` in `web/src/config.js` (juniper). The side cards are there too, as a fallback.

`plant-models.js` finds these shrub cards automatically (it reads `cards[name]`), so each shrub species with a card swaps from the 3D model to its card in the distance; the low cushion stays only as a fallback for a species without a card.

What still looks fake: the cards hold soft baked light, not the scene sun, so they come out lighter and flatter than the 3D shrubs (most for alder); the two side pictures give an alder card the same width both ways though the thicket is narrower front to back.

## Retired: stylised trees and shrubs (make_trees.py)

`make_trees.py` built the first stylised pass (Quaternius CC0 pines for the trees, hand-made shrubs) on 2026-12-02. All of it is superseded. It is kept for reference: a rerun now writes into `world/source/trees/retired_stylised/` and never touches `world/exports/`. Its old outputs stay here as `preview.png` and `trees_draft.blend`; the Quaternius source is in `quaternius/` (CC0, licence there).

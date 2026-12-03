# Shrub textures: sources and licences

Downloaded 2026-12-02 for the realistic shrub test round (`make_leaf_cards.py`, `make_shrubs.py`).

| Folder | Asset | Page | Download used | Licence | Used for |
|---|---|---|---|---|---|
| `ambientcg/LeafSet024/` | ambientCG "Leaf Set 024" (photo-scanned broad oval serrated leaves, green) | https://ambientcg.com/view?id=LeafSet024 | `LeafSet024_1K-JPG.zip` | CC0 1.0 | Green alder leaves, darkened |
| `ambientcg/LeafSet022/` | ambientCG "Leaf Set 022" (photo-scanned elliptic entire leaves) | https://ambientcg.com/view?id=LeafSet022 | `LeafSet022_1K-JPG.zip` | CC0 1.0 | Rhododendron leaves, narrowed and recoloured |
| `ambientcg/Bark005/` | ambientCG "Bark 005" (smooth bark, photo scan) | https://ambientcg.com/view?id=Bark005 | `Bark005_1K-JPG.zip` | CC0 1.0 | Bark strip in all three atlases, tinted per species |
| `cards/` | Leaf card atlases made here from the above | | | CC0 (our derivative; credit welcome) | `world/exports/trees/{green_alder,rhododendron,juniper}.glb` |

- ambientCG licence: all assets are CC0 1.0 Universal (public domain dedication), https://docs.ambientcg.com/license/ . No credit is required; we credit anyway.
- **Juniper needles are procedural** (drawn by `make_leaf_cards.py`), not a photo. ambientCG "Leaf Set 019" (a conifer needle sprig, CC0) was checked and not used: it shows a soft frond like a cypress, not the short stiff whorled needles of juniper. Poly Haven (checked 2026-12-02) has bark and leaf-litter ground textures but no cut-out leaf or needle atlas, and no juniper model; its fir and pine models carry their own needle textures (CC0, not used here).
- Kept from each zip: the Color and Opacity maps (Bark005: Color only is used) and the small preview PNG. The bundled .blend, .usdc, .mtlx and .tres files were deleted unopened, and the normal, roughness, displacement, AO and scattering maps were deleted as unused, to keep the repo light. Re-download from the page above if they are wanted.

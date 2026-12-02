# Forest and scrub edges, 1863 vs today (method A, draft)

Date: 2026-12-02. Status: **draft**. The checker ran on 2026-12-02 (`reviews/checks/2026-12-02-treeline.md`), and its two blocking items are fixed here.

## What this is
- Caitlin chose method A on 2026-12-02: we compare outlines the publishers already drew. We trace nothing.
- She also OK'd one step that is our own: computing elevations inside those outlines.
- Area: the core box, 8 x 8 km around the col (UTM 32N, 338911 to 346911 E, 5092980 to 5100980 N). The near box (2.5 km) has almost no trees, so it was too small for this.
- How to rerun: `world/source/terrain/forest_edges.sh`, then `world/source/terrain/forest_edges_stats.py`.
- Raw numbers: `2026-12-02-forest-edges-stats.json`. Draft map: `2026-12-02-forest-edges-draft.png`.

## Sources used
| Date | Outline | Side | Source | Status |
|---|---|---|---|---|
| 1863 | BD CARTO Etat-major, theme EM9.1 (forest) | French only | S236. The year 1863 is the sheet year (field MILLESIME in table Z_2_FEUILLE, sheets 4EM160TNO and 4EM160TSO). IGN's definition of that field has not been read | reconstructed (IGN digitised it from the 1:40 000 minute) |
| 2023 | OCS GE 2.0, CS2.1.1.x (trees) and CS2.1.2 (shrubs) | French | S183 | measured |
| 2023 | swissTLM3D 2026-02 release: Wald and Wald offen (forest), Gebueschwald (shrub forest). Every polygon in the box was revised in 2023; source data 2010 to 2023 | Swiss | S182 | measured |

- **EM9 = forest:** the code family is confirmed by S273 (Lallemant, Touzet, Gervaise 2017, figure 4 caption).
- **Other EM codes:** their labels (EM1.1, EM1.2, EM4.1, EM7.1, EM8.1, EM10.3, EM14.1, EM15.1) are **not confirmed**. IGN's content spec (DC_DL_BDCARTO-EM_1-0.pdf) now redirects to cartes.gouv.fr and could not be read.
- **Swiss side in 1863:** no outline exists. It stays `missing`.

## Elevation inside each outline (core box, 10 m cells)
| Outline | Area (ha) | Median (m) | 95th pct (m) | 99th pct (m) | Max (m) |
|---|---|---|---|---|---|
| 1863 forest, French side | 785 | 1,579 | 1,896 | 1,989 | 2,088 |
| 2023 trees, French side | 1,240 | 1,533 | 1,874 | 1,974 | 2,183 |
| 2023 shrubs, French side | 426 | 1,910 | 2,527 | 2,659 | 2,797 |
| 2023 forest, Swiss side | 290 | 1,733 | 2,115 | 2,223 | 2,391 |
| 2023 shrub forest, Swiss side | 73 | 1,842 | 2,060 | 2,112 | 2,222 |

The max is sensitive to single mapping errors. The 95th and 99th percentiles are steadier.

## What the numbers say (our reading, for the forest ecologist to judge)
- **Area grew:** on the French side, mapped tree cover in the box grew from 785 ha (1863) to 1,240 ha (2023), about +58%. Most of the gain is below 1,800 m.
- **Whether the top edge rose is unclear:**
  - The 95th and 99th percentiles are within 22 m and 15 m of each other in 1863 and 2023.
  - Above 2,000 m, 8.8 of today's 8.9 ha of trees sit outside the 1863 forest outline. Above 2,100 m there are 1.7 ha today and none in 1863.
  - The 1863 outline itself has a horizontal error of RMS 41 to 95 m (mean 60 m), and it is often worse in mountains (S273, pp. 344 to 345, for georeferencing level 4).
  - On a steep slope, a shift of that size could move an edge by tens of metres in height. That conversion is our own reasoning, not a sourced figure.
  - So the small upper patches could be real rise or map error. We cannot tell yet.
- **Where the new trees grew:** today's trees cover 340.3 ha, and today's shrubs 322.0 ha, of ground mapped in 1863 as class EM8.1 (script output: `today_on_1863_classes` in the JSON). The label of EM8.1 is unconfirmed. If it turns out to be pasture, that fits grazing ending, alongside warming (share unknown). Do not claim it until the label is confirmed.
- **Shrubs reach higher than trees:** French shrubs reach high (95th percentile about 2,530 m). OCS GE CS2.1.2 may include dwarf shrub heath as well as alder. That is a guess; the class definition has not been checked.
- **Why this is not a treeline:** these are elevations of mapped cover inside one box. None of them is a treeline value as a paper would define it, so they do not go into `treeline_m` without Caitlin's OK.

## Gaps
1. Labels for the EM classes, especially EM8.1, EM7.1, EM4.1 and EM15.1. These need IGN's content spec.
2. 1863 scrub: whether the état-major has a scrub or heath class here at all.
3. Positional accuracy at Balme itself. S273 gives the national range for level 4 (RMS 41 to 95 m), but not a value for this sheet.
4. The Swiss side before today.
5. Snapshots between 1863 and today: by eye only (1928 photos, 1952, 1970s and 1999 to 2005 aerials). See `research/reviews/forest-2026-12-02.md`.

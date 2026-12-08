# Climbing trees and a French-side forest limit

Data scientist, 2026-12-07. From Caitlin's decision of 2026-12-07 (`docs/decisions.md`). Draft for her gate. Nothing in `web/` touched.

**Rerun 2026-12-07 (engine developer, Caitlin's approval of the same day):** the climb now starts from the forest the scene shows, per side: French side IGN OCS GE 2023 (unchanged), Swiss side BFS Arealstatistik 2016 held to 2023 (was swissTLM3D 2023). The Swiss gap numbers below are the rerun; the French ones did not change. The per-direction cross-check in section 3 was not rerun.

![Draft map](2026-12-07-treeline-climb-and-derived-limit.png)

## 1. Short answer

| Question | Answer |
|---|---|
| Can the Swiss limit be described by height and slope direction? | Yes. Tested on one half of the Swiss side after fitting on the other: 93 to 97% of cells near the limit land on the same side as BAFU (97 to 99% of all cells) |
| Does slope direction matter? | Yes, a little: south-facing slopes sit about 34 to 70 m higher than north-facing, depending on the period (S minus N: 57 m 1981-2010, 34 m RCP2.6, 68 m RCP8.5). It improves the check in 11 of 12 tests |
| Does steepness matter? | Hardly: 0 to 23 m, mostly under 15 m. Left out |
| French-side limit | Drawn from the Swiss heights by slope direction. **Derived by us, not published** |
| Do trees nearly reach the RCP2.6 line by 2100? | **Swiss side: partly.** About a third of the upper forest edge gets there (median gap 134 m vs a 77 m climb). **French side: no.** Gap 332 m, nobody gets there |
| Do they fall far short of RCP8.5? | **Yes, on both sides.** Gap 325 m (Swiss), 570 m (French) |

So the forest ecologist's claim ("strong action: trees nearly catch the line; business as usual: line runs far ahead") holds only loosely on the Swiss side and not at all on the French side for RCP2.6. On both sides the line runs far ahead under RCP8.5.

## 2. Task A: French-side limit from the Swiss model

### Method (details in `data/methods.md`)
| Step | Choice | Why |
|---|---|---|
| Slope direction | Aspect from the 10 m DEM blurred at 25 m | BAFU used the 25 m DHM25 (S260) |
| Sectors | 8 x 45 degrees | As asked; enough cells in every sector |
| Limit per sector | Height with the fewest cells on the wrong side | Uses the whole edge, not one percentile, and needs no tuning |
| Edges on the French side | Height slides between sector centres; flat ground uses the overall height | No step at sector borders; scored equal or better than steps |

### Limit height by slope direction (m)
| Period | N | NE | E | SE | S | SW | W | NW |
|---|---|---|---|---|---|---|---|---|
| 1981-2010 | 2,104 | 2,110 | 2,124 | 2,133 | 2,161 | 2,157 | 2,151 | 2,119 |
| 2070-2099 RCP2.6 | 2,223 | 2,223 | 2,237 | 2,250 | 2,257 | 2,279 | 2,242 | 2,230 |
| 2070-2099 RCP8.5 | 2,449 | 2,465 | 2,481 | 2,504 | 2,517 | 2,510 | 2,503 | 2,471 |

### Check: fit on one half, test on the other (share of cells on the same side as BAFU)
Near = within 150 m of the limit, where it is not obvious.

| Period | Split | With aspect, near | Height only, near | With aspect, all |
|---|---|---|---|---|
| 1981-2010 | west to east | 93.2% | 92.0% | 98.6% |
| 1981-2010 | east to west | 94.0% | 92.1% | 97.7% |
| 1981-2010 | north to south | 94.4% | **96.2%** | 99.3% |
| 1981-2010 | south to north | 92.9% | 92.3% | 96.8% |
| RCP2.6 | west to east | 94.5% | 93.2% | 98.9% |
| RCP2.6 | east to west | 95.6% | 94.3% | 98.1% |
| RCP2.6 | north to south | 97.4% | 96.2% | 99.5% |
| RCP2.6 | south to north | 94.7% | 93.4% | 97.7% |
| RCP8.5 | west to east | 95.0% | 92.9% | 99.4% |
| RCP8.5 | east to west | 93.1% | 93.0% | 97.8% |
| RCP8.5 | north to south | 96.1% | 87.4% | 98.9% |
| RCP8.5 | south to north | 94.5% | 91.6% | 98.8% |

Agreement is good. The one test where aspect does worse is the past period (1981-2010), which the scene does not use.

### Limits of this
- The check stays inside Switzerland. Whether French slopes behave the same cannot be tested: no French model exists. BAFU also uses July rain, snow-free days and bedrock (S260); we carry none of that across.
- The Swiss side in the box faces mostly north. South-facing heights rest on fewer cells (S: 4,734 cells; 715 to 2,046 near the limit).
- The derived line ignores ground: it crosses rock and glacier as the BAFU line does. Trees should not grow there (review section 7); that is for the engine.
- Our edge is smoother than BAFU's (24 to 44 edge cells per km2 below the limit, vs 102 to 216 for BAFU's stepped raster). A look difference across the border, not data.

### Status: proposal, for Caitlin
| Option | Fits? |
|---|---|
| `projected` | **No.** That needs a model and pathway for this place. No model covers the French side |
| `scenario` (proposed for 2070-2099) | Built from a real model, shown as "a possible future". The whole French climb is already a scenario, so the cap matches it. Label idea: "Forest limit, French side: our estimate from the Swiss model" |
| `placeholder` (used for 1981-2010, checks only) | Honest too, but says "stand-in while building", which suggests we will replace it. We have no better source in sight |

Set in the files as `scenario` (2070-2099) and `placeholder` (1981-2010), flagged in the manifest as awaiting Caitlin. One word to change if she prefers otherwise.

## 3. Task B: climbing trees

### Sources relied on (rows from `research/sources-log.md`)
| ID | Row, as logged |
|---|---|
| S16 | Frei et al. 2023, Evidence for 40 Years of Treeline Shift in a Central Alpine Valley (Forests). CC BY 4.0. "Dischma valley near Davos, 1972 to 2012. Treeline up about 10 m per decade. Swiss context only." |
| S51 | Leonelli, Pelfini, Morra di Cella, Garavaglia, Climate warming and the recent treeline shift in the European Alps (Ambio 40(3)). "Restates S44 figures; land abandonment shaping treeline since 1850. Year to confirm." Rates (+115 m 1901 to 2000; 2465 to 2515 m 1974 to 2008) come from the review's full-text reading, not from the log row |
| S200 | Delpouve et al. 2024, EGU24-15287. "Forest line 1879 ± 21 m (1859), 2032 ± 12 m (1994) ... +152 ± 18 m 1859 to 1994; HS -69 ± 12 m 1994 to 2007. No split of drivers" |
| S296 | Lu et al. 2021 (low end): "mean 0.354 m per year, Northern Hemisphere; about half the rate warming alone predicts" (Northern Hemisphere, not global) |

### The scenario block
| Item | Value |
|---|---|
| Rate | 10 m per decade from 2023 (S16) |
| Rise by 2100 | 77 m (range 26.9 to 115.5 m: 3.5 to 15 m per decade, S296 and S51) |
| Status | `scenario` |
| Both futures | Same rate; cap differs |
| Caps | Swiss: BAFU RCP2.6 / RCP8.5 (`projected`). French: derived RCP2.6 / RCP8.5 (proposed `scenario`) |

### How far trees get vs each limit (highest quarter of the start forest edge: Swiss 2016, French 2023)
| Side | Edge cells (all / top quarter) | Future | Median gap | Middle half | Reach by 2100 (3.5 / 10 / 15 m per decade) |
|---|---|---|---|---|---|
| Swiss | 3,446 / 862 | RCP2.6 | 134 m | 49 to 212 m | 20% / **32%** / 44% |
| Swiss | | RCP8.5 | 325 m | 219 to 418 m | 8% / **8%** / 8% |
| French | 14,420 / 3,605 | RCP2.6 | 332 m | 286 to 382 m | 0% / **0%** / 1% |
| French | | RCP8.5 | 570 m | 518 to 618 m | 0% / **0%** / 0% |

Already at or above the line on the Swiss side: 13% (RCP2.6), 6% (RCP8.5). Whole edge (including low clearings): Swiss gaps 382 m (RCP2.6) and 593 m (RCP8.5); French 648 m and 880 m. Cross-check with the per-direction heights at each edge cell (Swiss on the earlier 2023 edge, not rerun): Swiss 169 and 413 m, French 344 and 593 m; same story.

Why the French side falls further short: its mapped forest stops lower (top-quarter edge from 1,802 m; Swiss from 1,961 m). Pasture, the ski area and the different maps on each side (OCS GE vs Arealstatistik) can all play a part; we cannot split them.

## 4. Flags for the story (scene scale)
- **The two futures look the same in the trees.** French side: no edge reaches either cap. Swiss side: about a third of the upper edge reaches the RCP2.6 cap. The difference between futures is the line, not the trees. That is the lag, and it is a real point to tell.
- **Near the col, almost nothing climbs.** In the 2.5 km near box, 2023 forest is 0.25 ha (Swiss, top 1,826 m; the 2016 map the scene shows: about 0.33 ha, top about 1,890 m) and 10.8 ha (French, top 2,032 m). Only 0.57 ha of forest sits within 77 m of the bird's home ground floor (2,050 m). Scrub, not forest, stays the change on the bird's ground.
- **French side caveat.** S200 also reports that the French northern Alps forest line stopped rising after 1994, and in Haute-Savoie fell 69 ± 12 m from 1994 to 2007, put down to tourism. So the French-side climb is even more a possible future. Kept as built (Caitlin, 2026-12-07).
- 77 m of height over 77 years is visible on the wide slopes as a thin band of young trees, not as a forest moving.

## 5. Open
1. Caitlin: status of the French derived limit (`scenario` proposed).
2. Avian expert: whether scattered young trees at the bottom of the home ground count as lost habitat (review section 9).
3. Martin 2014 (S202) may hold a local rate; would replace S16 if so.

## Files
- `world/source/terrain/timberline_derived_fr.py`, masks `world/exports/vegetation/timberline_<period>_derived_fr_<grid>.png`, manifest block `timberline_derived_fr`
- `research/findings/2026-12-07-timberline-derived-fr.json` (fit, checks)
- `data/scripts/treeline_climb.py`, `data/data.json` (`treeline_climb_scenario`), `research/findings/2026-12-07-treeline-climb-stats.json`
- `data/methods.md`, `data/README.md`, `data/scripts/validate_data.py`

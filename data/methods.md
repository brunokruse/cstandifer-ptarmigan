# Methods

## Spike mode (2026-11-23)

Every number in `data.json` right now is a spike stand-in. None of it is real data.

| Field | What it holds | Status | Why these numbers |
|---|---|---|---|
| `treeline_m` | Height of the treeline | `placeholder` | Round hundreds, chosen so the change is easy to see on the stand-in slope |
| `snowline_m` | Height of the snowline | `placeholder` | Same |
| `habitat_band_low_m` | Lowest height the bird uses | `placeholder` | Sits 100 m above the stand-in treeline |
| `habitat_band_high_m` | Highest height the bird uses | `placeholder` | Top of the stand-in slope |
| `habitat_share` | Share of habitat left | `missing` | Left empty on purpose so the scene does not imply a real loss figure |
| `meta.elevation_offset_m` | What height 0 on the stand-in slope means in meters | `placeholder` | Matches the stand-in slope (1800 m to 3200 m) |

### Shape for the two futures
Years up to `meta.today_year` hold one value per field:

```json
"treeline_m": { "value": 2100, "status": "placeholder", "sources": [] }
```

Years after today hold one value per future, keyed by the names in `meta.futures`:

```json
"treeline_m": {
  "action": { "value": 2100, "status": "placeholder", "sources": [] },
  "usual":  { "value": 2200, "status": "placeholder", "sources": [] }
}
```

`meta.futures` names each future and its emissions pathway. The pathways are not sourced yet.

### Between listed years
The scene blends linearly between the listed years. A blended value keeps the status of the two values around it (here, `placeholder`). When real data arrives, any blending method gets written up here before use.

### Replacing the placeholders
When vetted facts arrive, replace each placeholder and list what changed in a table below.

| Date | Field and year | Old | New | Source |
|---|---|---|---|---|

## Human-impact layer (added 2026-11-23, spike)

| Field | What it holds | Status | Notes |
|---|---|---|---|
| `trail_condition` | Look of the trail: `single`, `widened`, `braided`, `restored` | `placeholder`, and `scenario` for `restored` on the strong-action future | Visual state only. No measured TMB trail data exists. Steps, not blended: each listed year holds until the next. |
| `events` | Dated history markers: `year`, `label`, `sources`, `status`, `path` | `measured` for the past, `projected` for the planned 2027 booking rule | From `research/reviews/history-2026-11-23.md`. Labels are drafts for Caitlin. First UTMB (2003) left out until it has a source. |

Not added yet, per the land-use handoff: `glacier_front_m`, `grazing_presence`, hiker counts, ptarmigan counts.

## Forest and scrub layers by data year (added 2026-12-02)

Method A (Caitlin, 2026-12-02): only outlines and points the publishers made. We trace nothing. `treeline_m` stays a spike `placeholder`; these layers do not change it, and none of the numbers below is a treeline.

- **Made by:** `world/source/terrain/vegetation_layers.py <scratch dir>`, then `data/scripts/add_vegetation_layers.py` (copies the year list into `data.json` and runs `data/scripts/validate_data.py`).
- **Run order** when rerunning: 1. `world/source/terrain/vegetation_layers.py <scratch dir>` (writes the masks, the grids and `manifest.json`; it keeps blocks other scripts added, but they may no longer match), 2. `world/source/terrain/timberline_potential.py <scratch dir>` (adds the `timberline_potential` block to `manifest.json`), 3. `data/scripts/add_vegetation_layers.py`. `timberline_projections` in `data.json` is written by hand from that block (see below).
- **Files:** `world/exports/vegetation/`: per year and side a forest mask, a scrub mask and a coverage mask, on `core_10m` (800 x 800, 10 m) and `near_1m` (2500 x 2500, 1 m). Full details in `manifest.json`.
- **Rule for a cell:** inside a polygon when its centre is inside. Swiss Arealstatistik points are drawn as the 100 m square centred on each point.
- **Missing:** a side with no data that year has no mask and is listed as `missing`. Nothing is filled from another year, and nothing is blended between years.

### What each year uses
| Year | Side | Source | Forest classes | Scrub classes | Status (forest / scrub) | Minimum mapping unit |
|---|---|---|---|---|---|---|
| 1863 | FR | IGN BD CARTO Etat-major (S236) | EM9.1 (EM9 = forest, S273) | none confirmed | reconstructed / missing | not read; position error RMS 41 to 95 m (S273) |
| 1863 | CH | none | | | missing / missing | |
| 1982, 1995, 2007, 2016 | CH | BFS Arealstatistik NOLC04, surveys 1979/85, 1992/97, 2004/09, 2013/18; photo years in the box 1982, 1995, 2007, 2016 (S274, S275) | 41 closed forest, 42 forest edges, 43 forest strips, 44 open forest, 46 linear woods, 47 clusters of trees | 31 shrubs, 32 brush meadows, 45 brush forest | measured / measured | 100 m point grid |
| 1995 | FR | IGN BD Foret v1, D074, reference year 1995 (S276, S277) | all forest types incl. open forest (WR conifer regrowth, XF, XR) | 40 "lande" left out: IGN defines it only as "terrain en lande" | measured / missing | 2.25 ha |
| 2008 | FR | IGN BD Foret v2, D074, photos 2008 (S250, S277, S278) | FF* closed, FO1 to FO3 open | LA4 Lande ("Lande ligneuse" on IGN's D074 sheet) | measured / measured | 0.5 ha, 20 m wide, trees 5 m |
| 2020 | FR | IGN OCS GE 2.0, 2020 edition (S279) | CS2.1.1.1 to CS2.1.1.3 | CS2.1.2 | measured / measured | not read |
| 2023 | FR | IGN OCS GE 2.0, 2023 edition (S183) | CS2.1.1.1 to CS2.1.1.3 | CS2.1.2 | measured / measured | not read |
| 2023 | CH | swisstopo swissTLM3D 2026-02, revised 2023 (S182) | Wald, Wald offen | Gebueschwald | measured / measured | not read |
| 1982, 2007, 2016 FR; 2008, 2020 CH | | none | | | missing / missing | |

Class labels: Arealstatistik labels read from the publisher's api3 service (S274), one point per code. BD Foret v1 definitions from IGN's nomenclature table in the download. Year 2008 for BD Foret v2 comes from IGN's D074 summary sheet and the metadata lineage "PVA_2008" (the decision log said "about 2010").

### Numbers (core box, 8 x 8 km; copied from `manifest.json`, which is the reference)
Cross-product comparison: each row uses a different product, class list and minimum area. Differences between rows can be method, not trees. Compare only within one product (the Swiss 1982 to 2016 rows, or French 2020 and 2023).

| Year | Side | Forest (ha) | Forest 95th pct (m) | Scrub (ha) | Scrub 95th pct (m) |
|---|---|---|---|---|---|
| 1863 | FR | 775 | 1,897 | missing | missing |
| 1982 | CH | 214 | 2,095 | 354 | 2,190 |
| 1995 | CH | 262 | 2,101 | 365 | 2,234 |
| 1995 | FR | 1,468 | 1,888 | missing | missing |
| 2007 | CH | 276 | 2,122 | 393 | 2,270 |
| 2008 | FR | 1,068 | 1,870 | 775 | 2,145 |
| 2016 | CH | 326 | 2,166 | 424 | 2,314 |
| 2020 | FR | 1,241 | 1,874 | 421 | 2,529 |
| 2023 | FR | 1,241 | 1,874 | 426 | 2,527 |
| 2023 | CH | 289 | 2,115 | 73 | 2,060 |

Elevations are our computation inside the publishers' maps (Caitlin's OK, 2026-12-02), on `core_10m.tif`.

### Too small to see at the scene's scale
- French side 2020 to 2023: forest area the same to 0.1 ha, scrub +4.6 ha. Nothing changes on screen.
- French forest 95th percentile, 1863 vs 2023: 23 m apart, small next to the 1863 map's position error.
- Swiss forest inside the near box (2.5 km around the pass): 0 to 0.3 ha in every survey. Forest change is out of sight from the col; scrub (49 to 85 ha in the near box, 1982 to 2016) is the change on the bird's ground.

## Projected natural forest limit (added 2026-12-02; this section 2026-12-03)
`timberline_projections` in `data.json`: one entry per future (`action`, `usual`). Status `projected`.

| Step | What |
|---|---|
| Source | S293: FOEN/BAFU upper timberline raster (data status 2021-01-01), read for the core box only. Layer description S260 |
| What it is | A model of the natural upper timberline: where climate would allow forest, excluding human influence and without shrub forest (S260). Not where trees stand or will stand. "No delay for trees to arrive" is our reading of "natural potential limit", not stated in what we read |
| Classes to periods | Five raster classes. Each value matched to the publisher's legend colour by rendering the publisher's own WMS over the same box (2026-12-02): 5 = 1961-1990, 4 = 1981-2010, 3 = 2070-2099 RCP2.6 (DMI_HIRHAM_ECEARTH_EUR11), 2 = RCP4.5 (SMHI-RCA_MPIESM_EUR44), 1 = RCP8.5 (CLMCOM-CCLM5_HADGEM_EUR44). Checked again by the checker on 2026-12-03 |
| Nested bands | **Our reading, not stated by BAFU in what we read:** each class is the extra ground below that period's limit, so "forest possible in period P" = class P and every earlier class. Supported by the median heights stepping up 5 < 4 < 3 < 2 < 1 in the box (`world/source/terrain/timberline_potential.py`) |
| Made by | `world/source/terrain/timberline_potential.py` (masks `timberline_<period>_<grid>.png` and the manifest block `timberline_potential`), after `vegetation_layers.py` |
| Into data.json | By hand: `mask` (the period key in the manifest), `period`, `first_year`, `last_year`, `side` (ch), `pathway`, `model`, `status`, `sources` (S293, S260), `note`. Pathway and model copied from the manifest. RCP2.6 for strong action, RCP8.5 for business as usual; RCP4.5 is not used |
| How the scene uses it | A labelled line on the ground after today, on the chosen future only, fading in from today to 2070 (that timing is a placeholder, labelled). It never moves trees |
| Not checked | `validate_data.py` does not check this block yet. The method document (ETH Research Collection 20.500.11850/124748) was not opened |

## Tree heights by ground height (added 2026-12-03)
| Step | What |
|---|---|
| Source | S294: FOEN/BAFU NFI vegetation height model (lidar, 2021, 0.5 m), read for the core box around Col de Balme |
| Where | Inside today's Swiss forest outline (swissTLM3D 2023). Swiss side only |
| Computation | `world/source/terrain/tree_heights_vhm.py`: tallest return per 10 m cell, then p25, median and p75 per ground band (below 1,700 m, 1,700 to 1,900, 1,900 to 2,100, above 2,100). Results in `research/findings/2026-12-03-tree-heights.json` |
| Into data.json | `tree_heights_m.bands`, copied as is, status `measured` |
| French side | Borrows the Swiss numbers. Not measured there |
| Caveats | Tallest return per cell, so it leans toward the taller trees. Steep slopes and forest edges can push a cell up. Leaf-off lidar: larch crowns may read lower than in summer (not checked) |
| How the scene uses it | Each tree draws its full-grown height from p25 to p75 of its ground height, with its own seeded random number. Between band centres the range slides smoothly (a look choice of the engine, so no step shows at a band edge). The median is not used directly |

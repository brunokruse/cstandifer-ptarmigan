# data.json format

`data.json` is the single source for every number the scene uses. The engine reads it. Only the data scientist writes it.

## Shape

```json
{
  "meta": {
    "site": "Aiguilles Rouges slope near Lac Blanc",
    "updated": "2026-11-23",
    "elevation_offset_m": null,
    "notes": ""
  },
  "years": [
    {
      "year": 2003,
      "treeline_m":       { "value": null, "status": "missing", "sources": [] },
      "snowline_m":       { "value": null, "status": "missing", "sources": [] },
      "habitat_share":    { "value": null, "status": "missing", "sources": [] },
      "habitat_band_low_m":  { "value": null, "status": "missing", "sources": [] },
      "habitat_band_high_m": { "value": null, "status": "missing", "sources": [] },
      "note": ""
    }
  ],
  "facts": [
    {
      "id": "F1",
      "claim": "",
      "value": null,
      "unit": "",
      "place": "",
      "years": "",
      "status": "measured",
      "source": "S1",
      "reviewed_by": "avian-expert"
    }
  ]
}
```

## Status values
| Status | Meaning | How the scene shows it |
|---|---|---|
| `reconstructed` | From a published reconstruction (tree rings, old maps, pictures, texts), study named | Clearly marked as a reconstruction |
| `measured` | Observed in a published record | Plain |
| `measured-interpolated` | Between two measured years, method in `methods.md` | Plain, with a note |
| `projected` | From a model or forecast, study and emissions pathway named | Clearly marked as a forecast |
| `scenario` | A hopeful land-use future built from real precedents, not a forecast | Shown as "a possible future" |
| `placeholder` | Stand-in while building | Clearly marked as a placeholder |
| `missing` | Not found yet | Not shown, or shown as unknown |

## Rules
- Units live in field names: `_m` meters, `_days` days, `_share` a fraction from 0 to 1.
- Source IDs point to `research/sources-log.md`.
- Years run 1850 to 2100. Each year a layer has no record is marked `missing`.
- Years after today hold two values per field, one per future: "action" (strong climate action) and "usual" (business as usual), each with its emissions pathway named. Shape set 2026-11-23: see "Shape for the two futures" in `methods.md`. Futures and pathways are named in `meta.futures`.
- `habitat_band_low_m` and `habitat_band_high_m` are the lowest and highest elevation the ptarmigan uses on this slope that year. The avian expert vets them.
- `meta` also holds `today_year`, `first_year`, `last_year` and, for the stand-in slope, `slope_top_m`.
- Adding a field: update this file first, then tell the engine developer.

## Human-impact fields (added 2026-11-23)
- `trail_condition` per year: `single`, `widened`, `braided` or `restored`. A state, not a number: it steps, never blends. `placeholder` until measured; `restored` is `scenario`.
- `events`: top-level list of `{ "year", "label", "sources", "status", "path" }`. `path` is `both`, `action` or `usual`. See `methods.md`.

## Vegetation layers (added 2026-12-02)
Forest and scrub are maps, not numbers, so the masks live in `world/exports/vegetation/` and `data.json` only lists which real data years exist and their status. `data/scripts/add_vegetation_layers.py` copies this list from `world/exports/vegetation/manifest.json`; never edit it by hand.

```json
"vegetation_layers": [
  {
    "year": 1995,
    "side": "fr",
    "forest": { "status": "measured", "sources": ["S276", "S277"] },
    "scrub":  { "status": "missing",  "sources": [] },
    "note": ""
  }
]
```

- One entry per real data year and side (`fr` or `ch`). A side with no data that year is listed with both layers `missing`.
- Files, class mapping, minimum mapping unit, caveats and stats: in the manifest under the same `year` and side.
- Only real data years appear. Nothing is interpolated between them.

## Projected natural forest limit (added 2026-12-02)
`timberline_projections`: one entry per future in `meta.futures` (`action`, `usual`), for the FOEN natural upper timberline model on the Swiss side. Each has `mask` (the period key in `world/exports/vegetation/manifest.json`, timberline_potential), `period`, `first_year`, `last_year`, `side`, `pathway`, `model`, `status` (projected), `sources` (S293, S260) and `note`. Pathway and model are copied from the manifest. It says where climate would allow forest, with no people and no shrub forest (S260; "no delay" is our reading): not where trees stand. The mask counts a period's raster class and every earlier one as forest possible, which reads the classes as nested bands: our reading, not stated by BAFU in what we read (`data/methods.md`). The engine draws it as a labelled line after today (`web/src/timberline.js`). Since 2026-12-07 it is also the Swiss cap for the climbing trees (below). `validate_data.py` checks status, pathway, model, sources and that both mask files exist.

## Tree heights by ground height (added 2026-12-03)
`tree_heights_m`: how tall today's Swiss forest stands, by the height of the ground. Status `measured`, source S294 (FOEN/BAFU NFI vegetation height model, lidar 2021). Fields: `what`, `status`, `sources`, `side` (ch), `year`, `note`, `computed_by`, and `bands`, in order from low to high ground:

| Field | Meaning |
|---|---|
| `ground_from_m`, `ground_to_m` | Ground height range in metres. `null` on the first band's lower edge and the last band's upper edge (open) |
| `p25`, `median`, `p75` | Canopy height in metres: middle half and median of the 10 m cells |
| `cells_10m` | How many 10 m cells the band holds |

Each cell value is the tallest lidar return in that cell, so it stands for the tallest tree there. Swiss side only: the French side borrows these (the note says so, and so does the scene's About drawer). The engine reads it in `web/src/tree-heights.js`. `validate_data.py` checks the status, sources, band order and p25 <= median <= p75.

## Climbing trees, a possible future (added 2026-12-07)
`treeline_climb_scenario`: after 2023, young trees creep uphill above today's forest edge at a fixed pace, the same in both futures, never past that future's forest limit. Status `scenario` ("a possible future"), not a forecast. Written by `data/scripts/treeline_climb.py`; never edit by hand.

| Field | Meaning |
|---|---|
| `status`, `sources` | `scenario`; S16 (the rate), S51 and S200 (support) |
| `start_year`, `end_year` | 2023 (the forest maps) to 2100 |
| `start_from` | Which forest the front starts from, per side (`fr`, `ch`): the forest the scene shows in 2023. French: IGN OCS GE 2023. Swiss: BFS Arealstatistik 2016, held to 2023 (Caitlin, 2026-12-07) |
| `rate_m_per_decade` | Main pace, 10 m per decade (S16) |
| `rate_low_m_per_decade`, `rate_high_m_per_decade` | Range for labels: 3.5 (S296) and 15 (S51); `range_sources` names them |
| `range_is` | `"our choice"`: the scene says the low and high are ours, not the fastest published |
| `faster_published` | Faster paces in print, each `m_per_decade`, `words`, `sources` (S302, S16, S297). Each must be above the high rate. Shown in the About drawer as published, not used |
| `faster_not_used_because` | Why the scene does not use them, in words |
| `rise_by_end_m`, `_low_m`, `_high_m` | Rate x years, 2023 to 2100 (77, 26.9, 115.5 m) |
| `same_rate_both_futures` | `true`: no source gives a pace per pathway |
| `caps.<future>.ch`, `caps.<future>.fr` | The limit the trees may not pass, per side: `mask` (the mask id: the file is `world/exports/vegetation/timberline_<mask>_<grid>.png`, `<grid>` = `core_10m` or `near_1m`), `period`, `first_year`, `last_year`, `pathway`, `model`, `status`, `sources`, `note`. The engine reads these fields; it never reads facts out of a file name. Swiss: the BAFU masks (`projected`). French: our derived masks (status `scenario`, Caitlin 2026-12-07; never `projected`) |
| `caps.<future>.pathway`, `model` | Copied from `timberline_projections` (which copies the manifest) |
| `rate_study`, `rate_sources`, `range_studies` | The words the scene shows for where the pace and its range come from, and the pace's source (S16; range S296 and S51) |
| `french_side_caveat` | `words`, `sources` (S200), `note`: the French northern Alps forest line stopped rising after 1994 and fell 69 m on average across Haute-Savoie from 1994 to 2007 (a regional average, not Balme; the study says tourism "may be" the cause), so the French climb is even more a possible future. Shown in the About drawer |
| `gap_check` | Per future and side: median height gap from the highest quarter of the start forest edge (`start_from`) to the limit, and the share of that edge that reaches the limit by 2100 at the main rate |
| `note` | Past rates mix pastures being left and warming; the rate measures scattered trees, not mapped forest; where each new tree stands is a placeholder |

The engine adds new, smaller trees above the start forest; the mapped forest itself stays as mapped. `validate_data.py` checks the status, sources (against `research/sources-log.md`), rate order, rise = rate x years, a cap per future and side with its period, first year, pathway and model, `start_from` per side, the study words and the French caveat with its sources, `range_is`, each faster published pace (above the high rate, with words and known sources) and `faster_not_used_because`, and that every mask file exists.

## Scrub every year, 1850 to 2100 (added 2026-12-07)
`scrub_timeline`: what the scene shows for scrub before each side's first scrub map and after its last one. Our assumption from the Swiss maps, never a record. Written by `data/scripts/scrub_timeline.py`; never edit by hand. Method and numbers: `methods.md`.

| Field | Meaning |
|---|---|
| `rates_ha_per_year` | Swiss scrub growth per box (`core`, `near`): `low`, `mean`, `high`, with `mean_period`, `low_period`, `high_period`; status `measured` (our computation on S274, S275) |
| `sides.<side>.before` | Before the side's first scrub map (`first_map_year`). `status` (`placeholder`), `grow_from_year` (growth starts; flat before), `floor_share_of_first_map` per box, `rule` and `derived_from` (words shown to the visitor), `sources`, `mask` (file `world/exports/vegetation/<mask>_<grid>.png`), `note`. Swiss side also: `grow_from_basis` (`short` for the HUD line, `words` and `sources` for the About drawer: why that start year, borrowed from the French valley) and `floor_basis` (`words`, `sources`: why the flat floor). French side also: `hud_words`, the short HUD wording |
| `sides.<side>.after` | After the side's last scrub map (`last_map_year`). `status` (`scenario`, after today), `status_until_today` (`placeholder`), `rate_ha_per_year` per box, `rule`, `derived_from`, `pace_words` (the HUD's name for the pace), `sources`, `mask`, `note`. French side also: `caveat` (`words`, `sources`: the ski area and the regional forest line fall, S200) |
| `same_pace_basis` | `words`, `sources` (S308): why both futures grow scrub at the same pace |
| `caps` | `alder_dense_max_m`, `any_scrub_max_m`, `front_max_m_per_decade`: each a `value`, `sources` and `basis` (general Alpine values, not measured at Balme); `never_on` and its sources |
| `placement` | The ranking settings (`gully_radius_m`, `density_radius_m`, `gully_bonus_m`, `reach_m`) and orders in words. Status `placeholder`: our guess |
| `ran_out_of_open_ground` | Where the caps leave too little ground for the rate, and the year growth stops there |
| `area_ha` | Scrub shown per side, `core` and `near`, in a few years. Every year: `research/findings/2026-12-07-scrub-timeline-stats.json` |

Raster values: year - 1850 when a cell's scrub is full grown (0 = there from 1850), 255 none. `before` holds only cells of the first map, `after` only cells not in the last map. `core_10m` is 255 inside the near box (read `near_1m` there). The engine reads `<layer>_timeline` for any layer. `validate_data.py` checks statuses (never measured or projected for the segments), rules, sources, mask files, rate order, caps, the HUD and About wording fields above and their sources.

## Forest maps derived by us (added 2026-12-08)
`forest_timeline`: forest maps we derived for years no real map covers. Now one: the Swiss forest standing for 1863 (Caitlin, 2026-12-08, option A). Written by `data/scripts/swiss_forest_before_1982.py`; never edit by hand. Method and numbers: `methods.md`. Not in `vegetation_layers`, which lists only real data years.

| Field | Meaning |
|---|---|
| `sides.<side>.derived_map.year` | The year the map stands for (1863). The engine uses it when that year is in `config.js` `drivingYears` and `vegetation_layers` has no real map for it |
| `status` | `placeholder` or `scenario` (never a record) |
| `words` | Shown to the visitor after "1863 forest": "derived by us from the French 1863 to 2023 change, plus forest the 1879 Swiss map shows" |
| `mask`, `coverage` | Files `world/exports/vegetation/<mask>_<grid>.png` and `<coverage>_<grid>.png` |
| `rule`, `derived_from`, `linear_scaling`, `lost_forest`, `note` | Words for the About drawer and the record |
| `lost_forest_caveat` | `words`, `sources`: part of the lost forest may be our Siegfried tracing spilling 40 to 80 m past the symbols. Shown in the About drawer |
| `caveats` | List of `words`, `sources`, shown in the About drawer |
| `french_years`, `swiss_map_year`, `siegfried_years`, `band_m`, `scaling_years` | The numbers the About drawer puts in its sentences (1863 and 2023; 1982; 1878 and 1879; 100 m; 119 of 160) |
| `sources`, `credit` | S236, S273, S183, S274, S275, S230, S231, S265; "Siegfried map, ©swisstopo" (licence still to confirm) |
| `area_ha`, `p95_m`, `removed_from_1982_ha`, `siegfried_added_ha` | Numbers for the About drawer |

`validate_data.py` checks the status, year, words, sources, mask files, `area_ha` and `p95_m` (numbers), the year and band fields above, the credit, each caveat and `lost_forest_caveat`.

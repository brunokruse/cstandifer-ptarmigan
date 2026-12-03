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
`timberline_projections`: one entry per future in `meta.futures` (`action`, `usual`), for the FOEN natural upper timberline model on the Swiss side. Each has `mask` (the period key in `world/exports/vegetation/manifest.json`, timberline_potential), `period`, `first_year`, `last_year`, `side`, `pathway`, `model`, `status` (projected), `sources` (S293, S260) and `note`. Pathway and model are copied from the manifest. It says where climate would allow forest, with no people and no shrub forest (S260; "no delay" is our reading): not where trees stand. The mask counts a period's raster class and every earlier one as forest possible, which reads the classes as nested bands: our reading, not stated by BAFU in what we read (`data/methods.md`). The engine draws it as a labelled line after today (`web/src/timberline.js`); it never moves trees. `validate_data.py` does not check this block yet.

## Tree heights by ground height (added 2026-12-03)
`tree_heights_m`: how tall today's Swiss forest stands, by the height of the ground. Status `measured`, source S294 (FOEN/BAFU NFI vegetation height model, lidar 2021). Fields: `what`, `status`, `sources`, `side` (ch), `year`, `note`, `computed_by`, and `bands`, in order from low to high ground:

| Field | Meaning |
|---|---|
| `ground_from_m`, `ground_to_m` | Ground height range in metres. `null` on the first band's lower edge and the last band's upper edge (open) |
| `p25`, `median`, `p75` | Canopy height in metres: middle half and median of the 10 m cells |
| `cells_10m` | How many 10 m cells the band holds |

Each cell value is the tallest lidar return in that cell, so it stands for the tallest tree there. Swiss side only: the French side borrows these (the note says so, and so does the scene's About drawer). The engine reads it in `web/src/tree-heights.js`. `validate_data.py` checks the status, sources, band order and p25 <= median <= p75.

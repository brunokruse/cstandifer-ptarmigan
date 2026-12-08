# Swiss-side forest on the Siegfried map (first edition, 1878/1879)

Date: 2026-12-07. Made by: world-builder (persona). Script: `world/source/terrain/siegfried_forest.py`.
Picture: `research/findings/2026-12-07-siegfried-forest.png`. Numbers: `research/findings/2026-12-07-siegfried-forest-stats.json`.

**In one line:** the script finds the core of the forest the map draws (Bois Magnin, the Trient slopes), with few false hits, but it misses part of the forest. The area and especially the upper edge come out **too low**. Fine as a rough picture of where the 1870s map draws forest. Not good enough to measure a treeline rise.

## Which map, which year

| Sheet | Name | swisstopo "data status" | Part of our box |
|---|---|---|---|
| 525 bis | Col de Balme | 1878 | south of LV95 N 1 098 000 (UTM N about 5 099 660): the col, the Autannes, la Romainze |
| 525 | Finhaut | 1879 | north of that line: Trient valley, Bois Magnin, Nant Noir. **Most of the forest is here** |
| 526, 529 | Martigny, Orsieres | 1878 | a thin strip on the east edge |

- How it was confirmed: api3 `identify` on `ch.swisstopo.hiks-siegfried.metadata` at timeInstant 1878, 1879, 1901, 1920, 1933, 1949, and api3 `find` on `ch.swisstopo.hiks-siegfried` (field `datenstand`). 525 bis has releases 1878, 1901, 1920 and 1933 (1933 is still shown in 1949).
- At TIME=1878, sheet 525 Finhaut is not in the service yet, so the forested strip would be blank. **We used TIME=1879**, which shows every sheet in its first edition. That is why the files say 1879.
- "Data status" is swisstopo's date for the sheet. We did not read the survey year printed in the sheet margin, so the ground may have been surveyed a few years earlier. Unconfirmed.
- Georeferencing check: near the col, the national border drawn on the map sits 10 to 30 m east of our `side_ch` border. Good for a 1:50 000 sheet.

## Licence

- swisstopo's "Terms of use for free geodata and geoservices" (swisstopo.admin.ch, read 2026-12-07): free use, commercial use included, with a credit such as "©swisstopo" or "Federal Office of Topography swisstopo". The page does not name the Siegfried layer or the WMS. The WMS capabilities say `Fees: none`.
- Suggested credit: **"Siegfried map, ©swisstopo"**. Still to confirm for this layer (same status as S230 in the sources log).
- Downloads stayed in scratch (one 4560 x 6640 px clip of our box, about 25 MB). Nothing from the map is committed except our masks and the comparison picture.

## Method (short)

1. One WMS clip of the Swiss part of the core box in LV95 at 1.25 m, warped to UTM 32N at 1 m.
2. A black-ink layer (dark, low colour). Brown contours, blue water and glaciers drop out.
3. **Forest symbol = small open ring** (12 to 20 m across). On this sheet forest is drawn as rings with dots between them, inside a dotted edge. Dots alone are not used, because scree is drawn with the same dots. A ring is found by looking out along 16 directions: ink on 13 or more, a clear centre, and clear paper just outside on 13 or more.
4. Rock filter: in rock and cliff areas contours and hatching are black, and they make ring look-alikes. Rings sitting where long black strokes cover more than 8% of the area around them (about 50 m) are dropped.
5. Forest = 10 m cells with 2 or more rings within 80 m, in patches holding 4 or more rings. Swiss side only.
6. near_1m: each 1 m cell copies its 10 m cell. The method cannot place an edge better than tens of metres.

## How well it works

| Check | Result |
|---|---|
| Rings found / dropped as rock / kept | 289 / 89 / 200 |
| Ring hits in two forest crops, checked by eye | about 65% of the visible rings found. Nearly all hits are real rings |
| Hits in rock and on glacier edges after the filter | scattered single rings. None makes a patch |
| Do the patches sit on the map's ring areas? | yes, by eye. The edges are round blobs that can spill 40 to 80 m past the symbols |

### Failure cases (seen on the map, not guessed)
1. **Brown tree symbols are missed.** Around Nant Noir and Chanton de l'Arolet (about 1,750 to 1,950 m), the map draws small upright tree marks in **brown**, the colour of the contours. The black-ink step drops them. They sit right at the upper edge. Their legend meaning (single trees? open forest?) is not confirmed. **Main reason the upper edge comes out too low.**
2. **Forest beside cliffs is lost.** Below Petoude (sheet 525 bis), rings and dots run up to a hatched cliff, and the rock filter drops them.
3. **Sparse forest at the edges.** Where rings are far apart (open forest), the "2 rings within 80 m" rule drops them. This also pulls the upper edge down.
4. Blob edges. Inside the forest the patches have holes. At the outside they can spill 40 to 80 m past the symbols.

## Numbers (core box 8 x 8 km, Swiss side; heights from `world/source/dem-raw/build/core_10m.tif`)

| | Siegfried 1878/79, our extraction | Arealstatistik 1982 (scene mask) |
|---|---|---|
| Forest area | 80.7 ha | 213.9 ha |
| Median height | 1,585 m | 1,759 m |
| 95th percentile | 1,883 m | 2,095 m |
| 99th percentile | 1,995 m | 2,199 m |
| Highest cell | 2,043 m | 2,283 m |
| Near box (2.5 km around the col) | 0.6 ha (NE corner, about 1.1 km from the col) | 0.0 ha |

Overlap: 43.1 ha. 53% of our 1879 mask lies in 1982 forest. 20% of the 1982 forest lies in our mask. IoU 0.17. In 1879 only: 37.6 ha. In 1982 only: 170.8 ha.

**How to read this.** Most of the 1982 forest that is not in our mask lies east of the Trient (Zeu d'Arni, Plan des Cercles, up to about 2,200 m). There the 1879 map shows brown contours and rock with no forest symbols. So part of the gap may be real regrowth on old pasture. S265 reports Swiss forest growing over 1880 to 2000, mainly on former pasture. But the gap mixes four things we cannot separate:
- our missed symbols (failure cases above, all biased toward too little forest and too low an edge)
- what the 1870s surveyors chose to draw (sparse larch on pasture may not have been mapped as forest; S265 warns that mapping rules can fake change)
- the 1982 method (100 m points, each drawn as a full 100 m square)
- real change.

**Do not show the 212 m difference in the 95th percentile (1,883 vs 2,095 m) as a treeline rise.**

## Status word I would suggest

**reconstructed**, with a visible caveat, if Caitlin wants to use it. Reasons:
- It comes from a dated publisher's map (1878/79), not from an estimate.
- But this is **our automatic extraction of symbols**, not the publisher's outline, and it under-captures. Method A said "nothing traced by us", so this is a change from method A, approved by Caitlin for this map on 2026-12-07.

Suggested label: "Forest on the 1878/79 Siegfried map (swisstopo), read automatically by us from its symbols. Under-counts open forest and the upper edge."

If the scene needs an upper-edge number for the 1870s, this mask should not provide it. A human pass over the brown tree symbols and the cliff-side forest (Caitlin's call, and a step beyond method A) would be needed first.

## Manifest block I would propose (not written; manifest.json belongs to vegetation_layers.py)

```json
{
 "year": 1879,
 "sides": {
  "ch": {
   "side": "ch",
   "source": "swisstopo Siegfried map, first editions: sheet 525 Finhaut (1879) and 525 bis Col de Balme (1878), WMS ch.swisstopo.hiks-siegfried TIME=1879",
   "sources": ["S230", "S231", "S232", "S265"],
   "min_mapping_unit": "Our extraction: forest = 2 or more detected ring symbols within 80 m, patches of 4 or more rings. Edges good to tens of metres at best.",
   "caveats": [
    "Our automatic reading of map symbols, not a publisher's outline (Caitlin's OK to use the Siegfried map, 2026-12-07).",
    "Under-counts: brown single-tree symbols (Nant Noir, Chanton de l'Arolet), forest beside cliffs, and sparse edges are missed. Upper edge too low.",
    "Years are swisstopo's data status per sheet; survey years in the sheet margin not read.",
    "Not comparable with Arealstatistik 1982 for a treeline rise: different method, and 1870s mapping rules."
   ],
   "files": {
    "coverage_core_10m": "side_ch_core_10m.png",
    "forest_core_10m": "forest_siegfried_1879_ch_core_10m.png",
    "scrub_core_10m": null,
    "coverage_near_1m": "side_ch_near_1m.png",
    "forest_near_1m": "forest_siegfried_1879_ch_near_1m.png",
    "scrub_near_1m": null
   },
   "stats": {
    "forest": {"area_ha_core_box": 80.7, "median_m": 1585, "p95_m": 1883, "p99_m": 1995, "max_m": 2043, "area_ha_near_box": 0.6}
   },
   "forest": {"status": "reconstructed", "method": "world/source/terrain/siegfried_forest.py"},
   "scrub": {"status": "missing", "reason": "The Siegfried map has no scrub symbol we could confirm."}
  }
 }
}
```

Note for whoever wires it in: the 1863 entry's Swiss side says "missing, Dufour and Siegfried maps are symbols only (method A: no tracing)". That reason would need updating, or the 1879 entry could sit next to it.

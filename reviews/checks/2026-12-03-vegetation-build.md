# Check: forest and scrub by year, tree and shrub assets, projected forest limit (2026-12-03)

**Result: FAIL** (1 blocker). The build loads and runs clean, the data checks out against its sources, and the labels are mostly right. It fails on one licence point: the two CC BY 4.0 tree models are not credited anywhere a visitor can see.

Branch `claude/project-thread-5n27sf`, uncommitted work on top of `1ca94d6`. Checker only: nothing was fixed.

## Blocker

| Item | File and line | Problem | Severity |
|---|---|---|---|
| CC BY 4.0 credit for the larch (S288) and spruce (S289) | `web/index.html:90-91`, `web/src/main.js:78-82`, `README.md:245-250` | No visitor-facing credit. In the live build the Credits paragraph shows only IGN, swisstopo, Copernicus and OSM (read from the DOM at every test year). `grep -i "sketchfab\|georgeous\|plantcatalog"` finds nothing in `web/` or `README.md`. Both licence.txt files say "Author must be credited" and give the exact line. `world/source/trees/SKETCHFAB_CREDITS.md:10` says the lines "must also go in the README credits"; they have not been added. The far cards (`conifer_card*.png`, `larch_card*.png`) come from these models too. | blocker |

## Other findings

| Item | File and line | Problem | Severity |
|---|---|---|---|
| Swiss forest labelled "no data, missing" from 1982 to 2022 | `web/src/hud.js:103-110` via `config.js` `drivingYears.forest: [1863, 2023]`; `docs/decisions.md:7` | On screen in 1990 and 2020: "Swiss side: no data MISSING". `data.json` has Swiss forest **measured** for 1982, 1995, 2007 and 2016 (BFS Arealstatistik, S274/S275). The map exists; it is not used. The 2026-12-03 decision row says "no map before 2023", which does not match the data file. Caitlin should know this before she approves. Possible wording: "not shown (other maps not used)", not `missing`. | should fix |
| Swiss scrub 2017 to 2023: "2016 map held, later years not mapped" | `web/src/hud.js:108` | swissTLM3D 2023 Swiss scrub exists and is `measured` in `data.json`. Caitlin chose not to switch to it, which is fine, but "not mapped" is not true. Same issue as the row above, smaller. | should fix |
| French forest 1863 to 2023 shown as gradual growth with no on-screen note about mixed methods | `web/index.html:59` (About, "What is real") | The scene grows French forest from the 1863 état-major map (775 ha in the core box, position error RMS 41 to 95 m) to OCS GE 2023 (1,241 ha). `data/methods.md` warns "Differences between rows can be method, not trees". The visitor is told the in-between years are a placeholder, but not that the two end maps were made in different ways. The 95th percentile height actually drops (1,897 to 1,874 m). | should fix |
| Projected limit: the HUD leaves out "no people" | `web/src/hud.js:133` | BAFU (S260, legend page read today): "excluding anthropogenic influences and without considering shrub forest". The HUD says "where climate would allow forest, not where trees stand", which is right but drops the no-people/no-grazing part. Shown next to forest that grew since 1863, a visitor could read the forest change as climate alone (CLAUDE.md honesty rule). `data.json` has the full wording. | should fix |
| FOEN, BFS and the IGN/swisstopo forest products not in the Credits | `web/index.html:91`, terrain credits | S293's licence (opendata.swiss open terms, confirmed today in the STAC record) asks for source credit. The Credits list only the terrain and photo products. BD CARTO Etat-major, BD Foret, OCS GE (Licence Ouverte, attribution), swissTLM3D and BFS Arealstatistik are not named. FOEN is named in the HUD line only after today. | should fix |
| S274 licence is "terms_by_ask" | `research/sources-log.md:232` | The STAC record (fetched today) gives licence "proprietary" with link `opendata.swiss/en/terms-of-use/#terms_by_ask`. The log calls it an "Open dataset" and marks it "to confirm". It needs confirming before the repo goes public (privacy-ethics seat). | should fix |
| `methods.md` has no section for `timberline_projections` | `data/methods.md` (whole file) | The block, the class-to-period mapping and the nested-bands reading are documented in `data/README.md:85-86`, the script and the manifest, but not in methods.md, which is the method record for the data gate. | should fix |
| "Nested bands" not marked as our reading everywhere | `data/data.json` (timberline_projections notes), `data/README.md:86`, `web/README.md` (Projected natural forest limit) | It is labelled as our reading in `timberline_potential.py` docstring, manifest `class_reading`, and `sources-log.md` S293. The `data.json` notes and both READMEs state the mask as fact with no caveat. Nothing on screen depends on it beyond the line position, so no visitor-facing claim is affected. | should fix |
| `web/README.md` out of date with `config.js` | `web/README.md:99`, `web/README.md:101-104` | Says scrub drives on "1982, 1995, 2007, 2016, 2023" and that Caitlin's two 2026-12-02 decisions are "not yet in `config.js`". Both are now in `config.js:58-61` (`holdAfterLast: true`, `scrub.ch` ends 2016). | should fix |
| "No lag / no delay" not in the source text | `research/sources-log.md` S293, `data/data.json` timberline notes | BAFU's description says no human influence and no shrub forest. "No delay" is a fair inference for a potential limit but is not stated in what was read (method doc 20.500.11850/124748 not opened). Mark as our reading or source it. | minor |
| Limit still shown in 2100 | `web/src/timberline.js` `update()` | The 2070-2099 line and HUD stay on in 2100 (observed). One year past the period. | minor |
| Stale comment | `web/src/vegetation-shader.js:17` | "The scrub series has five": the Swiss scrub track now has four. | minor |
| Future label inconsistency | Corner text (observed) | Corner says "RCP2.6 / SSP1-2.6 (not yet sourced)" while the forest limit line below it is a sourced RCP2.6 projection. Pre-existing, but now side by side. | minor |
| Validator does not check `timberline_projections` | `data/scripts/validate_data.py` | Known and stated in `data/README.md:86`. Source ids were checked by hand (below). | minor |
| favicon 404 | browser console | The only console error, `GET /favicon.ico 404`. Harmless. | minor |

## Checked and correct

| What | How | Result |
|---|---|---|
| BAFU classes to periods (S293) | Read class values from the publisher's COG with `gdallocationinfo` at one point per class near Balme, then fetched the same points from `wms.geo.admin.ch` and compared with the legend image | 1 purple (76,0,115) RCP8.5, 2 dark red (115,0,0) RCP4.5, 3 red (246,53,0) RCP2.6, 4 orange (230,152,0) 1981-2010, 5 yellow (230,230,0) 1961-1990. Matches the script and the log |
| Pathways and model names | BAFU api3 legend page and STAC description | RCP2.6 DMI_HIRHAM_ECEARTH_EUR11, RCP8.5 CLMCOM-CCLM5_HADGEM_EUR44, data status 01.01.2021: all match `data.json` and the HUD |
| S293 licence | STAC collection, licence link | opendata.swiss `terms_open`: matches |
| S275 (BFS brochure) | PDF text | 100 m grid, 4.1 million points, surveys ending 1985, 1997, 2009, 2018, new survey from 2021, yearly releases to 2027: matches |
| S277 (data.gouv BD Foret) | Page | Licence Ouverte 2.0; v1 min 2.25 ha; v2 min 0.5 ha; v2 made 2007 to 2018: matches |
| S278 (IGN slides) | PDF text | v1 made 1987 to 2004; v2 0.5 ha, 20 m wide, 5 m trees; 32 classes: matches |
| S276, S279 links | IGN download feeds | Both resolve; titles match. Polygon count (104), anref 1995 and byte sizes not re-read: **unverified** |
| S288, S289 | Sketchfab pages and the licence.txt files in the downloads | Titles, authors, CC BY 4.0, larch tagged "russian", spruce Picea abies, 1.6 m, winter stage: all match the log |
| S290 to S292 | ambientCG pages and licence page | CC0, no species named: matches |
| S280 to S286 | Not opened | Leads only, not used by `data.json` or the scene: **unverified** |
| Source ids | Script: every id in `vegetation_layers` and `timberline_projections` | All present in `sources-log.md` |
| `methods.md` numbers | Compared with `manifest.json` stats | Areas and 95th percentiles match (rounded) |
| Validator | `python3 data/scripts/validate_data.py` | "data.json format check passed", exit 0 |
| Em dashes | grep for U+2014 in every changed and new text file, manifest, cards.json, trees README and scripts | None |
| Decisions vs code | `config.js`, `vegetation-layers.js`, `vegetation-shader.js`, `timberline.js` | `holdAfterLast: true`; Swiss scrub ends 2016; linear growth (`mix` across the gap); limit drawn only when `name === future` and after today; Swiss forest bare until 2023. All match the 2026-12-02 and 2026-12-03 rows |

## What I ran

- Served the repo root with `python3 -m http.server 8813`, then stopped it.
- Headless Chrome (system Chrome through playwright-core installed in the scratchpad, Metal), 1400 x 900, `/web/?debug`. Loaded in 3.5 s; vegetation ready in 1.4 s.
- Set years with `window.ptarmigan.clock.setYear` (clock paused), chose futures with `chooseFuture('action')` and `chooseFuture('usual')`, and read the corner, Forest/Scrub key, forest limit key, on-ground label and Credits from the DOM.
- Bird walks: arrow key for 1.5 s moved it from (0, 0) to (-1.6, 3.4).
- Year changes the world: French forest visibly part-grown in 1943 and full in 2023; Swiss scrub present 1982 and 2016; the dashed limit line and its label ("Projected natural forest limit, RCP8.5") visible in 2085 when the bird stands near the line (it sits about 144 m north of the col on RCP8.5).
- Console: no script errors, only the favicon 404.

### HUD lines read

| Year | Forest | Scrub | Forest limit |
|---|---|---|---|
| 1850 | Both sides: no data MISSING | Both sides: no data MISSING | hidden |
| 1900 | FR: changing from 1863 RECONSTRUCTED to 2023 MEASURED, PLACEHOLDER TRANSITION. CH: no data MISSING | Both: no data MISSING | hidden |
| 1990 | as 1900 | FR: no data MISSING. CH: changing from 1982 to 1995 MEASURED, PLACEHOLDER TRANSITION | hidden |
| 2020 | as 1900 | FR: no data MISSING. CH: 2016 map held, later years not mapped PLACEHOLDER | hidden |
| 2050 action | Both: 2023 map held, future not mapped PLACEHOLDER | FR 2023 held, CH 2016 held, PLACEHOLDER | 2070-2099, RCP2.6 (FOEN model DMI_HIRHAM_ECEARTH_EUR11), Swiss side, PROJECTED; fading in until 2070 PLACEHOLDER TIMING |
| 2085 action | as 2050 | as 2050 | as 2050, "Faded in from today to 2070" |
| 2050 / 2085 usual | as above | as above | RCP8.5 (FOEN model CLMCOM-CCLM5_HADGEM_EUR44), otherwise as above |
| 2100 both | as above | as above | still shown (see minor finding) |

Not tested: frame rate, a real (non-headless) window, keyboard-only play beyond walking, reduced motion.

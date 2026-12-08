# Check: climbing young trees, French-side forest limit, the map (2026-12-07)

**Result: PASS, no blockers.** There are 6 should-fix items and some minor ones. Every number traced to its source and every script reproduced its outputs byte for byte. The build loads and runs clean, apart from the favicon 404. The French limit is never called "projected", and the climb is never credited to climate alone. The earlier blocker (CC BY tree model credits) is fixed. Two items are decisions only Caitlin can make: which Swiss forest map the climb starts from, and the status word for the French limit.

Branch `claude/project-thread-5n27sf`, uncommitted work on top of `ac879f8`. I fixed nothing.

## Blockers

None.

## Should fix

| Item | File and line | Problem | Severity |
|---|---|---|---|
| Swiss start edge: the data and the scene use different maps | `data/data.json:770` (`start_from`), `data/scripts/treeline_climb.py:77`, `web/src/tree-climb.js:137`, `web/README.md:218` | `data.json` says the climb starts from the 2023 masks on both sides (`2023_ch_forest`), and the gap-check numbers (`data.json` `gap_check`, `methods.md` gap table, findings section 3) were computed from swissTLM3D 2023. The scene starts the Swiss side from the 2016 Arealstatistik map held to 2023. I confirmed this in the live HUD: "Swiss side: 2016 map held". So the "23% of the Swiss upper edge reaches the RCP2.6 cap" figure does not describe what is drawn. `web/README.md:218` flags this as "Caitlin to confirm". `data.json` does not. | should fix (Caitlin to decide) |
| HUD says "above the 2023 edge" on the Swiss side | `web/src/hud.js:171` | Same cause. On the Swiss side the visible edge is the 2016 map, and the HUD line just above says so. A visitor reads two different start maps in the same panel. | should fix |
| The French derived line looks exactly like the projected Swiss line, and its tag rarely shows | `web/README.md:241` ("same dashes, colour"), `web/src/main.js:407-409` | The only visual difference between a `projected` line and a `scenario` line is the on-screen tag. That tag shows only when the nearest segment is in front of the camera. In 16 positions across both futures in 2100 (col, Swiss and French spots, after map drops), its opacity was always 0, yet a dashed line was visible in the screenshots (for example `scene-2100-action.png`). The HUD text does tell the two apart, but it does not say which dashed line on screen is which. Rule: never show a scenario as a projection. | should fix |
| The climb's study is not named anywhere a visitor can see | `web/src/hud.js:171`, `web/index.html:62` (About), `web/index.html:94-100` (Credits) | The HUD says "pace measured in other Alpine valleys". Frei et al. 2023, Dischma valley, Davos (S16) is not named in the HUD, About or Credits, and the 3.5 to 15 m per decade range is not shown. A scenario is not strictly a projection, but this is the one study the pace rests on. Naming it and its place would also make clear that the pace comes from the central Swiss Alps, not Balme. | should fix |
| The nearest regional record against a French-side climb is not mentioned | `data/data.json:855` (`note`), `web/src/hud.js:171`, About `web/index.html:62` | S200 is cited as support for the rate (1859 to 1994). The same abstract (checked today) reports no general rise from 1994 to 2007, and the forest line in Haute-Savoie, which includes Balme's French side, **fell** 69 ± 12 m, credited to tourism pressure. Caitlin chose a French-side climb (decision 2026-12-07), which is hers to make. But neither the data note nor the visitor text mentions the recent French counter-evidence. The forest review (section 6, "Which line climbs") raised it. | should fix |
| The map does not show missing data | `web/src/map-picture.js:96-106`, `web/index.html` map legend | In 1900 the HUD says "Swiss side: no data MISSING", but the map draws the Swiss side as plain relief (`map-1900.png`), which reads as "no forest". The map has no border line and no "not mapped" fill. Placeholders and missing data should be visible as such. | should fix |

## Minor

| Item | File and line | Problem | Severity |
|---|---|---|---|
| "South-facing 50 to 70 m higher than north-facing" | `data/methods.md:149`, `research/findings/2026-12-07-treeline-climb-and-derived-limit.md:12` | From the manifest numbers, S minus N is 57 m (1981-2010), 34 m (RCP2.6) and 68 m (RCP8.5). For RCP2.6 the 50 to 70 m range only holds using SW (56 m). | minor |
| S296 called "global mean" | `data/methods.md:157`, review section 2 row 6 ("Global") | The source says Northern Hemisphere: 143 sites, 38 studies, 0.354 m per year. `sources-log.md` S296 has it right. | minor |
| Explore-only map is not in the decision log | `web/src/config.js:37`, `web/README.md:84` vs `docs/decisions.md:8` | Both files quote Caitlin, "map jump just for explore". The 2026-12-04 row has neither that quote nor the explore-only rule. Behaviour matches the code, but the log should carry it. | minor |
| French status word shown before Caitlin rules | `world/exports/vegetation/manifest.json` `timberline_derived_fr.status_note`, `data/data.json:806,828` | `scenario` is on screen while the files say "proposed, awaiting Caitlin". `scenario` is the safer word and the decision row does not set one. Decide at this gate. | minor (gate item) |
| S303 link is the draft report | `research/sources-log.md:261` | The link goes to `task_8_atd_treeline_draft_report_vx.3.2_ack2.pdf`, but the notes say the final version was read via adaptecca.es. I confirmed EUR 30084 EN, doi 10.2760/653658, CC BY 4.0, 11 simulations, "up to 8 m every year" at 3 °C and "climatic treeline will shift faster than trees", all from the final version. The link should point to that file. | minor |
| S304 licence "Check", venue unknown | `research/sources-log.md:262` | Matches the page. Not used for a number. | minor |
| S51 log row still says "Restates S44 figures ... Year to confirm" | `research/sources-log.md:57` | PMC says Ambio 40(3), online 12 Oct 2010, issue May 2011. The rates now taken from it (+115 m 1901 to 2000; 2465 m 1974, 2515 m 2008) are not in the row, and "S44" is a Chamonix heritage charter, which looks like a wrong cross-reference. | minor |
| Young trees appear partly grown at today | `web/src/tree-climb.js:195`, `web/src/main.js` (`afterToday`) | Trees start "appearing" in 2023 but are hidden until after 2026. At 2026.5 the front is already about 35 m up and the first trees are about 7% grown. This is a small pop-in, and it implies 2023 to 2026 growth that was never shown. | minor |
| On-ground French tag has no status word | `web/src/hud.js` `limitLabel` | It says "derived ... not published", which is clear, but unlike the HUD it carries no `scenario` tag. | minor |
| favicon 404 | browser console | This is the only console error, and it was there before. | minor |

## Checked and correct

### Sources (opened today)
| Source | Claim in the files | Result |
|---|---|---|
| S16 Frei et al. 2023 (MDPI page) | About 10 m per decade, max 42, Dischma near Davos, 1972/73 to 2012. Land use was the strongest driver below 2330 m, temperature above | Matches |
| S51 Leonelli et al. (PMC full text) | +115 m 1901 to 2000; 2465 m (1974) to 2515 m (2008); human impact Veny 47.4%, Valpelline 68.5%, Gressoney 75.8% | Matches. 11.5 and 14.7 m per decade (derived) are correct |
| S200 EGU24-15287 | 1879 ± 21 (1859), 2032 ± 12 (1994), 2013 ± 13 (2007); +152 ± 18; Haute-Savoie -69 ± 12 | Matches. 152 m over 135 years is 11.3 m per decade |
| S296 Lu et al. 2021 | 0.354 m per year, 143 sites, 38 studies, about half of what warming predicts | Matches (Northern Hemisphere, see minor) |
| S295 Harsch et al. 2009 | 166 sites, 52% advanced, 1% receded, winter warming, diffuse form; Ecol. Lett. 12: 1040-1049 | Matches |
| S297 Vitasse et al. 2021 (CREA PDF, text extracted) | Woody plants +32.7 ± 17.9; leading edge +28.2 ± 21.8; isotherms +62 to +71 m per decade since 1970; Delestrade co-author; © Cambridge Philosophical Society | Matches |
| S298 Körner and Hiltbrunner 2024 (Crossref) | 2.5 K, about 400 m expected, about 140 m observed, lag over 200 m, P. cembra over 2 m at about 2500 m, CC BY 4.0 | Matches |
| S299 Scherrer et al. 2020 (Europe PMC) | J. Ecol. 108(6): 2416-2430, 16 species, demography then competition, dispersal marginal | Matches |
| S300 Schwörer et al. 2014 (Europe PMC) | Iffigsee 2065 m, LandClim, about 500 m, about 2500 m, scenario not named | Matches |
| S301 Bolli et al. 2007 (Silva Fennica) | Sedrun 1900 m, 1965 to 1980s, about 15 years after abandonment, 105 spruce, CC BY-SA 4.0 | Matches |
| S302 Delpouve et al. 2025 (Biogeosciences) | 114 communes; 0.9, 3.5 and 5.6 m per year; CC BY 4.0 | Matches |
| S303 Barredo et al. 2020 (final PDF, text extracted) | See minor row | Matches |
| S304 Nicoud et al. 2025 (Météo-France record) | Acceleration since the early 2000s, climate main driver, abandonment set the stage, no rate, venue not stated | Matches |

### Arithmetic and reproducibility
| What | How | Result |
|---|---|---|
| Rise by 2100 | 77 years x 10, 3.5 and 15 m per decade | 77.0, 26.95 (logged as 26.9), 115.5. The validator checks the same |
| French derived limit | Ran a copy of `timberline_derived_fr.py` with outputs sent to the scratchpad | All 6 masks identical (0 differing pixels); `2026-12-07-timberline-derived-fr.json` identical; manifest sector heights match |
| Gap check | Ran a copy of `treeline_climb.py` (stats part only) to the scratchpad | `2026-12-07-treeline-climb-stats.json` identical; `data.json` `gap_check` matches it |
| Split-half check, slope check, edge roughness | Read from the findings JSON | 92.9 to 97.4% near (with aspect); aspect better in 11 of 12; steepness 0 to 23 m; edges 24 to 44 vs 102 to 216 per km2. All as stated |
| Aspect formula | Read `aspect_slope` | Downhill compass bearing is correct for rows running north to south |
| Validator | `python3 data/scripts/validate_data.py` | Passed. It now checks `timberline_projections` and the climb block, and refuses `projected` on the French cap |

### Labels and decisions
| What | Result |
|---|---|
| French limit never "projected" | HUD "Forest limit 2070-2099, French side ... derived from the Swiss model ... not published SCENARIO"; on-ground tag says "derived ... not published"; About, `data.json`, manifest, `methods.md`, READMEs and validator all agree. Comment `web/index.html:36` still says "the projected natural forest limit" for the box that now holds both; it is a code comment, not shown |
| Climb status | HUD shows `SCENARIO` and "a possible future"; map legend says "a possible future"; hidden before today and with no future |
| Not climate alone | HUD "part people leaving pastures, part warming"; About and `data.json` note say the same |
| Decision 2026-12-07 | 10 m per decade from S16 with S51 and S200, same pace in both futures, capped per future, status scenario, French limit labelled as ours: all match the code and data |
| Decision 2026-12-04 | M and the Map button open it, the clock pauses, the bird drops anywhere inside the walkable bounds (same `terrain.bounds` the bird is held to), the game starts at the col (bird at 0, 0 on load) |
| Earlier blocker (CC BY tree credits) | Fixed: `web/index.html:100`, and read from the live About drawer |
| No em dashes | None in any changed or new text file |

## What I tested and how

- Served the repo with `python3 -m http.server 8792` (port 8790 avoided), stopped it after each run and confirmed the port was free. Headless Google Chrome through playwright-core in the scratchpad, Metal, 1400 x 900, `/web/?debug`.
- Loaded in 3.3 s. Young trees placed in 130 ms: strong action 6,138 French and 2,115 Swiss, business as usual 6,138 French and 2,388 Swiss, matching `web/README.md`. Console: only the favicon 404, no page errors.
- Walking: ArrowUp for 1.5 s moved the bird 3.8 m, and it walked again after a map drop.
- HUD at 2023, 2060 and 2100 under both futures, set with `clock.setYear` and `clock.chooseFuture`. At 2023 the future is cleared by design (going below today clears it), so the climb and limit lines are hidden under both. At 2060 and 2100 the climb line, both limit lines (Swiss `PROJECTED`, French `SCENARIO`) with the right pathway and model, and "Fading in until 2070" / "Faded in" show correctly. Two limit meshes are visible.
- Map: M opened it ("Map, 2060"), the clock paused and stayed at 2060.04 for 1.5 s, and the cursor readout gave the height. A click dropped the bird on the ground (y equals ground height), the map closed, the clock resumed, and the camera glide ran and finished. Shift+Right then Down then Enter moved the cursor drop 250 m east and 50 m south. Escape with a paused clock left it paused. The map does not open while the future question is up. Map screenshots at 1900, 2060 (action) and 2100 (usual): young trees only after today.
- French tag test: dropped the bird at 5 spots per future in 2100 and read the tag text (correct per side) and its opacity (always 0; see should-fix).
- Sources: opened each link above with web fetch. The two PDFs were text-extracted with `pdftotext`.
- Screenshots are in the session scratchpad: `scene-2060-*.png`, `scene-2100-*.png`, `map-1900.png`, `map-2060-action.png`, `map-2100-usual.png`, `after-drop.png`, `fr-tag-*.png`.

Not tested: reduced-motion cut for the glide (read in code only), screen-reader output of the map, and frame rate.

# Scrub before the first map and after the last one, 1850 to 2100

Forest ecologist (persona, not a real expert), 2026-12-07. Question from Caitlin via the thread: scrub (green alder, dwarf shrubs, juniper, rhododendron) has to change every year from 1850 to 2100. Where there are no maps, what rule should the engine use, and is it sourced or our assumption?

How I worked: re-read `data/data.json` (vegetation_layers, treeline_climb_scenario), `world/exports/vegetation/manifest.json` (scrub stats), `research/findings/2026-11-29-balme-timeline.md` and the 2026-12-04 review. Web search, then opened what I could. "Opened" means I read the paper or its abstract on a publisher or repository page. "Summary only" means I saw it only in a search summary: no number from those is used. All arithmetic marked "ours" is mine on numbers already in the repo. No code or data edited.

Scale labels: **Balme**, **Massif**, **Western Alps**, **Alps**, **Other**.

## 1. Short answer

| Question | Answer |
|---|---|
| Constant backward rate from the Swiss 1982 to 2016 change, run to 1850? | **Drop.** It runs the near-box scrub to zero by about 1935 and the core box to about a fifth of 1982 by 1850 (section 2). The Balme series also speeds up over time, so a constant rate misreads it, and documented alder stands persist for decades under grazing (S307) |
| Follow the grazing history instead? | **Yes.** Hold scrub flat through the grazing era, start growth when the cows leave, join the 1982 map. Shape sourced (S44, S85, S307); the start year and floor are our assumption |
| Published scrub extent at Balme before 1982? | **Missing.** The 1863 état-major has no confirmed scrub class (data.json). No Balme or Mont Blanc shrub reconstruction found |
| Published shrub rates for the future, per emissions pathway? | One modelling study: woody encroachment 0.24% a year (RCP4.5) and 0.15% a year (RCP8.5) on a Swiss subalpine pasture at current grazing (S308). Not faster under business as usual. Measured rates: Stelvio shrub cover +5.6 to +6.6% per decade at 2230 to 2500 m, 1953 to 2003, with grazing constant (S305) |
| Shrubline vs treeline gap, published for the Alps? | **Missing** as a direct comparison. At Balme, the upper part of the mapped Swiss scrub rose about 30 to 36 m per decade 1982 to 2016 (ours), about three times the 10 m per decade tree front (S16). Matches the Alpine woody-plant shift of +32.7 m per decade (S297) |

## 2. What the Balme data already says (Swiss side, BFS Arealstatistik, same method each survey)

Source: S274, S275, figures from `manifest.json`. Status `measured`. Scrub = NOLC04 classes 31 Shrubs, 32 Brush meadows, 45 Brush forest.

| Survey year | Core box scrub (ha) | Near box scrub (ha) | Core p95 elevation (m) | Core median (m) |
|---|---|---|---|---|
| 1982 | 353.5 | 48.8 | 2190 | 1941 |
| 1995 | 364.8 | 53.9 | 2234 | 1984 |
| 2007 | 393.4 | 64.0 | 2270 | 1998 |
| 2016 | 424.1 | 84.5 | 2314 | 2038 |

Rates, ours:

| Period | Core (ha a year) | Near (ha a year) |
|---|---|---|
| 1982 to 1995 | 0.87 | 0.39 |
| 1995 to 2007 | 2.38 | 0.84 |
| 2007 to 2016 | 3.41 | 2.28 |
| 1982 to 2016 mean | 2.08 (0.59% of the 1982 area a year) | 1.05 (2.15% of the 1982 area a year) |

What a constant rate back to 1850 gives (ours, to show why it fails):

| Method | Core 1850 | Near 1850 |
|---|---|---|
| Linear at the mean rate | 79.5 ha (22% of 1982) | 0 ha, reached about 1935 |
| Compound at the 1982 to 2016 growth rate | 174 ha (49%) | 6 ha (12%) |

Reading: the rate quadrupled from the 1980s to the 2010s. That fits a process that started a few decades before 1982 and is still gathering pace, which is what the grazing history says (section 3). A straight line back over 132 years has no support.

## 3. Evidence for the shape before 1982

| # | Finding | Place | Period | Scale | Source | Opened |
|---|---|---|---|---|---|---|
| 1 | Farming peaked late 19th to early 20th century, then pastures shrank | Pays du Mont-Blanc | 19th to 20th c. | Massif | S44 | Earlier thread |
| 2 | Last peasant families gave up cows 1950s to 1960s; Pendant alpage abandoned 1960s; Balme pasture once 160 cows on 200 ha, now about 140 ha with scrub | Chamonix valley, Balme | 1950s to today | Balme (tourism source, soft dates) | S85 | Earlier thread |
| 3 | Loriaz alpage last used 1963; sheep back on the lower slopes from 1976 | Vallorcine; Balme slopes | 1963, 1976 | Massif | S44, S85 via `2026-11-29-balme-timeline.md` | Earlier thread |
| 4 | Green alder area roughly doubled in about 75 years: Surselva +126%, Glarus +94%. Old distribution maps show many alder stands barely changed since 1928. Main cause: less grazing on many alps. Alder also grows on SE to SW slopes, not only north slopes | Eastern Switzerland | About 75 years to about 2012 | Alps | S307 | Yes (web article of the BAFU project) |
| 5 | Green alder dominated the Anterne area (1855 m, Upper Arve) from 3700 to 1965 cal. BP; human clearing made today's grasslands; today's spread follows falling human impact and is the first step back to spruce and arolla | Anterne, above Passy | Holocene | Massif | S143 | Abstract |
| 6 | Dwarf shrub (rhododendron) colonisation started in 1867, at the end of the Little Ice Age; no link with land-use change; linked to air temperature and snow cover | Stelvio Pass, Italian Alps | 1867 on | Alps | S306 | Abstract |
| 7 | Forest area +21.6% 1880 to 2000, mainly on former pastures | Switzerland | 1880 to 2000 | Alps | S265 | Earlier thread |
| 8 | Tree establishment about 15 years after farming stopped | Sedrun | 1965 on | Alps | S301 | Earlier thread |
| 9 | Swiss shrubland about 70% green alder | Switzerland | Recent | Alps | S203 (citing S314) | Earlier thread |

What this means:
- **Green alder** (the bulk of mapped scrub, row 9) is a grazing story. It existed under heavy grazing (row 4: stands unchanged since 1928; row 5: natural on this ground), so the 1850 floor is well above zero. It spread mainly after alps were given up (rows 2 to 4).
- **Dwarf shrubs high up** can creep with warming even when grazing stays the same (row 6, and S305 in section 4). So a slow climate-driven rise in the 19th century is possible, but no number for Balme exists. Hold flat.
- No source gives 19th-century shrub clearing at Balme (cutting alder for firewood or pasture). **Missing.** Do not show it.

## 4. Evidence for after the last map

| # | Value | What it measures | Place | Period | Driver | Pathway | Scale | Source | Opened |
|---|---|---|---|---|---|---|---|---|---|
| 1 | Shrub cover +33.3% (2230 to 2400 m) and +28.1% (2400 to 2500 m) over the period, i.e. +6.6 and +5.6% per decade; +1.9% per decade over the whole 2230 to 3094 m area. Shrubland moved up to 2500 m; bog bilberry (Vaccinium uliginosum) above 2650 m | Shrub cover in each elevation band (change in % of band area: my reading of Table 1) | Stelvio Pass, 5.6 km² | 1953 to 2003 | Climate. Pasturing constant since 1950 per archives | None (past) | Alps | S305 | Full text pp. 360 to 363 |
| 2 | Mean woody encroachment 0.24% a year under RCP4.5, 0.15% a year under RCP8.5; wide spread across RCP8.5 model chains, mainly from rainfall. Grazing pressure the strongest lever, then rainfall, then temperature. More grazing strongly cuts encroachment | Woody cover (shrubs and trees) on a 61 ha pasture with 21% woody cover now | Swiss subalpine pasture near the tree line (site name and horizon not in the abstract) | Future | Climate and grazing | RCP4.5, RCP8.5 (LandClim) | Alps (CH) | S308 | Abstract |
| 3 | Treeline up from about 1800 to 2400 m under climate change with today's management, but tree cover barely changed in the first 100 years; most plant groups took about 50 years to reach new habitat. No shrub numbers | Vegetation structure | Ecrins National Park | Model years 0 to 500 | Climate, three grazing scenarios | SRES A1B, RCA3 driven by CCSM3 | Western Alps | S309 | Full text (PMC) |
| 4 | Upper part of the Swiss scrub: p95 +124 m (about 36 m per decade), median +97 m (about 29 m per decade) | Elevation of mapped scrub on a 100 m point grid | Balme core box | 1982 to 2016 | Not split | None (past) | Balme | S274, S275; ours | Data in repo |
| 5 | Woody plants' optimum elevation +32.7 ± 17.9 m per decade | Species optimum, not a line | Alps | Studies 1980 to 2020 | Land use and climate | None | Alps | S297 | Earlier thread |
| 6 | Treeline +10 m per decade | Trees over 0.5 m | Dischma | 1972 to 2012 | Mostly warming, local factors | None | Alps | S16 | Earlier thread |
| 7 | Leads, no numbers used: shrub growth decoupled from air temperature since the 1990s (French Alps, S311); greening above the treeline (S312); dwarf pine spreads slowly under warming (S310); a 1860 to 2023 land-cover study of the French northern Alps is in progress (S313) | | | | | | | S310 to S313 | Summary only |

Reading:
- The only per-pathway numbers (row 2) are **not** faster under RCP8.5. Same as for trees (forest-2026-12-04): no source supports a faster scrub under business as usual. Use one rate for both futures.
- Grazing controls scrub more than temperature does (row 2; section 3 rows 2 to 4). A future rate taken from the past is a "same pace as before" scenario, not a climate projection.
- Shrubline vs treeline: no Alpine study I opened measures both lines in the same place. At Balme the scrub's upper part rose about three times faster than the tree front rate we use (ours, rows 4 and 6), in line with row 5. The point-grid mapping can exaggerate this, so treat it as a rough sign, not a result.

## 5. Recommended rules for the engine

Notation: `A(y)` = scrub extent in a box (core or near) in year `y`. `r` = the box's mean 1982 to 2016 rate (core 2.08 ha a year, near 1.05 ha a year). Years with a map keep the map exactly (decision 2026-12-02).

### Swiss side

| Years | Rule | Status | Basis |
|---|---|---|---|
| 1850 to 1960 | Hold flat at the floor `A(1960)` | placeholder | Shape from S44, S85, S307 (grazing at its height, alder stands stable). Flat because no rate exists: ours |
| 1960 to 1982 | Grow linearly from `A(1960) = A(1982) − r × 22` to the 1982 map. Floor: core about 307.8 ha (87% of 1982), near about 25.7 ha (53% of 1982) | placeholder | Start year 1960 = middle of the 1950s to 1960s cow departures (S85, S44), our assumption; Swiss-side dates are **missing**. Rate = Balme measured mean (S274, S275) |
| 1982 to 2016 | Measured maps, linear between | measured, then placeholder between | Decisions 2026-12-02, 2026-12-03 |
| 2016 to 2100 | Grow at `r` from the 2016 map. Range for the label: low = 1982 to 1995 rate (core 0.87, near 0.39 ha a year), high = 2007 to 2016 rate (core 3.41, near 2.28). Same in both futures | scenario | S274, S275 (Balme). Same rate both pathways: S308 gives no faster rate for RCP8.5 |

Cross-check on the floor: applying the eastern Swiss doubling (S307) to the 2007 Balme extent gives a 1930s level of about 174 to 203 ha core and 28 to 33 ha near (ours). The near-box value agrees with the rule above (25.7 ha); the core value is lower. The truth is **missing**; both say pre-abandonment scrub was roughly half to nine tenths of 1982, not near zero.

Uncapped 2100 values (ours, before the caps below bite): core about 599 ha (range 497 to 711), near about 173 ha (range 117 to 276). Data scientist to check how much grass is left for scrub under the caps.

### French side

| Years | Rule | Status | Basis |
|---|---|---|---|
| 1850 to 2023 | Scale the French 2023 mask by the Swiss curve: `FR(y) = FR(2023) × A_ch(y) / A_ch(2023)`, where `A_ch(2023) = A_ch(2016) + 7 × r` for the same box. Do not use BD Forêt v2 2008 (775 ha core) against OCS GE (421 ha): different methods, no trend | placeholder, labelled "derived from the Swiss series" | Ours. French grazing history (S44, S85) is the better documented of the two and has the same timing |
| 2023 to 2100 | Same relative rate as the Swiss side: grow by `r / A_ch(2023)` of the 2023 French area each year | scenario | Ours on S274, S275. Note: the French side is a ski area; S200 found Haute-Savoie's forest line falling 1994 to 2007 under tourism pressure. Pistes may keep scrub down: no source at Balme |

### Caps and placement (both sides, all years)

| Rule | Value | Status | Source |
|---|---|---|---|
| Never on rock, scree, ice, water, buildings, lift pads, or inside mapped forest | | our assumption | Landforms limit woody plants (S51); exact pixels a guess |
| Dense green alder upper limit | 2300 m | general | S263 (1600 to 2300 m, scattered to 2500 m) |
| Any scrub upper limit | 2500 m | general | S263; Stelvio shrubland reached 2500 m by 2003 (S305) |
| Upper front speed | No faster than about 33 m per decade | general | S297; Balme 29 to 36 m per decade (ours) |
| Growth order forward | Next to existing scrub first, then gullies, stream banks, avalanche tracks and moist north slopes, then other grass | general, exact spots a guess | S263 (alder habitat); S307 (also SE to SW slopes); infill-first is a guess borrowed from forest (S50) |
| Loss order backward (before 1982) | Remove first the highest, most isolated patches on open grass; keep alder in gullies, avalanche tracks and stream banks | guess | S263, S307 |
| Trees vs scrub | New scenario trees avoid dense scrub | general | S16 (front advanced where dwarf shrubs were absent); S307 (dense alder blocks high forest) |
| Rhododendron, juniper, bilberry | Low heath on rocky and snow-sheltered ground near and above the alder, the part that can creep with warming | general | S305, S306 |

### Grazing note for any hopeful scenario
More grazing strongly slows woody encroachment (S308; Boulangeat's intensification scenario, S309). A "pasture kept open" future is a `scenario`, shown as "a possible future", never as a projection.

## 6. Verdicts

| Item | Verdict | Reason | Scale |
|---|---|---|---|
| Planned constant backward rate to 1850 | Drop | Runs scrub to zero; ignores the acceleration and the grazing history | Balme |
| Grazing-shaped back-cast (section 5) | Keep with caveat | Shape sourced; start year 1960 and flat floor are ours | Balme and Massif sources, Alps pattern |
| Swiss measured rate as the future rate | Keep with caveat | Local and same-method, but mixes grazing and warming | Balme |
| Faster scrub under RCP8.5 | Drop | No source; S308 finds slower | Alps |
| Stelvio rates (S305) as Balme rates | Keep as a check only | Higher, drier site; units are % of band area | Alps |
| Class 45 Brush forest counted as scrub | Keep with caveat | Mostly alder or dwarf pine thicket (S203); confirms the manifest choice. Swiss NFI counts it as forest (S204, unverified) | Alps |

## 7. Open questions
1. Swiss-side grazing dates for the Balme and Herbagères alps (cows, sheep, years). Historian. Would replace the borrowed 1960 start.
2. S308 full text: site name (Alps or Jura?), horizon, and the abandonment run.
3. Huber and Frehner 2012 BAFU report: the baseline map year behind "75 years" (the PDF was too large to fetch).
4. S313 results (French northern Alps 1860 to 2023, with a heath or shrub class?) when published.
5. Does Arealstatistik class 21 (grass and herbs) hold dwarf-shrub heath? If so, the mapped "scrub" misses most rhododendron and bilberry, and the rate covers alder-type scrub only.
6. Whether pistes at Balme are cleared of scrub. No source.

## Sources to log (next free ID after S304)

| ID | Title | Link | Type | License | Date accessed | Added by | Notes |
|---|---|---|---|---|---|---|---|
| S305 | Cannone, Sgorbati, Guglielmin 2007, Unexpected impacts of climate change on alpine vegetation (Frontiers in Ecology and the Environment 5(7): 360 to 364) | https://irinsubria.uninsubria.it/bitstream/11383/1674311/1/Canone_ESA_Sept07.pdf | Journal | © The Ecological Society of America | 2026-12-07 | forest-ecologist (persona) | Read pp. 360 to 363. Stelvio Pass, 2230 to 3094 m, 5.6 km², maps 1953 vs 2003. Pasturing constant since 1950. Shrubs +33.3% (2230 to 2400 m), +28.1% (2400 to 2500 m); +6.6 and +5.6% per decade; +1.9% per decade whole area; shrubland up to 2500 m |
| S306 | Malfasi, Cannone 2020, Climate warming persistence triggered tree ingression after shrub encroachment in a high alpine tundra (Ecosystems, doi:10.1007/s10021-020-00495-7), Insubria repository record | https://irinsubria.uninsubria.it/handle/11383/2088486 | Journal record (abstract) | Copyrighted | 2026-12-07 | forest-ecologist (persona) | Stelvio. Rhododendron colonisation from 1867 (end of Little Ice Age); P. mugo from 1960, larch from 1972; no link of shrubs with land-use change |
| S307 | Huber, Frehner 2013, Die Grünerle breitet sich aus (Wald und Holz 94(8): 47 to 50), waldwissen.net version 2016; French version "L'aulne vert gagne du terrain" | https://www.waldwissen.net/de/technik-und-planung/landschaftsentwicklung/die-gruenerle-breitet-sich-aus | Trade journal (web version) of a BAFU project | Check | 2026-12-07 | forest-ecologist (persona) | French: https://www.waldwissen.net/fr/planification/evolution-du-paysage/laulne-vert-gagne-du-terrain. Alder about doubled in 75 years: Surselva +126%, Glarus +94%; many stands unchanged since 1928; cause less grazing; also SE to SW slopes. Report: Huber, Frehner 2012 for BAFU (not read) |
| S308 | Snell, Peringer, Frank, Bugmann 2022, Management-based mitigation of the impacts of climate-driven woody encroachment in high elevation pasture woodlands (Journal of Applied Ecology 59(7): 1925 to 1936, doi:10.1111/1365-2664.14199), Europe PMC record | https://www.ebi.ac.uk/europepmc/webservices/rest/search?query=DOI:10.1111/1365-2664.14199&resultType=core&format=json | Journal record (abstract) | CC BY-NC-ND | 2026-12-07 | forest-ecologist (persona) | 61 ha Swiss subalpine pasture, 21% woody now, LandClim. Mean encroachment 0.24% a year RCP4.5, 0.15% a year RCP8.5; grazing most influential. Site name and horizon not in abstract |
| S309 | Boulangeat, Georges, Dentant, Bonet, Van Es, Abdulhak, Zimmermann, Thuiller 2014, Anticipating the spatio-temporal response of plant diversity and vegetation structure to climate and land use change in a protected area (Ecography 37(12): 1230 to 1239, doi:10.1111/ecog.00694) | https://pmc.ncbi.nlm.nih.gov/articles/PMC4338509 | Journal | Check | 2026-12-07 | forest-ecologist (persona) | Ecrins NP, FATE-HD, SRES A1B, RCA3/CCSM3. Treeline about 1800 to 2400 m, but tree cover barely changes in first 100 years; groups need about 50 years to reach new habitat. Baseline, abandonment, intensification scenarios. No shrub numbers |
| S310 | Dullinger, Dirnböck, Grabherr 2004, Modelling climate change-driven treeline shifts: relative effects of temperature increase, dispersal and invasibility (Journal of Ecology 92: 241 to 252) | https://typeset.io/pdf/modelling-climate-change-driven-treeline-shifts-relative-lwc8vf3jch.pdf | Journal | Copyrighted | 2026-12-07 | forest-ecologist (persona) | Lead, search summary only. Dwarf pine (Pinus mugo), NE Calcareous Alps; slow spread under warming. No number used |
| S311 | Francon et al. 2021, Shrub growth in the Alps diverges from air temperature since the 1990s (Environmental Research Letters) | https://doaj.org/article/053f3477102442aab326d37ff7bdf06a | Journal record | Check | 2026-12-07 | forest-ecologist (persona) | Lead, page returned 403; search summary only. French Alps, eight sites. No number used |
| S312 | Rumpf et al. 2022, From white to green: Snow cover loss and increased vegetation productivity in the European Alps (Science 376: 1119 to 1122) | https://research-portal.uu.nl/en/publications/from-white-to-green-snow-cover-loss-and-increased-vegetation-prod/ | Journal record | Copyrighted | 2026-12-07 | forest-ecologist (persona) | Lead, search summary only. Greening above the treeline 1984 to 2021 (productivity, not shrub area). No number used |
| S313 | Mutillod, Delpouve, Rathgeber, Dupouey et al. 2026, Land use land cover changes and their drivers since 1860 within the French northern Alps (EGU26-16873) | https://meetingorganizer.copernicus.org/EGU26/EGU26-16873.html | Conference abstract | CC BY 4.0 (EGU abstracts; to confirm) | 2026-12-07 | forest-ecologist (persona) | Abstract read. 726,953 ha, 1 point per ha, four periods 1860 to 2023, maps and aerials. No results yet |
| S314 | Anthelme, Villaret, Brun 2007, Shrub encroachment in the Alps gives rise to the convergence of sub-alpine communities on a regional scale (Journal of Vegetation Science 18: 355 to 362, doi:10.1111/j.1654-1103.2007.tb02547.x) | https://doi.org/10.1111/j.1654-1103.2007.tb02547.x | Journal | Copyrighted | 2026-12-07 | forest-ecologist (persona) | Not opened. Cited by S203 for about 70% of Swiss shrubland being green alder |

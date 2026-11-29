# Check: avian review 2026-11-25

Target: `research/reviews/avian-2026-11-25.md`
Checked: 2026-11-29 by the checker (a research persona). No files other than this report were changed.

**Result: Pass, with 5 ERRORs to fix before the facts go into `data/data.json`.**

The review is careful and mostly right. Every source ID it uses is in the sources log. Every S75 and S46 number I spot-checked matches the PDFs, and the page numbers are right. The S75 offset (PDF page = printed page + 2) is correct. The molt mismatch is clearly marked unconfirmed. No em dashes. The errors are small: one wrong denominator, years that are not in the source, two status labels that overstate what the source is, and two projections that do not say whether a pathway is named.

---

## Findings

Line numbers are in `research/reviews/avian-2026-11-25.md`. Pages are printed pages (S75 PDF page = printed + 2; S46 printed = PDF).

| # | Class | Review line | Item | Source and page | Problem |
|---|---|---|---|---|---|
| 1 | ERROR | 188 (AV18) | "Young per hen in mid-August (43 of 67 hens)" | S75 p.23 | Wrong denominator wording. The source says 67 hens were alive in mid-August, 15 of them had a brood, and the broods held 43 young in total. 0.6 = 43 young / 67 hens. "43 of 67 hens" reads as 43 hens. Write "43 young across 67 hens (15 with a brood)". |
| 2 | ERROR | 200 (AV30) | Flush distance about 30 m, years "2003 to 2013" | S75 p.42 | The years are not in the source. The text gives no period for this observation (it mentions winter 2012 to 13 for snow, and study birds from 2003). It is also a general statement ("la majorité ... ne bougent généralement pas" until about 30 m), not a measured flush-distance study. Set years to "not stated" and add "general field observation, no n". |
| 3 | ERROR | 174 (AV4) | Fully white plumage early November to late March, status `measured`, place Haute-Savoie | S75 p.6 | This sentence sits in the general species section ("Quelques généralités sur l'espèce"). It is a species description, with no data, n or site. Labeling it `measured` in Haute-Savoie overstates it. Mark it as a species description from S75, with no place-specific measurement. The `data/README.md` status list may not have a fitting value; flag for the data scientist rather than forcing `measured`. |
| 4 | ERROR | 118 (row 68) | Swiss Alps habitat "up to two-thirds" by 2070 (S58) | S46 p.1 (secondary) | A projection with no pathway named and no statement that none is named. Per the check rule, add the pathway or "pathway not checked / not named". |
| 5 | ERROR | 119 (row 69) | Vanoise range up 230 m (+1.5 °C) and 460 m (+3 °C) (S70) | not checked (S70 not opened) | Same issue: projection by warming level only. Say "warming levels, no pathway named" as was done for S1 (line 212). |
| 6 | NOTE | 171 to 172 (AV1, AV2) | Body mass cocks 420 to 540 g, hens 350 to 480 g, place Haute-Savoie | S75 p.6 | Numbers correct. Same section as AV4: general species text with no n or footnote. Probably from the study's own captures, but the source does not say. Consider "species description, S75" rather than a Haute-Savoie measurement. |
| 7 | NOTE | 197 (AV27) | Longest juvenile dispersal 12.1 km, years "2008 to 2009" | S75 p.30 | 12.1 km, Col du Bonhomme to Pierra Menta, is correct. The years are not in the p.30 text. They may be on the Figure 5 map, which I could not read as text. **Unverified** for the years. |
| 8 | NOTE | 207 (AV37) | Snow cover start 10 Oct to 25 Nov, median 2 Nov, years "about 1996 to 2012" | S46 p.3 | Dates correct. The source says "during the study period" for the weather station and does not give the station's years. 1996 to 2012 are the census years. Mark the years as inferred. Also say the station is Lake Vannino dam, 2,200 m, about 6 km from the census area (S46 p.3); "near Veglia-Devero" is fine but the 6 km is checkable. |
| 9 | NOTE | 64 (row 26) | Les Autanes: "30 to 40 birds flushed a day until the 1990s" | S75 p.54 | Review says "The text matches". The hunter says "je levais entre 30 et 40 oiseaux aux Autanes" with no "a day". Drop "a day" or say "per outing (not stated)". Drops in 1995 to 2000 and about 2007 to 2009 are correct. |
| 10 | NOTE | 65 (row 27) | Hunting bag 258 to 45, 11 to 2 | S75 p.52 | Numbers correct. Add the periods so they are not read as a trend: average 1998 to 2006 vs 2007 to 2011, seven Alpine departments. The authors credit rule changes from 2007. |
| 11 | NOTE | 103 (row 59) | Flaine cable collisions "15 (22 all grouse)" | S75 p.43 | 15 ptarmigan and Flaine first in the French Alps for ptarmigan: correct. The 22 is "toutes espèces de galliformes", not grouse only. Say "all galliforms". |
| 12 | NOTE | 98 (row 52) | Ski-lift model run | S46 p.4, p.7 to 8 | Numbers and pages correct (1.83 birds per km² from Watson and Moss 2004, Cairngorms; M2 gives 1% extinction). This is a projection but the row does not name the pathway. Add "A1B, PROTHEUS" as rows 70 to 71 do. |
| 13 | NOTE | 285 | "Hens return to nest near the same spot each year (about 330 m apart)" | S75 p.22 | The 328 m mean covers successive nests in the same year or two different years (38 nests, 15 hens). "Each year" is slightly stronger than the source. |
| 14 | NOTE | 294 | "Flocks of 40 to 50 are now rare in Haute-Savoie" | S75 p.29 | Row 3 (line 37) rightly calls this the authors' impression. The builder note states it as fact. Add "the authors' impression" here too. |
| 15 | NOTE | 194 (AV24) | 13% at 6 to 9 km and 14% at 8 to 33 km | S75 p.28 | Correct as printed. The two ranges overlap (8 to 9 km) in the source itself. Worth a word so the data scientist does not read it as a typo. |
| 16 | NOTE | 117 (row 67) | S1 author | S1 (opened 2026-11-29) | Confirmed: Hillary Gerardi, 9 Jan 2018, 60% by 2050, over 90% by 2090, "3 and 5° Celsius by 2100", no RCP or SSP, LECA (Wilfried Thuiller) as partner. The post credits the analysis to Brad Carlson; worth adding so the study can be traced. The lede says "the Alps" while the numbers are for the Mont Blanc massif; the review already labels them massif-wide. |

---

## What passed

### 1. Source IDs
Every ID in the review (S1, S4, S15, S18, S46, S52 to S63, S65, S67, S69 to S75) has a row in `research/sources-log.md`. No unlogged source.

### 2. S75 spot-check (Novoa et al. 2014), all correct

| Review item | Printed page | Confirmed |
|---|---|---|
| AV1, AV2 mass; plumage, black lore, adult wings always white, late-snow qualifier | p.6 | yes |
| Diet incl. airelle rouge, small molluscs for chicks | p.7 | yes |
| Table 1: 40 regular + 7 occasional communes; 20 lost 1950 to 1990, 2 in 2000s | p.8 | yes |
| AV34 44 to 40, AV35 205 to 161; Thollon-les-Mémises, Thorens-Glières; 18 units, 590 km²; OGM strata 1,700 to 3,000 and 1,800 to 3,000 m | p.9 | yes |
| Brévent and Crochues-Bérard; Contamines 1,800 to 3,300 m; sheep flocks of 200 and 2,500 near Col du Bonhomme | p.14, p.15 | yes |
| AV5, AV6 nests 2,050 to 2,450 m (72 nests), 1,600 to 1,750 m in 1970s, climate and grazing | p.22 | yes |
| AV23 328 m (0 to 1,323; 38 nests, 15 hens) | p.22 | yes |
| AV13 6.4 (2 to 9), n = 39; AV14 21 to 24 days; AV15 20 June to 20 August, median 13 July (150) | p.23 | yes |
| AV16 41% (36/87) to 55% (36/66), 2001 to 2012; AV17 24% / 11% | p.23 | yes |
| AV19 173 young, 620 adults, 0.28, 0.56; 0.04 (2002) to 0.73 (1998) | p.23 to 24 | yes |
| AV22 125 tracked, 74 died, cause for 47, 40 predation; 16 carnivore (6 fox, 1 stoat, 1 Martes) | p.25 | yes |
| AV20 hens 0.60 (0.51 to 0.69), n = 76, 2001 to 2011; AV21 cocks 0.73 (0.52 to 0.86), n = 20, 2006 to 2011; juveniles about 0.50, n = 17 | p.26 | yes |
| AV24 63 hens: 73% 2 to 4 km, 13% 6 to 9 km, 14% 8 to 33 km; valleys at about 500 m elevation | p.27 to 28 | yes |
| AV25 hen 101, Lac du Brévent to NNW of Grand Combin, about 33 km | p.28 | yes |
| AV26 12 of 13 cocks; AV28, AV29 flocks (over 40 Contamines 2007, about 50 Combe de Sales Oct 1988) | p.29 | yes |
| Under 10% of hens over 10 km | p.30 | yes |
| AV8 to AV12 Flaine winter 2006 to 07: 1,900 to 2,430 m, mean 2,200; 30° (15 to 60); 60% NW (23/38); 2.6 (1 to 10); snow under 30 cm (0 to 80) | p.34 to 36 | yes |
| 215 ski areas, 49 in Haute-Savoie | p.40 | yes |
| AV31 4,244 blasts, 6 winters 2005 to 2012; "Paulinette" round trips near 4 km, back in 2 to 3 days; confirmed on 2 more hens | p.41 | yes |
| AV32 1 of 12 attempts, 2003 to 2008 | p.42 | yes |
| AV33 15 ptarmigan, OGM 2006; one tagged bird killed by cable | p.43 | yes |
| *Capillaria* 70% vs 26%, Haut-Giffre | p.46 to 47 | yes |
| Grazing: cows 1,400 to 1,900 m, sheep combes 1,800 to 2,500 m, transhumant flocks up since 2000s | p.48 | yes |
| Sheep harm before 15 August (Aravis) | p.49 to 51 | yes |
| Hunter: birds easy to shoot with no snow late October and early November | p.54 | yes |
| Chicks cannot thermoregulate for about 10 days | p.56 | yes |
| AV7 about 2,200 m (Alps) vs about 2,470 m (Pyrenees); nests no rise 1999 to 2011; chance sightings over 100 m | p.57 to 58 | yes |

### 3. S46 spot-check (Imperio et al. 2013), all correct

| Review item | Page | Confirmed |
|---|---|---|
| "between one-quarter and two-thirds by 2070" citing Revermann | p.1 | yes |
| Mismatch "possibly" in the abstract | p.1 | yes |
| AV3 385 to 520 g citing Brenot et al. 2005 [29] | p.2 | yes |
| Italy 5,000 to 8,000 pairs, about 30% in the last decade [10, 11] = Brichetti and Fracasso 2004, Peronace et al. 2012 | p.2 | yes |
| Breeding habitat 2,100 to 2,700 m; breeding second half of May and June; hatch first half of July; molt dates [10] | p.2 | yes |
| AV36 census area 2.66 km², 1996 to 2012; cocks heard to 1 km; monogamous | p.3 | yes |
| AV37 snow cover start 10 Oct to 25 Nov, median 2 Nov | p.3 | yes (years see #8) |
| 1.83 birds per km², Watson and Moss 2004 | p.4 | yes |
| AV36 7.52 (1997) to 2.63 (2012), minus 0.26 per year | p.5 | yes |
| AV40 0.26 days per year (p = 0.005), melt minus 0.06 (p = 0.56), 1990 to 2050, A1B, PROTHEUS, 30 km grid | p.4, p.6 | yes |
| AV41 M1: 50% by 2033, 95% by 2040 | p.6 | yes |
| AV42 M2 2.50, M6 1.01 cocks per km², 2041 to 2050 | p.6 | yes |
| Ski-lift run "almost all" projections; M2 1% extinction | p.7 to 8 | yes |
| Photoperiod (Höst 1942, willow ptarmigan); temperature (Hewson 1973, captive Scottish rock ptarmigan); 46-day spread | p.8 | yes |
| Spring molt: upper parts greyish, wings and under parts white [10] | p.8 | yes |
| Authors say no density dependence is unlikely; expect stabilization at very low densities | p.9 | yes |
| Row 93: no 40% satellite males in S46 | p.3 | yes, drop is right |

### 4. Guesses
Guesses are marked as guesses (lines 237, 256, 257, 283). The S4 "Western region" call is kept as a guess (line 88). Unchecked rows say "not re-checked". I found no invented numbers apart from the years in #2 and the inferred years in #7 and #8.

### 5. Measured vs projected
Section 2a holds only measured values; 2b only projected. AV38 to AV39 say no pathway is named. AV40 to AV42 name A1B and PROTHEUS. Row 72 names the three SSPs and says the average fits neither path. Exceptions are #3, #4, #5 and #12 above.

### 6. Place labels
Every value in section 2 carries a place. None says or implies Col de Balme. Line 19, line 166 and line 228 state that nothing was measured at Balme. Row A (line 152) says habitat fit, not presence. The vertical-layers check (lines 302 to 305) keeps the Haute-Savoie and Flaine labels.

### 7. Molt mismatch
Presented as unconfirmed (lines 23, 112, 247, 309 to 319). It separates S75's plain statement, S46's measured association and S46's "possibly", and notes the day-length sources are not Alpine birds. Matches the PDFs.

### 8. Em dashes
`grep` for the em dash character (U+2014) in the review: 0 hits. En dash (U+2013): 0 hits.

## How I tested
- Read the review in full and listed every source ID with `grep`, then matched each against `research/sources-log.md`.
- `pdftoppm` is not installed, so the Read tool could not render PDF pages. I extracted text from both PDFs page by page with macOS PDFKit (a small Swift script in the scratchpad), tagged each line with its PDF page, and checked each number against that text. Printed page numbers on each page confirmed the S75 offset of +2.
- Figures and maps that exist only as images could not be read. Items that rely on them are marked unverified (#7).
- Reopened S1 (CREA blog, `?p=1040`) on 2026-11-29 to confirm AV38 and AV39.
- Did not reopen S4, S18, S53, S54 or S57 to S74. The review already marks those rows "not re-checked", and they stay unverified.
- No build run (no `web/` changes).

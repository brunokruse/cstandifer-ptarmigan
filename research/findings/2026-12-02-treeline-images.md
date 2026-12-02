# Treeline images: dated maps, aerials and photos of the forest edge at Col de Balme, 1850 to today

Researcher (persona), 2026-12-02. For method A ("compare dated sources"). No tracing was done. No images were saved into the repo; map tiles fetched to check coverage stayed in the session's tool cache.

## Question
Find dated old maps, historical aerials and photos that show the forest edge and scrub around Col de Balme (about 46.028 N, 6.958 E; LV95 about 2562781 / 1097499, my conversion) from 1850 to today. Summer images only. Record exact layer names, dates, URLs and licences. Mark anything unconfirmed.

How I checked: swisstopo layers were queried with api3.geo.admin.ch `identify` at the col (point above, plus 2563500 / 1097300 on the Swiss side). IGN layers were checked with single WMTS tiles at zoom 13. Commons file data came from the Commons API (it worked this time; it was blocked in the 2026-11-29 photo pass).

## 1. Old maps

| Source | Date | What it shows at Balme | Forest and scrub symbol, visibility | Licence | Link |
|---|---|---|---|---|---|
| IGN Carte de l'état-major, 1:40 000 minutes, WMTS layer `GEOGRAPHICALGRIDSYSTEMS.ETATMAJOR40` (S234) | IGN gives the series as 1820 to 1866 (S236). Haute-Savoie became French in 1860, so this area is at the late end. The 1:40 000 sheet "Massif du Mont Blanc" was surveyed by Capitaine Mieulet in 1863 and published 1865 (S237, lead only). The survey year of the exact minute at Balme is **not confirmed** | Tile at z13 row 2913 col 4254 shows "Col de Balme", "Signal de Balme", the Charamillon chalets and the French slope. Tile row 2914 shows Le Tour village and the Glacier du Tour. **The Swiss side is blank** | Hand-coloured minute. Green wash is visible on the Vallorcine side; the colour key for woods, pasture and scrub was **not found** in a primary source | to confirm (IGN Geoplateforme; most IGN data is Licence Ouverte 2.0) | https://data.geopf.fr/wmts (layer above) |
| IGN BD CARTO État-major, Haute-Savoie, file `BDCARTO-EM_1-0_TOUS-THEMES_SHP_LAMB93_D074_2020-12-31` (S236) | Vector digitised by IGN from the état-major minutes (series 1820 to 1866; some sheets updated to 1889 per data.gouv summary) | All land-cover themes, including forest, for the French side. This is IGN's own digitised outline, not ours | Forest is a polygon theme. Whether scrub (landes, broussailles) is a separate class: **not confirmed** (documentation pages need JavaScript) | Licence Ouverte 2.0 (data.gouv page) | https://www.data.gouv.fr/datasets/bd-carto-r-etat-major ; download list: https://data.geopf.fr/telechargement/resource/BDCARTO-EM |
| swisstopo Dufour Map first edition, layer `ch.swisstopo.hiks-dufour`; sheet index `ch.swisstopo.hiks-dufour.metadata` (S233) | Series published 1845 to 1865 (swisstopo). Sheet at the col: id "022", name "Martigny, Aoste" (sheet XXII). First-edition year of this sheet: **not confirmed** (catalogue records give 1861, 1875, 1908, none primary) | Whole area, both sides, at 1:100 000 | Forest symbol not stated by swisstopo. At 1:100 000 the forest edge will be coarse | swisstopo OGD terms (S254), to confirm for this layer | https://www.swisstopo.admin.ch/en/dufour-map |
| swisstopo Siegfried Map, layer `ch.swisstopo.hiks-siegfried`; sheet index `ch.swisstopo.hiks-siegfried.metadata` (S230) | Sheet **525 bis "Col de Balme"**. Edition keys (`releasekey`) at the col: **1878, 1901, 1920, 1933**. The `year` field runs 1878 to 1949, each year pointing to the edition in force. The popup for the 1878 feature gives "Stato d'attualità 1878". Whether releasekey is the survey year or the print year: **not confirmed** | Sheet named for the col. The Alpine sheets are 1:50 000 lithographs in black, brown and blue (S231). Whether the French side is drawn on this sheet: **not checked** | The 1922 legend had separate symbols for "open forest" and "closed forest" (S232). The symbol for scrub, if any: **not found** | swisstopo OGD terms (S254), to confirm for this layer | https://map.geo.admin.ch (layer above); https://www.swisstopo.admin.ch/en/siegfried-map |
| swisstopo Journey through time maps, layer `ch.swisstopo.zeitreihen` (S230) | Includes the Siegfried editions above and later national map editions. National map 1:25 000 sheet 1344 "Col de Balme" exists (Commons copy dated 2023). Edition years at the col: **not queried** | Both sides | Modern national map: forest with defined and undefined outline, open forest, scattered trees | swisstopo OGD terms | https://map.geo.admin.ch |
| IGN historical 1:50 000 map, WMTS layer `GEOGRAPHICALGRIDSYSTEMS.MAPS.SCAN50.1950` (S235) | Layer name says 1950. The edition date of the sheet at Balme is **not confirmed**. A catalogue record names a Type 1922 sheet "XXXVI-30 Chamonix" (lead) | Tile z13 row 2913 col 4254 shows Col de Balme 2191, Tête de Balme, Les Herbagères, Charamillon, an "Abri" and dotted lines. Both sides are drawn | Green forest fill with tree marks is visible near Vallorcine | to confirm | https://data.geopf.fr/wmts (layer above) |

## 2. Historical aerials

### swisstopo LUBIS single images (S238, S239), api3 identify, 1.5 km radius of the col

| Layer | Image ID (`lubis-luftbilder_...`) | Flight date | Centre LV95 E / N | Flying height (m) | Orthophoto file |
|---|---|---|---|---|---|
| ch.swisstopo.lubis-luftbilder_schwarzweiss | schwarzweiss_000-437-057 | 29.08.1952 | 2562292.2 / 1096270.5 | 5060.0 | no |
| ch.swisstopo.lubis-luftbilder_schwarzweiss | schwarzweiss_000-220-948 | 25.08.1970 | 2562578.9 / 1098105.3 | 4864.91 | yes |
| ch.swisstopo.lubis-luftbilder_schwarzweiss | schwarzweiss_000-220-949 | 25.08.1970 | 2562291.0 / 1096814.5 | 4863.01 | yes |
| ch.swisstopo.lubis-luftbilder_schwarzweiss | schwarzweiss_000-233-571 to -574 | 12.07.1977 | 572 is at 2562536.9 / 1097101.7 | about 4080 | yes |
| ch.swisstopo.lubis-luftbilder_schwarzweiss | schwarzweiss_000-231-418 | 25.08.1977 | 2562772.7 / 1096156.0 | 5966.19 | yes |
| ch.swisstopo.lubis-luftbilder_schwarzweiss | schwarzweiss_000-245-781 | 18.08.1982 | 2563049.6 / 1096333.4 | 6211.99 | yes |
| ch.swisstopo.lubis-luftbilder_schwarzweiss | schwarzweiss_000-477-378 | 18.08.1982 | 2562417.0 / 1096967.0 | 6000.0 | no |
| ch.swisstopo.lubis-luftbilder_farbe | farbe_000-280-460, -461 | 02.09.1999 | 2563231.3 / 1096981.9 and 2561993.6 / 1096982.7 | about 5052 | yes |
| ch.swisstopo.lubis-luftbilder_schwarzweiss | schwarzweiss_000-272-981, -982 | 25.08.2001 | 982 is at 2562546.5 / 1097024.3 | about 5453 | yes |
| ch.swisstopo.lubis-luftbilder_farbe | farbe_000-293-553 | 09.08.2005 | 2563420.1 / 1096944.2 | 5980.41 | yes |

Widening the radius to about 4 km added: 02.08.1946 (`schwarzweiss_000-001-547`, centre 2562688.8 / 1093720.1, about 3.8 km south of the col, height 8154.36 m; **coverage of the col not confirmed**); 29.08.1952 strips 000-437-054 to -060 and 000-437-281 to -297 (no orthophoto); 16.05.1956 (spring, snow likely, not summer); 31.07.1957 (000-193-340 to -343, orthophoto yes, centres about 1.8 km north); 24.08.1960 (000-203-889 to -892, centres 2.5 to 3.5 km south-east). No infrared or oblique swisstopo images near the col. Each orthophoto file follows `https://data.geo.admin.ch/ch.swisstopo.lubis-luftbilder_schwarzweiss/<id>/<id>_op_2056.tif`. Licence per the STAC collection: swisstopo OGD conditions (S254).

### SWISSIMAGE Journey through time, layer `ch.swisstopo.swissimage-product`, tile index `ch.swisstopo.swissimage-product.metadata` (S245)
At 2563500 / 1097300 (Swiss side by the col), flight years: **1960, 1970, 1977, 1982, 1988, 1995, 1999, 2001, 2005, 2007, 2010, 2013, 2016, 2017, 2020, 2023**. At the col point itself (tile 1344-21) the series starts **1970** and has no 2017 or later tile. 50 cm black and white to 1995, colour from 1999. Viewing is free; per the 2026-11-29 photo pass, the HIST data is not a free download (R71 in `reference/photos.md`). A separate layer `ch.swisstopo.swissimage-product_1946` (SWISSIMAGE HIST 1946) exists; **coverage at Balme not checked**.

### Older aerials held by ETH-Bibliothek and listed in LUBIS, layer `ch.swisstopo.lubis-luftbilder-dritte-firmen` (S244)
| ETH ID | Date as given | Image number | Place | Height (m) | DOI |
|---|---|---|---|---|---|
| ETH00000502229 | 1919 (stored as 19191231, so year only) | LBS_MH01-001095 | Trient | 4139 | http://doi.org/10.3932/ethz-a-000340847 |
| ETH00000499006 | 1926 (stored as 19261231) | not read | not read | 3104 | not read |
| ETH00000542619 and ETH00000558165 | 13.08.1966 | 558165 = LBS_P1-662948 | 558165: centre 2563697 / 1097259 | 2718; 3365 | http://doi.org/10.3932/ethz-a-000484579 |
| ETH00000484674 | 08.10.1965 | not read | not read | 2041 | not read |
| ETH00000487841 | 03.10.1969 | LBS_P1-696785 | Trient | 3346 | http://doi.org/10.3932/ethz-a-000307889 |
Titles and licences for these were not read (e-pics needs JavaScript). Other ETH-BIB Mittelholzer files on Commons carry CC BY-SA 4.0 or public domain.

### IGN (France)
| Source | Date | Notes |
|---|---|---|
| BD ORTHO Historique 1950-1965 (S148, S150) | 27 Jul 1952 at the pass | Already logged. Greyscale ortho |
| BD ORTHO Historique 1965-1980 (S148, S150) | 15 Sep 1970 at the pass | Already logged |
| IGN aerial mission 3630-0141 (S246) | 23 Jun 1939 to 3 Jul 1939, scale 1:20 000 (field `res` = 20000) | From the open mission-footprint file `missions_1939.geojson`. A machine reading of the polygon says it contains the col; **not confirmed by eye and not checked at the photo level**. The "3630" matches the 1:50 000 sheet XXXVI-30 Chamonix. Earlier years (1919 to 1938) and 1940 to 1949 were not fully scanned: the files are too large to read here. Confirm on remonterletemps.ign.fr |

## 3. Dated ground photos

| Source | Date | Viewpoint, facing | Forest in frame | Licence | Link |
|---|---|---|---|---|---|
| swisstopo terrestrial survey photos, operat Trient, station **Col de Balme (1688)**, Commons files "Trient - Col de Balme - Swisstopo 175485" to "175494" (S240, S242) | **17 July 1928** | Station at about 46.031 N, 6.967 E, 2,319 m (smapshot pose for 175491). Facing: 175485 and 175486 at 189°; 175487, 175488, 175490 at 202.5°; 175489 SSW; 175491 and 175492 at 234° (toward Chamonix-Mont-Blanc); 175493 and 175494 at 265.5° (toward Vallorcine) | inferred: the French slope below the col, Charamillon and Le Tour, and the Vallorcine side. Contents not seen by me | "Attribution-Swisstopo" on Commons; swisstopo OGD, credit "Quelle: Bundesamt für Landestopografie swisstopo" | https://commons.wikimedia.org/wiki/File:Trient_-_Col_de_Balme_-_Swisstopo_175489.tif |
| Same operat, station **Les grandes Outannes Nord (1686)**, LUBIS 000-175-507, -511, -518, -521 (S240, S241) | **16 July 1928** | About 46.021 N, 6.980 E, 2,581 to 2,591 m; azimuth 339.5° (NNW), tilt about -16° | inferred: looks down over the col, Les Herbagères and the Swiss slope | swisstopo OGD | https://smapshot.heig-vd.ch (ids 58753, 70928, 37885, 42367) |
| Same operat, station **L'Arolette (1685)**, LUBIS 000-175-432, -452, -462, -477 (S240, S241) | **14 July 1928** | About 46.033 to 46.034 N, 6.971 to 6.973 E, 2,294 to 2,298 m; azimuth 184.7° (south), tilt about -10.8° | inferred: the Swiss slope toward the col and Trient side | swisstopo OGD | smapshot ids 56083, 85211, 82828, 50774 |
| More Trient operat photos 1928 (Jul to Sep) and 16 to 17 Aug 1929 within about 4 km (S240) | 1928, 1929 | Stations not all read | not read | swisstopo OGD | layer `ch.swisstopo.lubis-terrestrische_aufnahmen` |
| Walter Mittelholzer, "Col de Balme, Ornygletscher, Mont Blanc v. N. aus 3300 m", LBS_MH01-005202 (S243) | **1926** (Commons; photos.md M55 had it as undated) | Oblique aerial from the north, 3,300 m | inferred: the Trient side and the col | Public domain (Commons) | https://commons.wikimedia.org/wiki/File:ETH-BIB-Col_de_Balme,_Ornygletscher,_Mont_Blanc_v._N._aus_3300_m-Inlandfl%C3%BCge-LBS_MH01-005202.tif |
| "Vue sur le col de Balme et la Croix de Fer depuis la vallée de Trient", Pucesurvitaminee (S252) | 5 Aug 2013 | From the Trient valley toward the col | inferred: the Swiss slope | CC BY-SA 3.0 | https://commons.wikimedia.org/wiki/File:Vue_sur_le_col_de_Balme_et_la_Croix_de_Fer_depuis_la_vall%C3%A9e_de_Trient.JPG |
| "Col de Balme ubac", Rémih (S251) | 1 Jul 2023 | North side of the col, Trient | inferred: the Swiss slope | CC BY-SA 4.0 | https://commons.wikimedia.org/wiki/File:Col_de_Balme_ubac.jpg |
| "Col de Balme & Le Tour @ Chamonix", Guilhem Vellut (S253) | 8 Sep 2021 | Col with Le Tour | inferred: the French slope | CC BY 2.0 | https://commons.wikimedia.org/wiki/File:Col_de_Balme_%26_Le_Tour_@_Chamonix_(51484422105).jpg |

Already in `reference/photos.md` and worth reusing for the forest edge (link only unless stated): M47 "Cours d'eau et conifères sur l'alpage de Balme" (undated, TCF, rights reserved); M22, M23, M28, M41 (Trient village and valley with forest, Médiathèque Valais, in copyright); R69 Argentière 1926 vs 2004 (tree regrowth noted); R16 (6 Jul 2021, CC BY-NC-SA). No new photos from Médiathèque Valais, Archives départementales Haute-Savoie or the Alpine Club were found in this pass.

## 4. Today's forest outline

| Source | Date | Forest and scrub classes | Licence | Notes |
|---|---|---|---|---|
| swissTLM3D land cover (S182) | 2026-02 release, revised 2023 near the col | Separate layer `ch.swisstopo.swisstlm3d-wald` (S247) distinguishes forest, open forest and shrub forest (Gebüschwald). I could not confirm from the local `.dbf` which forest classes fall in our cut | swisstopo OGD | Raw in `world/source/dem-raw/landcover/ch/` |
| IGN OCS GE 2.0, D074, 2023 (S183) | 2023-01-01 | Nomenclature in the local CSV: CS2.1.1.1 broadleaf, CS2.1.1.2 conifer, CS2.1.1.3 mixed stands, **CS2.1.2 shrub and sub-shrub formations**, CS2.1.3 other woody | as S183 | Raw in `world/source/dem-raw/landcover/fr/` |
| OpenStreetMap forest (S147) | no survey date | forest polygons | ODbL | already used |
| IGN BD Forêt v2, D074, file `BDFORET_2-0__SHP_LAMB93_D074_2014-04-01` (S250) | edition 2014-04-01 | forest types incl. open forest and heath (class list not read) | to confirm (IGN open data) | newer forest layer for the French side, older than OCS GE 2023 |
| BAFU upper forest limit, layer `ch.bafu.wald-obere_waldgrenze` (S248) | modelled for 1961-1990, 1981-2010 and 2070-2099 (RCP2.6, 4.5, 8.5) | **natural potential limit**, excludes human influence and shrub forest | to confirm | a model, not a mapped edge. Do not use as a dated snapshot. Could matter later for projections |
| BAFU NFI vegetation height model, `ch.bafu.landesforstinventar-vegetationshoehenmodell` and `..._lidar` (S249) | updated yearly for part of the country | tree height | to confirm | could show today's real canopy edge on the Swiss side |

## Best set for method A (usable, dated, summer, covers the col)

| Snapshot | Use | Covers | Caveats |
|---|---|---|---|
| **~1863 to 1866** | IGN état-major minute (`GEOGRAPHICALGRIDSYSTEMS.ETATMAJOR40`) plus IGN's own digitised outline BD CARTO État-major D074 | French side only | Exact minute survey year not confirmed (Mieulet 1863 is a lead). Swiss side needs Siegfried 525 bis 1878 (15 years later) or Dufour XXII (1:100 000) |
| **1928** | swisstopo terrestrial photos, 14, 16, 17 July 1928, from three stations around the col, georeferenced on smapshot; ten open files on Commons | Both sides, as oblique views | Photos, not maps: compare by eye. Pair with Siegfried 525 bis 1933 edition and Mittelholzer 1926 |
| **1952** | IGN 27 Jul 1952 ortho (S148) and swisstopo 29.08.1952 (no orthophoto) | Both sides | Greyscale |
| **1970 to 1977** | IGN 15 Sep 1970; swisstopo 25.08.1970 orthophotos; SWISSIMAGE 1970 and 1977 | Both sides | Greyscale |
| **1999 to 2005** | swisstopo colour 02.09.1999 and 09.08.2005 orthophotos; IGN 2000-2005 (S149) | Both sides | IGN 2000-2005 date is year only (S150) |
| **Today** | swissTLM3D (S182), OCS GE 2023 (S183), current orthos (S149, SWISSIMAGE 2023) | Both sides | Already in hand |

## Could not find or confirm
- Survey year of the état-major minute at Balme, and its colour key for wood, pasture and scrub.
- Whether Siegfried 525 bis draws the French side; whether `releasekey` is survey or print year; the Siegfried scrub symbol.
- Dufour sheet XXII first-edition year.
- IGN missions before 1952 at the col: only 1939 (3630-0141) found, unconfirmed. Years 1919 to 1938 and 1940 to 1949 not fully scanned.
- swisstopo 1946 coverage of the col.
- Titles and licences of ETH 1919, 1926 (LUBIS), 1965, 1966, 1969 aerials.
- What each 1928 photo actually shows: I did not view them.
- Which swissTLM3D forest classes are in our cut.

## Needs Caitlin to download
None needed now. If full-resolution 1928 photos are wanted, the Commons files are open (credit swisstopo). LUBIS terrestrial records have no download file (`filename` is null); swisstopo lists a shop link.

## Sources to log
| ID | Title | Link | Type | License | Date accessed | Added by | Notes |
|---|---|---|---|---|---|---|---|
| S230 | swisstopo Siegfried Map, layers ch.swisstopo.hiks-siegfried and ch.swisstopo.hiks-siegfried.metadata (api3 identify), and Journey through time ch.swisstopo.zeitreihen | https://api3.geo.admin.ch/rest/services/api/MapServer/identify | Historical map (web service) | swisstopo OGD, source must be given (S254); to confirm for this layer | 2026-12-02 | researcher (persona) | Sheet 525 bis "Col de Balme"; releasekeys 1878, 1901, 1920, 1933; years 1878 to 1949 |
| S231 | swisstopo, Siegfried map (product page) | https://www.swisstopo.admin.ch/en/siegfried-map | Government web page | swisstopo | 2026-12-02 | researcher (persona) | 1:50 000 Alpine sheets, lithographs, black/brown/blue; publication from 1870, updates to 1949 |
| S232 | swisstopo, Chestnut wood on the Siegfried map | https://www.swisstopo.admin.ch/en/chestnut-wood-siegfried-map-20201111 | Government web page | swisstopo | 2026-12-02 | researcher (persona) | 1922 legend: open forest and closed forest symbols |
| S233 | swisstopo Dufour Map first edition, layers ch.swisstopo.hiks-dufour and .metadata; product page | https://www.swisstopo.admin.ch/en/dufour-map | Historical map (web service) | swisstopo OGD (S254); to confirm | 2026-12-02 | researcher (persona) | Sheet 022 "Martigny, Aoste"; 1:100 000; series published 1845 to 1865 |
| S234 | IGN Carte de l'état-major 1:40 000, WMTS layer GEOGRAPHICALGRIDSYSTEMS.ETATMAJOR40 | https://data.geopf.fr/wmts | Historical map (web service) | Check | 2026-12-02 | researcher (persona) | Covers the French side at the col; Swiss side blank; survey year at Balme not confirmed |
| S235 | IGN historical 1:50 000 map, WMTS layer GEOGRAPHICALGRIDSYSTEMS.MAPS.SCAN50.1950 | https://data.geopf.fr/wmts | Historical map (web service) | Check | 2026-12-02 | researcher (persona) | Both sides drawn; sheet edition date not confirmed |
| S236 | IGN BD CARTO État-major, D074 all themes (BDCARTO-EM_1-0_TOUS-THEMES_SHP_LAMB93_D074_2020-12-31) | https://www.data.gouv.fr/datasets/bd-carto-r-etat-major | Open dataset (vector) | Licence Ouverte 2.0 | 2026-12-02 | researcher (persona) | Digitised land cover from the état-major minutes; not downloaded |
| S237 | Mieulet, Massif du Mont Blanc, 1:40 000, surveyed 1863, published 1865 (BnF authority record) | https://data.bnf.fr/15371848/jean-joseph_mieulet/ | Library record | Check | 2026-12-02 | researcher (persona) | Lead only. Defence digital library record seen in search, exact URL not kept |
| S238 | swisstopo LUBIS aerial images b/w, layer ch.swisstopo.lubis-luftbilder_schwarzweiss (api3 identify; STAC collection) | https://data.geo.admin.ch/api/stac/v0.9/collections/ch.swisstopo.lubis-luftbilder_schwarzweiss | Open dataset (aerial images) | swisstopo OGD conditions (S254) | 2026-12-02 | researcher (persona) | Summer flights near the col: 29.08.1952, 25.08.1970, 12.07.1977, 25.08.1977, 18.08.1982, 25.08.2001 |
| S239 | swisstopo LUBIS aerial images colour, layer ch.swisstopo.lubis-luftbilder_farbe | https://api3.geo.admin.ch/rest/services/api/MapServer/identify | Open dataset (aerial images) | swisstopo OGD conditions (S254) | 2026-12-02 | researcher (persona) | 02.09.1999, 09.08.2005 |
| S240 | swisstopo LUBIS terrestrial images, layer ch.swisstopo.lubis-terrestrische_aufnahmen (STAC collection) | https://data.geo.admin.ch/api/stac/v0.9/collections/ch.swisstopo.lubis-terrestrische_aufnahmen | Open dataset (survey photos) | swisstopo OGD conditions (S254) | 2026-12-02 | researcher (persona) | Operat Trient, 14 to 17 Jul 1928, stations Col de Balme, L'Arolette, Les grandes Outannes Nord |
| S241 | smapshot image records for the 1928 Trient photos (camera position and azimuth) | https://smapshot.heig-vd.ch/api/v1/images/63097/attributes | Georeferenced photo platform | Credit swisstopo as stated | 2026-12-02 | researcher (persona) | ids 63097, 56083, 85211, 58753, 37885 read |
| S242 | Wikimedia Commons, "Trient - Col de Balme - Swisstopo 175485" to "175494" | https://commons.wikimedia.org/wiki/File:Trient_-_Col_de_Balme_-_Swisstopo_175489.tif | Photo (Commons) | Attribution-Swisstopo | 2026-12-02 | researcher (persona) | 17 Jul 1928; azimuths 189°, 202.5°, 234°, 265.5° |
| S243 | Walter Mittelholzer, Col de Balme, Ornygletscher, Mont Blanc v. N. aus 3300 m, LBS_MH01-005202 (ETH-Bibliothek via Commons) | https://commons.wikimedia.org/wiki/File:ETH-BIB-Col_de_Balme,_Ornygletscher,_Mont_Blanc_v._N._aus_3300_m-Inlandfl%C3%BCge-LBS_MH01-005202.tif | Photo (oblique aerial) | Public domain (Commons) | 2026-12-02 | researcher (persona) | Dated 1926 on Commons |
| S244 | ETH-Bibliothek aerials listed in swisstopo LUBIS, layer ch.swisstopo.lubis-luftbilder-dritte-firmen | https://api3.geo.admin.ch/rest/services/api/MapServer/identify | Photo records | Not read | 2026-12-02 | researcher (persona) | 1919 LBS_MH01-001095; 1926; 1965; 1966 LBS_P1-662948; 1969 LBS_P1-696785 |
| S245 | swisstopo SWISSIMAGE Journey through time, layers ch.swisstopo.swissimage-product and .metadata | https://api3.geo.admin.ch/rest/services/api/MapServer/identify | Orthophoto series | View free; HIST download not free (see reference/photos.md R71) | 2026-12-02 | researcher (persona) | Flight years by the col 1960 to 2023 |
| S246 | IGN old aerial photo mission metadata (missions_1939.geojson, extraction by C. Quest; data.gouv) | https://www.data.gouv.fr/datasets/56da0bd9c751df556a1ffccd | Open dataset (metadata) | Licence Ouverte | 2026-12-02 | researcher (persona) | Mission 3630-0141, 23 Jun to 3 Jul 1939, 1:20 000; coverage of col unconfirmed |
| S247 | swisstopo Wald swissTLM3D, layer ch.swisstopo.swisstlm3d-wald | https://map.geo.admin.ch | Open dataset (vector) | swisstopo OGD (S254) | 2026-12-02 | researcher (persona) | Forest, open forest, shrub forest |
| S248 | BAFU upper forest limit, layer ch.bafu.wald-obere_waldgrenze | https://map.geo.admin.ch | Model (raster) | Check | 2026-12-02 | researcher (persona) | Natural potential limit 1961-1990, 1981-2010, 2070-2099, RCP2.6/4.5/8.5; excludes human influence |
| S249 | BAFU NFI vegetation height models, layers ch.bafu.landesforstinventar-vegetationshoehenmodell and _lidar | https://map.geo.admin.ch | Open dataset (raster) | Check | 2026-12-02 | researcher (persona) | Today's canopy height, Swiss side |
| S250 | IGN BD Forêt v2, D074 (BDFORET_2-0__SHP_LAMB93_D074_2014-04-01) | https://data.geopf.fr/telechargement/resource/BDFORET | Open dataset (vector) | Check (IGN open data) | 2026-12-02 | researcher (persona) | Edition 2014-04-01; not downloaded |
| S251 | Rémih, Col de Balme ubac (Commons) | https://commons.wikimedia.org/wiki/File:Col_de_Balme_ubac.jpg | Photo | CC BY-SA 4.0 | 2026-12-02 | researcher (persona) | 1 Jul 2023, Trient side |
| S252 | Pucesurvitaminee, Vue sur le col de Balme et la Croix de Fer depuis la vallée de Trient (Commons) | https://commons.wikimedia.org/wiki/File:Vue_sur_le_col_de_Balme_et_la_Croix_de_Fer_depuis_la_vall%C3%A9e_de_Trient.JPG | Photo | CC BY-SA 3.0 | 2026-12-02 | researcher (persona) | 5 Aug 2013 |
| S253 | Guilhem Vellut, Col de Balme & Le Tour @ Chamonix (Commons) | https://commons.wikimedia.org/wiki/File:Col_de_Balme_%26_Le_Tour_@_Chamonix_(51484422105).jpg | Photo | CC BY 2.0 | 2026-12-02 | researcher (persona) | 8 Sep 2021 |
| S254 | swisstopo OGD conditions | https://www.swisstopo.admin.ch/ogd-conditions | Licence page | n/a | 2026-12-02 | researcher (persona) | Linked as licence from the LUBIS STAC collections; page itself not read |

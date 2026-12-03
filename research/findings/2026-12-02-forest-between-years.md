# Forest and shrub data between 1863 and today, Col de Balme

Researcher (persona), 2026-12-02. Nothing was downloaded. All checks were public API, WFS or catalogue queries. Source IDs S274 to S286 are proposed here and are **not yet in `research/sources-log.md`** (I was asked not to edit it).

## Question
Is there data on where trees were in years between 1863 (IGN BD CARTO État-major, S236) and today (OCS GE 2023, S183; swissTLM3D revised 2023, S182) at Col de Balme (UTM 32N 342911 E, 5098980 N; core box 338911 to 346911 E, 5092980 to 5100980 N)? For each product: exact name, years, scale, forest and shrub classes, coverage at Balme, licence, download URL and size.

How I checked coverage:
- **French products:** IGN Géoplateforme WFS (`https://data.geopf.fr/wfs/ows`), GetFeature with a lat/long box of **46.00 to 46.07 N, 6.90 to 7.00 E**. This box is my own choice around the col. It is close to the core box but not identical to it.
- **Swiss Arealstatistik:** api3 `identify` returns nothing for this layer, even at a test point in Bern. Instead I read single points with the feature endpoint `.../MapServer/ch.bfs.arealstatistik-bodenbedeckung/<id>`. The id is the LV03 hectare easting (4 digits) plus the northing (4 digits), a dash, then a year key. I worked that format out from a sample id in the layer metadata (`49831592-1979` sits at 2498300 / 1159200).

## Summary table

| Product | Years | Side | Scale or unit | Forest and shrub classes | Confirmed at Balme? | Licence | Download | Size |
|---|---|---|---|---|---|---|---|---|
| **BFS Arealstatistik, land cover NOLC04**, layer `ch.bfs.arealstatistik-bodenbedeckung` (S274) | Surveys 1979/85, 1992/97, 2004/09, 2013/18. **Aerial photo year (`fj`) at Balme: 1982, 1995, 2007, 2016.** The 2020/25 survey started in 2021 and should end about 2027 (S275). At Balme the newest key (2024) still returns 2013/18 | Swiss | Points on a 100 m grid, 4.1 million points nationally (S275). Each point gets one class | 27 basic classes. Read at points: **41 Closed forest, 47 Clusters of trees, 31 Shrubs** (seen in layer field values), 21 Grass and herb vegetation, 52 Granular soil. Main groups in the legend: "Gebüsch und verbuschte Flächen" (shrub) and "Baumvegetation" (trees). Full 27-code list **not read** | **Yes.** Point 2564000 / 1098000 (about 1.3 km NE of the col): class 21 in all four surveys. Point 2564000 / 1099000: class 52 in 1979/85 and 2013/18. Trient point 2565000 / 1099500: 41 Closed forest in 1979/85 and 1992/97, then 47 Clusters of trees in 2004/09 and 2013/18 | STAC says "proprietary", linked to opendata.swiss terms `terms_by_ask`. Meaning of that term **to confirm** | Time series GPKG: https://data.geo.admin.ch/ch.bfs.arealstatistik/arealstatistik-zeitreihe/arealstatistik-zeitreihe_2056.gpkg (also `.csv.zip` in the same folder) | Not given in STAC |
| BFS Arealstatistik, standard NOAS04, layer `ch.bfs.arealstatistik` (S274) | Same surveys | Swiss | 100 m points | 72 classes; groups include Geschlossener Wald, Aufgelöster Wald, Gebüschwald, Gehölze (S275). Field values seen: 50 "Normal dense forest", 54 "Damaged forest areas", 65 "Unproductive grass und shrubs" | Not queried at Balme (same grid as above) | as above | Same STAC collection | Not given |
| **IGN BD Forêt v1**, WFS `LANDCOVER.FORESTINVENTORY.V1:resu_bdv1_shape` (S276) | **`anref` = 1995, `cycle` = 3** on all 104 polygons in the box. IGN's national map gives years 1987 to 2004 by département (S278) | French | Polygons, minimum 2.25 ha (22,500 m²); photos 1:17,000 to 1:25,000 (S277) | In the box: CQI conifer high forest (26), DR other dense woodland mostly conifer (17), XF marginal broadleaf woodland (14), XR marginal conifer woodland (13), BF other dense woodland mostly broadleaf (12), 40 **lande** (7), MR conifer high forest and coppice mix (7), **WR accrue de conifères** (3), QF broadleaf coppice (2), **60 pâturage montagnard ou subalpin** (2), SR fragmented conifer woodland (1). Counts are polygons | **Yes** (WFS, 104 polygons) | Licence Ouverte 2.0 (S277) | https://data.geopf.fr/telechargement/download/BDFORET/BDFORET_1-0__SHP_LAMB93_D074_2014-04-01/BDFORET_1-0__SHP_LAMB93_D074_2014-04-01.7z | 4,822,759 bytes |
| **IGN BD Forêt v2**, WFS `LANDCOVER.FORESTINVENTORY.V2:formation_vegetale` (S250) | Made 2007 to 2018 from BD ORTHO infrared photos. **Photo year for D074 not confirmed.** IGN's map of years by département (S278, slide 12) is a picture, and I could not read the 74 label with confidence. File edition date 2014-04-01 | French | Polygons, minimum 0.5 ha (5,000 m²), minimum width 20 m, minimum tree height 5 m (S278) | 32 classes nationally (S278). In the box: FF1-00 (5), FF1-00-00 (3), FF2-00 (5), FF2G61-61 closed fir or spruce forest (9), FF31 (4), FF32 (2), **FO1, FO2, FO3 open forest** (4, 12, 3), **LA4 Lande** (40), **LA6 Formation herbacée** (27). Total 114 | **Yes** (WFS, 114 polygons) | Licence Ouverte 2.0 (S277) | https://data.geopf.fr/telechargement/download/BDFORET/BDFORET_2-0__SHP_LAMB93_D074_2014-04-01/BDFORET_2-0__SHP_LAMB93_D074_2014-04-01.7z | 28,986,825 bytes |
| **IGN OCS GE 2.0, D074, edition 2020-01-01** (S279) | 2020 | French | Same specification as the 2023 edition (S183) | Same CS codes as 2023: CS2.1.1.x trees, CS2.1.2 shrubs | Département file covers Chamonix and Vallorcine. **Not queried at the col** | as S183 (to confirm) | https://data.geopf.fr/telechargement/download/OCSGE/OCS-GE_2-0__GPKG_LAMB93_D074_2020-01-01/OCS-GE_2-0__GPKG_LAMB93_D074_2020-01-01.7z | 168,037,380 bytes |
| IGN OCS GE 2.0 change file, 2020 to 2023, D074 (S279) | 2020 to 2023 | French | Change polygons | not read | not queried | as S183 | https://data.geopf.fr/telechargement/download/OCSGE/OCS-GE_2-0_DIFF-2020-2023_GPKG_LAMB93_D074_2025-09-04/OCS-GE_2-0_DIFF-2020-2023_GPKG_LAMB93_D074_2025-09-04.7z | 3,755,272 bytes |
| **Corine Land Cover, France**, WFS `LANDCOVER.CLC90_FR:clc90_fr`, `CLC00_FR:clc00_fr`, `CLC06_FR:clc06_fr`, `CLC12_FR:clc12_fr`, `CLC18_FR:clc18_fr` (S280) | 1990, 2000, 2006, 2012, 2018 | French (these layers) | 1:100,000, minimum 25 ha, minimum width 100 m; change layers 5 ha (S281) | 312 conifer, 313 mixed, 321 natural grassland, 322 moors and heathland, **324 transitional woodland-shrub**, 332 bare rock, 333 sparse vegetation, 335 glaciers. Polygon counts in the box: 25 (1990), 25 (2000), 32 (2006), 39 (2012), 39 (2018). 324 appears in 2012 (2) and 2018 (1), not in 1990, 2000 or 2006. The 1990 and 2000 lists are identical | **Yes**, French side (WFS) | Copernicus: full, open and free (Regulation (EU) No 1159/2013), per S281 | Queryable by WFS; European download at land.copernicus.eu (**page returned 503**, URL and login not confirmed) | not found |
| Corine Land Cover, Switzerland | CLC 2000, 2006, 2012 said to exist for BAFU; one EEA record lists CH as missing CLC 1990 (search snippets only) | Swiss | 25 ha minimum; a 250 m raster version also mentioned | as above | **Not confirmed** (EEA server 503; no geo.admin layer found for "corine") | to confirm | not found | not found |
| Corine, 100 m raster (Earth Engine `COPERNICUS/CORINE/V20/100m`) (S281) | 1990, 2000, 2006, 2012, 2018 | EEA39 (Switzerland not named on the page) | 100 m cells | 44 CLC classes | not queried | full, open, free (as above) | Earth Engine only | n/a |
| **Copernicus HRL Tree Cover Density** (S282) | 2012 and 2015 at 20 m; 2018 to 2023 at 10 m; 100 m versions too. 2015 means 2014 to 2016 | EEA39 (both sides, per catalogue wording) | 0 to 100 % tree cover per cell; 2012 has a 20 m minimum width, no minimum area | Tree cover only, no shrub class | **Not confirmed** (EEA services returned 503) | Copernicus free and open (to confirm) | not confirmed | not found |
| **IGN BD Forêts anciennes 1.0, D074** (S283) | Crosses BD CARTO État-major (1820 to 1866) with BD Forêt v2 (2007 to 2018). Edition 2025-05-01 | French | Minimum 500 m² | Three: ancient forest, recent forest (since about 1850), disappeared forest | Not queried. Note: the product leaves out areas the état-major did not cover; 06 and 73 are named, 74 is not | Licence Ouverte 2.0 | https://data.geopf.fr/telechargement/download/FORETS-ANCIENNES/FORETS-ANCIENNES_1-0__GPKG_LAMB93_D074_2025-05-01/FORETS-ANCIENNES_1-0__GPKG_LAMB93_D074_2025-05-01.7z | 30,638,305 bytes |
| swisstopo VECTOR25 primary surfaces, layer `ch.swisstopo.vec25-primaerflaechen` (S285) | Data status 1998 to 2006 | Swiss | Based on the 1:25,000 national map | Forest named; boundary types "defined forest outline" and "undefined forest outline". Shrub forest class **not confirmed** | Identify at 2564000 / 1098000 returns one polygon of 20,293,322 m², **with no class field in the reply** | swisstopo (to confirm) | No order or download link on the layer page | not found |
| WSL Siegfried forest sample (Ginzler, Brändli, Hägeli 2011, Schweiz Z Forstwes 162(9)) (S284) | 1880, 1915, 1940 (Siegfried) and 2000 (national map) | Swiss | 20,638 sample plots, 50 x 50 m, on a 1.4 x 1.4 km grid; forest edges traced by hand | forest yes or no | Not checked; it is a national sample, not a wall-to-wall map | article | **No dataset offered**, only the article PDF | n/a |
| Swiss NFI (LFI1 1983/85, LFI2 1993/95, LFI3 2004/06, LFI4 2009/17) (S286) | as listed | Swiss | LFI1 on a 1 km grid, later 1.4 km | plot data | Not checked | WSL Data Policy | Only result tables are public; plot coordinates would need a request to WSL | n/a |
| Mutillod et al. 2026 (S146) | Four periods, 1860 to 2023 | French northern Alps, 726,953 ha in 3 eco-regions | not given | land use, focus on forest | Chamonix and Vallorcine **not named** | abstract CC BY 4.0; data not published | none | n/a |
| Martin 2014 thesis (S202) | 1952 and 2006 (from the title) | Mont Blanc massif | not read | forest and upper limit | not confirmed | not confirmed | DUMAS blocks automated access again today | n/a |

## Best usable set

| Snapshot | Product | Side | How it is drawn | Note |
|---|---|---|---|---|
| 1863 | BD CARTO État-major (S236) | FR | polygons | already in hand |
| 1982 | Arealstatistik 1979/85 | CH | 100 m points | first Swiss year with real data |
| 1995 | BD Forêt v1, `anref` 1995 | FR | polygons, 2.25 ha minimum | has **"accrue de conifères"** (conifer regrowth), lande and subalpine pasture classes |
| 1995 | Arealstatistik 1992/97 | CH | 100 m points | same year as BD Forêt v1, so a both-sides snapshot |
| 2007 | Arealstatistik 2004/09 | CH | 100 m points | |
| 2007 to 2018, year to confirm | BD Forêt v2 | FR | polygons, 0.5 ha minimum | open forest (FO) and lande (LA4) classes |
| 2016 | Arealstatistik 2013/18 | CH | 100 m points | |
| 2020 | OCS GE 2.0, 2020 edition | FR | polygons | same classes as the 2023 data in hand |
| 2023 | OCS GE 2023, swissTLM3D (S182, S183) | both | polygons | already in hand |

Corine (1990 to 2018) works as a coarse cross-check on both sides, if the Swiss part can be confirmed. At a 25 ha minimum it is too coarse for a forest edge.

Cautions for the forest ecologist:
- The sources do not share one method. Minimum areas differ (2.25 ha, 0.5 ha, 25 ha), and points are not polygons. The class lists differ between BD Forêt v1 and v2. Differences between years could be method, not trees.
- Arealstatistik measures single points 100 m apart. It can show how many points changed class. It cannot draw an edge line.
- The Trient point that changed from 41 Closed forest to 47 Clusters of trees is one point. I am recording it, not interpreting it.

## Needs Caitlin to download

| File | Exact URL | Size | Why |
|---|---|---|---|
| Arealstatistik time series (all four surveys, every point, with class codes) | https://data.geo.admin.ch/ch.bfs.arealstatistik/arealstatistik-zeitreihe/arealstatistik-zeitreihe_2056.gpkg | not stated; national, 4.1 million points per survey, so likely large | The only Swiss forest and shrub data for 1982, 1995, 2007 and 2016. The API has no area query for this layer, so the about 6,400 points in the core box cannot be pulled one by one in reasonable time |
| BD Forêt v1, D074 | https://data.geopf.fr/telechargement/download/BDFORET/BDFORET_1-0__SHP_LAMB93_D074_2014-04-01/BDFORET_1-0__SHP_LAMB93_D074_2014-04-01.7z | 4,822,759 bytes | French 1995 polygons. Small; the WFS could also serve just the box |
| BD Forêt v2, D074 | https://data.geopf.fr/telechargement/download/BDFORET/BDFORET_2-0__SHP_LAMB93_D074_2014-04-01/BDFORET_2-0__SHP_LAMB93_D074_2014-04-01.7z | 28,986,825 bytes | French snapshot, 2007 to 2018. The bundled docs may give the photo year for 74 |
| OCS GE 2.0, D074, 2020 | https://data.geopf.fr/telechargement/download/OCSGE/OCS-GE_2-0__GPKG_LAMB93_D074_2020-01-01/OCS-GE_2-0__GPKG_LAMB93_D074_2020-01-01.7z | 168,037,380 bytes | Same classes as the 2023 file in hand |
| Optional: BD Forêts anciennes, D074 | https://data.geopf.fr/telechargement/download/FORETS-ANCIENNES/FORETS-ANCIENNES_1-0__GPKG_LAMB93_D074_2025-05-01/FORETS-ANCIENNES_1-0__GPKG_LAMB93_D074_2025-05-01.7z | 30,638,305 bytes | IGN's own "old forest vs recent forest" crossing. It gives no new year, but is an independent check of our 1863 comparison |

Corine France does not need a download. The WFS layers above can be queried for the box.

## Could not find or confirm
- BD Forêt v2 photo year for Haute-Savoie.
- Full NOLC04 27-class list with codes. Seen so far: 21, 31, 41, 47, 52.
- What `terms_by_ask` means for Arealstatistik, and the file sizes of its downloads.
- Corine and HRL Tree Cover Density coverage on the Swiss side, and the HRL at the col. EEA and land.copernicus.eu servers returned 503.
- VECTOR25 classes at Balme, and whether VECTOR25 can still be downloaded.
- Any open digitisation of Siegfried forest for Trient or Valais. The WSL study is a national sample with no published data.
- Martin 2014 (S202) content, and whether Mutillod et al. (S146) cover Chamonix or Vallorcine.
- Swiss NFI plot locations near Balme.

## Sources to log
| ID | Title | Link | Type | License | Date accessed | Added by | Notes |
|---|---|---|---|---|---|---|---|
| S274 | BFS Arealstatistik, layers ch.bfs.arealstatistik-bodenbedeckung (NOLC04) and ch.bfs.arealstatistik (NOAS04); api3 feature endpoint and STAC collection | https://data.geo.admin.ch/api/stac/v0.9/collections/ch.bfs.arealstatistik | Open dataset (point sample) | STAC "proprietary", opendata.swiss terms_by_ask (to confirm) | 2026-12-02 | researcher (persona) | Balme points 56400980, 56400990, Trient 56500995; fj 1982, 1995, 2007, 2016 |
| S275 | BFS, Arealstatistik der Schweiz, brochure 2024 | https://dam-api.bfs.admin.ch/hub/api/dam/assets/30245479/master | Government publication | BFS | 2026-12-02 | researcher (persona) | 100 m grid, 4.1 million points; surveys ending 1985, 1997, 2009, 2018; new survey from 2021 to about 2027 |
| S276 | IGN BD Forêt v1, D074, WFS LANDCOVER.FORESTINVENTORY.V1:resu_bdv1_shape and download BDFORET_1-0__SHP_LAMB93_D074_2014-04-01 | https://data.geopf.fr/telechargement/resource/BDFORET/BDFORET_1-0__SHP_LAMB93_D074_2014-04-01 | Open dataset (vector) | Licence Ouverte 2.0 | 2026-12-02 | researcher (persona) | anref 1995, cycle 3; 104 polygons in box |
| S277 | data.gouv.fr, BD Forêt page | https://www.data.gouv.fr/datasets/bd-foret-r | Dataset page | Licence Ouverte 2.0 | 2026-12-02 | researcher (persona) | v1 min 2.25 ha; v2 min 0.5 ha, made 2007 to 2018 |
| S278 | IGN, Les données forestières de l'IGN, online talk slides, 19/01/2021 | https://www.ign.fr/publications-de-l-ign/institut/Conferences-ligne/210119_donnees_forestieres/conference_en_ligne_donnees_forestieres_19012021.pdf | Government slides | IGN | 2026-12-02 | researcher (persona) | v1 1987 to 2004; v2 thresholds 0.5 ha, 20 m, 5 m; 32 classes; year maps on slides 7 and 12 |
| S279 | IGN OCS GE 2.0 D074 edition 2020-01-01 and change file 2020 to 2023 | https://data.geopf.fr/telechargement/resource/OCSGE?zone=D074 | Open dataset (vector) | as S183 | 2026-12-02 | researcher (persona) | 168,037,380 and 3,755,272 bytes |
| S280 | Corine Land Cover France via IGN WFS, LANDCOVER.CLC90_FR, CLC00_FR, CLC06_FR, CLC12_FR, CLC18_FR | https://data.geopf.fr/wfs/ows | Open dataset (vector service) | Copernicus free and open | 2026-12-02 | researcher (persona) | Codes and polygon counts in a 46.00 to 46.07 N, 6.90 to 7.00 E box |
| S281 | Google Earth Engine catalogue, COPERNICUS/CORINE/V20/100m; EEA catalogue on CLC MMU | https://developers.google.com/earth-engine/datasets/catalog/COPERNICUS_CORINE_V20_100m | Catalogue page | Regulation (EU) No 1159/2013 | 2026-12-02 | researcher (persona) | Years 1990 to 2018; 100 m; MMU 25 ha, change 5 ha |
| S282 | EEA catalogue, HRL Tree Cover Density 2015 (20 m) | https://sdi.eea.europa.eu/catalogue/srv/api/records/8bfbda74-7b62-4659-96dd-86600ea425a2 | Catalogue record | Copernicus (to confirm) | 2026-12-02 | researcher (persona) | Search snippet only; 2012/2015 20 m, 2018 to 2023 10 m |
| S283 | IGN BD Forêts anciennes 1.0, D074 | https://www.data.gouv.fr/datasets/bd-forets-anciennes | Open dataset (vector) | Licence Ouverte 2.0 | 2026-12-02 | researcher (persona) | État-major x BD Forêt v2; 30,638,305 bytes |
| S284 | Ginzler, Brändli, Hägeli 2011, Waldflächenentwicklung der Schweiz (via waldwissen.net) | https://www.waldwissen.net/de/technik-und-planung/landschaftsentwicklung/waldflaechenentwicklung-in-der-schweiz | Article summary | Check | 2026-12-02 | researcher (persona) | Siegfried 1880, 1915, 1940; sample, no data released |
| S285 | swisstopo VECTOR25 primary surfaces, layer ch.swisstopo.vec25-primaerflaechen | https://api3.geo.admin.ch/rest/services/api/MapServer/ch.swisstopo.vec25-primaerflaechen/legend | Vector layer | to confirm | 2026-12-02 | researcher (persona) | Data status 1998 to 2006 |
| S286 | WSL Swiss NFI, inventory concept and EnviDat NFI1 tables | https://www.lfi.ch/lfi/lfi-en.php | Research inventory | WSL Data Policy | 2026-12-02 | researcher (persona) | Search snippets only |

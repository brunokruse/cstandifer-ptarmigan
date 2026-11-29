# Terrain and imagery data sources for Col de Balme

Researcher, 2026-11-29. Facts only, from official pages. Nothing downloaded. Anything I could not confirm says "not confirmed". Which source to use is for the world-builder, the environmental scientist and Caitlin to decide.

## The question
Which elevation datasets (and matching orthophotos) can give us real terrain for a 3D world centered on Col de Balme (2,191 m, France/Switzerland border above Le Tour)? Core about 6 x 6 km at high resolution (Col de Balme to the Glacier du Tour and its moraines), wider about 30 x 30 km at low resolution (Mont Blanc range, Aiguilles Rouges, Le Tour glacier on the horizon). For each: resolution, coverage of this border area, vertical accuracy, format, how to download, license and attribution, redistribution, file size, and the date of the glacier surface.

## Short answer
- **No single high-res dataset found covers both sides of the col.** IGN covers France, swisstopo covers Switzerland. The Glacier du Tour is on the French side (Chamonix valley, S87).
- **Copernicus GLO-30 covers both sides** at 1 arc-second (30 m), and its two tiles for this area are 38,504,837 and 42,310,635 bytes.
- **All three main sources allow public redistribution with attribution.** Copernicus also requires a liability sentence and that anyone we pass the data to is bound by the same notices.
- **The glacier surface has a different date in each dataset** (section 7).

## 1. Comparison at a glance

| | IGN RGE ALTI | swisstopo swissALTI3D | Copernicus DEM GLO-30 |
|---|---|---|---|
| Grid | 1 m and 5 m (S93) | 0.5 m and 2 m (S98) | 1.0 arc-second, called 30 m (S104) |
| Surface type | Terrain model (bare ground) (S93) | Terrain model "without vegetation and development" (S98) | Surface model, includes buildings, infrastructure and vegetation (S104) |
| French side of the col | Yes, Haute-Savoie (D074) file exists (S92) | Not confirmed (see section 3) | Yes (global) |
| Swiss side of the col | No (French product) | Yes (S100) | Yes (global) |
| Vertical accuracy | 0.2 to 0.5 m lidar areas; 0.5 to 0.7 m correlation areas; steep slopes average "of the order of 7m" (S94, secondary) | 0.3 m new LiDAR; 0.5 m older LiDAR; 1 to 3 m stereo correlation; all 1 sigma (S99) | Absolute under 4 m (90% linear error); relative under 2 m on slopes up to 20%, under 4 m steeper (S104) |
| Format | ASCII grid or GeoTIFF, Lambert-93, IGN69 heights, in .7z (S92) | Cloud Optimized GeoTIFF or XYZ, LV95 / LN02 (EPSG:2056) (S98, S100) | Cloud Optimized GeoTIFF, WGS84, EGM2008 heights (S104, S106) |
| Download unit | Whole department (D074) (S92) | 1 km x 1 km tiles (S98, S99) | 1 x 1 degree tiles (S106) |
| Account needed | No login seen on the download feed (S92). Not confirmed for every route | No for STAC file links (S100) | No for AWS bucket (S106). Copernicus Data Space needs registration (S104) |
| License | Licence Ouverte / Open Licence 2.0 (S93, S95) | swisstopo terms for free geodata (no named license) (S101) | Copernicus WorldDEM-30 licence (S105) |
| Public GitHub / web game | Allowed with attribution (S95) | Allowed with source reference (S101) | Allowed with notice plus liability sentence (S105) |
| Glacier surface date | Edition 2020-10-15; source flight years for the Mont Blanc area not confirmed (S92, S94) | Tile versions 2019 and 2024 in STAC (S100); exact flight year not confirmed | TanDEM-X 2011 to 2015, older gap fill possible (S104) |

## 2. IGN RGE ALTI (France)

| Item | Fact | Source |
|---|---|---|
| What | Gridded terrain model, 1 m and 5 m steps, designed for 1:3,000 to 1:20,000 | S93 |
| Main source | "principalement des nuages de points LiDAR depuis 2010" | S93 |
| Mountain source | Radar used in mountain areas (Alps, Pyrenees, Cevennes, Corsica) | S94 (Earth Engine catalog, secondary). IGN document not opened |
| Accuracy | Lidar areas 0.2 to 0.5 m; correlation areas 0.5 to 0.7 m; steep slopes average "of the order of 7m" | S94 (secondary, cites IGN guide) |
| Updates | Update stopped in 2024, waiting for a new reference built on LiDAR HD | S93 |
| Tile size | 1000 x 1000 nodes per tile at either step (so 1 km at 1 m, 5 km at 5 m) | Search snippet of S110, PDF not opened |
| Haute-Savoie files | 3 products, all edition 2020-10-15 | S92 |
| 1 m GeoTIFF D074 | `RGEALTI_2-0_1M_TIF_LAMB93-IGN69_D074_2020-10-15`, 2 parts, 7,696,277,916 bytes total | S92 |
| 1 m ASCII D074 | `RGEALTI_2-0_1M_ASC_LAMB93-IGN69_D074_2020-10-15`, 2 parts, 5,014,789,077 bytes total | S92 |
| 5 m ASCII D074 | `RGEALTI_2-0_5M_ASC_LAMB93-IGN69_D074_2020-10-15`, 1 file, 329,244,862 bytes | S92 |
| URL pattern | `https://data.geopf.fr/telechargement/download/RGEALTI/<product>/<product>.7z[.001]` | S92 |
| Core-area file size | Not available. The download is the whole department; there is no core-area cut on the feed | S92 |
| CRS | Lambert-93 horizontal, IGN69 heights (from the file names) | S92 |
| License | Licence Ouverte / Open Licence version 2.0 | S93 |
| Attribution required | Name the source (at least the licensor) and the date of last update of the data. A link to the source is accepted | S95 |
| Exact IGN wording | Not confirmed. IGN's own preferred credit line was not found | |
| Redistribution | Reproduce, redistribute, publish, modify, commercial use: all allowed | S95 |
| Glacier date | Edition date 2020-10-15. The Earth Engine copy lists 2009-01-01 to 2021-01-01 as its date range for France. Flight year over the Glacier du Tour: not confirmed | S92, S94 |

### Newer French option: MNT LiDAR HD
| Item | Fact | Source |
|---|---|---|
| Grid | 50 cm, 1 km x 1 km GeoTIFF tiles; a 5 m version announced "prochainement" | S96 |
| Point density | At least 10 pulses per m², 5 per m² above 3,200 m | S96 |
| License | Licence Ouverte / Open Licence version 2.0 | S96 |
| National status | 27 March 2025: 55 blocks, close to 135,000 km², available; 80% of France expected by end of 2025 | S97 |
| Chamonix / Le Tour coverage | **Not confirmed.** The tracking map (macarte.ign.fr) is interactive and I could not read it | S96 |

## 3. swisstopo swissALTI3D and swissSURFACE3D (Switzerland)

### swissALTI3D
| Item | Fact | Source |
|---|---|---|
| Grid offered | 0.5 m or 2 m download; where point density is too low, 0.5 m is oversampled | S98 |
| Other grids | Release report also lists 10 m and 5 m meshes | S99 |
| Accuracy (1 sigma) | New LiDAR 0.3 m; older LiDAR 0.5 m; stereo correlation 1 to 3 m; manual stereo 0.1 to 1 m | S99 |
| History above 2,000 m | Before LiDAR replacement: stereo autocorrelation, 2 points per m², from swisstopo aerial photos flown 2008 to 2011 | S99 |
| Update | LiDAR replaces old data from the 2019 edition on, one sixth of Switzerland per year; six-year cycle | S99 |
| Dec 2025 status | Derived entirely from high-resolution LiDAR for the first time | S98 (Dec 2025 update page) |
| Tiles | 1 km x 1 km, about 43,500 tiles; all tiles touching a chosen area are delivered whole, not cut at the edge | S98, S99 |
| File size | COG 0.5 m about 26 MB per tile; COG 2 m about 1 MB per tile; XYZ 0.5 m about 120 MB per tile; XYZ 2 m about 6 MB per tile | S98 |
| Core-area file size | Not measured. Upper bound if all 36 tiles of a 6 x 6 km box existed: 36 x 26 MB at 0.5 m, 36 x 1 MB at 2 m (arithmetic from S98 per-tile sizes). Fewer tiles exist because part of the box is in France | S98, S100 |
| Tiles found near Col de Balme | STAC search over 6.95 to 6.98 E, 46.01 to 46.04 N returned 7 tiles per version: 2562-1098, 2563-1097, 2563-1098, 2564-1095, 2564-1096, 2564-1097, 2564-1098 | S100 |
| Versions | Each tile has a 2019 and a 2024 version | S100 |
| URL pattern | `https://data.geo.admin.ch/ch.swisstopo.swissalti3d/swissalti3d_<year>_<E>-<N>/swissalti3d_<year>_<E>-<N>_<0.5 or 2>_2056_5728.tif` | S100 |
| Account | None needed for the STAC links | S100 |
| French side | **Not confirmed.** Product describes "the surface of Switzerland" (and Liechtenstein). The search did not return tiles wholly on the French side. Whether border tiles hold values on the French part: not confirmed | S98, S100 |
| Glacier date | Tile versions labelled 2019 and 2024 in STAC. The release report's flight-year map is not legible enough for me to read this exact zone: not confirmed | S99, S100 |

### swissSURFACE3D Raster (surface model)
| Item | Fact | Source |
|---|---|---|
| What | Surface model with vegetation and buildings (power lines and masts removed), from airborne LiDAR | S102 |
| Grid | 0.5 m, 1 km² tiles | S102 |
| Accuracy | Planimetric ±20 cm, altimetric ±10 cm (1 sigma) | S102 |
| Size | COG about 16 MB per tile | S102 |
| Note | Includes trees, unlike swissALTI3D. Same terms as below | S102 |

### swisstopo terms (both products and SWISSIMAGE)
| Item | Fact | Source |
|---|---|---|
| Use | May be used, distributed, made accessible, processed and used commercially | S101 |
| Attribution | Source reference mandatory. Accepted wording: "Federal Office of Topography swisstopo" or "©swisstopo" | S101 |
| Named license | None (based on the Swiss Geoinformation Act). STAC lists license as "proprietary" | S101, S100 |
| Limits | Excessive use of services may be restricted. Sample files on product pages are test-only and may not go in a product | S101, S98 |

## 4. Copernicus DEM

| Item | Fact | Source |
|---|---|---|
| GLO-30 | 1.0 arc-second grid, global | S104 |
| EEA-10 | 10 m, 39 European countries. Download limited to public authorities, Copernicus Services, EU institutions, EU-funded research projects and Copernicus Operators. General public can view but download only GLO-30 and GLO-90 | S104 |
| Licence note | WorldDEM-10 distribution to the general public is excluded from the GLO-30 licence | S105 |
| Surface type | Surface model (DSM): buildings, infrastructure and vegetation included. Water bodies flattened | S104 |
| Acquisition | TanDEM-X, 2011 to 2015; older DEMs fill gaps, so some sensing dates go back before 2011 | S104 |
| Per-tile source map | Each tile ships a `_SRC.kml` preview (source layer) | S106 |
| Format | COG, DEFLATE, 32-bit float; WGS84 (EPSG 4326); heights EGM2008 (EPSG 3855) | S104, S106 |
| AWS tiles for this area | `Copernicus_DSM_COG_10_N46_00_E006_00_DEM` (DEM file 38,504,837 bytes) and `Copernicus_DSM_COG_10_N45_00_E006_00_DEM` (DEM file 42,310,635 bytes), both last modified 2022-05-09 | S106 |
| Which tiles | N46 E006 holds Col de Balme (46.0 N). The Mont Blanc summit is south of 46 N, so the backdrop needs N45 E006 too. A 30 km box centered on the col may cross 7 E (N45 E007, N46 E007): check once the box is fixed | S106 (tile names) |
| URL pattern | `https://copernicus-dem-30m.s3.amazonaws.com/Copernicus_DSM_COG_10_N46_00_E006_00_DEM/Copernicus_DSM_COG_10_N46_00_E006_00_DEM.tif` (no account, public bucket) | S106 |
| Required notice (distributing as is) | "© DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA; all rights reserved." | S105, Art. 6(a) |
| Required notice (if adapted or modified) | "produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA; all rights reserved" | S105, Art. 6(b) |
| Required liability sentence | "The organisations in charge of the Copernicus programme by law or by delegation do not incur any liability for any use of the Copernicus WorldDEM-30" | S105, Art. 6(c) |
| Redistribution | Reproduction, distribution, communication to the public, adaptation all granted, free. Must not imply endorsement. Anyone we pass it to must be bound by the same notices | S105, Art. 4 and 6 |

## 5. Other options (brief)

| Dataset | Facts | Source |
|---|---|---|
| AWS Terrain Tiles (Mapzen / Tilezen) | Global bare-earth heights tiled on S3 (`elevation-tiles-prod`), listable without an AWS account. Mixed sources; attribution list includes EU-DEM, SRTM, GMTED2010, ETOPO1, with example credits like "SRTM data courtesy of the U.S. Geological Survey". No Swiss or French national source listed. Which source feeds the Mont Blanc area at each zoom: not confirmed | S108 |
| SRTM 1 arc-second | Global, 1 arc-second (30 m), from the shuttle mission of 11 to 22 February 2000. Public domain. Download through USGS EarthExplorer (account needed: not confirmed) | S109 |

## 6. Orthophotos for a reference texture

| | IGN BD ORTHO (France) | swisstopo SWISSIMAGE 10 cm (Switzerland) |
|---|---|---|
| Resolution | 20 cm (S107) | 10 cm in plains and main valleys, 20 to 25 cm over the Alps; 2017 to 2025 sets 0.1 m or 0.25 m; 2 m also offered (S103) |
| Accuracy | Class "20 cm" (S107) | ±0.15 m at 0.1 m GSD, 2017 onward (S103) |
| Cycle | 3 years (S107) | 3 years (S103) |
| Haute-Savoie / Balme editions | Color (RVB) 20 cm: 2015, 2020, 2023, 2025; color 50 cm: 2012. Infrared also available (S107) | Tiles near Col de Balme: 2017, 2020, 2023 (S103) |
| Date meaning | Name date is the edition date; the feed gives no separate flight date. A mosaic graph file (seamlines) exists per edition, for example 2025 GPKG 91,642,064 bytes (S107) | Tile year = flight year of the image covering at least 70% of the tile; no seamline-level dates (S103) |
| Format | JPEG 2000 (JP2-E080), Lambert-93, .7z (S107) | COG, RGB, JPEG95, EPSG:2056 (2017 to 2025) (S103) |
| Size | 2025 color 20 cm D074: 6 parts, 21,825,338,547 bytes, whole department (S107) | About 55 MB per 1 km tile at 0.1 m; about 0.14 MB per tile at 2 m (2017 to 2025) (S103) |
| URL | `https://data.geopf.fr/telechargement/resource/BDORTHO/BDORTHO_2-0_RVB-0M20_JP2-E080_LAMB93_D074_2025-01-01` (S107) | `https://data.geo.admin.ch/ch.swisstopo.swissimage-dop10/...` from STAC (S103) |
| License | Licence Ouverte / Open Licence 2.0 (S107) | swisstopo free geodata terms (S101) |
| Attribution | Source plus date of last update (S95). Exact IGN wording not confirmed | "©swisstopo" or "Federal Office of Topography swisstopo" (S101). Extra Planet credit applies only to the centers of the 20 largest Swiss lakes (S103) |
| Other side of the border | Not covered | Not stated (S103) |

## 7. Glacier dates in one place
Each dataset records the Glacier du Tour surface in a different year.

| Dataset | Surface date for our area | Status |
|---|---|---|
| SRTM | 11 to 22 February 2000 | Confirmed (S109) |
| Copernicus GLO-30 | 2011 to 2015 (TanDEM-X), some older gap fill | Range confirmed; exact year for our pixels not confirmed (S104) |
| IGN RGE ALTI D074 | Edition 2020-10-15 | Flight year not confirmed (S92) |
| swissALTI3D (Swiss side) | Versions 2019 and 2024 | Flight year not confirmed (S100) |
| IGN MNT LiDAR HD | Unknown | Coverage not confirmed (S96) |
| BD ORTHO D074 | Editions 2012, 2015, 2020, 2023, 2025 | Edition dates, not flight dates (S107) |
| SWISSIMAGE | 2017, 2020, 2023 | Flight year of at least 70% of each tile (S103) |

## What I could not find
- IGN's official RGE ALTI documentation (S110): all geoservices.ign.fr pages now redirect to cartes.gouv.fr, which loads by script and returned no text. The accuracy figures above come from the Earth Engine catalog copy (S94), a secondary source.
- The flight year of the RGE ALTI source data over the Glacier du Tour and Col de Balme.
- Whether IGN MNT LiDAR HD (50 cm) is published yet for Chamonix / Le Tour.
- The exact flight year behind the swissALTI3D 2024 tiles at Balme.
- Whether swissALTI3D border tiles carry values on the French side.
- IGN's exact preferred credit line (the licence only requires source plus date).
- File sizes for a core-area cut from IGN (only whole-department archives are listed).
- Which source AWS Terrain Tiles uses over the Alps.
- SRTM: whether EarthExplorer needs an account (the USGS page timed out).

## Needs Caitlin to download
| What | URL | Why |
|---|---|---|
| IGN RGE ALTI content description v2.0 (PDF) | https://geoservices.ign.fr/sites/default/files/2021-07/DC_RGEALTI_2-0.pdf | Redirects for me. Needed for the official accuracy table, tile size and mountain source |
| swissALTI3D product info (French PDF) | https://www.swisstopo.admin.ch/dam/fr/sd-web/D6hcUzfZuiQc/swissALTI3D-ProdInfo-FR.pdf | Fetched but I could not read its text. Has the perimeter section (does it reach into France?) |
| IGN LiDAR HD tracking map | https://macarte.ign.fr/carte/mThSup/diffusionMNxLiDARHD | Interactive map; a look shows whether Chamonix / Le Tour is published |

No datasets were downloaded. Whole-department IGN files are large (1 m GeoTIFF D074: 7,696,277,916 bytes; BD ORTHO 2025 color D074: 21,825,338,547 bytes).

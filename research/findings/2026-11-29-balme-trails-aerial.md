# Trails, lift lines and buildings at Col de Balme in IGN aerial photos (2026-11-29)

Then-and-now comparison for the human-impact layer. Area: about 1 km around the pass, French side (IGN covers France only). Image: `world/source/dem-raw/work/preview/balme_then_now.jpg` (git-ignored). Observations are what is visible in the photos; anything worked out is marked *inferred*.

## Sources (now logged in `research/sources-log.md` as S96, S148, S149, S150; T numbers kept for reference)

| ID | Source | Licence | Accessed |
|---|---|---|---|
| T1 = S148 | IGN BD ORTHO Historique via Géoplateforme WMS (data.geopf.fr/wms-r), layers ORTHOIMAGERY.ORTHOPHOTOS.1950-1965 and .1965-1980; catalogue https://www.data.gouv.fr/datasets/bd-ortho-r-historique | Licence Ouverte 2.0 (data.gouv.fr page) | 2026-11-29 |
| T2 = S149 | IGN orthophoto layers ORTHOIMAGERY.ORTHOPHOTOS2000-2005, 2011-2015, 2021-2023 and current BD ORTHO, same WMS | Licence Ouverte 2.0 (BD ORTHO, S107) | 2026-11-29 |
| T3 = S150 | Flight dates from IGN mosaic graph WFS (data.geopf.fr/wfs, layers ORTHOIMAGERY.ORTHOPHOTOS.GRAPHE.*), field `date_vol`, queried at the pass | as T1/T2 | 2026-11-29 |
| T4 = S96 | IGN LiDAR HD MNT via WMS layer IGNF_LIDAR-HD_MNT_ELEVATION.ELEVATIONGRIDCOVERAGE.LAMB93; catalogue https://www.data.gouv.fr/datasets/mnt-lidar-hd | Licence Ouverte 2.0; no data in ZICAD zones | 2026-11-29 |

## Flight dates at the pass (T3)

| Photo set | Flight date at the pass |
|---|---|
| 1950-1965 | 27 July 1952 |
| 1965-1980 | 15 September 1970 |
| 1980-1995 | no coverage here |
| 2000-2005 | 2004 (field gives 1 January, so year only) |
| 2006-2010 | 2008 (year only; not fetched) |
| 2011-2015 | 28 to 29 June 2015 |
| 2016-2020 | 8 July 2020 (not fetched) |
| 2021-2023 | 22 to 24 August 2023 |
| Current BD ORTHO | mix of 22 to 24 August 2023 and 25 June 2025 tiles |

## What is visible

| Year | Paths and tracks | Lift lines and stations | Buildings |
|---|---|---|---|
| 1952 | Narrow footpaths only: one climbing diagonally from Charamillon to the pass, others braiding across the slope | None visible | Small buildings at the pass |
| 1970 | A narrow path still; a straight bare line runs from the pass south down the slope | Straight line from the pass down to a structure lower on the slope (*inferred*: the 1958 Autannes chairlift, which the timeline puts at the col, S84 via photo thread); a second straight line lower left (*inferred*: another lift) | A station at the bottom of the straight line; building at the pass. A dotted patch on the slope west of the line is unidentified |
| 2004 | **A wide, winding vehicle track with switchbacks** comes up from the west to the pass, and a track runs down beside the lift line to a station | Lift line and lower station | Refuge and lift buildings |
| 2015, 2023, now | Same wide track; extra footpaths and zigzags near the lower station | Same | Same |

**Answer to Caitlin's question:** the wide track at Balme was not always there. In 1952 and 1970 there are only narrow paths (plus the 1970 lift line). The wide switchback track is present by 2004. The photos don't show when between 1970 and 2004 it was cut, because 1980 to 1995 has no coverage here. The timeline file has candidate events in that window (1972 and 1982 tows near the col, the 1990 tows, the 1992 Autannes chairlift, S84, S116), but no source yet says when or why the track was built: **gap**.

## Not yet done

- Track width: visibly much wider than the old paths, but not measured. A measurement needs the 25 cm photo and LiDAR cross-sections.
- The Swiss side (swisstopo historical imagery, LUBIS) is not covered here.
- Fetch 2008 and 2020 to narrow when the zigzag footpaths appeared.

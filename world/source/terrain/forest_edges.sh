#!/bin/bash
# Forest and scrub outlines by date, cut to the core box (8 x 8 km around the col, UTM 32N).
# Method A (Caitlin, 2026-12-02): we only use outlines the publishers already drew. No tracing.
#   1863  IGN BD CARTO Etat-major, Haute-Savoie (S236). French side only. Theme EM9.x = forest (S273).
#   today IGN OCS GE 2023 (S183): CS2.1.1.x trees, CS2.1.2 shrubs. swissTLM3D 2026-02 (S182): Wald, Wald offen, Gebueschwald.
# Output: world/source/dem-raw/landcover/forest_core.gpkg (gitignored raw folder), one layer per source.
set -e
cd "$(dirname "$0")/../dem-raw/landcover"
BOX="338911 5092980 346911 5100980"   # core_10m grid, same as export_heights.py
OUT=forest_core.gpkg
rm -f $OUT

EM=$(find fr_em -path "*NIVEAU4*" -name "C_1_1_OCS_ANCIEN.shp")
OCS=$(find fr -name "OCCUPATION_SOL.gpkg")
TLM=ch/swissTLM3D_TLM_BODENBEDECKUNG_WEST.shp

ogr2ogr -f GPKG $OUT "$EM" -nln em1863 -t_srs EPSG:32632 -clipdst $BOX -nlt MULTIPOLYGON \
  -where "THEME LIKE 'EM9.%'"
ogr2ogr -f GPKG -update $OUT "$OCS" -nln ocs2023 -t_srs EPSG:32632 -clipdst $BOX -nlt MULTIPOLYGON \
  -where "code_cs LIKE 'CS2.1.1%' OR code_cs = 'CS2.1.2'"
ogr2ogr -f GPKG -update $OUT "$TLM" -nln tlm2026 -t_srs EPSG:32632 -clipdst $BOX -nlt MULTIPOLYGON -dim XY \
  -where "OBJEKTART IN ('Wald', 'Wald offen', 'Gebueschwald')"
ogrinfo -q $OUT

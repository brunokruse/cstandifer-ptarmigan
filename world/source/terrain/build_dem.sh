#!/bin/sh
# Builds the Col de Balme height grids from the raw downloads in world/source/dem-raw/.
# Output: world/source/dem-raw/work/core_10m.tif and backdrop_20m.tif, both in UTM 32N (EPSG:32632).
# Sources and licenses: research/findings/2026-11-29-terrain-data-sources.md
#   swissALTI3D 2024, 2 m (Swiss side), IGN RGE ALTI 5 m edition 2020-10-15 (French side),
#   Copernicus GLO-30 (fills the gaps and the far backdrop; includes trees and buildings).
set -e
cd "$(dirname "$0")/../dem-raw"
mkdir -p work

# Origin of the scene: Col de Balme pass (OpenStreetMap, 46.02637 N, 6.97029 E) in UTM 32N, meters.
OX=342911
OY=5098980

# Core box around the bird's range (Balme to the Glacier du Tour moraines), meters from the origin.
CX0=$((OX-4000)); CX1=$((OX+4000)); CY0=$((OY-6000)); CY1=$((OY+2000))
# Backdrop box: reaches Mont Blanc (about 21 km south) and the Aiguilles Rouges.
BX0=$((OX-20000)); BX1=$((OX+16000)); BY0=$((OY-25000)); BY1=$((OY+11000))

find ign -name '*.asc' > work/ign_list.txt
gdalbuildvrt -q -a_srs EPSG:2154 -srcnodata -99999 -vrtnodata -99999 -input_file_list work/ign_list.txt work/ign.vrt
gdalbuildvrt -q -srcnodata -9999 -vrtnodata -9999 work/swiss.vrt swiss/*.tif
gdalbuildvrt -q work/cop.vrt copernicus/*.tif

W="-t_srs EPSG:32632 -r bilinear -overwrite -q -dstnodata -32768 -ot Float32"
# Core at 5 m: Copernicus first, then swisstopo, then IGN on top.
# IGN goes last because swissALTI3D border tiles also hold values over France, and there they
# are smoother than IGN (checked on a hillshade, 2026-11-29). IGN has no values in Switzerland.
gdalwarp $W -te $CX0 $CY0 $CX1 $CY1 -tr 5 5 work/cop.vrt work/core_cop.tif
gdalwarp $W -te $CX0 $CY0 $CX1 $CY1 -tr 5 5 work/ign.vrt work/core_ign.tif
gdalwarp $W -te $CX0 $CY0 $CX1 $CY1 -tr 5 5 work/swiss.vrt work/core_swiss.tif
gdalbuildvrt -q -srcnodata -32768 work/core_stack.vrt work/core_cop.tif work/core_swiss.tif work/core_ign.tif
gdal_translate -q work/core_stack.vrt work/core_5m.tif
# Source map: 1 Copernicus, 2 IGN, 3 swisstopo (for the methods note and for checking seams).
gdal_calc --quiet --overwrite --hideNoData -A work/core_ign.tif -B work/core_swiss.tif --outfile work/core_source.tif --type Byte \
  --calc "where(A>-1000,2,where(B>-1000,3,1))"
gdalwarp -q -overwrite -r average -tr 10 10 work/core_5m.tif work/core_10m.tif
# Backdrop at 20 m: Copernicus first, then IGN on top for the French side of the massif
# (Mont Blanc, Verte, Drus are all in IGN). IGN is averaged down from 5 m, not interpolated.
gdalwarp $W -te $BX0 $BY0 $BX1 $BY1 -tr 20 20 work/cop.vrt work/back_cop.tif
gdalwarp -t_srs EPSG:32632 -r average -overwrite -q -dstnodata -32768 -ot Float32 -te $BX0 $BY0 $BX1 $BY1 -tr 20 20 work/ign.vrt work/back_ign.tif
gdalbuildvrt -q -srcnodata -32768 work/back_stack.vrt work/back_cop.tif work/back_ign.tif
gdal_translate -q work/back_stack.vrt work/backdrop_20m.tif
echo "origin $OX $OY" > work/origin.txt
gdalinfo -stats work/core_10m.tif | grep -E "Size is|STATISTICS_(MIN|MAX)"
gdalinfo -stats work/backdrop_20m.tif | grep -E "Size is|STATISTICS_(MIN|MAX)"

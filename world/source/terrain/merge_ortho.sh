#!/bin/sh
# Merges the aerial photos by country: IGN BD ORTHO where IGN has elevation data (France),
# swisstopo SWISSIMAGE elsewhere. Writes JPEG textures for Blender and the browser test.
# Inputs come from the WMS fetch in world/source/dem-raw/ortho/ (see sources in the preview page).
set -e
cd "$(dirname "$0")/../dem-raw"
O=ortho
# France mask at each texture's grid, from the IGN elevation coverage
gdalwarp -q -overwrite -tr 2 2 -te 338911 5092980 346911 5100980 -r near work/core_ign.tif $O/mask_core.tif
gdalwarp -q -overwrite -tr 10 10 -te 322911 5073980 358911 5109980 -r near work/back_ign.tif $O/mask_back.tif
for k in core back; do
  if [ $k = core ]; then r=2m; else r=10m; fi
  for b in 1 2 3; do
    gdal_calc --quiet --overwrite --hideNoData -A $O/mask_$k.tif -B $O/${k}_ign_$r.tif --B_band=$b -C $O/${k}_swiss_$r.tif --C_band=$b \
      --type Byte --outfile $O/${k}_b$b.tif --calc "where(A>-1000,B,C)"
  done
  gdal_merge.py -q -separate -o $O/${k}_rgb.tif $O/${k}_b1.tif $O/${k}_b2.tif $O/${k}_b3.tif 2>/dev/null || \
    gdalbuildvrt -q -separate $O/${k}_rgb.vrt $O/${k}_b1.tif $O/${k}_b2.tif $O/${k}_b3.tif
  src=$O/${k}_rgb.tif; [ -f $src ] || src=$O/${k}_rgb.vrt
  gdal_translate -q -of JPEG -co QUALITY=90 $src $O/${k}_ortho.jpg
done
ls -la $O/*_ortho.jpg

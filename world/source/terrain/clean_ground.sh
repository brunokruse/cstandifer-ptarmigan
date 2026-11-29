#!/bin/sh
# Option A (Caitlin, 2026-11-29): the base ground carries no human features. Trails, tracks, buildings and
# lift stations are cut out of the elevation and the aerial photos using the buffered OpenStreetMap mask
# (human_features.py), and the holes are filled smoothly from the surrounding ground.
# Inputs: dem-raw/lidar/near_50cm.tif, dem-raw/work/core_5m.tif, dem-raw/ortho/near_rgb.tif, core_rgb.tif
# Outputs (git-ignored): dem-raw/clean/*.tif
set -e
HERE="$(cd "$(dirname "$0")" && pwd)"
cd "$HERE/../dem-raw"
mkdir -p clean
M=work/human_mask.geojson

clean_dem () { # src dst res coarse te...
  src=$1; dst=$2; res=$3; coarse=$4; shift 4
  gdal_rasterize -q -burn 1 -init 0 -ot Byte -at -tr $res $res -te "$@" $M clean/mask_tmp.tif
  gdal_rasterize -q -burn 1 -at work/extra_mask.geojson clean/mask_tmp.tif
  python3 "$HERE/fill_dem.py" $src clean/mask_tmp.tif $dst $coarse
}

clean_rgb () { # src dst res coarse paint te...
  src=$1; dst=$2; res=$3; coarse=$4; paint=$5; shift 5
  gdal_rasterize -q -burn 1 -init 0 -ot Byte -at -tr $res $res -te "$@" $M clean/mask_rgb.tif
  gdal_rasterize -q -burn 1 -at work/extra_mask.geojson clean/mask_rgb.tif
  # base colour from the land's shape (neutral_paint.py), so large removed areas such as lift stations
  # don't become one flat smear of the gravel and roofs around them
  python3 "$HERE/fill_photo.py" $src clean/mask_rgb.tif $dst $coarse - $paint
}

NEAR="341661 5097480 344161 5099980"
CORE="338911 5092980 346911 5100980"
clean_dem lidar/near_50cm.tif clean/near_50cm.tif 0.5 4 $NEAR
clean_dem work/core_5m.tif clean/core_5m.tif 5 20 $CORE
python3 "$HERE/neutral_paint.py" clean/near_50cm.tif clean/neutral_near.tif 0.25 $NEAR
python3 "$HERE/neutral_paint.py" clean/core_5m.tif clean/neutral_core.tif 2 $CORE
clean_rgb ortho/near_rgb.tif clean/near_rgb_h.tif 0.25 2 clean/neutral_near.tif $NEAR
clean_rgb ortho/core_rgb.tif clean/core_rgb_h.tif 2 10 clean/neutral_core.tif $CORE

# Option 1 (2026-11-29): glaciers and forest are painted neutral (filled from the ground around them),
# because they change by year and come back as layers. Mask from nature_mask.py.
paint_nature () { # src dst res kind paint te...
  src=$1; dst=$2; res=$3; kind=$4; paint=$5; shift 5
  gdal_rasterize -q -burn 1 -init 0 -ot Byte -at -tr $res $res -te "$@" -where "kind='$kind'" work/nature_mask.geojson clean/mask_nature.tif
  python3 "$HERE/fill_photo.py" $src clean/mask_nature.tif $dst 10 - $paint
}
# Neutral ground painted from the land's shape (neutral_paint.py, made above): rock, scree and meadow by slope and height.
paint_nature clean/near_rgb_h.tif clean/near_rgb_g.tif 0.25 glacier clean/neutral_near.tif $NEAR
paint_nature clean/near_rgb_g.tif clean/near_rgb_f.tif 0.25 forest clean/neutral_near.tif $NEAR
paint_nature clean/near_rgb_f.tif clean/near_rgb.tif 0.25 scrub clean/neutral_near.tif $NEAR
paint_nature clean/core_rgb_h.tif clean/core_rgb_g.tif 2 glacier clean/neutral_core.tif $CORE
paint_nature clean/core_rgb_g.tif clean/core_rgb_f.tif 2 forest clean/neutral_core.tif $CORE
paint_nature clean/core_rgb_f.tif clean/core_rgb.tif 2 scrub clean/neutral_core.tif $CORE

# Map of what was changed, shipped with the terrain so nothing filled looks measured:
# 0 untouched, 1 today's human feature removed, 2 glacier painted neutral, 3 forest painted neutral, 4 scrub painted neutral
label_map () { # dst res te...
  dst=$1; res=$2; shift 2
  gdal_rasterize -q -init 0 -ot Byte -at -tr $res $res -te "$@" -burn 4 -where "kind='scrub'" work/nature_mask.geojson $dst
  gdal_rasterize -q -burn 3 -at -where "kind='forest'" work/nature_mask.geojson $dst
  gdal_rasterize -q -burn 2 -at -where "kind='glacier'" work/nature_mask.geojson $dst
  gdal_rasterize -q -burn 1 -at $M $dst
  gdal_rasterize -q -burn 1 -at work/extra_mask.geojson $dst
}
label_map clean/changes_near_1m.tif 1 $NEAR
label_map clean/changes_core_10m.tif 10 $CORE
ls -la clean/

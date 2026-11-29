#!/bin/sh
# Turns the cleaned grids and photos (clean_ground.sh) into the files build_terrain.py and export_heights.py read:
# dem-raw/build/{near_2m,near_1m,core_10m,far_40m}.bin (float32, rows north to south) and {near,core,far}_tex.jpg
set -e
HERE="$(cd "$(dirname "$0")" && pwd)"
cd "$HERE/../dem-raw"
mkdir -p build
gdalwarp -q -overwrite -r average -tr 2 2 clean/near_50cm.tif build/near_2m.tif
gdalwarp -q -overwrite -r average -tr 1 1 clean/near_50cm.tif build/near_1m.tif
gdalwarp -q -overwrite -r average -tr 10 10 clean/core_5m.tif build/core_10m.tif
gdalwarp -q -overwrite -r average -tr 40 40 work/backdrop_20m.tif build/far_40m.tif
for f in near_2m near_1m core_10m far_40m; do gdal_translate -q -of ENVI -ot Float32 build/$f.tif build/$f.bin; done
# Far photo: fill the strip neither IGN nor swisstopo covers (Italy, near-black pixels) from the ground around it
python3 - <<'PY'
import subprocess, numpy as np
subprocess.run(["gdal_translate", "-q", "-of", "ENVI", "-co", "INTERLEAVE=BSQ", "ortho/back_rgb.tif", "build/back.bin"], check=True)
a = np.fromfile("build/back.bin", "u1").reshape(3, 3600, 3600)
dark = (a.astype(int).sum(0) < 24).astype(np.uint8)
dark.tofile("build/dark.bin")
open("build/dark.hdr", "w").write("ENVI\nsamples = 3600\nlines = 3600\nbands = 1\ndata type = 1\ninterleave = bsq\nbyte order = 0\n")
print("dark share", round(float(dark.mean()), 3))
PY
gdal_translate -q -a_srs EPSG:32632 -a_ullr 322911 5109980 358911 5073980 build/dark.bin build/dark.tif
# Italy has no IGN or swisstopo photo: paint it neutral from the land shape (barely visible from Balme)
python3 "$HERE/neutral_paint.py" work/backdrop_20m.tif build/neutral_far.tif 10 322911 5073980 358911 5109980
python3 "$HERE/fill_photo.py" ortho/back_rgb.tif build/dark.tif build/far_rgb_d.tif 100 - build/neutral_far.tif
# Home glaciers in full on the far level too (no straight seam at the core edge), from nature_mask.py
gdal_rasterize -q -burn 1 -init 0 -ot Byte -at -tr 10 10 -te 322911 5073980 358911 5109980 work/home_glaciers.geojson build/home_gl.tif
python3 "$HERE/fill_photo.py" build/far_rgb_d.tif build/home_gl.tif build/far_rgb.tif 100 - build/neutral_far.tif
python3 - <<'PY'
import subprocess
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
for src, dst, size in (("clean/near_rgb.tif", "build/near_tex.jpg", 8192), ("clean/core_rgb.tif", "build/core_tex.jpg", 4096),
                       ("build/far_rgb.tif", "build/far_tex.jpg", 4096)):
    subprocess.run(["gdal_translate", "-q", "-of", "PNG", src, "build/tmp.png"], check=True)
    Image.open("build/tmp.png").convert("RGB").resize((size, size), Image.LANCZOS).save(dst, quality=88)
    print("wrote", dst)
PY

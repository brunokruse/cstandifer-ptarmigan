# Fills the masked human features in an aerial photo so the fill keeps the look of the ground around it:
# a smooth colour base (filled at coarse resolution with GDAL) plus fine grain borrowed from nearby
# unmasked ground. Usage: python3 fill_photo.py <in_rgb.tif> <mask.tif (1 = fill)> <out_rgb.tif> <coarse_m>
import os, subprocess, sys, tempfile
import numpy as np
from PIL import Image, ImageFilter
Image.MAX_IMAGE_PIXELS = None

src, maskf, out, coarse = sys.argv[1], sys.argv[2], sys.argv[3], float(sys.argv[4])
maxd = sys.argv[5] if len(sys.argv) > 5 and sys.argv[5] != "-" else "60"
# optional 6th argument "R,G,B": paint the hole this flat neutral colour (plus grain) instead of filling from around it
# optional 6th argument: an RGB raster on the same grid (from neutral_paint.py) to use as the base instead
paint = sys.argv[6] if len(sys.argv) > 6 else None
flat = None
tmp = tempfile.mkdtemp()

def read(path, band=1):
    p = os.path.join(tmp, "r.bin")
    subprocess.run(["gdal_translate", "-q", "-of", "ENVI", "-b", str(band), path, p], check=True)
    info = subprocess.run(["gdalinfo", path], capture_output=True, text=True).stdout
    w, h = [int(v) for v in info.split("Size is ")[1].split("\n")[0].split(", ")]
    return np.fromfile(p, "u1").reshape(h, w)

mask = read(maskf) > 0
h, w = mask.shape
_info = subprocess.run(["gdalinfo", src], capture_output=True, text=True).stdout
pixel_m = float(_info.split("Pixel Size = (")[1].split(",")[0])
shift_px = max(1, int(round(20 / pixel_m)))      # borrow grain from ground about 20 m away, whatever the resolution
soft = np.asarray(Image.fromarray((mask * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(4)), np.float32) / 255
soft = np.maximum(soft, mask)
bands = []
for b in (1, 2, 3):
    img = read(src, b)
    # 1. smooth base: blank the mask, average down to the coarse grid, fill holes, bring back up
    hp = os.path.join(tmp, "holes.tif"); cp = os.path.join(tmp, "coarse.tif"); fp = os.path.join(tmp, "filled.tif")
    subprocess.run(["gdal_translate", "-q", "-b", str(b), "-a_nodata", "0", src, hp], check=True)
    hm = os.path.join(tmp, "holes_m.tif")
    subprocess.run(["gdal_calc", "--quiet", "--overwrite", "--hideNoData", "-A", hp, "-B", maskf, "--outfile", hm,
                    "--NoDataValue=0", "--type", "Byte", "--calc", "where(B>0,0,maximum(A,1))"], check=True)
    subprocess.run(["gdalwarp", "-q", "-overwrite", "-tr", str(coarse), str(coarse), "-r", "average",
                    "-srcnodata", "0", "-dstnodata", "0", hm, cp], check=True)
    if os.path.exists(fp):
        os.remove(fp)
    subprocess.run(["gdal_fillnodata", "-q", "-md", maxd, "-si", "2", cp, fp], check=True)
    if paint:
        base = read(paint, b).astype(np.float32)
    else:
        base = read(fp)
        base = np.asarray(Image.fromarray(base).resize((w, h), Image.BILINEAR), np.float32)
    # 2. grain: high-frequency detail from ground about 20 m away
    f = img.astype(np.float32)
    hf = f - np.asarray(Image.fromarray(img).filter(ImageFilter.GaussianBlur(6)), np.float32)
    shifted = np.roll(np.roll(hf, shift_px, axis=0), shift_px, axis=1)
    smask = np.roll(np.roll(mask, shift_px, axis=0), shift_px, axis=1)
    shifted[smask] = 0
    shifted = np.clip(shifted, -40, 40)   # keep borrowed grain from bringing in bright snow or dark shadow edges
    fill = np.clip(base + shifted, 0, 255)
    bands.append((f * (1 - soft) + fill * soft).astype(np.uint8))
    print("band", b, "done", flush=True)

stack = os.path.join(tmp, "stack.raw")
np.stack(bands).tofile(stack)
hdr = open(os.path.join(tmp, "stack.hdr"), "w")
hdr.write(f"ENVI\nsamples = {w}\nlines = {h}\nbands = 3\ndata type = 1\ninterleave = bsq\nbyte order = 0\nheader offset = 0\n")
hdr.close()
subprocess.run(["gdal_translate", "-q", "-of", "GTiff", "-co", "COMPRESS=DEFLATE", stack, os.path.join(tmp, "plain.tif")], check=True)
# copy georeferencing from the source
info = subprocess.run(["gdalinfo", src], capture_output=True, text=True).stdout
ox, oy = [float(v) for v in info.split("Origin = (")[1].split(")")[0].split(",")]
px = float(info.split("Pixel Size = (")[1].split(",")[0])
if os.path.exists(out):
    os.remove(out)
subprocess.run(["gdal_translate", "-q", "-a_srs", "EPSG:32632", "-a_ullr", str(ox), str(oy), str(ox + w * px), str(oy - h * px),
                "-co", "COMPRESS=DEFLATE", os.path.join(tmp, "plain.tif"), out], check=True)
print("wrote", out)

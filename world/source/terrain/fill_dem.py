# Fills masked human cuts (tracks, pads, terraces) in an elevation grid so the filled ground looks natural:
# a smooth surface filled at coarse resolution, plus fine natural relief borrowed from ground about 20 m away.
# Usage: python3 fill_dem.py <in_dem.tif> <mask.tif (1 = fill)> <out_dem.tif> <coarse_m>
import os, subprocess, sys, tempfile
import numpy as np
from PIL import Image, ImageFilter

src, maskf, out, coarse = sys.argv[1], sys.argv[2], sys.argv[3], float(sys.argv[4])
tmp = tempfile.mkdtemp()

def info(path):
    s = subprocess.run(["gdalinfo", path], capture_output=True, text=True).stdout
    w, h = [int(v) for v in s.split("Size is ")[1].split("\n")[0].split(", ")]
    ox, oy = [float(v) for v in s.split("Origin = (")[1].split(")")[0].split(",")]
    px = float(s.split("Pixel Size = (")[1].split(",")[0])
    return w, h, ox, oy, px

def read(path, dtype):
    p = os.path.join(tmp, "r.bin")
    subprocess.run(["gdal_translate", "-q", "-of", "ENVI", "-ot", "Float32" if dtype == "<f4" else "Byte", path, p], check=True)
    w, h, *_ = info(path)
    return np.fromfile(p, dtype).reshape(h, w)

w, h, ox, oy, px = info(src)
dem = read(src, "<f4"); mask = read(maskf, "u1") > 0
holes = os.path.join(tmp, "holes.tif"); coarse_t = os.path.join(tmp, "coarse.tif"); filled = os.path.join(tmp, "filled.tif")
subprocess.run(["gdal_calc", "--quiet", "--overwrite", "--hideNoData", "-A", src, "-B", maskf, "--outfile", holes,
                "--NoDataValue=-9999", "--type", "Float32", "--calc", "where(B>0,-9999,A)"], check=True)
subprocess.run(["gdalwarp", "-q", "-overwrite", "-tr", str(coarse), str(coarse), "-r", "average", "-srcnodata", "-9999",
                "-dstnodata", "-9999", holes, coarse_t], check=True)
subprocess.run(["gdal_fillnodata", "-q", "-md", "80", "-si", "3", coarse_t, filled], check=True)
cw, ch, cox, coy, cpx = info(filled)
base_c = read(filled, "<f4")
# bilinear upsample of the coarse surface onto the fine grid
ys = (np.arange(h) + 0.5) * px / cpx - 0.5; xs = (np.arange(w) + 0.5) * px / cpx - 0.5
y0 = np.clip(np.floor(ys).astype(int), 0, ch - 2); x0 = np.clip(np.floor(xs).astype(int), 0, cw - 2)
fy = np.clip(ys - y0, 0, 1)[:, None]; fx = np.clip(xs - x0, 0, 1)[None, :]
base = (base_c[y0][:, x0] * (1 - fy) * (1 - fx) + base_c[y0][:, x0 + 1] * (1 - fy) * fx +
        base_c[y0 + 1][:, x0] * fy * (1 - fx) + base_c[y0 + 1][:, x0 + 1] * fy * fx)
# natural micro-relief from nearby unmasked ground (detrended)
k = max(1, int(round(4 / px)))
def box(a, r):
    """Mean over a (2r+1) square window, using a summed-area table (works on float grids)."""
    p = np.pad(a, r + 1, mode="edge").astype(np.float64)
    c = p.cumsum(0).cumsum(1)
    n = 2 * r + 1
    s = c[n:, n:] - c[:-n, n:] - c[n:, :-n] + c[:-n, :-n]
    return (s / (n * n))[:a.shape[0], :a.shape[1]].astype(np.float32)
smooth = box(dem, k)
hf = dem - smooth
sh = int(round(20 / px))
hf_s = np.roll(np.roll(hf, sh, 0), sh, 1); m_s = np.roll(np.roll(mask, sh, 0), sh, 1)
hf_s[m_s] = 0
hf_s = np.clip(hf_s, -1.0, 1.0)
fill = base + hf_s
soft = np.asarray(Image.fromarray((mask * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(max(1, 3 / px))), np.float32) / 255
soft = np.maximum(soft, mask)
res = (dem * (1 - soft) + fill * soft).astype(np.float32)
raw = os.path.join(tmp, "res.bin"); res.tofile(raw)
open(os.path.join(tmp, "res.hdr"), "w").write(f"ENVI\nsamples = {w}\nlines = {h}\nbands = 1\ndata type = 4\ninterleave = bsq\nbyte order = 0\nheader offset = 0\n")
if os.path.exists(out):
    os.remove(out)
subprocess.run(["gdal_translate", "-q", "-a_srs", "EPSG:32632", "-a_ullr", str(ox), str(oy), str(ox + w * px), str(oy - h * px),
                "-a_nodata", "-9999", "-co", "COMPRESS=DEFLATE", raw, out], check=True)
print("wrote", out)

# Paints a neutral ground colour from the shape of the land, for areas whose real look changes by year
# (glaciers and forest, option 1, 2026-11-29). A LOOK, not data: steep ground is rock, gentle high ground is
# grey scree and moraine, gentle low ground is dull meadow, with noise so it isn't flat.
# Usage: python3 neutral_paint.py <dem.tif> <out_rgb.tif> <res_m> <xmin> <ymin> <xmax> <ymax>
import os, subprocess, sys, tempfile
import numpy as np

dem, out, res = sys.argv[1], sys.argv[2], float(sys.argv[3])
te = sys.argv[4:8]
tmp = tempfile.mkdtemp()
d = os.path.join(tmp, "d.tif")
subprocess.run(["gdalwarp", "-q", "-overwrite", "-r", "bilinear", "-tr", str(res), str(res), "-te", *te, dem, d], check=True)
subprocess.run(["gdal_translate", "-q", "-of", "ENVI", "-ot", "Float32", d, os.path.join(tmp, "d.bin")], check=True)
s = subprocess.run(["gdalinfo", d], capture_output=True, text=True).stdout
w, h = [int(v) for v in s.split("Size is ")[1].split("\n")[0].split(", ")]
z = np.fromfile(os.path.join(tmp, "d.bin"), "<f4").reshape(h, w)
gy, gx = np.gradient(z, res)
slope = np.degrees(np.arctan(np.hypot(gx, gy)))
rng = np.random.default_rng(7)
# smooth-ish noise at a few scales, so colour varies like real ground
noise = np.zeros((h, w), np.float32)
for cell in (64, 16, 4):
    c = rng.standard_normal((h // cell + 2, w // cell + 2)).astype(np.float32)
    up = np.kron(c, np.ones((cell, cell), np.float32))[:h, :w]
    noise += up / (cell ** 0.3)
noise = noise / (np.abs(noise).max() + 1e-6)
MEADOW = np.array([104, 108, 66], np.float32)
SCREE = np.array([138, 132, 122], np.float32)
ROCK = np.array([96, 92, 88], np.float32)
t_high = np.clip((z - 2100) / 500, 0, 1)[..., None]
col = MEADOW * (1 - t_high) + SCREE * t_high
t_rock = np.clip((slope - 32) / 12, 0, 1)[..., None]
col = col * (1 - t_rock) + ROCK * t_rock
col = col * (1 + 0.12 * noise[..., None])
rgb = np.clip(col, 0, 255).astype(np.uint8).transpose(2, 0, 1)
rgb.tofile(os.path.join(tmp, "o.bin"))
open(os.path.join(tmp, "o.hdr"), "w").write(f"ENVI\nsamples = {w}\nlines = {h}\nbands = 3\ndata type = 1\ninterleave = bsq\nbyte order = 0\n")
if os.path.exists(out):
    os.remove(out)
subprocess.run(["gdal_translate", "-q", "-a_srs", "EPSG:32632", "-a_ullr", te[0], te[3], te[2], te[1], "-co", "COMPRESS=DEFLATE",
                os.path.join(tmp, "o.bin"), out], check=True)
print("wrote", out)

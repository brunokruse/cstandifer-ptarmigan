# Writes the changes masks as small lossless PNGs for the browser (web/src/ground-detail.js reads them to keep
# grass, flowers and stones off today's tracks and off the glacier, forest and scrub areas painted neutral).
# Same values as the .u8 files: 0 untouched, 1 human feature removed, 2 glacier, 3 forest, 4 scrub (see info.json).
# Run from the project folder: python3 world/source/terrain/export_mask_png.py
import numpy as np
from PIL import Image

OUT = "world/exports/terrain_heights"
for name, cells in (("changes_near_1m", 2500), ("changes_core_10m", 800)):
    values = np.fromfile(f"{OUT}/{name}.u8", np.uint8).reshape(cells, cells)
    Image.fromarray(values).save(f"{OUT}/{name}.png", optimize=True)
    print(name, "written")

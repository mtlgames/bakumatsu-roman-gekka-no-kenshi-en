"""boxsheet.py: the How to Play text box of each distinct frame in a snapshot folder, stacked at 2x.

    python neogeo/boxsheet.py DIR OUT.png
"""
import glob
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

BOX = (0, 172, 320, 216)  # the 2-line text box at the bottom of the How to Play screen
d, out = sys.argv[1], sys.argv[2]
crops, prev = [], None
for f in sorted(glob.glob(os.path.join(d, "f*.png"))):
    im = Image.open(f).convert("RGB")
    c = im.crop(BOX)
    a = np.asarray(c).astype(int)
    if prev is not None and np.abs(a - prev).mean() < 2:
        continue
    prev = a
    crops.append((os.path.basename(f), c))
w, h = (BOX[2] - BOX[0]) * 2, (BOX[3] - BOX[1]) * 2
sheet = Image.new("RGB", (w, len(crops) * (h + 12)), (40, 40, 40))
dr = ImageDraw.Draw(sheet)
for k, (name, c) in enumerate(crops):
    sheet.paste(c.resize((w, h), Image.NEAREST), (0, k * (h + 12) + 12))
    dr.text((2, k * (h + 12)), name, fill=(255, 255, 0))
sheet.save(out)
print(len(crops), "distinct boxes ->", out)

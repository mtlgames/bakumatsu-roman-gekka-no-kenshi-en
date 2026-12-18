"""sheet.py: contact sheet of a folder of MAME snapshots.

    python neogeo/sheet.py DIR OUT.png [COLS] [FIRST LAST]
"""
import glob
import os
import sys

from PIL import Image, ImageDraw

d, out = sys.argv[1], sys.argv[2]
cols = int(sys.argv[3]) if len(sys.argv) > 3 else 6
fs = sorted(glob.glob(os.path.join(d, "*.png")))
if len(sys.argv) > 5:
    fs = fs[int(sys.argv[4]):int(sys.argv[5])]
w, h = Image.open(fs[0]).size
sc = 0.5 if len(fs) > 24 else 1
tw, th = int(w * sc), int(h * sc)
rows = (len(fs) + cols - 1) // cols
im = Image.new("RGB", (cols * tw, rows * (th + 12)), (40, 40, 40))
dr = ImageDraw.Draw(im)
for k, f in enumerate(fs):
    r, c = divmod(k, cols)
    im.paste(Image.open(f).convert("RGB").resize((tw, th)), (c * tw, r * (th + 12) + 12))
    dr.text((c * tw + 2, r * (th + 12)), os.path.basename(f), fill=(255, 255, 0))
im.save(out)
print(len(fs), im.size)

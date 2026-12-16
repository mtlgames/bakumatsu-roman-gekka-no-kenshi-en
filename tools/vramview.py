"""Render a PS1 VRAM dump (1024x512 16-bit) for graphics recon.

  python tools/vramview.py DUMP.vram.bin OUT.png                       # 15-bit direct view
  python tools/vramview.py DUMP.vram.bin OUT.png --4bpp X,Y,W,H [--clut CX,CY] [--zoom 2]
  python tools/vramview.py DUMP.vram.bin OUT.png --8bpp X,Y,W,H [--clut CX,CY]

X/W are in VRAM 16-bit units; a 4bpp region shows 4 px per unit, 8bpp 2 px. Without --clut, greyscale.
"""
import argparse
import numpy as np
from PIL import Image


def load(path):
    return np.fromfile(path, dtype="<u2").reshape(512, 1024)


def to_rgb(v):
    r = (v & 31) << 3
    g = ((v >> 5) & 31) << 3
    b = ((v >> 10) & 31) << 3
    return np.stack([r, g, b], -1).astype(np.uint8)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("dump")
    ap.add_argument("out")
    ap.add_argument("--4bpp", dest="b4")
    ap.add_argument("--8bpp", dest="b8")
    ap.add_argument("--clut")
    ap.add_argument("--zoom", type=int, default=1)
    a = ap.parse_args()
    v = load(a.dump)
    if a.b4 or a.b8:
        x, y, w, h = map(int, (a.b4 or a.b8).split(","))
        reg = v[y:y + h, x:x + w]
        if a.b4:
            idx = np.stack([(reg >> s) & 15 for s in (0, 4, 8, 12)], -1).reshape(h, w * 4)
            n = 16
        else:
            idx = np.stack([reg & 255, reg >> 8], -1).reshape(h, w * 2)
            n = 256
        if a.clut:
            cx, cy = map(int, a.clut.split(","))
            pal = to_rgb(v[cy, cx:cx + n])
            img = pal[idx]
        else:
            img = (idx * (255 // (n - 1))).astype(np.uint8)
    else:
        img = to_rgb(v)
    im = Image.fromarray(img)
    if a.zoom > 1:
        im = im.resize((im.width * a.zoom, im.height * a.zoom), Image.NEAREST)
    im.save(a.out)


if __name__ == "__main__":
    main()

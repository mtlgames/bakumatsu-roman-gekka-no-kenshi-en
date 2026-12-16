"""pieces.py: find the word pieces of a menu word-piece sheet (docs/re/graphics.md G3-G5) and where their rects are
defined. Pieces = ink runs in each 16-px row band, split at column gaps of GAP px or more.

  python -X utf8 tools/pieces.py GKK_096_g00_7F_00A0D4 [--band 16] [--gap 6] [--find FILE..]

--find searches files for each piece's rect as bytes (u, v, w, h) or halfwords, with a slack of 2 px on u and w,
and prints hits clustered by file offset (a table shows as many hits a fixed stride apart).
"""
import argparse
import os
import struct
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(os.path.join(ROOT, "tools"))
import gfx  # noqa: E402
import tim  # noqa: E402


def pieces(name, band=16, gap=6):
    arc, fn, off, _ = gfx.locate(name)
    t = tim.parse(open(os.path.join(gfx.OVL, arc, fn), "rb").read(), off)
    idx = gfx.indices(t)
    out = []
    for y in range(0, idx.shape[0], band):
        cols = (idx[y:y + band] != 0).any(axis=0)
        x = 0
        while x < len(cols):
            if not cols[x]:
                x += 1
                continue
            x0, run = x, 0
            while x < len(cols) and run < gap:
                run = 0 if cols[x] else run + 1
                x += 1
            out.append((x0, y, x - run - x0, band))
    return out


def find(ps, files):
    for path in files:
        d = open(path, "rb").read()
        hits = []
        for (u, v, w, h) in ps:
            for du in range(-2, 3):
                for dw in range(-2, 5):
                    for pat in (bytes([u + du & 255, v, w + dw & 255, h]),
                                struct.pack("<4H", u + du & 0xFFFF, v, w + dw & 0xFFFF, h)):
                        o = d.find(pat)
                        while o >= 0:
                            hits.append((o, (u, v, w, h), len(pat)))
                            o = d.find(pat, o + 1)
        hits.sort()
        print(f"{path}: {len(hits)} hits")
        for o, p, n in hits[:80]:
            print(f"  {o:#07x} {n}B {p}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("name")
    ap.add_argument("--band", type=int, default=16)
    ap.add_argument("--gap", type=int, default=6)
    ap.add_argument("--find", nargs="*")
    a = ap.parse_args()
    ps = pieces(a.name, a.band, a.gap)
    for p in ps:
        print("%d,%d,%d,%d" % p)
    if a.find:
        find(ps, a.find)


if __name__ == "__main__":
    main()

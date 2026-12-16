"""inkspan.py: ink extents of a redrawn sheet, row band by row band (to set word-piece record widths).

    python -X utf8 tools/inkspan.py PNG Y H [Y H ..] [--gap 4]

Per band (y, h): the first and last inked column, and each run of inked columns separated by >= --gap empty
columns (= the words), as `x0-x1 (w)`. Index 0 counts as empty.
"""
import argparse
import sys

import numpy as np
from PIL import Image


def spans(band, gap):
    cols = np.flatnonzero(band.any(axis=0))
    if not len(cols):
        return []
    out, start, prev = [], cols[0], cols[0]
    for c in cols[1:]:
        if c - prev > gap:
            out.append((start, prev))
            start = c
        prev = c
    out.append((start, prev))
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("png")
    ap.add_argument("bands", nargs="+", type=int)
    ap.add_argument("--gap", type=int, default=4)
    a = ap.parse_args()
    idx = np.array(Image.open(a.png))
    for y, h in zip(a.bands[::2], a.bands[1::2]):
        s = spans(idx[y:y + h] != 0, a.gap)
        print(f"y {y} h {h}: " + "  ".join(f"{x0}-{x1} ({x1 - x0 + 1})" for x0, x1 in s))
    return 0


if __name__ == "__main__":
    sys.exit(main())

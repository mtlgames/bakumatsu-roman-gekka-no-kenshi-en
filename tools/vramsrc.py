"""Find where a VRAM rectangle's pixels come from: search raw files for its rows.

  python tools/vramsrc.py DUMP.vram.bin X,Y,W,H FILE_OR_DIR..

For each file, looks for the rect's most distinctive rows (>= 12 distinct bytes) as raw bytes and reports
hits with the implied row stride (consecutive rows found at a constant distance = uncompressed image data).
"""
import os
import sys
import numpy as np


def main():
    dump, rect = sys.argv[1], sys.argv[2]
    x, y, w, h = map(int, rect.split(","))
    v = np.fromfile(dump, dtype="<u2").reshape(512, 1024)
    rows = [v[y + i, x:x + w].tobytes() for i in range(h)]
    cand = [(i, r) for i, r in enumerate(rows) if len(set(r)) >= 12]
    if not cand:
        raise SystemExit("rect has no distinctive rows")
    picks = cand[:: max(1, len(cand) // 6)][:6]
    files = []
    for p in sys.argv[3:]:
        if os.path.isdir(p):
            files += [os.path.join(p, f) for f in sorted(os.listdir(p))]
        else:
            files.append(p)
    for fn in files:
        d = open(fn, "rb").read()
        hits = []
        for i, r in picks:
            o = d.find(r)
            if o >= 0:
                hits.append((i, o))
        if hits:
            strides = set()
            for (i1, o1), (i2, o2) in zip(hits, hits[1:]):
                if i2 != i1:
                    strides.add((o2 - o1) / (i2 - i1))
            print("%s: %d/%d rows, first row %d at 0x%X, strides %s" % (
                os.path.basename(fn), len(hits), len(picks), hits[0][0], hits[0][1], sorted(strides)))


if __name__ == "__main__":
    main()

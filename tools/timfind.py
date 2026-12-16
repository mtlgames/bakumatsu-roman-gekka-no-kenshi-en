"""timfind.py: where in a VRAM dump does a TIM's image sit (games often upload a sheet away from its header's x,y).

  python -X utf8 tools/timfind.py DUMP.vram.bin TIMNAME..     # names as in work/tims/index.tsv (with or without .png)

Takes a few distinctive pixel rows of each TIM (raw bytes from its source file) and reports the VRAM x,y (16-bit
units) where they match, and how many sampled rows matched there.
"""
import collections
import os
import struct
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def index():
    rows = {}
    with open(os.path.join(ROOT, "work", "tims", "index.tsv"), encoding="utf-8") as f:
        head = f.readline().rstrip("\n").split("\t")
        for line in f:
            r = dict(zip(head, line.rstrip("\n").split("\t")))
            rows[r["png"][:-4]] = r
    return rows


def pixels(r):
    d = open(os.path.join(ROOT, r["source"]), "rb").read()
    off = int(r["offset"], 16)
    flags = struct.unpack_from("<I", d, off + 4)[0]
    p = off + 8
    if flags & 8:
        p += struct.unpack_from("<I", d, p)[0]
    _, _, _, wu, h = struct.unpack_from("<IHHHH", d, p)
    return d[p + 12:p + 12 + wu * 2 * h], wu * 2, h


def main():
    dump = open(sys.argv[1], "rb").read()
    idx = index()
    for name in sys.argv[2:]:
        name = name[:-4] if name.endswith(".png") else name
        img, stride, h = pixels(idx[name])
        votes = collections.Counter()
        picks = [y for y in range(h) if len(set(img[y * stride:(y + 1) * stride])) >= 12]
        picks = picks[:: max(1, len(picks) // 8)][:8]
        for y in picks:
            row = img[y * stride:(y + 1) * stride]
            s = 0
            while True:
                i = dump.find(row, s)
                if i < 0:
                    break
                vy, vx = divmod(i // 2, 1024)
                if i % 2 == 0:
                    votes[(vx, vy - y)] += 1
                s = i + 1
        best = votes.most_common(3)
        print(name, idx[name]["vram"], "->", ", ".join(f"{x},{y} ({n}/{len(picks)})" for (x, y), n in best) or "not found")


if __name__ == "__main__":
    main()

"""stripfind.py: find where a narrow VRAM strip (e.g. a 16-px-wide sprite column) is stored, as one contiguous
block (the strip's rows back to back), in raw files or RAM dumps (graphics recon).

  python -X utf8 tools/stripfind.py DUMP.vram.bin X,Y,W,H FILE_OR_DIR.. [--min 32]

X/W in VRAM 16-bit units. Builds the strip's bytes row by row (W*2 bytes a row) and searches for runs of at least
--min bytes of it that are not all one value; reports file, offset and which row the hit starts at.
"""
import argparse
import os


def strip_bytes(vram, x, y, w, h):
    out = bytearray()
    for r in range(y, y + h):
        o = (r * 1024 + x) * 2
        out += vram[o:o + w * 2]
    return bytes(out)


def files(paths):
    for p in paths:
        if os.path.isdir(p):
            for n in sorted(os.listdir(p)):
                fp = os.path.join(p, n)
                if os.path.isfile(fp):
                    yield fp
        else:
            yield p


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("dump")
    ap.add_argument("rect")
    ap.add_argument("paths", nargs="+")
    ap.add_argument("--min", type=int, default=32)
    a = ap.parse_args()
    vram = open(a.dump, "rb").read()
    x, y, w, h = map(int, a.rect.split(","))
    s = strip_bytes(vram, x, y, w, h)
    rowb = w * 2
    # probes: chunks of --min bytes starting at row boundaries, skipping flat ones
    probes = []
    for r in range(0, h):
        c = s[r * rowb:r * rowb + a.min]
        if len(c) == a.min and len(set(c)) >= 6:
            probes.append((r, c))
    if not probes:
        print("strip has no distinctive chunks")
        return
    for fp in files(a.paths):
        d = open(fp, "rb").read()
        hits = {}
        for r, c in probes[:40]:
            i = d.find(c)
            while i >= 0:
                base = i - r * rowb
                hits.setdefault(base, []).append(r)
                i = d.find(c, i + 1)
        for base, rows in sorted(hits.items(), key=lambda kv: -len(kv[1]))[:3]:
            print(f"{fp}\t0x{base:X}\t{len(rows)} probe rows match (first {rows[:6]})")


if __name__ == "__main__":
    main()

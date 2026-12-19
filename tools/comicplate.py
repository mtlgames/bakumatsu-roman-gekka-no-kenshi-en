"""comicplate.py: the 4-koma viewer's title and author plates (おまけ > 4コマ漫画鑑賞) sized to the English strips.

The viewer's page of four panels shows each comic's title strip (panel 1 TIM, rows 224-240) on the orange plate and
its author strip (panel 2 TIM, rows 224-240) on the red plate. How much of each strip it shows comes from a table in
MOVI (GKK 097_g00_80.bin, 0x9780): one 8-byte record per comic (61, GAL_002..GAL_062), four u16s:
title screen x, title width, author screen x, author width. The widths are the Japanese names' ink, so a longer
English strip was cut ("Ryuzo Hattori-s"). This sets every width to the English strip's ink and keeps the
original's centre (title ~156, author ~224), found by the v1.0 release tour (docs/re/graphics.md A2).

    python -X utf8 tools/comicplate.py check      every strip's ink against its plate; exit 1 if one is too wide
    python -X utf8 tools/comicplate.py show       original and English records

Build step: apply(edit) rewrites the table in build/edit/GKK/097_g00_80.bin.
"""
import glob
import os
import struct
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REL = "GKK/097_g00_80.bin"
TABLE = 0x9780
COUNT = 61
FIRST = 2  # GAL_002
TITLE_MAX = 204  # inside the orange plate (screen ~51-260)
AUTHOR_MAX = 100  # the slanted red plate (screen ~160-283) clears its frame up to the original's widest name, 99


def ranges():
    """[(rel, start, end)] the build writes (romcheck)."""
    return [(REL, TABLE, TABLE + 8 * COUNT)]


def ink(png):
    """Right edge (columns 0..) of the strip's ink on rows 224-240 of a comic panel PNG, 0 if none."""
    import numpy as np
    from PIL import Image
    a = np.array(Image.open(png))
    s = a[224:240]
    bg = np.bincount(s.flatten()).argmax()
    c = np.where((s != bg).any(0))[0]
    return int(c.max()) + 1 if len(c) else 0


def strip(n, off):
    p = glob.glob(os.path.join(ROOT, "gfx", "out", "comics*", "GAL_%03d_*_%s.png" % (n, off)))
    return p[0] if p else None


def records(orig):
    """[(comic, original (tx, tw, ax, aw), English (tx, tw, ax, aw))]. A comic with no redrawn strip keeps its
    original width."""
    out = []
    for i in range(COUNT):
        n = FIRST + i
        tx, tw, ax, aw = struct.unpack_from("<4H", orig, TABLE + 8 * i)
        new = []
        for x, w, off in ((tx, tw, "000000"), (ax, aw, "0078C0")):
            p = strip(n, off)
            e = ink(p) if p else w
            c2 = 2 * x + w  # twice the centre: keeps half pixels
            new += [(c2 - e) // 2, e]
        out.append((n, (tx, tw, ax, aw), tuple(new)))
    return out


def orig():
    return open(os.path.join(ROOT, "work", "ovl", REL), "rb").read()


def problems(recs):
    bad = []
    for n, _, (tx, tw, ax, aw) in recs:
        if tw > TITLE_MAX:
            bad.append("GAL_%03d title strip %d px, plate holds %d" % (n, tw, TITLE_MAX))
        if aw > AUTHOR_MAX:
            bad.append("GAL_%03d author strip %d px, plate holds %d" % (n, aw, AUTHOR_MAX))
    return bad


def apply(edit):
    path = os.path.join(edit, *REL.split("/"))
    src = open(path, "rb").read() if os.path.exists(path) else orig()
    recs = records(orig())
    bad = problems(recs)
    if bad:
        raise SystemExit("comicplate: " + "; ".join(bad))
    d = bytearray(src)
    for i, (_, _, r) in enumerate(recs):
        struct.pack_into("<4H", d, TABLE + 8 * i, *r)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, "wb").write(bytes(d))
    print("comicplate: %d plate records sized to the English strips" % COUNT)


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else "check"
    recs = records(orig())
    if cmd == "show":
        for n, o, e in recs:
            print("GAL_%03d  title x %3d w %3d -> x %3d w %3d   author x %3d w %3d -> x %3d w %3d" % (
                n, o[0], o[1], e[0], e[1], o[2], o[3], e[2], e[3]))
    bad = problems(recs)
    for b in bad:
        print(b)
    print("comicplate: %d records, %d too wide" % (len(recs), len(bad)))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())

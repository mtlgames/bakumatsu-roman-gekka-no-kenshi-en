"""mcmsg.py: memory-card messages (MCRD overlay 210_g03_F3.bin) re-pointed at the English fragments (build step).

MCRD draws each message from a descriptor (file 0x2C34.., 12 bytes: u16 x, u16 y, u16 z, u16 n, u32 ptr to n
pointers into the fragment table). A fragment is 4 bytes (u, v, w, 0) of the 16-px-high sheet GKK_096 0x12118 (PSEL
215 carries an identical copy). Pieces are drawn side by side from x. docs/re/graphics.md "Memory-card messages".

  gfx/mcmsg.tsv   the redrawn sheet (tools/gfxpieces.py); text rows with a note `frag:<key>` are fragments: u = the
                  rect's x, w = the word's width (a leading space in the text is part of it)
  gfx/mcmsgs.tsv  desc offset, fragment keys, English: each message's new pieces (no more than the original count)

    python -X utf8 tools/mcmsg.py apply [--edit build/edit]   # also run by tools/build.py
    python -X utf8 tools/mcmsg.py show                         # the original messages as fragment rects

Fragments take the table's slots in order; each message is re-centred on its original centre.
"""
import argparse
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.append(str(ROOT / "tools"))

FILE = "210_g03_F3.bin"
BASE = 0x800BC174  # RAM address of file offset 0 (g03 base 0x800BC178 less the 4-byte package id)
FRAG0, FRAG_END = 0x2A08, 0x2A8C  # fragment table (33 slots)
DESC0, DESC_END = 0x2C34, 0x2DCC


def descs(d):
    out = []
    for o in range(DESC0, DESC_END, 12):
        x, y, z, n, ptr = struct.unpack_from("<4HI", d, o)
        out.append((o, x, y, z, n, ptr - BASE))
    return out


def frags():
    import gfxpieces
    font = gfxpieces.strokes()
    out = {}
    for line in (ROOT / "gfx" / "mcmsg.tsv").read_text(encoding="utf-8").splitlines()[1:]:
        c = line.split("\t")
        if c[0] != "GKK_096_g00_7F_012118" or c[1] != "text" or not c[8].startswith("frag:"):
            continue
        key = c[8].split()[0][5:]
        x, y, _, _ = (int(v) for v in c[2].split(","))
        out[key] = (x, y, gfxpieces.word(c[4], font)[0].shape[1])
    return out


def apply(edit):
    p = Path(edit) / "GKK" / FILE
    d = bytearray((p if p.is_file() else ROOT / "work" / "ovl" / "GKK" / FILE).read_bytes())
    orig = bytes(d)
    fr = frags()
    slots = list(range(FRAG0, FRAG_END, 4))
    if len(fr) > len(slots):
        raise SystemExit(f"mcmsg: {len(fr)} fragments, the table has {len(slots)} slots")
    slot = {}
    for (key, (u, v, w)), o in zip(fr.items(), slots):
        if u + w > 256 or w > 255:
            raise SystemExit(f"mcmsg: fragment {key} {u},{v},{w} past the sheet")
        d[o:o + 4] = bytes((u, v, w, 0))
        slot[key] = o
    old = {o: (x, y, z, n, lst) for o, x, y, z, n, lst in descs(orig)}
    n_done = 0
    for line in (ROOT / "gfx" / "mcmsgs.tsv").read_text(encoding="utf-8").splitlines()[1:]:
        if not line.strip():
            continue
        c = line.split("\t")
        o = int(c[0], 0)
        keys = c[1].split()
        if o not in old:
            raise SystemExit(f"mcmsg: no descriptor at {c[0]}")
        x, y, z, n, lst = old[o]
        if not 0 < len(keys) <= n:
            raise SystemExit(f"mcmsg: {c[0]} has {n} pieces, the row gives {len(keys)}")
        ow = sum(orig[struct.unpack_from("<I", orig, lst + 4 * i)[0] - BASE + 2] for i in range(n))
        nw = sum(fr[k][2] for k in keys)
        nx = max(0, x + ow // 2 - nw // 2)
        for i, k in enumerate(keys):
            struct.pack_into("<I", d, lst + 4 * i, BASE + slot[k])
        struct.pack_into("<4H", d, o, nx, y, z, len(keys))
        n_done += 1
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(d)
    print(f"mcmsg: {len(fr)} fragments, {n_done} messages")
    return n_done


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["apply", "show"])
    ap.add_argument("--edit", default=str(ROOT / "build" / "edit"))
    a = ap.parse_args()
    if a.cmd == "apply":
        apply(a.edit)
        return 0
    d = (ROOT / "work" / "ovl" / "GKK" / FILE).read_bytes()
    for o, x, y, z, n, lst in descs(d):
        pcs = [tuple(d[struct.unpack_from("<I", d, lst + 4 * i)[0] - BASE:][:3]) for i in range(n)]
        print(f"0x{o:X}\tx {x} y {y} z {z}\t" + " ".join(f"{u},{v},{w}" for u, v, w in pcs))
    return 0


if __name__ == "__main__":
    sys.exit(main())

"""Menu word-piece records (docs/re/graphics.md "Menu word pieces"): find and list them in the overlays.

A record is `H F (u v w X)* FF`: H = piece height (0x10 word pieces, 0x18 orange titles), F = flag/colour byte,
then one 4-byte group per piece. Records sit in runs, back to back. This finds runs of 3+ records.

    python -X utf8 tools/menurec.py scan [--dir work/ovl/GKK] [--min 3]      every run: file, offset, records
    python -X utf8 tools/menurec.py show FILE OFFSET [--count N]             records from one offset
"""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def parse_at(d, o, max_pieces=8):
    """Record at o -> (end, h, flag, [(u, v, w, x)]) or None."""
    if o + 7 > len(d) or d[o] not in (0x10, 0x18):
        return None
    h, f = d[o], d[o + 1]
    p, pieces = o + 2, []
    while p < len(d) and d[p] != 0xFF and len(pieces) < max_pieces:
        if p + 4 > len(d):
            return None
        u, v, w, x = d[p:p + 4]
        if w == 0 and pieces == []:
            return None
        if u + w > 256 or (h == 0x10 and x != 0):
            return None
        pieces.append((u, v, w, x))
        p += 4
    if not pieces or p >= len(d) or d[p] != 0xFF:
        return None
    return p + 1, h, f, pieces


def runs(d, min_run=3):
    o, out = 0, []
    while o < len(d):
        recs, p = [], o
        while True:
            r = parse_at(d, p)
            if not r:
                break
            recs.append((p,) + r[1:])
            p = r[0]
        if len(recs) >= min_run:
            out.append(recs)
            o = p
        else:
            o += 1
    return out


TSV = ROOT / "gfx" / "menurec.tsv"


def apply(edit, tsv=TSV):
    """Build step: rewrite word-piece records from gfx/menurec.tsv (`file<TAB>offset<TAB>u,v,w u,v,w..<TAB>note`).

    Each row keeps the original record's piece count (the record length is fixed) and its 4th byte per piece;
    only u, v, w change. The file is read from edit/GKK when the text build wrote it, else from work/ovl/GKK."""
    if not tsv.is_file():
        return 0
    files = {}
    n = 0
    for ln, line in enumerate(tsv.read_text(encoding="utf-8").splitlines(), 1):
        if ln == 1 or not line.strip() or line.startswith("#"):
            continue
        fn, off, pieces = line.split("\t")[:3]
        if fn not in files:
            p = Path(edit) / "GKK" / fn
            files[fn] = bytearray((p if p.is_file() else ROOT / "work/ovl/GKK" / fn).read_bytes())
        d = files[fn]
        o = int(off, 0)
        r = parse_at(bytes(d), o)
        new = [tuple(int(v) for v in pc.split(",")) for pc in pieces.split()]
        if not r or len(r[3]) != len(new):
            raise SystemExit(f"menurec.tsv line {ln}: {fn} {off}: no record or not {len(new)} pieces")
        for i, ((u, v, w), old) in enumerate(zip(new, r[3])):
            if u + w > 256 or not 0 < w < 256:
                raise SystemExit(f"menurec.tsv line {ln}: piece {u},{v},{w} past the sheet")
            d[o + 2 + 4 * i:o + 5 + 4 * i] = bytes((u, v, w))
        n += 1
    for fn, d in files.items():
        p = Path(edit) / "GKK" / fn
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(d)
    print(f"menurec: {n} records rewritten in {len(files)} file(s)")
    return n


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("scan")
    s.add_argument("--dir", default="work/ovl/GKK")
    s.add_argument("--min", type=int, default=3)
    sh = sub.add_parser("show")
    sh.add_argument("file")
    sh.add_argument("offset")
    sh.add_argument("--count", type=int, default=50)
    a = ap.parse_args()
    if a.cmd == "scan":
        for f in sorted((ROOT / a.dir).glob("*.bin")):
            d = f.read_bytes()
            for rs in runs(d, a.min):
                hs = sorted({r[1] for r in rs})
                print(f"{f.name}\t0x{rs[0][0]:X}\t{len(rs)} records\th={','.join(hex(h) for h in hs)}"
                      f"\tflags={','.join(sorted({hex(r[2]) for r in rs}))}")
    else:
        d = (ROOT / a.file).read_bytes() if not Path(a.file).is_absolute() else Path(a.file).read_bytes()
        o = int(a.offset, 0)
        for _ in range(a.count):
            r = parse_at(d, o)
            if not r:
                break
            print(f"0x{o:X}\th={r[1]:#x} f={r[2]:#x}\t" + " ".join(f"{u},{v},{w}" + (f"/{x:#x}" if x else "")
                                                             for u, v, w, x in r[3]))
            o = r[0]
    return 0


if __name__ == "__main__":
    sys.exit(main())

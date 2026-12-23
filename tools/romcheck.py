"""romcheck.py: no build step writes outside the ranges it owns (phase 7 ROM-level check).

Every file the build changes (build/edit: the EXE and the GKK/GAL overlay entries) is compared byte by byte with
its original (work/disc/tree, work/ovl) by tools/romdiff.py, against allowed ranges worked out here from the
ORIGINAL files and the repo's sources, independently of the writers:

  insert     EXE layout immediates (insert.EXE_PATCH, one word each); per text table: the table, the glyph sheet
             TIMs it draws from, the lui/addiu pairs that point at it (a moved table is repointed)
  gfx        every redrawn TIM in gfx/out (<ARC>_<stem>_<offset>.png): that TIM's pixel block
  gtile      every TS_ image (gfx/gtiles.tsv): its tile set's entry table and payloads up to the last payload
             (repack never moves the last one), in the overlay and its copies; grid records: the record bytes
  titlelogo  212_g04_F5 set 0x3174, as gtile; the logo's plate and grid cell lists (titlelogo.list_spans)
             and the TM mark's x, y immediates (titlelogo.tm_spans)
  bioscroll  the biography pages' scroll limits in MOVI (tools/bioscroll.py: 2 tables of 14 u16)
  menurec    every gfx/menurec.tsv record: its u,v,w piece bytes
  comicplate the 4-koma viewer's plate table in MOVI (tools/comicplate.py: 61 records x 8 bytes)
  mcmsg      the fragment table and the message descriptors of 210_g03_F3, and the pointer lists they point to
  cmdlist    every command list of a translated character (the list bytes) and the overlay word that points at it
  subs       the EXE header's entry point and size, and the hooked calls (tools/subs.py HOOKS)
  any file   bytes past the original end (tables and lists appended; insert.py / cmdlist.py hold the load-group
             limit)

A changed byte outside all of them fails (a write that wipes flags, code or art next to what was meant).
Also fails when a file under build/edit is not one any step is known to write.

    python -X utf8 tools/romcheck.py [--edit build/edit] [-v]
"""
import argparse
import glob
import os
import struct
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(os.path.join(ROOT, "tools"))
import bioscroll  # noqa: E402
import cmdlist  # noqa: E402
import comicplate  # noqa: E402
import gcell  # noqa: E402
import gfx  # noqa: E402
import gfx_neogeo  # noqa: E402
import gtile  # noqa: E402
import insert  # noqa: E402
import mcmsg  # noqa: E402
import romdiff  # noqa: E402
import subs  # noqa: E402
import tim  # noqa: E402
import titlelogo  # noqa: E402

EXE = "SLPM_861.18"


def orig_path(rel):
    return os.path.join(ROOT, "work", "disc", "tree", rel) if "/" not in rel else os.path.join(ROOT, "work", "ovl", rel)


_cache = {}


def orig(rel):
    if rel not in _cache:
        _cache[rel] = open(orig_path(rel), "rb").read()
    return _cache[rel]


def set_span(buf, base):
    n = gtile.set_count(buf, base)
    last = max(struct.unpack_from("<I", buf, base + 4 * i)[0] & 0xFFFFF for i in range(n))
    return base, base + last


def grid_span(buf, off):
    g = gtile.grid_parse(buf, off)
    n = g["cols"] * g["rows"]
    if g["mode"] == 1:
        return off, g["data"] + 2 + (n + 7) // 8
    code_len = 2 * (n // 8) + (2 if n % 8 else 0)
    return off, g["data"] + 2 + code_len + 2 * g["nlist"]


def allowed():
    """{file rel path: [(start, end, why)]}"""
    out = {}

    def add(rel, a, b, why):
        out.setdefault(rel, []).append((a, b, why))

    # insert: EXE immediates
    for addr, _, _ in insert.EXE_PATCH:
        o = addr - insert.EXE_BASE
        add(EXE, o, o + 4, "insert EXE_PATCH %08X" % addr)
    # insert: text tables, their sheets, their references
    for t in gcell.tables():
        rel = "GKK/" + t["file"]
        d = orig(rel)
        add(rel, t["table"], (t["end"] + 3) // 4 * 4, "insert table " + t["id"] + " (+ its 4-alignment pad)")
        base = insert.BASES[int(t["file"].split("_")[1][1:], 16)]
        # compact() may shrink and move the sheet after the table: its refs are repointed too
        for target in [t["table"]] + [so for so, _ in t["sheets"]]:
            for lui, lo in insert.find_refs(d, base, base + target):
                add(rel, lui, lui + 4, "insert ref %X of %s" % (target, t["id"]))
                add(rel, lo, lo + 4, "insert ref %X of %s" % (target, t["id"]))
        for so, st in t["sheets"]:
            add(rel, so, st["end"], "insert sheet of " + t["id"])
    # gfx: TIM pixel blocks
    for p in glob.glob(os.path.join(ROOT, "gfx", "out", "*", "*.png")):
        name = os.path.basename(p)[:-4]
        if name.startswith(("TS_", "LOGO_")):
            continue
        arc, fn, off, _ = gfx.locate(name)
        rel = arc + "/" + fn
        t = tim.parse(orig(rel), off)
        add(rel, t["pix_off"], t["end"], "gfx " + name)
        for carc, cfn, coff in gfx.COPIES.get((arc, fn, off), []):
            crel = carc + "/" + cfn
            ct = tim.parse(orig(crel), coff)
            add(crel, ct["pix_off"], ct["end"], "gfx copy of " + name)
    # gtile: sets and grid records
    sp = gtile.specs()
    for name, (lay, _, _) in sp.items():
        if not glob.glob(os.path.join(ROOT, "gfx", "out", "*", name + ".png")):
            continue
        stem, base = gtile.where(name)
        for cp in gtile.COPIES.get(stem, [stem]):
            rel = "GKK/%s.bin" % cp
            a, b = set_span(orig(rel), base)
            add(rel, a, b, "gtile set %X" % base)
            if lay.startswith("grid:"):
                a, b = grid_span(orig(rel), gtile.grid_off(lay)[0])
                add(rel, a, b, "gtile grid " + name)
    for fn, off, _, _, _ in gfx_neogeo.frames():  # frame-table dx, dy of the arcade's English battle calls
        add("GKK/%s.bin" % fn, off + 2, off + 6, "gfx_neogeo frame offset")
    rel = "GKK/" + titlelogo.FILE
    a, b = set_span(orig(rel), titlelogo.SET)
    add(rel, a, b, "titlelogo set")
    for off, n in titlelogo.list_spans():
        add(rel, off, off + n, "titlelogo cell list")
    for off, n in titlelogo.tm_spans():
        add(rel, off, off + n, "titlelogo TM position")
    # menurec: piece bytes
    tsv = os.path.join(ROOT, "gfx", "menurec.tsv")
    for ln, line in enumerate(open(tsv, encoding="utf-8").read().splitlines(), 1):
        if ln == 1 or not line.strip() or line.startswith("#"):
            continue
        fn, off, pieces = line.split("\t")[:3]
        rel = fn if fn == EXE else "GKK/" + fn
        o = int(off, 0)
        add(rel, o + 2, o + 2 + 4 * len(pieces.split()), "menurec %s" % off)
    # comicplate: the 4-koma viewer's plate table (61 records of 4 u16)
    for rel, a, b in comicplate.ranges():
        add(rel, a, b, "comicplate table")
    # bioscroll: the biography pages' scroll limits (2 tables of 14 u16)
    for rel, a, b in bioscroll.ranges():
        add(rel, a, b, "bioscroll table")
    # mcmsg: fragment table, descriptors, their pointer lists
    rel = "GKK/" + mcmsg.FILE
    d = orig(rel)
    add(rel, mcmsg.FRAG0, mcmsg.FRAG_END, "mcmsg fragments")
    add(rel, mcmsg.DESC0, mcmsg.DESC_END, "mcmsg descriptors")
    for o in range(mcmsg.DESC0, mcmsg.DESC_END, 12):
        n, ptr = struct.unpack_from("<HI", d, o + 6)
        po = ptr - mcmsg.BASE
        if 0 <= po < len(d):
            add(rel, po, po + 4 * n, "mcmsg pointer list")
    # cmdlist: lists of translated characters and their pointer words (g00 and the g01 copy)
    strings, _ = cmdlist.plan()
    ptrs = {(stem, off): ptr for stem, off, ptr, _, _, _ in cmdlist.scan()}
    for (stem, off) in strings:
        k = int(stem[:3])
        for cp in (stem, "%03d_g01_%s" % (k + 98, stem.split("_")[2])):
            rel = "GKK/%s.bin" % cp
            d = orig(rel)
            lst = cmdlist.parse(d, off)
            end = off + 2 + sum(len(g) + 2 for _, g in lst)
            add(rel, off + 2, end, "cmdlist list %X" % off)
            p = ptrs.get((cp, off), ptrs.get((stem, off)))
            add(rel, p, p + 4, "cmdlist pointer")
    # subs: EXE header words and the hooked calls (the engine itself is appended)
    for rel, parts in subs.spans().items():
        for a, b, why in parts:
            add(rel, a, b, why)
    return out


def run(edit, verbose=False):
    """Check every file under edit; returns (files that fail, report lines)."""
    al = allowed()
    bad = 0
    files = 0
    total = 0
    lines = []
    for p in sorted(glob.glob(os.path.join(edit, "**", "*"), recursive=True)):
        if not os.path.isfile(p):
            continue
        rel = os.path.relpath(p, edit).replace("\\", "/")
        new = open(p, "rb").read()
        old = orig(rel)
        if new == old:
            continue
        files += 1
        spans = [range(s, e) for s, e, _ in al.get(rel, [])]
        if len(new) > len(old):
            spans.append(range(len(old), len(new)))
        errs, ok = romdiff.check(old, new, spans, [])
        total += ok
        if errs:
            bad += 1
            lines.append("%s: %s" % (rel, "; ".join(errs[-1:] + errs[:5])))
        elif verbose:
            lines.append("%s: %d changed bytes, all in allowed ranges" % (rel, ok))
    lines.append("romcheck: %d changed files, %d changed bytes, %s" % (
        files, total, "all in allowed ranges" if not bad else "%d files FAIL" % bad))
    return bad, lines


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--edit", default=insert.EDIT)
    ap.add_argument("-v", action="store_true")
    a = ap.parse_args()
    bad, lines = run(a.edit, a.v)
    print("\n".join(lines))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())

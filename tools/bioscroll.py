"""bioscroll.py: how far the Character Biographies pages scroll (Extras > Character Biographies), from the English text.

A biography has a profile sheet (GAL_230-243 0x7120) and a story sheet (0xF160), 256 px wide, seen through a window
143 px high that moves 16 px per press: the Japanese has 16-px lines, 9 to a window. So the English has 16-px lines
too (size `12/16` in gfx/profiles.tsv); at any other pitch each stop cuts a line at the top or bottom of the box
(issue #1). The scroll stops at a limit per character, (lines - 9) * 16 px, from two tables of 14 u16 in MOVI
(GKK 097_g00_80.bin): profile 0x84E8, story 0x8508. This writes the English limits.

A sheet is 256 rows: 16 lines. A story may run 3 lines past it (STORY_MAX): the game draws them from the tail TIM
(0x171A0, 128x96: the lines' left half over their right half, gfxtext op `tail`), which only the first four
characters have. Lines are counted in gfx/profiles.tsv.

    python -X utf8 tools/bioscroll.py      each character's lines and limits; exit 1 when a page is too long

Build step: apply(edit) rewrites the tables in build/edit/GKK/097_g00_80.bin.
"""
import os
import struct
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(os.path.join(ROOT, "tools"))
import gfxtext  # noqa: E402

REL = "GKK/097_g00_80.bin"
FIRST, COUNT = 230, 14  # GAL_230 .. GAL_243
PITCH = 16
WINDOW = 9  # lines shown at once
SHEET = 16  # lines on a 256-row sheet
TAIL = 3
TABLES = {"007120": 0x84E8, "00F160": 0x8508}  # profile, story


def ranges():
    """[(rel, start, end)] the build writes (romcheck)."""
    return [(REL, o, o + 2 * COUNT) for o in TABLES.values()]


def lines():
    """{(GAL number, TIM offset): text lines}, a story's tail lines included; exits on a page the game can't show."""
    out, tails, bad = {}, {}, []
    for r in gfxtext.rows("profiles"):
        n, off = int(r["png"][4:7]), r["png"].rsplit("_", 1)[1]
        if r["op"] not in ("text", "tail") or off == "000000":
            continue
        k = len(r["text"].split("\\n"))
        if not r["size"].endswith("/%d" % PITCH):
            bad.append("line %d: size %s, not a %d-px pitch" % (r["line"], r["size"], PITCH))
        if r["op"] == "tail":
            tails[n] = k
        else:
            out[n, off] = max(out.get((n, off), 0), k)
    for (n, off), k in out.items():
        if k > SHEET:
            bad.append("GAL_%d %s: %d lines, a sheet holds %d" % (n, off, k, SHEET))
    for n, k in tails.items():
        if out[n, "00F160"] != SHEET or k > TAIL:
            bad.append("GAL_%d tail: %d lines after %d (up to %d, after a full sheet)" % (n, k, out[n, "00F160"], TAIL))
        out[n, "00F160"] += k
    if bad:
        raise SystemExit("bioscroll: " + "; ".join(bad))
    return out


def limits(off):
    ls = lines()
    return [max(0, ls[FIRST + i, off] - WINDOW) * PITCH for i in range(COUNT)]


def orig():
    with open(os.path.join(ROOT, "work", "ovl", REL), "rb") as f:
        return f.read()


def apply(edit):
    path = os.path.join(edit, *REL.split("/"))
    d = bytearray(open(path, "rb").read() if os.path.exists(path) else orig())
    for off, table in TABLES.items():
        struct.pack_into("<%dH" % COUNT, d, table, *limits(off))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(bytes(d))
    print("bioscroll: scroll limits of %d biographies" % COUNT)


def main():
    for off, table in TABLES.items():
        print(off, "Japanese", list(struct.unpack_from("<%dH" % COUNT, orig(), table)))
        print(off, "English ", limits(off))
    return 0


if __name__ == "__main__":
    sys.exit(main())

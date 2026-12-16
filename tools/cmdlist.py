"""cmdlist.py: the pause menu's command lists (G9 move names, G5 notes): byte strings in each character's battle
overlay, drawn by EXE 0x8001D07C (docs/re/graphics.md "Command list").

    python -X utf8 tools/cmdlist.py scan            # every list in every GKK overlay: file, offset, header, strings
    python -X utf8 tools/cmdlist.py show FILE OFF   # one list, each string as glyph labels

A list: two header bytes (N strings, M), then N strings, each a flag byte (0x80 command line, 0x81-0x83 name line)
and glyph bytes up to 0xFF. A glyph byte: u = b & 0xF0; row b & 0x0F: 0-7 the battle sheets on page 960,0
(v 128 + 16*row), 8-9 the character's CLST sheet (GKK_068), A-F the button icons. Lists are found by the pointer
to them (overlay base + offset) that the overlay holds.
"""
import glob
import os
import struct
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OVL = os.path.join(ROOT, "work", "ovl", "GKK")
BASES = {"g00": 0x800DAB18, "g01": 0x8016BD54}

# glyph labels of the shared rows (page 960,0, v 128..255), 16 cells a row; '?' = unknown, '' = blank
ROWS = {
    1: "空中接近以外×め可後強発目HIT",
    2: "時①②③④⑤⑥⑦⑧⑨⑩12345",
    3: "6789～一二三四五六七八九十",
    4: "相手の近く回転して打要素押続け続",
    5: "入力・天咆吼り脚斬刃刀金行みと火",
    6: "炎夜　人形変化合百狸　（）",
}


def parse(buf, off):
    """[(flag, [glyph bytes])] of the list at off, or None if it is not one."""
    n = buf[off]
    if not 2 <= n <= 40:
        return None
    p = off + 2
    out = []
    for _ in range(n):
        if p >= len(buf) or not 0x80 <= buf[p] <= 0x83:
            return None
        flag = buf[p]
        q = buf.index(0xFF, p + 1) if 0xFF in buf[p + 1:p + 40] else -1
        if q < 0 or q - p > 30:
            return None
        out.append((flag, list(buf[p + 1:q])))
        p = q + 1
    return out


def scan():
    res = []
    for f in sorted(glob.glob(os.path.join(OVL, "*.bin"))):
        stem = os.path.basename(f)[:-4]
        grp = stem.split("_")[1]
        if grp not in BASES:
            continue
        buf = open(f, "rb").read()
        base = BASES[grp]
        for k in range(0, len(buf) - 3, 4):
            v = struct.unpack_from("<I", buf, k)[0]
            off = v - base
            if 0 <= off < len(buf) - 4 and v & 0xFF000000 == 0x80000000:
                lst = parse(buf, off)
                if lst and any(fl != 0x80 for fl, _ in lst):
                    res.append((stem, off, k, buf[off], buf[off + 1], lst))
    return res


def label(b):
    row, col = b & 15, b >> 4
    if row in ROWS:
        s = ROWS[row]
        return s[col] if col < len(s) else "?"
    if row in (8, 9):
        return f"C{(row - 8) * 16 + col:02d}"
    if row == 0:
        return f"a{col}"
    return f"i{b:02X}"


def main():
    a = sys.argv[1:]
    if a and a[0] == "scan":
        seen = set()
        for stem, off, ptr, n, m, lst in scan():
            if (stem, off) in seen:
                continue
            seen.add((stem, off))
            names = [" ".join(label(b) for b in g) for fl, g in lst if fl != 0x80]
            print(f"{stem}\t{off:05X}\tptr {ptr:05X}\t{n} {m}\t" + " | ".join(names))
    elif a and a[0] == "show":
        buf = open(os.path.join(OVL, a[1] + ".bin"), "rb").read()
        for fl, g in parse(buf, int(a[2], 16)):
            print(f"{fl:02X}", " ".join(f"{b:02X}" for b in g), "  ", " ".join(label(b) for b in g))


if __name__ == "__main__":
    main()

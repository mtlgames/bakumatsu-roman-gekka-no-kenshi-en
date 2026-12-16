"""Glyph-cell strings (docs/re/text.md): string tables, glyph sheets and the code <-> token codec.

A string is little-endian u16 codes ending in 0xFFFF:
  0x04xx..0x09xx, xx even  glyph g = (hi - 4) * 128 + xx / 2, drawn from the scene's glyph list
  0x84nn                   blank (nn = width variant), kept as a control code
  0xFFnn                   control (FF00 new line; FF01-FF14 window/style/position codes)
The glyph list of a table = the 4bpp sheets the scene loads (VRAM 768,0 and/or the shared font at 960,256), in
order; sheet glyph g sits at row g // 32, layer (g // 16) % 2 (bits 0-1 or 2-3 of each pixel), column g % 16.
TEMP uses the shared font (banks 4-7, 512 glyphs) then its own sheet (banks 8-9).

  python -X utf8 tools/gcell.py list          # every table: entry, offset, strings, sheets
"""
import hashlib
import os
import struct
import sys

import numpy as np

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import tim  # noqa: E402

OVL = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "work", "ovl", "GKK")
SHEET_VRAM = ((768, 0), (960, 256))
FONT_VRAM = (960, 256)

# GKK entries that hold string tables (docs/re/text.md). The table id is the package name in the entry's
# header (bytes 4-7, e.g. "E0C"), plus "_g01" for the group-1 copies.
TEXT_ENTRIES = {18, 20, 69, 71, 72, 116, 118, 167, 168, 169, 170, 171, 172, 173, 174, 178} | set(range(73, 92))


def entry_name(fn, d):
    name = d[4:8].split(b"\0")[0].decode("ascii").strip()
    return name + ("_g01" if "_g01_" in fn else "")


def u16(d, o):
    return struct.unpack_from("<H", d, o)[0]


def find_tables(d):
    """u32 offset[n] tables (offset[0] == 4n, increasing, every string starts with a control or glyph code,
    first string starts with 0xFF??). Returns [(table_offset, n)]."""
    hits = []
    p = 0
    while p + 8 <= len(d):
        v = struct.unpack_from("<I", d, p)[0]
        if 8 <= v <= 0x800 and v % 4 == 0 and p + v <= len(d):
            n = v // 4
            offs = struct.unpack_from("<%dI" % n, d, p)
            if all(b > a for a, b in zip(offs, offs[1:])) and offs[-1] < 0x10000 and \
                    all(p + o + 2 <= len(d) and d[p + o + 1] in (0xFF, 0x04, 0x84, 0x00, 0x08, 0x0C) for o in offs) \
                    and d[p + v + 1] == 0xFF:
                hits.append((p, n))
                p += v
                continue
        p += 4
    return hits


def read_string(d, o):
    """Codes from o up to and including 0xFFFF; returns (codes, end offset)."""
    out = []
    while True:
        c = u16(d, o)
        out.append(c)
        o += 2
        if c == 0xFFFF:
            return out, o


def sheets(d):
    """Every 4bpp glyph sheet TIM in d: [(offset, tim)] at a sheet VRAM position."""
    out = []
    o = 0
    while o < len(d) - 20:
        t = tim.parse(d, o)
        if t and t["bpp"] == 4 and (t["x"], t["y"]) in SHEET_VRAM and t["w"] == 64:
            out.append((o, t))
            o = t["end"]
            continue
        o += 4
    return out


def sheet_glyphs(t):
    """Glyphs of one sheet as an array (n, 16, 16) of 2-bit values, in code order."""
    raw = np.frombuffer(t["pix"], dtype="<u2").reshape(t["h"], t["w"])
    idx = np.stack([(raw >> s) & 15 for s in (0, 4, 8, 12)], -1).reshape(t["h"], t["w"] * 4)
    out = []
    for r in range(t["h"] // 16):
        for layer in (0, 1):
            for c in range(16):
                out.append((idx[r * 16:r * 16 + 16, c * 16:c * 16 + 16] >> (2 * layer)) & 3)
    return np.array(out, np.uint8)


def glyph_key(g):
    """Stable id of a glyph bitmap (shared across sheets)."""
    return hashlib.sha1(np.ascontiguousarray(g, np.uint8).tobytes()).hexdigest()[:10]


def tables():
    """Every text table on the disc: dicts with entry file, name, table offset, n, string offsets, end, and
    the sheets [(offset, tim)] that make its glyph list."""
    out = []
    for fn in sorted(os.listdir(OVL)):
        n_ent = int(fn[:3])
        if n_ent not in TEXT_ENTRIES:
            continue
        with open(os.path.join(OVL, fn), "rb") as f:
            d = f.read()
        shs = sheets(d)
        tabs = find_tables(d)
        for k, (a, n) in enumerate(tabs):
            offs = struct.unpack_from("<%dI" % n, d, a)
            end = a + 4 * n
            for o in offs:
                if a + o != end:
                    raise ValueError("%s %X: string %X not back to back (expected %X)" % (fn, a, a + o, end))
                _, end = read_string(d, a + o)
            after = [s for s in shs if s[0] >= end]
            if not after:
                raise ValueError("%s %X: no glyph sheet after the table" % (fn, a))
            first = after[0]
            if (first[1]["x"], first[1]["y"]) == FONT_VRAM and first[1]["h"] == 256:
                use = after[:2]            # TEMP: shared font, then its own sheet
            else:
                use = [first]
            tid = entry_name(fn, d) + ("" if len(tabs) == 1 else "_%d" % k)
            out.append({"id": tid, "file": fn, "table": a, "n": n, "offs": offs, "end": end, "sheets": use})
    return out


def glyph_list(t):
    return np.concatenate([sheet_glyphs(s[1]) for s in t["sheets"]])


# ---- text codec -------------------------------------------------------------------------------------------
# Text form of a string (the `jp` field of script/*.json):
#   a character   a glyph, through tbl/glyphs.tsv (glyph bitmap -> character, hand-read)
#   "\n"          0xFF00 new line
#   "　"          0x8400 full-width blank
#   [XXXX]        any other control or blank code (0xFFnn, 0x84nn), kept as is
#   {XXXX}        a glyph code written raw: its glyph has no label, or another glyph of the same table
#                 carries the same label first (so the character alone would encode to that one)
# The 0xFFFF terminator is implicit.

TBL =os.path.normpath(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tbl", "glyphs.tsv"))


def load_labels(path=TBL):
    """{glyph key: character} from tbl/glyphs.tsv."""
    out = {}
    with open(path, encoding="utf-8") as f:
        for line in f:
            if line.startswith("#") or not line.strip("\n"):
                continue
            key, ch = line.rstrip("\n").split("\t")[:2]
            out[key] = ch
    return out


def is_glyph(c):
    return 4 <= c >> 8 <= 9 and not c & 1


def glyph_index(c):
    return ((c >> 8) - 4) * 128 + (c & 0xFF) // 2


def glyph_code(g):
    return ((g // 128 + 4) << 8) | (g % 128) * 2


class Codec:
    """Codec for one table: its glyph list and the labels."""

    def __init__(self, glyphs, labels):
        self.keys = [glyph_key(g) for g in glyphs]
        self.label = [labels.get(k) for k in self.keys]
        self.code_of = {}
        for g, ch in enumerate(self.label):
            if ch is not None and ch not in self.code_of:
                self.code_of[ch] = glyph_code(g)

    def decode(self, codes):
        """codes without the 0xFFFF terminator -> text."""
        out = []
        for c in codes:
            if c == 0xFFFF:
                raise ValueError("terminator inside a string")
            if c == 0xFF00:
                out.append("\n")
            elif c == 0x8400:
                out.append("　")
            elif is_glyph(c):
                g = glyph_index(c)
                ch = self.label[g] if g < len(self.label) else None
                out.append(ch if ch is not None and self.code_of.get(ch) == c else "{%04X}" % c)
            else:
                out.append("[%04X]" % c)
        return "".join(out)

    def encode(self, text):
        """text -> codes without the terminator."""
        out = []
        i = 0
        while i < len(text):
            ch = text[i]
            if ch in "[{" and i + 5 < len(text) and text[i + 5] == "]}"["[{".index(ch)]:
                out.append(int(text[i + 1:i + 5], 16))
                i += 6
                continue
            if ch == "\n":
                out.append(0xFF00)
            elif ch == "　":
                out.append(0x8400)
            elif ch in self.code_of:
                out.append(self.code_of[ch])
            else:
                raise ValueError("no glyph for %r in this table" % ch)
            i += 1
        return out


def table_strings(d, t):
    """[(offset, codes without terminator)] of a table."""
    out = []
    for o in t["offs"]:
        codes, _ = read_string(d, t["table"] + o)
        out.append((t["table"] + o, codes[:-1]))
    return out


def build_table(strings):
    """Codes lists -> table bytes (u32 relative offsets, then the strings back to back with 0xFFFF)."""
    n = len(strings)
    offs = []
    body = bytearray()
    for codes in strings:
        offs.append(4 * n + len(body))
        body += struct.pack("<%dH" % (len(codes) + 1), *codes, 0xFFFF)
    return struct.pack("<%dI" % n, *offs) + bytes(body)


def main(argv):
    if len(argv) > 1 and argv[1] == "list":
        for t in tables():
            print("%-10s %s table %X n=%3d end %X sheets %s" % (
                t["id"], t["file"], t["table"], t["n"], t["end"],
                " ".join("%X@%d,%d:%d" % (o, s["x"], s["y"], s["h"] // 16 * 32) for o, s in t["sheets"])))
    else:
        print(__doc__)


if __name__ == "__main__":
    main(sys.argv)

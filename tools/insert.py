"""insert.py: script/*.json English -> patched overlays (build/edit/GKK) and EXE (build/edit/SLPM_861.18).

English is drawn in half-width cells (docs/re/text.md "Half-width cells"): a code with bit 0x8000 fills one 8-px
cell with tile T of the table's glyph list, code = 0x8000 | (0x400 + T); tile T = half T % 2 of glyph T // 2.
Each table gets the 8x16 tiles of the characters its English uses (tools/enfont.py), written into its own sheet
over tiles no kept code uses. The table is rebuilt in place when it fits, else appended to the overlay (4-aligned)
and its lui/addiu reference repointed; the overlay may not outgrow the largest entry of its load group (groups are
packed back to back in RAM, docs/re/disc.md).

Text form of `en`: as `jp` (\\n new line, [XXXX] raw code), plus plain ASCII. When `en` does not start with "[",
the JP string's leading control codes (box + timing header) are put in front. Lines of centred boxes (FF01-FF03)
are centred by the encoder: write no leading spaces. A g01 copy (TEMP_g01, MSD_g01) with an empty `en` takes the
g00 string's `en`. Strings with an empty `en` keep their Japanese codes (and the tiles they use).

  python -X utf8 tools/insert.py                 # en -> build/edit
  python -X utf8 tools/insert.py --marker        # every string -> "[id] quick brown fox..." at full box width
  python -X utf8 tools/insert.py --qa KGM.003="text" [--qa ...]   # override single strings (stress lines)
"""
import argparse
import json
import os
import re
import struct
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(os.path.join(ROOT, "tools"))
import enfont  # noqa: E402
import gcell  # noqa: E402

SCRIPT = os.path.join(ROOT, "script")
OVL = os.path.join(ROOT, "work", "ovl", "GKK")
EXE_IN = os.path.join(ROOT, "work", "disc", "tree", "SLPM_861.18")
EDIT = os.path.join(ROOT, "build", "edit")
EXE_BASE = 0x8000F800
BASES = {0x00: 0x800DAB18, 0x01: 0x8016BD54, 0x02: 0x800C10E8, 0x03: 0x800BC178, 0x04: 0x8009E0C8}

# Box layouts after the EXE patch (docs/re/text.md "Boxes"): header code -> (align, cells per line, lines per page)
BOX = {0xFF01: ("center", 36, 2), 0xFF02: ("center", 36, 2), 0xFF03: ("center", 36, 2),
       0xFF04: ("left", 31, 3), 0xFF09: ("left", 20, 2), 0xFF0D: ("left", 20, 2)}

# EXE patch: (address, original 32-bit word, new low 16 bits). Each is an immediate of the text layout code
# (0x80037E84 interpreter, docs/re/text.md "Boxes"); the original word is checked before patching.
EXE_PATCH = [
    # FF04 (win quotes, TEMP), the arcade's layout (D40): vertical 16x16 grid in the right panel -> a horizontal band
    # along the bottom, 31 cells x 8 rows (3 lines 24 px apart, as SNK's FF03 English), left-aligned at x 32 px.
    # 31 x 8 = 248 cells is the most the grid buffer holds (s6+0x14EE..0x16EC, 255 cells). The win screen shows
    # ~300 frames and never pages, so a quote must fit 3 lines (encode_en re-wraps it).
    (0x800380B4, 0x24021010, 0x1F08),   # header: w 0x10 h 0x10 -> w 0x1F h 0x08
    (0x800380C0, 0x24020001, 0x0000),   # vertical flag 1 -> 0
    (0x800380C8, 0x24020005, 0x0003),   # lines per page 5 -> 3
    (0x800380D0, 0x24021508, 0x0414),   # position (8 px cells) x 21, y 8 -> x 4, y 20 (right-hand quote)
    (0x800380E4, 0x24020308, 0x0414),   # left-hand quote x 3, y 8 -> the same band
    (0x800380EC, 0x26D01508, 0x14EE),   # first cell: top right -> top left of the grid
    (0x800380F4, 0x2402FFFA, 0x00BA),   # line step: -3 cells (next column) -> 3 rows of 31 cells (bytes)
    # FF01/FF02/FF03 (endings, cutscenes, after-fight lines): 32 -> 36 cells, x 4 -> 2
    (0x8003803C, 0x24032005, 0x2405),   # FF01 header w 0x20 -> 0x24
    (0x80038044, 0x24020403, 0x0203),   # FF01 position
    (0x80038060, 0x240200C0, 0x00D8),   # FF01 line step 3 rows of 32 -> 3 rows of 36 cells
    (0x80037EE8, 0x24022005, 0x2405),   # FF02 header (set in the dispatcher's delay slot)
    (0x80038068, 0x2403040F, 0x020F),   # FF02 position
    (0x80038088, 0x240200C0, 0x00D8),   # FF02 line step
    (0x80037EF4, 0x24022005, 0x2405),   # FF03 header (dispatcher delay slot)
    (0x80038090, 0x24030417, 0x0217),   # FF03 position
    (0x800380B0, 0x240200C0, 0x00D8),   # FF03 line step
]

FILLER = ("The quick brown fox jumps over the lazy dog while five boxing wizards jump quickly; "
          "pack my box with five dozen liquor jugs. ")


def group_limits():
    lim = {}
    for fn in os.listdir(OVL):
        g = int(fn.split("_")[1][1:], 16)
        lim[g] = max(lim.get(g, 0), os.path.getsize(os.path.join(OVL, fn)))
    return lim


def patch_exe(out):
    d = bytearray(open(EXE_IN, "rb").read())
    for addr, old, imm in EXE_PATCH:
        o = addr - EXE_BASE
        w = struct.unpack_from("<I", d, o)[0]
        if w != old:
            raise SystemExit("EXE patch %08X: found %08X, expected %08X" % (addr, w, old))
        struct.pack_into("<I", d, o, (w & 0xFFFF0000) | imm)
    with open(out, "wb") as f:
        f.write(d)


def tokens(text):
    """text -> [("code", n) | ("nl",) | ("ch", c)]"""
    out = []
    i = 0
    while i < len(text):
        m = re.match(r"\[([0-9A-F]{4})\]|\{([0-9A-F]{4})\}", text[i:])
        if m:
            out.append(("code", int(m.group(1) or m.group(2), 16)))
            i += 6
            continue
        ch = text[i]
        out.append(("nl",) if ch == "\n" else ("ch", ch))
        i += 1
    return out


def header(jp):
    m = re.match(r"(?:\[FF[0-9A-F]{2}\])+", jp)
    return m.group(0) if m else ""


def box_of(jp):
    for t in tokens(jp):
        if t[0] == "code" and t[1] in BOX:
            return t[1]
    return None


def width(line):
    """cells a line takes: characters and 84xx codes 1, other codes 0."""
    return sum(1 for t in line if t[0] == "ch" or (t[0] == "code" and t[1] >> 8 == 0x84))


def lines_of(toks):
    out = [[]]
    for t in toks:
        if t[0] == "nl":
            out.append([])
        else:
            out[-1].append(t)
    return out


def marker(sid, jp):
    """The marker form of a string: same header, line and page structure, each line with text filled to the
    full box width; the first such line starts with the id."""
    box = box_of(jp) or 0xFF03
    w = BOX[box][1]
    head = header(jp)
    body = jp[len(head):]
    if box == 0xFF04:  # win quotes are re-wrapped (wq_layout): id + filler for all their lines, short of full
        _, w, most = BOX[box]
        return head + (sid + " " + FILLER * 3)[:(w - 6) * most].rstrip()
    out = []
    first = True
    pos = 0
    for line in lines_of(tokens(body)):
        codes = "".join("[%04X]" % t[1] for t in line if t[0] == "code" and t[1] >> 8 == 0xFF)
        has_text = any(t[0] == "ch" or (t[0] == "code" and t[1] >> 8 != 0xFF) for t in line)
        if not has_text:
            out.append(codes)
            continue
        if first:
            s = sid + " "
            first = False
        else:
            s = ""
        s += (FILLER * 3)[pos:pos + w - len(s)]
        pos += w
        out.append(codes + s)
    return head + "\n".join(out)


class Table:
    def __init__(self, t, d):
        self.t = t
        self.d = d
        self.glyphs = gcell.glyph_list(t)
        self.sheet_first = sum(gcell.sheet_glyphs(s[1]).shape[0] for s in t["sheets"][:-1]) * 2
        self.ntiles = self.glyphs.shape[0] * 2
        self.used = set()           # tiles kept codes draw
        self.drawn = set()          # tiles any original string draws (note_jp)
        self.alloc = {}             # char -> tile
        self.font = None

    def tile_bitmap(self, T):
        g = self.glyphs[T // 2]
        return g[:, (T % 2) * 8:(T % 2) * 8 + 8]

    def note_jp(self, codes):
        """Tiles the original strings draw (any string, kept or not)."""
        for c in codes:
            if gcell.is_glyph(c):
                T = c - 0x400
                self.drawn |= {T, T + 1}
            elif c >> 8 in range(0x84, 0x8A):
                self.drawn.add((c & 0xFFF) - 0x400)

    def keep(self, codes):
        for c in codes:
            if gcell.is_glyph(c):
                T = c - 0x400
                self.used |= {T, T + 1}
            elif c >> 8 in range(0x84, 0x8A):
                self.used.add((c & 0xFFF) - 0x400)

    def code_for(self, ch):
        if ch not in self.alloc:
            if ch == " " and 0 not in self.alloc.values() and not self.tile_bitmap(0).any():
                self.alloc[ch] = 0
            else:
                taken = self.used | set(self.alloc.values())
                free = [T for T in range(self.sheet_first, self.ntiles) if T not in taken and T != 0]
                # Letters in tiles the original text never draws (e.g. E04's sheet row 0, tiles 0x00-0x1F) came
                # out cyan where the Japanese is white (phase-8 tour; the grid's cell attribute was the same
                # 0xD000): use tiles the original strings draw first.
                free.sort(key=lambda T: (T not in self.drawn, T))
                if not free:
                    raise SystemExit("%s: out of tiles (%d chars: %s)" % (
                        self.t["id"], len(self.alloc), "".join(sorted(self.alloc))))
                self.alloc[ch] = free[0]
        return 0x8000 | (0x400 + self.alloc[ch])

    def write_tiles(self, out):
        """Write the allocated tiles into the last sheet of the table, in out (bytearray of the file)."""
        so, st = self.t["sheets"][-1]
        pix = st["pix_off"]
        row_bytes = st["w"] * 2
        for ch, T in self.alloc.items():
            if T == 0 and ch == " ":
                continue
            bm = self.font[ch]
            g = T // 2 - self.sheet_first // 2
            half = T % 2
            row, layer, col = g // 32, (g // 16) % 2, g % 16
            x0, y0 = col * 16 + half * 8, row * 16
            for y in range(16):
                for x in range(8):
                    px = x0 + x
                    o = pix + (y0 + y) * row_bytes + px // 2
                    sh = (px % 2) * 4 + layer * 2
                    out[o] = (out[o] & ~(3 << sh) & 0xFF) | (int(bm[y, x]) << sh)


def wrap_balanced(words, w):
    """Words (token lists) -> the fewest lines of at most w cells, broken so the lines are even (no one-word
    widow) and, where that costs little, after a sentence or clause ends."""
    ws = [width(x) for x in words]
    ends = [x[-1] if x[-1][0] == "ch" else ("ch", "") for x in words]
    bonus = [120 if e[1] in ".!?" else 30 if e[1] in ",;" else 0 for e in ends]
    m = len(words)
    if not m:
        return []
    # fewest lines: greedy count
    n, cur = 1, -1
    for x in ws:
        if cur + 1 + x > w and cur >= 0:
            n, cur = n + 1, x
        else:
            cur += 1 + x
    if n == 1:
        return [sum(([("ch", " ")] + x for x in words[1:]), list(words[0]))]
    target = (sum(ws) + m - n) / n
    inf = float("inf")
    # best[k][j]: cost of words[:j] in k lines
    best = [[inf] * (m + 1) for _ in range(n + 1)]
    back = [[0] * (m + 1) for _ in range(n + 1)]
    best[0][0] = 0
    for k in range(1, n + 1):
        for j in range(1, m + 1):
            ln = -1
            for i in range(j - 1, -1, -1):
                ln += 1 + ws[i]
                if ln > w:
                    break
                if best[k - 1][i] == inf:
                    continue
                c = best[k - 1][i] + (target - ln) ** 2 - (bonus[j - 1] if j < m else 0)
                if c < best[k][j]:
                    best[k][j], back[k][j] = c, i
    out, j = [], m
    for k in range(n, 0, -1):
        i = back[k][j]
        out.append(sum(([("ch", " ")] + x for x in words[i + 1:j]), list(words[i])))
        j = i
    return out[::-1]


def wq_layout(lines, w, most):
    """A win quote (FF04) as the arcade lays it out (D40): the script's lines joined and re-wrapped to w cells.
    The header codes lead; a quote of 1 or 2 lines starts one line down, on the arcade's two line positions
    (y 170 / 194), and only a 3-line quote uses the line above. Returns the lines and the count of text lines."""
    first = lines[0]
    i = 0
    while i < len(first) and first[i][0] == "code" and first[i][1] >> 8 == 0xFF:
        i += 1
    head = first[:i]
    words, cur = [], []
    for line in [first[i:]] + lines[1:]:
        for t in line + [("ch", " ")]:
            if t == ("ch", " "):
                if cur:
                    words.append(cur)
                cur = []
            else:
                cur.append(t)
    out = wrap_balanced(words, w)
    n = len(out)
    if n < most:
        out.insert(0, [])
    out = out or [[]]
    out[0] = head + out[0]
    return out, n


def encode_en(tab, sid, jp, en, errors):
    """English text -> codes (no terminator)."""
    if not en.startswith("["):
        en = header(jp) + en
    box = box_of(en) or box_of(jp)
    align, w, most = BOX.get(box, ("left", 36, 2))
    out = []
    lines = lines_of(tokens(en))
    if box == 0xFF04:
        lines, n = wq_layout(lines, w, most)
        if n > most:
            errors.append("%s: %d lines at %d cells, the win screen shows %d" % (sid, n, w, most))
    for k, line in enumerate(lines):
        if k:
            out.append(0xFF00)
        n = width(line)
        if n > w:
            errors.append("%s line %d: %d cells, box %04X takes %d" % (sid, k + 1, n, box or 0, w))
        lead = (w - n) // 2 if align == "center" and n else 0
        # header codes stay in front of the centring blanks
        i = 0
        while i < len(line) and line[i][0] == "code" and line[i][1] >> 8 == 0xFF:
            out.append(line[i][1])
            i += 1
        out += [tab.code_for(" ")] * lead
        for t in line[i:]:
            if t[0] == "code":
                out.append(t[1])
            else:
                if t[1] not in tab.font:
                    errors.append("%s: no glyph for %r" % (sid, t[1]))
                    continue
                out.append(tab.code_for(t[1]))
    return out


def find_refs(d, base, target):
    """[(lui offset, lo offset)] of lui + addiu/ori pairs building target (lo within 24 instructions)."""
    hi_a = ((target + 0x8000) >> 16) & 0xFFFF
    hi_o = target >> 16 & 0xFFFF
    out = []
    for off in range(0, len(d) - 3, 4):
        w = struct.unpack_from("<I", d, off)[0]
        if w >> 26 != 0x0F or (w & 0xFFFF) not in (hi_a, hi_o):
            continue
        r = (w >> 16) & 31
        for o2 in range(off + 4, min(off + 100, len(d) - 3), 4):
            w2 = struct.unpack_from("<I", d, o2)[0]
            op, rs, rt, imm = w2 >> 26, (w2 >> 21) & 31, (w2 >> 16) & 31, w2 & 0xFFFF
            if rs == r and op in (0x09, 0x0D):
                v = ((w & 0xFFFF) << 16)
                a = (v | imm) if op == 0x0D else (v + (imm - 0x10000 if imm & 0x8000 else imm)) & 0xFFFFFFFF
                if a == target:
                    out.append((off, o2))
                break
            if op == 0x0F and rt == r:
                break
    return out


def repoint(d, base, old, new):
    refs = find_refs(d, base, old)
    if not refs:
        raise SystemExit("no lui/addiu reference to %08X" % old)
    for lui, lo in refs:
        w2 = struct.unpack_from("<I", d, lo)[0]
        if w2 >> 26 == 0x0D:
            hi, lo16 = new >> 16, new & 0xFFFF
        else:
            hi, lo16 = ((new + 0x8000) >> 16) & 0xFFFF, new & 0xFFFF
        w = struct.unpack_from("<I", d, lui)[0]
        struct.pack_into("<I", d, lui, (w & 0xFFFF0000) | hi)
        struct.pack_into("<I", d, lo, (w2 & 0xFFFF0000) | lo16)
    return len(refs)


def compact(d, base, t, tab, blob):
    """Table too big for its slot and no room to append: shrink the sheet right after it to the glyph rows in
    use (tiles already written), keep the sheet's end where it was, and grow the table into the freed space.
    The sheet's lui/addiu reference is repointed."""
    so, st = t["sheets"][-1]
    if so - t["end"] > 3 or len(t["sheets"]) != 1:
        raise SystemExit("%s: no room to append and the sheet does not follow the table" % t["id"])
    top = max(list(tab.used) + list(tab.alloc.values()))
    rows = (top // 2) // 32 + 1
    ph = st["pix_off"] - 12                       # pixel block header: len, x, y, w, h
    keep = rows * 16 * st["w"] * 2
    tim_new = bytearray(d[so:st["pix_off"]]) + d[st["pix_off"]:st["pix_off"] + keep]
    struct.pack_into("<I", tim_new, ph - so, 12 + keep)
    struct.pack_into("<H", tim_new, ph - so + 10, rows * 16)
    new_so = (st["end"] - len(tim_new)) // 4 * 4
    if new_so - t["table"] < len(blob):
        raise SystemExit("%s: %d bytes do not fit even with the sheet cut to %d rows" % (t["id"], len(blob), rows))
    n = repoint(d, base, base + so, base + new_so)
    d[t["table"]:st["end"]] = bytes(st["end"] - t["table"])
    d[t["table"]:t["table"] + len(blob)] = blob
    d[new_so:new_so + len(tim_new)] = tim_new
    return "in place, sheet cut to %d rows and moved to %X (%d refs)" % (rows, new_so, n)


def load_script():
    out = {}
    for fn in sorted(os.listdir(SCRIPT)):
        if fn.endswith(".json"):
            with open(os.path.join(SCRIPT, fn), encoding="utf-8") as f:
                j = json.load(f)
            out[fn[:-5]] = j
    return out


def run(mode="en", qa=None, out_dir=EDIT, quiet=False):
    qa = qa or {}
    font = enfont.load()
    script = load_script()
    os.makedirs(os.path.join(out_dir, "GKK"), exist_ok=True)
    patch_exe(os.path.join(out_dir, "SLPM_861.18"))
    limits = group_limits()
    by_file = {}
    for t in gcell.tables():
        by_file.setdefault(t["file"], []).append(t)
    errors = []
    report = []
    written = set()
    for fn, tabs in sorted(by_file.items()):
        orig = open(os.path.join(OVL, fn), "rb").read()
        d = bytearray(orig)
        grp = int(fn.split("_")[1][1:], 16)
        base = BASES[grp]
        changed = False
        # tables in decreasing offset order so appends don't move each other
        for t in sorted(tabs, key=lambda t: -t["table"]):
            j = script[t["id"]]
            g00 = script.get(t["id"][:-4]) if t["id"].endswith("_g01") else None
            tab = Table(t, orig)
            tab.font = font
            strings = gcell.table_strings(orig, t)
            for _, codes in strings:
                tab.note_jp(codes)
            texts = []
            for k, s in enumerate(j["strings"]):
                en = s["en"]
                if not en and g00 is not None:
                    en = g00["strings"][k]["en"]
                if mode == "marker":
                    en = marker(s["id"], s["jp"])
                if s["id"] in qa:
                    en = qa[s["id"]]
                texts.append(en)
            if not any(texts):
                continue
            for (o, codes), en in zip(strings, texts):
                if not en:
                    tab.keep(codes)
            new = []
            for s, (o, codes), en in zip(j["strings"], strings, texts):
                new.append(encode_en(tab, s["id"], s["jp"], en, errors) if en else codes)
            blob = gcell.build_table(new)
            old_len = t["end"] - t["table"]
            tab.write_tiles(d)
            if len(blob) <= old_len:
                d[t["table"]:t["end"]] = blob + bytes(old_len - len(blob))
                where = "in place"
            elif (len(d) + 3) // 4 * 4 + len(blob) > limits[grp]:
                where = compact(d, base, t, tab, blob)
            else:
                d[t["table"]:t["end"]] = bytes(old_len)
                while len(d) % 4:
                    d.append(0)
                new_off = len(d)
                d += blob
                n = repoint(d, base, base + t["table"], base + new_off)
                where = "moved to %X (%d refs)" % (new_off, n)
            report.append("%-9s %4d -> %5d bytes, %3d tiles, %s" % (t["id"], old_len, len(blob), len(tab.alloc), where))
            changed = True
        if changed:
            if len(d) > limits[grp]:
                errors.append("%s: %d bytes, past its group's limit %d" % (fn, len(d), limits[grp]))
            with open(os.path.join(out_dir, "GKK", fn), "wb") as f:
                f.write(d)
            written.add(fn)
    # stale edits from an earlier run
    for fn in os.listdir(os.path.join(out_dir, "GKK")):
        if fn not in written:
            os.remove(os.path.join(out_dir, "GKK", fn))
    if not quiet:
        print("\n".join(report))
    if errors:
        print("\n".join("ERROR " + e for e in errors))
        raise SystemExit("insert: %d errors" % len(errors))
    return report


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--marker", action="store_true")
    ap.add_argument("--qa", action="append", default=[], help="ID=text (\\n for a new line)")
    a = ap.parse_args()
    qa = {}
    for q in a.qa:
        k, v = q.split("=", 1)
        qa[k] = v.replace("\\n", "\n")
    run("marker" if a.marker else "en", qa)


if __name__ == "__main__":
    main()

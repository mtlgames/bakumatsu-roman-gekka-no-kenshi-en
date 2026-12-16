"""extract.py: glyph-cell string tables <-> script/*.json (phase 4). Format: tools/gcell.py, docs/re/text.md.

  python -X utf8 tools/extract.py dump [--force]   # script/<table>.json for every table; never overwrites a
                                                   # file without --force (English lives there)
  python -X utf8 tools/extract.py check            # roundtrip + coverage on the original disc; exit 1 on failure
  python -X utf8 tools/extract.py glyphs [--out work/glyphs]   # label pages: every tbl/glyphs.tsv row, numbered,
                                                   # beside its label, to re-check a reading

script/<table>.json: {"table", "file", "offset", "end", "sheets", "strings": [{"id", "ptr", "jp", "en",
"status", "notes"[, "same_as"]}]}. ids are "<table>.<index>" (index in the pointer table). "same_as" marks a
string of a g01 copy (MSD_g01, TEMP_g01) whose codes equal the g00 string of that id.
"""
import argparse
import json
import os
import struct
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(os.path.join(ROOT, "tools"))
import gcell  # noqa: E402
import tim  # noqa: E402

SCRIPT = os.path.join(ROOT, "script")
EXE = os.path.join(ROOT, "work", "disc", "tree", "SLPM_861.18")
GAL = os.path.join(ROOT, "work", "ovl", "GAL")

# Runs the out-of-table scan flags that are not text (checked by hand: frame/offset tables and code bytes;
# docs/re/text.md "Coverage"). (file, start offset).
KNOWN_DATA = {
    ("005_g00_05.bin", 0x84AEE), ("006_g00_06.bin", 0x77CBE), ("006_g00_06.bin", 0x78EBA),
    ("008_g00_08.bin", 0x7E48E), ("008_g00_08.bin", 0x7F02C), ("078_g00_6D.bin", 0x614),
    ("089_g00_78.bin", 0x650), ("103_g01_05.bin", 0x84AEE), ("104_g01_06.bin", 0x77CBE),
    ("104_g01_06.bin", 0x78EBA), ("106_g01_08.bin", 0x7E48E), ("106_g01_08.bin", 0x7F02C),
    ("169_g02_CA.bin", 0x4E6), ("174_g02_CF.bin", 0x1EC),
}
G01_OF = {"MSD_g01": "MSD", "TEMP_g01": "TEMP"}


def read(path):
    with open(path, "rb") as f:
        return f.read()


def table_json(t, d, codec):
    strings = []
    for i, (ptr, codes) in enumerate(gcell.table_strings(d, t)):
        strings.append({"id": "%s.%03d" % (t["id"], i), "ptr": "0x%X" % ptr, "jp": codec.decode(codes),
                        "en": "", "status": "", "notes": ""})
    return {"table": t["id"], "file": t["file"], "offset": "0x%X" % t["table"], "end": "0x%X" % t["end"],
            "sheets": ["0x%X" % o for o, _ in t["sheets"]], "strings": strings}


def all_tables():
    labels = gcell.load_labels()
    for t in gcell.tables():
        d = read(os.path.join(gcell.OVL, t["file"]))
        yield t, d, gcell.Codec(gcell.glyph_list(t), labels)


def dump(force):
    os.makedirs(SCRIPT, exist_ok=True)
    codes_of = {}
    docs = []
    for t, d, codec in all_tables():
        codes_of[t["id"]] = [c for _, c in gcell.table_strings(d, t)]
        docs.append(table_json(t, d, codec))
    wrote = kept = 0
    for doc in docs:
        base = G01_OF.get(doc["table"])
        if base:
            for i, s in enumerate(doc["strings"]):
                if i < len(codes_of[base]) and codes_of[base][i] == codes_of[doc["table"]][i]:
                    s["same_as"] = "%s.%03d" % (base, i)
        path = os.path.join(SCRIPT, doc["table"] + ".json")
        if os.path.exists(path) and not force:
            kept += 1
            continue
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            json.dump(doc, f, ensure_ascii=False, indent=1)
            f.write("\n")
        wrote += 1
    print("dump: wrote %d, kept %d existing (use --force to overwrite)" % (wrote, kept))


def is_code(c):
    hi, lo = c >> 8, c & 0xFF
    return (4 <= hi <= 9 and not lo & 1) or (hi == 0x84 and lo < 8) or (hi == 0xFF and lo <= 0x14)


def scan_outside(path, d, covered):
    """Text-like glyph-string runs (>= 3 codes with >= 3 distinct, non-monotonic glyphs, ending in 0xFFFF)
    outside `covered` ranges and outside TIMs. Returns [(start, end)]."""
    mask = bytearray(len(d))
    o = 0
    while o < len(d) - 20:
        t = tim.parse(d, o)
        if t:
            mask[o:t["end"]] = b"\1" * (t["end"] - o)
            o = t["end"]
            continue
        o += 4
    for a, e in covered:
        mask[a:e] = b"\1" * (e - a)
    hits = []
    run = glyphs = 0
    start = None
    seq = []
    for p in range(0, len(d) - 1, 2):
        c = d[p] | d[p + 1] << 8
        if mask[p]:
            run = 0
            seq = []
        elif c == 0xFFFF and run >= 3:
            gs = [x for x in seq if 4 <= x >> 8 <= 9]
            if len(set(gs)) >= 3 and not all(b >= a for a, b in zip(gs, gs[1:])):
                hits.append((start, p + 2))
            run = 0
            seq = []
        elif is_code(c):
            if run == 0:
                start = p
            run += 1
            seq.append(c)
        else:
            run = 0
            seq = []
    return hits


def check():
    """Return a list of failure strings (empty = pass)."""
    fails = []
    n_str = n_tab = 0
    covered = {}
    for t, d, codec in all_tables():
        n_tab += 1
        strings = gcell.table_strings(d, t)
        re_codes = []
        for ptr, codes in strings:
            n_str += 1
            text = codec.decode(codes)
            try:
                back = codec.encode(text)
            except ValueError as e:
                fails.append("%s %X: encode failed: %s" % (t["id"], ptr, e))
                continue
            if back != codes:
                fails.append("%s %X: roundtrip differs" % (t["id"], ptr))
            re_codes.append(back)
        # the rebuilt table covers the original range byte for byte
        if len(re_codes) == len(strings) and gcell.build_table(re_codes) != d[t["table"]:t["end"]]:
            fails.append("%s: rebuilt table != original bytes %X-%X" % (t["id"], t["table"], t["end"]))
        # between the last string and the glyph sheet only zero padding (< 4 bytes)
        gap = d[t["end"]:t["sheets"][0][0]] if t["sheets"][0][0] >= t["end"] else b""
        nxt = [a for a, _n in gcell.find_tables(d) if a >= t["end"]]
        if not nxt or nxt[0] > t["sheets"][0][0]:
            if len(gap) >= 4 or gap.strip(b"\0"):
                fails.append("%s: %d unexplained bytes between table end %X and sheet" % (t["id"], len(gap), t["end"]))
        covered.setdefault(t["file"], []).append((t["table"], t["end"]))
        # script in sync
        path = os.path.join(SCRIPT, t["id"] + ".json")
        if not os.path.exists(path):
            fails.append("%s: script/%s.json missing (run dump)" % (t["id"], t["id"]))
            continue
        with open(path, encoding="utf-8") as f:
            doc = json.load(f)
        if len(doc["strings"]) != len(strings):
            fails.append("%s: script has %d strings, disc %d" % (t["id"], len(doc["strings"]), len(strings)))
        for s, (ptr, codes) in zip(doc["strings"], strings):
            if s["jp"] != codec.decode(codes) or int(s["ptr"], 16) != ptr:
                fails.append("%s: jp/ptr out of date (labels changed? dump --force keeps no English!)" % s["id"])
                break
    # coverage: no glyph strings outside the tables, anywhere on the disc
    files = [(f, os.path.join(gcell.OVL, f)) for f in sorted(os.listdir(gcell.OVL))]
    files += [(f, os.path.join(GAL, f)) for f in sorted(os.listdir(GAL))] + [("SLPM_861.18", EXE)]
    for name, path in files:
        for a, e in scan_outside(path, read(path), covered.get(name, [])):
            if (name, a) not in KNOWN_DATA:
                fails.append("%s %X-%X: glyph-string-like run outside every table" % (name, a, e))
    print("check: %d tables, %d strings, %d files scanned, %d failures" % (n_tab, n_str, len(files), len(fails)))
    return fails


def glyph_pages(out):
    from PIL import Image, ImageDraw, ImageFont
    os.makedirs(out, exist_ok=True)
    labels = gcell.load_labels()
    bm = {}
    for t, d, codec in all_tables():
        for g, k in zip(gcell.glyph_list(t), codec.keys):
            bm.setdefault(k, g)
    rows = [(k, ch) for k, ch in labels.items()]
    try:
        font = ImageFont.truetype("C:/Windows/Fonts/msgothic.ttc", 24)
    except OSError:
        font = None
    per, z, cw, ch_ = 64, 3, 16 * 3 + 40, 16 * 3 + 14
    for p in range(0, len(rows), per):
        chunk = rows[p:p + per]
        im = Image.new("L", (8 * cw, ((len(chunk) + 7) // 8) * ch_), 0)
        dr = ImageDraw.Draw(im)
        for i, (k, ch) in enumerate(chunk):
            x, y = (i % 8) * cw, (i // 8) * ch_
            dr.text((x + 2, y), str(p + i), fill=140)
            if k in bm:
                a = np.kron(np.where(bm[k] == 3, 255, np.where(bm[k] == 1, 50, 0)).astype(np.uint8),
                            np.ones((z, z), np.uint8))
                im.paste(Image.fromarray(a), (x + 2, y + 12))
            dr.text((x + 16 * z + 8, y + 22), ch, fill=255, font=font)
        im.save(os.path.join(out, "glyphs_%03d.png" % p))
    print("%d glyphs -> %s" % (len(rows), out))


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["dump", "check", "glyphs"])
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--out", default=os.path.join(ROOT, "work", "glyphs"))
    a = ap.parse_args(argv[1:])
    if a.cmd == "dump":
        dump(a.force)
    elif a.cmd == "glyphs":
        glyph_pages(a.out)
    else:
        fails = check()
        for f in fails[:50]:
            print("FAIL", f)
        return 1 if fails else 0
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))

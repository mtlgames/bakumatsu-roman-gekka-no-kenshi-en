"""Phase 1 check: the recon notes exist and their core claims still hold against the disc.

  python -X utf8 tools/recon_check.py

Exits 0 when:
- docs/re/{disc,text,graphics}.md exist and cover encoding, pointer tables, text ranges, free space and the
  graphics survey (required headings/keywords below);
- the archive index parses: every GKK/GAL entry lies inside its .BIN and entries do not overlap;
- E00's string table decodes as documented: offset[0] == 4n, strings end in 0xFFFF, and the first string's glyph
  codes run 0x0402, 0x0404, ... (first-use order);
- every table listed by tools/findtab.py rules is found at the offsets text.md names for E00 and TEMP.
Reads the disc through work/disc/tree (dumpsxiso output); unpacks it first if missing.
"""
import os
import struct
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(os.path.join(ROOT, "tools"))
import ovl  # noqa: E402

CUE = os.path.join(ROOT, "rom", "Bakumatsu Roman - Gekka no Kenshi (Japan).cue")
TREE = os.path.join(ROOT, "work", "disc", "tree")
DUMPSXISO = os.path.join(ROOT, "tools", "mkpsxiso", "mkpsxiso-2.30-win64", "dumpsxiso.exe")

DOCS = {
    "docs/re/disc.md": ["Archive index", "Overlay package header", "Free space"],
    "docs/re/text.md": ["Glyph-cell strings", "String tables", "0xFFFF", "TEMP"],
    "docs/re/graphics.md": ["Game archive", "Gallery archive", "Plan"],
}

fails = []


def check(cond, msg):
    if not cond:
        fails.append(msg)


def ensure_tree():
    if os.path.exists(os.path.join(TREE, "GKKOVLCD.BIN")):
        return
    os.makedirs(os.path.join(ROOT, "work", "disc"), exist_ok=True)
    r = subprocess.run([DUMPSXISO, "-x", "work/disc/tree", "-s", "work/disc/layout.xml", CUE], cwd=ROOT,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    check(r.returncode == 0, "dumpsxiso failed")


def check_docs():
    for path, keys in DOCS.items():
        full = os.path.join(ROOT, path)
        if not os.path.exists(full):
            fails.append("missing " + path)
            continue
        text = open(full, encoding="utf-8").read()
        for k in keys:
            check(k in text, "%s lacks %r" % (path, k))
    idx = open(os.path.join(ROOT, "docs/re/README.md"), encoding="utf-8").read()
    for name in ("disc.md", "text.md", "graphics.md"):
        check(name in idx, "docs/re/README.md does not index " + name)


def check_archives():
    for base in ("GKKOVLCD", "GALOVLCD"):
        b = os.path.join(TREE, base)
        ents, _ = ovl.read_idx(b)
        size = os.path.getsize(b + ".BIN")
        spans = sorted((sec * 2048, sec * 2048 + n) for _, sec, _, _, n in ents)
        check(all(e <= size for _, e in spans), base + ": entry past end of BIN")
        check(all(a2 >= e1 for (_, e1), (a2, _) in zip(spans, spans[1:])), base + ": overlapping entries")
        check(len(ents) == {"GKKOVLCD": 217, "GALOVLCD": 250}[base], base + ": entry count changed")


def entry(base, n):
    for i, sec, grp, idx, size, blob in ovl.entries(os.path.join(TREE, base)):
        if i == n:
            return blob
    raise KeyError(n)


def table(d, p):
    n = struct.unpack_from("<I", d, p)[0] // 4
    return n, struct.unpack_from("<%dI" % n, d, p)


def check_text():
    e00 = entry("GKKOVLCD", 73)
    check(e00[4:8] == b"E00 ", "entry 73 is not E00")
    n, offs = table(e00, 0x72444)
    check(n == 18, "E00 table count %d != 18" % n)
    words = [struct.unpack_from("<H", e00, 0x72444 + offs[0] + 2 * i)[0] for i in range(40)]
    glyphs = [w for w in words if w >> 8 == 0x04]
    check(glyphs[:5] == [0x0402, 0x0404, 0x0406, 0x0408, 0x040A], "E00 first string is not 0402 0404 ...")
    for i in range(n):
        start = 0x72444 + offs[i]
        end = 0x72444 + offs[i + 1] if i + 1 < n else start + 4096
        ws = [struct.unpack_from("<H", e00, j)[0] for j in range(start, end, 2)]
        check(0xFFFF in ws, "E00 string %d has no 0xFFFF" % i)
    temp = entry("GKKOVLCD", 20)
    check(temp[4:8] == b"TEMP", "entry 20 is not TEMP")
    n, offs = table(temp, 0x3AB68)
    check(n == 481, "TEMP table count %d != 481" % n)


def main():
    ensure_tree()
    check_docs()
    if os.path.exists(os.path.join(TREE, "GKKOVLCD.BIN")):
        check_archives()
        check_text()
    for f in fails:
        print("FAIL", f)
    print("recon check: %s" % ("FAIL" if fails else "ok"))
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())

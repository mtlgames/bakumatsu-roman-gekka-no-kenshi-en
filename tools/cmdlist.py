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
LIMIT = 0x9123C  # largest entry of load groups g00 / g01 (004 / 102): an overlay may grow up to it (insert.py)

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


SHEETS = {0: ("GKK_096_g00_7F_025228", 0), 1: ("GKK_096_g00_7F_025A6C", 0), 2: ("GKK_096_g00_7F_025A6C", 16),
          3: ("GKK_096_g00_7F_025A6C", 32), 4: ("GKK_096_g00_7F_0272B0", 0), 5: ("GKK_096_g00_7F_0272B0", 16),
          6: ("GKK_096_g00_7F_0272B0", 32)}


def clst_sheet(stem):
    """work/tims name of the CLST sheet (GKK_068) of a character overlay: sheet k for overlay k, 014/015/016 reuse
    4/6/11's glyphs (their lists are copies), 017 uses sheet 14."""
    import glob as g
    names = sorted(os.path.basename(p)[:-4] for p in g.glob(os.path.join(ROOT, "work", "tims", "GKK_068_*.png")))
    k = int(stem[:3]) % 98
    k = {14: 4, 15: 6, 16: 11, 17: 14}.get(k, k)
    return names[k]


def render(stem, off, out):
    """PNG of one list as the game draws it: each string a row of 16x16 cells at 15 px (icons as grey boxes)."""
    from PIL import Image, ImageDraw
    buf = open(os.path.join(OVL, stem + ".bin"), "rb").read()
    lst = parse(buf, off)
    tims = {}

    def tim(n):
        if n not in tims:
            tims[n] = Image.open(os.path.join(ROOT, "work", "tims", n + ".png")).convert("RGB")
        return tims[n]
    w = 24 + 15 * max(len(g) for _, g in lst) + 2
    im = Image.new("RGB", (w, 18 * len(lst)), (0, 0, 64))
    d = ImageDraw.Draw(im)
    for i, (fl, g) in enumerate(lst):
        y = 18 * i + 1
        d.text((1, y + 3), f"{i:02d}", fill=(255, 255, 0) if fl != 0x80 else (120, 120, 120))
        x = 24
        for b in g:
            row, u = b & 15, b & 0xF0
            if row in SHEETS:
                n, v = SHEETS[row]
                im.paste(tim(n).crop((u, v, u + 16, v + 16)), (x, y))
            elif row in (8, 9):
                im.paste(tim(clst_sheet(stem)).crop((u, 16 * (row - 8), u + 16, 16 * (row - 7))), (x, y))
            else:
                d.rectangle((x + 2, y + 2, x + 13, y + 13), outline=(160, 160, 160))
            x += 15
    im = im.resize((im.width * 2, im.height * 2), Image.NEAREST)
    im.save(out)


TSV = os.path.join(ROOT, "gfx", "cmdlist.tsv")
GROUP = "g9cmdlist"
NARROW = {0x78, 0xA8, 0xB6, 0xC6}  # the draw advances 10 px after these: never give them to a text cell
# cells of the battle sheets on page 960,0 open to English: rows 1-6, and row 0 past the arrows / + / OR
# (cols 8-15: 溜 連 轟 弾 and blanks; the 11-px advance only applies to row-0 cols 0-6)
SHARED = [(c << 4) | r for r in range(1, 7) for c in range(16)] + [c << 4 for c in range(8, 16)]


def keep_byte(b):
    """Bytes a command line keeps when its note is replaced: arrows / + / OR (row 0 cols 0-7), icons (A-F),
    digits. 溜 / 連 (row 0 cols 8, 9) are note glyphs."""
    r, c = b & 15, b >> 4
    return (r == 0 and c <= 7) or r >= 10 or (r == 2 and c >= 11) or (r == 3 and c <= 3)


def load_tl(path=TSV):
    """{(list name, string index): English} from gfx/cmdlist.tsv (list = <stem>_<offset hex>)."""
    out = {}
    if not os.path.exists(path):
        return out
    for ln, line in enumerate(open(path, encoding="utf-8").read().splitlines(), 1):
        if ln == 1 or not line.strip() or line.startswith("#"):
            continue
        p = line.split("\t")
        out[(p[0], int(p[1]))] = p[3]
    return out


def strip(text):
    """English text as 16-px cells for the 15-px advance: [(16, 16) uint8], fill 3, outline 1, column 15 clear."""
    import numpy as np
    sys.path.append(os.path.join(ROOT, "tools"))
    import gfxpieces
    m, o = gfxpieces.word(text, strip.font) if text else (np.zeros((16, 1), bool),) * 2
    img = np.zeros((16, max(15, -(-m.shape[1] // 15) * 15)), np.uint8)
    img[:, :m.shape[1]][o] = 1
    img[:, :m.shape[1]][m] = 3
    cells = []
    for k in range(img.shape[1] // 15):
        c = np.zeros((16, 16), np.uint8)
        c[:, :15] = img[:, 15 * k:15 * k + 15]
        cells.append(c)
    return cells


def sheet_of(stem):
    return clst_sheet(stem)


def plan(tl=None):
    """Lay every translated string into cells. Returns (strings {(stem, off): [(flag, bytes)]},
    cells {sheet name or 'shared': {code: (16,16) array}}). Raises SystemExit when a pool or a list overflows."""
    import numpy as np
    sys.path.append(os.path.join(ROOT, "tools"))
    import gfxpieces
    strip.font = gfxpieces.strokes()
    tl = load_tl() if tl is None else tl
    lists = {}
    seen = set()
    for stem, off, _, _, _, lst in scan():
        if stem.split("_")[1] == "g00" and (stem, off) not in seen:
            seen.add((stem, off))
            lists[(stem, off)] = lst
    # each translated string -> its English cells (bytes decided below)
    want = {}  # (stem, off, i) -> (prefix bytes, [cells], suffix bytes)
    for (stem, off), lst in lists.items():
        for i, (fl, g) in enumerate(lst):
            en = tl.get((f"{stem}_{off:05X}", i))
            if en is None:
                continue
            if fl != 0x80:
                cs = strip(en)
                if len(cs) > 9:  # the name bar is 144 px from x 8: 9 cells of 15 px
                    raise SystemExit(f"cmdlist: {stem} {off:X} #{i} {en!r} is {len(cs)} cells, the bar holds 9")
                want[(stem, off, i)] = ([], cs, [])
            else:
                idx = [k for k, b in enumerate(g) if not keep_byte(b)]
                if not idx:
                    raise SystemExit(f"cmdlist: {stem} {off:X} #{i}: a translated command line with no note")
                if idx[-1] - idx[0] + 1 != len(idx):
                    raise SystemExit(f"cmdlist: {stem} {off:X} #{i}: the note is split by kept glyphs "
                                     f"({' '.join(f'{b:02X}' for b in g)}): one note run per line")
                want[(stem, off, i)] = (g[:idx[0]], strip(en), g[idx[-1] + 1:])
    # cells per CLST sheet; a cell used by 2+ sheets goes to the shared rows
    users = {}
    notlast = set()  # cells that something is drawn after: they may not take a narrow-advance code
    for (stem, off, i), (_, cs, suf) in want.items():
        for k, c in enumerate(cs):
            users.setdefault(c.tobytes(), set()).add(sheet_of(stem))
            if k < len(cs) - 1 or suf:
                notlast.add(c.tobytes())
    # bytes still drawn after the rewrite (untranslated strings, kept command bytes) keep their cells
    reserved = {"shared": set()}
    for (stem, off), lst in lists.items():
        for i, (fl, g) in enumerate(lst):
            w = want.get((stem, off, i))
            keep = g if w is None else w[0] + w[2]
            for b in keep:
                reserved.setdefault(sheet_of(stem) if b & 15 in (8, 9) else "shared", set()).add(b)
    free_shared = [b for b in SHARED if b not in NARROW and b not in reserved["shared"]]
    from PIL import Image

    def sheet_codes(sh):  # a 256x16 sheet has row 8 only
        h = Image.open(os.path.join(ROOT, "work", "tims", sh + ".png")).height
        return [(c << 4) | r for r in range(8, 8 + h // 16) for c in range(16)]
    for (stem, off) in lists:
        reserved.setdefault(sheet_of(stem), set())
    pools = {sh: [b for b in sheet_codes(sh) if b not in NARROW and b not in rs]
             for sh, rs in reserved.items() if sh != "shared"}
    code = {}  # (sheet or 'shared', cell bytes) -> byte
    cells = {"shared": {}}
    # narrow-advance codes (free ones) for cells only ever drawn last in a string: the advance after them is unused
    narrow = {sh: [b for b in (sheet_codes(sh) if sh != "shared" else SHARED) if b in NARROW and b not in rs]
              for sh, rs in reserved.items()}

    def put(where, key, arr):
        if key not in notlast and narrow.get(where):
            b = narrow[where].pop(0)
        elif where == "shared":
            if not free_shared:
                if key not in notlast and narrow.get("shared"):
                    return put("shared", key, arr)
                raise SystemExit("cmdlist: the shared cells of page 960,0 are full")
            b = free_shared.pop(0)
        else:
            pool = pools[where]
            if not pool:
                return put("shared", key, arr)
            b = pool.pop(0)
        cells.setdefault(where if b & 15 >= 8 else "shared", {})[b] = arr
        return b
    for key, us in sorted(users.items(), key=lambda kv: (-len(kv[1]), sorted(kv[1]))):
        if len(us) > 1:
            code[("shared", key)] = put("shared", key, np.frombuffer(key, np.uint8).reshape(16, 16))
    out = {k: [(fl, list(g)) for fl, g in lst] for k, lst in lists.items()}
    for (stem, off, i), (pre, cs, suf) in sorted(want.items()):
        sh = sheet_of(stem)
        bs = []
        for c in cs:
            key = c.tobytes()
            b = code.get(("shared", key)) or code.get((sh, key))
            if b is None:
                b = code[(sh, key)] = put(sh, key, c)
                if b & 15 < 8:
                    code[("shared", key)] = b
            bs.append(b)
        out[(stem, off)][i] = (out[(stem, off)][i][0], pre + bs + suf)
    errs = []
    grow = {}
    for (stem, off), lst in out.items():
        old = sum(len(g) + 2 for _, g in lists[(stem, off)])
        new = sum(len(g) + 2 for _, g in lst)
        if new > old:  # appended to the overlay instead: it may grow up to its load group's largest entry
            grow[stem] = grow.get(stem, 0) + (new + 3) // 4 * 4
            if os.path.getsize(os.path.join(OVL, stem + ".bin")) + grow[stem] > LIMIT:
                errs.append(f"cmdlist: {stem} list {off:X} needs {new} bytes, has {old}, and the overlay cannot "
                            f"grow: shorten its strings")
    if errs:
        raise SystemExit("\n".join(errs))
    return out, cells


def draw(out_dir=None):
    """Write the redrawn sheets (CLST TIMs, g00 + g01 names, and the battle sheets 0x25A6C / 0x272B0) as indexed
    PNGs for gfx.apply: gfx/out/g9cmdlist/<TIM>.png."""
    import numpy as np
    from PIL import Image
    sys.path.append(os.path.join(ROOT, "tools"))
    import gfxtext  # noqa: F401  (export helper below)
    out_dir = out_dir or os.path.join(ROOT, "gfx", "out", GROUP)
    os.makedirs(out_dir, exist_ok=True)
    _, cells = plan()
    imgs = {}

    def base(name):
        if name not in imgs:
            p = os.path.join(ROOT, "work", "gfx", "jp", name + ".png")
            if not os.path.exists(p):
                import subprocess
                subprocess.run([sys.executable, "-X", "utf8", os.path.join(ROOT, "tools", "gfxtext.py"), "export",
                                name], check=True, capture_output=True)
            im = Image.open(p)
            imgs[name] = (np.array(im), im.getpalette())
        return imgs[name][0]
    for where, cs in cells.items():
        for b, arr in cs.items():
            r, u = b & 15, b & 0xF0
            if r < 8:
                n, v = SHEETS[r]
                base(n)[v:v + 16, u:u + 16] = arr
            else:
                for n in (where, where.replace("GKK_068_g00_44", "GKK_166_g01_44")):
                    base(n)[16 * (r - 8):16 * (r - 7), u:u + 16] = arr
    for n, (a, pal) in imgs.items():
        im = Image.fromarray(a, "P")
        im.putpalette(pal)
        im.save(os.path.join(out_dir, n + ".png"))
    print(f"cmdlist: {len(imgs)} sheets, {sum(len(c) for c in cells.values())} cells")


def apply(edit):
    """Build step: rewrite every translated command list in place (overlay and its g01 copy, from edit/GKK if the
    build wrote it), after checking the committed sheets in gfx/out/g9cmdlist match plan()."""
    import tempfile
    if not os.path.exists(TSV):
        return 0
    with tempfile.TemporaryDirectory() as tmp:
        draw(tmp)
        for n in os.listdir(tmp):
            a = open(os.path.join(tmp, n), "rb").read()
            p = os.path.join(ROOT, "gfx", "out", GROUP, n)
            from PIL import Image
            import numpy as np
            if not os.path.exists(p) or not (np.array(Image.open(p)) == np.array(Image.open(os.path.join(tmp, n)))).all():
                raise SystemExit(f"cmdlist: gfx/out/{GROUP}/{n} is stale: run tools/cmdlist.py draw")
            del a
    strings, _ = plan()
    ptrs = {(stem, off): ptr for stem, off, ptr, _, _, _ in scan() if stem.split("_")[1] == "g00"}
    n = moved = 0
    for (stem, off), lst in strings.items():
        k = int(stem[:3])
        for cp in (stem, f"{k + 98:03d}_g01_{stem.split('_')[2]}"):
            path = os.path.join(edit, "GKK", cp + ".bin")
            src = path if os.path.exists(path) else os.path.join(OVL, cp + ".bin")
            buf = bytearray(open(src, "rb").read())
            old = parse(bytes(buf), off)
            end = off + 2 + sum(len(g) + 2 for _, g in old)
            body = b"".join(bytes([fl] + g + [0xFF]) for fl, g in lst)
            if len(body) <= end - off - 2:
                buf[off + 2:end] = body + bytes(end - off - 2 - len(body))
            else:  # append the whole list (header + strings), 4-aligned, and repoint the overlay's pointer to it
                base = BASES[cp.split("_")[1]]
                p = ptrs[(stem, off)]
                if struct.unpack_from("<I", buf, p)[0] != base + off:
                    raise SystemExit(f"cmdlist: {cp} {p:X} does not point at the list {off:X}")
                buf += bytes(-len(buf) % 4)
                new_off = len(buf)
                buf += bytes(buf[off:off + 2]) + body
                buf += bytes(-len(buf) % 4)
                if len(buf) > LIMIT:
                    raise SystemExit(f"cmdlist: {cp} grows past {LIMIT:X}")
                struct.pack_into("<I", buf, p, base + new_off)
                moved += 1
            os.makedirs(os.path.dirname(path), exist_ok=True)
            open(path, "wb").write(bytes(buf))
            n += 1
    print(f"cmdlist: {len(strings)} lists rewritten ({n} files, {moved} lists appended)")
    return n


def main():
    a = sys.argv[1:]
    if a and a[0] == "draw":
        draw()
        return
    if a and a[0] == "render":
        # cmdlist.py render OUTDIR : one PNG per g00 list (<stem>_<offset>.png), zoom 2
        os.makedirs(a[1], exist_ok=True)
        seen = set()
        for stem, off, _, _, _, _ in scan():
            if stem.split("_")[1] == "g00" and (stem, off) not in seen:
                seen.add((stem, off))
                render(stem, off, os.path.join(a[1], f"{stem}_{off:05X}.png"))
        return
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

"""gtile.py: codec for the game's compressed 4bpp tile sets (16x16 tiles, 128 bytes each), decoded by the EXE at
0x80020FD4 (tables at EXE 0x80067528 = t2, copied to the scratchpad). Used by the player-select portraits, names,
style panels and VS banners (docs/re/graphics.md "Compressed tile sets").

Tile set: u32 per tile, entry = mode << 20 | count << 24 | offset (20 bits, from the set's start).
Modes: 0 delta-Huffman ((count+32) words straight into the tile), 1 blank, 2 mask + Huffman-coded words,
3 copy tile N (u16 after the mask) + Huffman-coded masked words, 4 raw 128 bytes, 5 mask + raw words,
6 copy tile N + raw masked words. The mask is a u32, bit 31 = word 0.

  python -X utf8 tools/gtile.py png FILE OFFSET COUNT OUT.png [--cols 16] [--first 0]   # render tiles (grey)
Library: decode_tile(buf, base, index) -> 128 bytes; encode_tile(tile) -> (mode, count, payload);
repack(buf, base, {index: tile}) -> buf with the set rebuilt in place.
"""
import struct
import sys
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXE = os.path.join(ROOT, "work", "disc", "tree", "SLPM_861.18")
T2 = 0x57D20  # file offset of the decoder's table block (RAM 0x80067528)

_tables = None


def tables():
    global _tables
    if _tables is None:
        e = open(EXE, "rb").read()
        t1 = [tuple(e[T2 + 0x68 + 3 * i:T2 + 0x68 + 3 * i + 3]) for i in range(64)]
        t2 = [tuple(e[T2 + 0x128 + 3 * i:T2 + 0x128 + 3 * i + 3]) for i in range(64)]
        _tables = (t1, t2)
    return _tables


def huff(buf, p, nbytes):
    """Delta-Huffman decoder (EXE 0x800211D0): nbytes of 4bpp pixels from buf[p:]."""
    t1, t2 = tables()
    out = bytearray()
    s4 = struct.unpack_from(">I", buf, p)[0]
    p += 4
    s5 = 0
    s3 = 0
    left = nbytes
    tab = t1
    while True:
        if tab is t1 and left <= 0:
            break
        ln, act, d = tab[s4 >> 26]
        s4 = (s4 << ln) & 0xFFFFFFFF
        s5 += ln
        if s5 & 16:
            s5 -= 16
            v = (buf[p] << 8) | buf[p + 1]
            p += 2
            s4 |= (v << s5) & 0xFFFFFFFF
        tab = t1
        b = lambda v: (v << 4) | v
        if act == 0:
            out.append(b(s3)); left -= 1
        elif act == 1:
            o = s3; s3 = (s3 + d) & 15; out.append(o | s3 << 4); left -= 1
        elif act == 2:
            out += bytes([b(s3)] * 2); left -= 2
        elif act == 3:
            o = s3; s3 = (s3 + d) & 15; x = o | s3 << 4; out.append(x); out.append((x & 0xF0) | s3); left -= 2
        elif act == 4:
            out.append(b(s3)); s3 = (s3 + d) & 15; out.append(b(s3)); left -= 2
        elif act == 5:
            out.append(b(s3)); o = s3; s3 = (s3 + d) & 15; out.append(o | s3 << 4); left -= 2
        elif act == 6:
            out += bytes([b(s3)] * 3); left -= 3
        elif act == 7:
            tab = t2
        elif act == 8:
            s3 = (s3 + d) & 15; tab = t2
        elif act == 9:
            s3 = (s3 + d) & 15; out.append(b(s3)); left -= 1
        elif act == 10:
            s3 = (s3 + d) & 15; o = s3; s3 = (s3 + (d >> 4)) & 15; out.append(o | s3 << 4); left -= 1
        elif act == 11:
            s3 = (s3 + d) & 15; out += bytes([b(s3)] * 2); left -= 2
        else:
            raise ValueError(f"bad action {act}")
    return bytes(out)


def masked(tile, mask, words):
    t = bytearray(tile)
    k = 0
    for i in range(32):
        if mask & (0x80000000 >> i):
            t[4 * i:4 * i + 4] = words[4 * k:4 * k + 4]
            k += 1
    return bytes(t)


def entry(buf, base, index):
    w = struct.unpack_from("<I", buf, base + 4 * index)[0]
    return (w >> 20) & 15, (w >> 24) & 0x3F, base + (w & 0xFFFFF)


def decode_tile(buf, base, index):
    mode, cnt, p = entry(buf, base, index)
    if mode == 1:
        return bytes(128)
    if mode == 4:
        return bytes(buf[p:p + 128])
    if mode == 0:
        return huff(buf, p, (cnt + 32) * 4)[:128]
    mask = struct.unpack_from("<I", buf, p)[0]
    if mode in (2, 5):
        tile, p = bytes(128), p + 4
    elif mode in (3, 6):
        tile, p = decode_tile(buf, base, struct.unpack_from("<H", buf, p + 4)[0]), p + 6
    else:
        raise ValueError(f"tile {index}: mode {mode}")
    n = bin(mask).count("1")
    words = huff(buf, p, n * 4) if mode in (2, 3) else bytes(buf[p:p + 4 * n])
    return masked(tile, mask, words)


def encode_masked(tile):
    """Mode-5 payload for a new tile: mask + its non-zero words (mode 1 if blank). Returns (mode, count, data)."""
    words = [tile[4 * i:4 * i + 4] for i in range(32)]
    mask = 0
    data = b""
    for i, w in enumerate(words):
        if any(w):
            mask |= 0x80000000 >> i
            data += w
    if not mask:
        return 1, 0, b""
    return 5, 0, struct.pack("<I", mask) + data


def _act_out(act, d, s):
    """Bytes an action writes from pixel state s, the new state and whether the next code is from table 2."""
    b = lambda v: (v << 4) | v
    n = (s + d) & 15
    if act == 0: return [b(s)], s, False
    if act == 1: return [s | n << 4], n, False
    if act == 2: return [b(s)] * 2, s, False
    if act == 3: return [s | n << 4, b(n)], n, False
    if act == 4: return [b(s), b(n)], n, False
    if act == 5: return [b(s), s | n << 4], n, False
    if act == 6: return [b(s)] * 3, s, False
    if act == 7: return [], s, True
    if act == 8: return [], n, True
    if act == 9: return [b(n)], n, False
    if act == 10:
        m = (n + (d >> 4)) & 15
        return [n | m << 4], m, False
    if act == 11: return [b(n)] * 2, n, False
    raise ValueError(act)


def huff_encode(data):
    """Shortest bitstream (fixed tables) that huff() decodes to exactly `data`.

    The decoder looks up the next 6 bits and consumes only the entry's length, and the tables are not a prefix
    code: index 000001 is a 4-bit code while 000000 is a 6-bit one. So choosing a code means choosing the whole
    6-bit window, which fixes the next 6-len bits of the stream. DP over (position, pixel state, table, those
    pending bits); the last window's pending bits are written out too."""
    t1, t2 = tables()
    N = len(data)
    start = (0, 0, 0, 0, 0)  # pos, s, table, pending value, pending length
    best = {start: (0, None)}
    by_pos = [[] for _ in range(N + 1)]
    by_pos[0].append(start)
    for pos in range(N + 1):
        k = 0
        while k < len(by_pos[pos]):  # same-pos states (escapes) are appended while we walk
            st = by_pos[pos][k]
            k += 1
            _, s, t, pv, pk = st
            if pos == N and t == 0:
                continue
            cost = best[st][0]
            tab = t2 if t else t1
            lo = pv << (6 - pk)
            for i in range(lo, lo + (1 << (6 - pk))):
                ln, act, d = tab[i]
                out, ns, esc = _act_out(act, d, s)
                if pos + len(out) > N or bytes(out) != data[pos:pos + len(out)]:
                    continue
                nk = 6 - ln
                nst = (pos + len(out), ns, 1 if esc else 0, i & ((1 << nk) - 1), nk)
                c = cost + ln
                old = best.get(nst)
                if old is None or c < old[0]:
                    if old is None:
                        by_pos[nst[0]].append(nst)
                    best[nst] = (c, (st, i, ln))
    ends = [(best[st][0] + st[4], st) for st in by_pos[N] if st[2] == 0 and best[st][1] is not None]
    if not ends:
        raise ValueError("no encoding")
    _, st = min(ends)
    tail = (st[3], st[4])
    seq = []
    while best[st][1] is not None:
        prev, i, ln = best[st][1]
        seq.append((i >> (6 - ln), ln))
        st = prev
    seq.reverse()
    seq.append(tail)
    acc, nacc = 0, 0
    for bits, nb in seq:
        acc = (acc << nb) | bits
        nacc += nb
    # No padding: the decoder reads 4 bytes, then 2 at a time, ahead of what it uses; like the game's own data, those
    # extra reads may run into the next payload, whose bits are never consumed.
    nbytes = (nacc + 7) // 8
    acc <<= nbytes * 8 - nacc
    return acc.to_bytes(nbytes, "big")


def encode_tile(tile):
    """Smallest payload for a 128-byte tile: (mode, count, data). Modes 1 (blank), 2 (mask + Huffman words),
    0 (Huffman, all 32 words), 5 (mask + raw words)."""
    words = [tile[4 * i:4 * i + 4] for i in range(32)]
    mask = sum(0x80000000 >> i for i, w in enumerate(words) if any(w))
    if not mask:
        return 1, 0, b""
    nz = b"".join(w for w in words if any(w))
    cands = [(2, len(nz) // 4, struct.pack("<I", mask) + huff_encode(nz)),
             (0, 0, huff_encode(bytes(tile))),
             (5, 0, struct.pack("<I", mask) + nz)]
    return min(cands, key=lambda c: len(c[2]))


def payload_spans(buf, base, count):
    """Original payload [start, end) per tile (by sorted offsets; the last ends at `end` found by decoding)."""
    offs = sorted(set(struct.unpack_from("<I", buf, base + 4 * i)[0] & 0xFFFFF for i in range(count)))
    return offs


def set_count(buf, base):
    """Tiles in a set: its entry table runs up to the first payload."""
    return (min(struct.unpack_from("<I", buf, base + 4 * i)[0] & 0xFFFFF for i in range(4)) // 4)


def repack(buf, base, new_tiles, count=None):
    """Rebuild a tile set in place: tiles in new_tiles {index: 128 bytes} get fresh payloads, the rest keep their
    original payload bytes. The set's last payload (its end is not recorded) stays where it is; every other payload
    is laid out from the end of the entry table up to it. Raises if they no longer fit. Returns the patched buffer.
    Tiles that copy another (mode 3/6) keep that index, so a tile they reference must not be given new pixels
    unless they are redrawn too (checked)."""
    buf = bytearray(buf)
    count = count or set_count(buf, base)
    ents = [struct.unpack_from("<I", buf, base + 4 * i)[0] for i in range(count)]
    new_tiles = {i: t for i, t in new_tiles.items() if t != decode_tile(bytes(buf), base, i)}  # real changes only
    grew = True
    while grew:  # a tile that copies a redrawn tile keeps its own original pixels, re-encoded standalone
        grew = False
        for i, e in enumerate(ents):
            if (e >> 20) & 15 in (3, 6) and i not in new_tiles:
                ref = struct.unpack_from("<H", buf, base + (e & 0xFFFFF) + 4)[0]
                if ref in new_tiles:
                    new_tiles[i] = decode_tile(bytes(buf), base, i)
                    grew = True
    offs = sorted(set(e & 0xFFFFF for e in ents if (e >> 20) & 15 != 1))
    limit = offs[-1]
    end_of = {o: offs[k + 1] for k, o in enumerate(offs[:-1])}
    end_of[limit] = limit
    out = bytearray()
    pos0 = 4 * count
    placed = {}
    newents = []
    for i, e in enumerate(ents):
        if i in new_tiles:
            mode, cnt, data = encode_tile(new_tiles[i])
            if mode == 1:
                newents.append(1 << 20 | (pos0 & 0xFFFFF))
                continue
            off = pos0 + len(out)
            out += data
            newents.append(mode << 20 | cnt << 24 | off)
            continue
        o = e & 0xFFFFF
        if (e >> 20) & 15 == 1:
            newents.append(e)  # blank: the offset is never read
            continue
        if o == limit:
            newents.append(e)
            continue
        if o not in placed:
            placed[o] = pos0 + len(out)
            out += buf[base + o:base + end_of[o]]
        newents.append((e & ~0xFFFFF) | placed[o])
    if pos0 + len(out) > limit:
        raise ValueError(f"tile set grows by {pos0 + len(out) - limit} bytes")
    for i, e in enumerate(newents):
        struct.pack_into("<I", buf, base + 4 * i, e)
    buf[base + pos0:base + pos0 + len(out)] = out
    buf[base + pos0 + len(out):base + limit] = bytes(limit - pos0 - len(out))
    return bytes(buf)


def tile_rows(tile):
    """128 bytes -> 16 rows of 16 4bpp pixel values (low nibble first)."""
    return [[(tile[r * 8 + c // 2] >> (4 * (c & 1))) & 15 for c in range(16)] for r in range(16)]


def vram_map(lines):
    """From one run's log with tilewatch.lua + loadwatch.lua lines interleaved, map each uploaded 16x16 VRAM block to
    the tile decoded into its source: {(x_halfwords, y): (set_ram, index)}. A strip upload `rect X,Y 4xH src=S`
    holds H/16 tiles, tile k at S + 128k (the last decode into that address before the upload)."""
    import re
    last = {}
    out = {}
    for ln in lines:
        m = re.search(r"a0=([0-9A-F]{8}) a1=([0-9A-F]{8}) a2=(\d+)", ln)
        if m:
            last[int(m.group(1), 16)] = (int(m.group(2), 16), int(m.group(3)))
            continue
        m = re.search(r"rect (\d+),(\d+) (\d+)x(\d+) src=([0-9A-F]{8})", ln)
        if m:
            x, y, w, h = (int(m.group(i)) for i in (1, 2, 3, 4))
            s = int(m.group(5), 16)
            if w != 4 or h % 16:
                continue
            for k in range(h // 16):
                t = last.get(s + 128 * k)
                if t:
                    out[(x, y + 16 * k)] = t
    return out


SPECS = os.path.join(ROOT, "gfx", "gtiles.tsv")
OVL = os.path.join(ROOT, "work", "ovl", "GKK")
COPIES = {"019_g00_13": ["019_g00_13", "117_g01_13"]}  # PSEL overlay and its identical copy: patch both


def specs():
    """gfx/gtiles.tsv rows: {name: (layout, clut hex words, note)}. A name is TS_<file stem>_<set hex>_<label>; the
    layout is `cols<N>:<t>,<t>..` (columns of N tiles top-down, tile t, t+1.. each), `row:<t>,<t>..` (one row of
    tiles) or `rowv:<t>,..` (one row, each tile drawn flipped vertically by the game: the image shows it upright)."""
    out = {}
    if not os.path.exists(SPECS):
        return out
    for n, ln in enumerate(open(SPECS, encoding="utf-8")):
        c = ln.rstrip("\r\n").split("\t")
        if n == 0 or not ln.strip() or ln.startswith("#"):
            continue
        out[c[0]] = (c[1], c[2], c[3] if len(c) > 3 else "")
    return out


def where(name):
    """(file stem, set offset) of a TS_ name."""
    p = name.split("_")
    return "_".join(p[1:4]), int(p[4], 16)


def cells(layout, buf=None):
    """[(x, y, tile index, flip)] in image pixels for a layout string; and the image size. `grid:<record hex>` is a
    tile-grid record (grid_parse) in buf: its slots, blank ones with tile 0."""
    kind, lst = layout.split(":")
    if kind == "grid":
        g = grid_parse(buf, int(lst, 16))
        return ([(16 * (k // g["rows"]), 16 * (k % g["rows"]), t, False) for k, t in enumerate(g["slots"])],
                (16 * g["cols"], 16 * g["rows"]))
    ts = [int(v) for v in lst.split(",")]
    out = []
    if kind.startswith("cols"):
        n = int(kind[4:])
        for c, t in enumerate(ts):
            out += [(16 * c, 16 * r, t + r, False) for r in range(n)]
        return out, (16 * len(ts), 16 * n)
    flip = kind == "rowv"
    return [(16 * c, 0, t, flip) for c, t in enumerate(ts)], (16 * len(ts), 16)


def clut_rgb(words):
    """16 RGB555 hex words -> 16 (r, g, b)."""
    out = []
    for w in words.split():
        v = int(w, 16)
        out.append(((v & 31) * 255 // 31, ((v >> 5) & 31) * 255 // 31, ((v >> 10) & 31) * 255 // 31))
    return out + [(0, 0, 0)] * (16 - len(out))


def image(name):
    """(indices HxW uint8 array, 16x3 palette array) of a TS_ image, from the original overlay."""
    import numpy as np
    layout, clut, _ = specs()[name]
    stem, base = where(name)
    buf = open(os.path.join(OVL, stem + ".bin"), "rb").read()
    cl, (w, h) = cells(layout, buf)
    idx = np.zeros((h, w), np.uint8)
    for x, y, t, flip in cl:
        if layout.startswith("grid:") and not t:
            continue  # blank slot
        rows = tile_rows(decode_tile(buf, base, t))
        if flip:
            rows = rows[::-1]
        idx[y:y + 16, x:x + 16] = rows
    return idx, np.array(clut_rgb(clut), np.uint8)


def grid_alloc(sp, stem, base, buf, jobs):
    """Tiles for redrawn grid records: jobs [(record offset, tiles needed)] -> {offset: [k consecutive indices]}.
    A record may take a tile it references itself when every grid record of this tile set that references it
    (all listed in gfx/gtiles.tsv) is being redrawn too, and no earlier job took it. Raises if a record finds no
    run of k such tiles."""
    use = {}
    for nm, (lay, _, _) in sp.items():
        if lay.startswith("grid:") and where(nm) == (stem, base):
            o = int(lay.split(":")[1], 16)
            for t in grid_parse(buf, o)["slots"]:
                if t:
                    use.setdefault(t, set()).add(o)
    redrawn = {off for off, _ in jobs}
    taken = set()
    out = {}
    for off, k in jobs:
        pool = sorted({t for t in grid_parse(buf, off)["slots"] if t and use[t] <= redrawn} - taken)
        runs = [pool[i:i + k] for i in range(len(pool) - k + 1) if pool[i + k - 1] - pool[i] == k - 1]
        if k and not runs:
            raise SystemExit(f"gtile: grid {off:#x} needs {k} tiles in a row; it may use {len(pool)}: {pool}")
        out[off] = runs[0] if k else []
        taken |= set(out[off])
    return out


def to_tile(rows):
    """16 rows of 16 pixel values -> 128 bytes (low nibble first)."""
    return bytes((rows[r][c] & 15) | (rows[r][c + 1] & 15) << 4 for r in range(16) for c in range(0, 16, 2))


def apply(edit, src=None):
    """Build step: every redrawn TS_ image (gfx/out/<group>/<name>.png) cut back into its tiles and its tile set
    repacked in place, in the overlay and its copies under edit/GKK. Returns the number of images."""
    import numpy as np
    from PIL import Image
    src = src or os.path.join(ROOT, "gfx", "out")
    sp = specs()
    pngs = sorted(os.path.join(dp, f) for dp, _, fs in os.walk(src) for f in fs if f.startswith("TS_") and
                  f.endswith(".png"))
    new = {}  # (stem, base) -> {tile: bytes}
    recs = {}  # stem -> [(record offset, filled slots, first tile)]: grid records to rewrite
    grids = {}  # (stem, base) -> [(record offset, image, cells)]
    orig = {}
    for p in pngs:
        name = os.path.basename(p)[:-4]
        if name not in sp:
            raise SystemExit(f"gtile: {p} has no row in gfx/gtiles.tsv")
        im = Image.open(p)
        if im.mode != "P":
            raise SystemExit(f"gtile: {p} is not an indexed PNG")
        a = np.array(im)
        stem, base = where(name)
        ob = orig.setdefault(stem, open(os.path.join(OVL, stem + ".bin"), "rb").read())
        cl, (w, h) = cells(sp[name][0], ob)
        if a.shape != (h, w) or a.max() > 15:
            raise SystemExit(f"gtile: {p} is {a.shape[1]}x{a.shape[0]} (max index {a.max()}), want {w}x{h}, 16 colours")
        tiles = new.setdefault((stem, base), {})
        if sp[name][0].startswith("grid:"):
            off = int(sp[name][0].split(":")[1], 16)
            grids.setdefault((stem, base), []).append((off, a, cl))
            continue
        for x, y, t, flip in cl:
            rows = a[y:y + 16, x:x + 16].tolist()
            if flip:
                rows = rows[::-1]
            if t in tiles and tiles[t] != to_tile(rows):
                raise SystemExit(f"gtile: tile {t} of {name} also drawn by another image, differently")
            tiles[t] = to_tile(rows)
    for (stem, base), jobs in grids.items():
        ob = orig[stem]
        runs = grid_alloc(sp, stem, base, ob, [(off, sum(bool(a[y:y + 16, x:x + 16].any()) for x, y, _, _ in cl))
                                               for off, a, cl in jobs])
        tiles = new.setdefault((stem, base), {})
        others = {t for nm, (lay, _, _) in sp.items() if lay.startswith("grid:") and where(nm) == (stem, base)
                  and int(lay.split(":")[1], 16) not in runs for t in grid_parse(ob, int(lay.split(":")[1], 16))["slots"]}
        for off, _, _ in jobs:  # tiles only redrawn records used: blank (mode 1, no payload) unless reused below
            for t in grid_parse(ob, off)["slots"]:
                if t and t not in others:
                    tiles[t] = bytes(128)
        for off, a, cl in jobs:
            filled = [bool(a[y:y + 16, x:x + 16].any()) for x, y, _, _ in cl]
            run = runs[off]
            for k, (x, y, _, _) in enumerate(c for c, f in zip(cl, filled) if f):
                tiles[run[k]] = to_tile(a[y:y + 16, x:x + 16].tolist())
            recs.setdefault(stem, []).append((off, filled, run[0] if run else grid_parse(ob, off)["start"] + 1))
    files = {}
    for (stem, base), tiles in new.items():
        for cp in COPIES.get(stem, [stem]):
            path = os.path.join(edit, "GKK", cp + ".bin")
            if cp not in files:
                files[cp] = open(path if os.path.exists(path) else os.path.join(OVL, cp + ".bin"), "rb").read()
            try:
                files[cp] = repack(files[cp], base, tiles)
            except ValueError as e:
                raise SystemExit(f"gtile: {cp} set {base:X}: {e}")
    for stem, rs in recs.items():
        for cp in COPIES.get(stem, [stem]):
            if cp not in files:
                path = os.path.join(edit, "GKK", cp + ".bin")
                files[cp] = open(path if os.path.exists(path) else os.path.join(OVL, cp + ".bin"), "rb").read()
            for off, filled, first in rs:
                d = grid_write(files[cp], off, filled)
                d = bytearray(d)
                struct.pack_into("<H", d, grid_parse(d, off)["data"], first - 1)
                files[cp] = bytes(d)
    for cp, d in files.items():
        os.makedirs(os.path.join(edit, "GKK"), exist_ok=True)
        with open(os.path.join(edit, "GKK", cp + ".bin"), "wb") as f:
            f.write(d)
    print(f"gtile: {len(pngs)} images into {len(files)} files")
    return len(pngs)


def grid_parse(buf, off):
    """A tile-grid record (EXE 0x80020B.. layout walker): at off `mode cols rows 00 15`, then at the next even
    offset `u16 start` and the slot codes, column-major (rows slots per column, one 16x16 tile each):
      mode 1: a bit per slot, MSB first: 1 = the next tile (start+1, +2..), 0 = blank;
      mode 2: 2 bits per slot from start+2 (list of u16 at start+2+2*((cols*rows+7)//8)): 01/11 = the next tile,
              10 = jump to the next u16 of the list (and count on from it), 00 = blank.
    Returns dict(mode, cols, rows, data (offset of start), start, slots [tile index or 0], nlist)."""
    mode, cols, rows = buf[off], buf[off + 1], buf[off + 2]
    if mode not in (1, 2) or buf[off + 3] != 0 or buf[off + 4] != 0x15:
        raise ValueError(f"no grid record at {off:#x}")
    p = off + 5 + ((off + 5) & 1)
    n = cols * rows
    s3 = struct.unpack_from("<H", buf, p)[0]
    slots = []
    if mode == 1:
        bits = int.from_bytes(buf[p + 2:p + 2 + (n + 7) // 8], "big")
        nb = 8 * ((n + 7) // 8)
        for k in range(n):
            if bits >> (nb - 1 - k) & 1:
                s3 += 1
                slots.append(s3)
            else:
                slots.append(0)
        return dict(mode=1, cols=cols, rows=rows, data=p, start=struct.unpack_from("<H", buf, p)[0], slots=slots,
                    nlist=0)
    code_len = 2 * (n // 8) + (2 if n % 8 else 0)  # bytes of codes the walker skips (EXE 0x80020C18)
    lst = p + 2 + code_len
    li = 0
    for k in range(n):
        c = (buf[p + 2 + k // 4] >> (6 - 2 * (k % 4))) & 3
        if c & 1:
            s3 += 1
            slots.append(s3)
        elif c == 2:
            s3 = struct.unpack_from("<H", buf, lst + 2 * li)[0]
            li += 1
            slots.append(s3)
        else:
            slots.append(0)
    return dict(mode=2, cols=cols, rows=rows, data=p, start=struct.unpack_from("<H", buf, p)[0], slots=slots,
                nlist=li)


def grid_write(buf, off, filled):
    """Rewrite a grid record so that the slots in `filled` (bool per slot, column-major) take tiles start+1,
    start+2.. in order and the rest are blank. Mode 2 uses codes 01/00 only (its jump list stays, unread)."""
    g = grid_parse(buf, off)
    buf = bytearray(buf)
    p, n = g["data"], g["cols"] * g["rows"]
    if g["mode"] == 1:
        nb = 8 * ((n + 7) // 8)
        v = sum(1 << (nb - 1 - k) for k, f in enumerate(filled) if f)
        buf[p + 2:p + 2 + nb // 8] = v.to_bytes(nb // 8, "big")
    else:
        for k in range(n):
            b = p + 2 + k // 4
            sh = 6 - 2 * (k % 4)
            buf[b] = (buf[b] & ~(3 << sh) & 0xFF) | ((1 if filled[k] else 0) << sh)
    return bytes(buf)


def read_map(path):
    """Rows of a `map` TSV: (x, y, set offset, index)."""
    rows = []
    for ln in open(path, encoding="utf-8"):
        if ln.startswith("#") or not ln.strip():
            continue
        x, y, s, i = ln.rstrip("\n").split("\t")[:4]
        rows.append((int(x), int(y), int(s, 16), int(i)))
    return rows


def main():
    a = sys.argv[1:]
    if a and a[0] == "map":
        # gtile.py map LOG [--base RAM] : TSV x y set index (x in VRAM halfwords; --base gives set offsets in a file)
        base = int(a[a.index("--base") + 1], 16) if "--base" in a else 0
        m = vram_map(open(a[1], encoding="utf-8", errors="replace").read().splitlines())
        print("# x\ty\tset\tindex")
        for (x, y), (s, i) in sorted(m.items(), key=lambda kv: (kv[0][1] // 256, kv[0][0], kv[0][1])):
            print(f"{x}\t{y}\t{s - base:X}\t{i}")
    elif a and a[0] == "clut":
        # gtile.py clut VRAM.bin X,Y : the 16 RGB555 words of a CLUT in a 1024x512 VRAM dump (for gfx/gtiles.tsv)
        v = open(a[1], "rb").read()
        x, y = (int(t) for t in a[2].split(","))
        print(" ".join(f"{struct.unpack_from('<H', v, 2 * (y * 1024 + x + i))[0]:04X}" for i in range(16)))
    elif a and a[0] == "page":
        # gtile.py page MAP.tsv FILE PX PY OUT.png : rebuild a 256x256 4bpp texture page (PX in halfwords) from the
        # mapped tiles (set offsets in MAP are file offsets in FILE); grey, unmapped blocks dark.
        from PIL import Image
        buf = open(a[2], "rb").read()
        px, py = int(a[3]), int(a[4])
        im = Image.new("L", (256, 256), 20)
        for x, y, s, i in read_map(a[1]):
            if px <= x < px + 64 and py <= y < py + 256:
                t = tile_rows(decode_tile(buf, s, i))
                for r in range(16):
                    for c in range(16):
                        im.putpixel(((x - px) * 4 + c, y - py + r), t[r][c] * 17)
        im.save(a[5])
        print(a[5])
    elif a and a[0] == "png":
        from PIL import Image
        buf = open(a[1], "rb").read()
        base, count = int(a[2], 16), int(a[3])
        cols = 16
        first = 0
        if "--cols" in a:
            cols = int(a[a.index("--cols") + 1])
        if "--first" in a:
            first = int(a[a.index("--first") + 1])
        rows = (count + cols - 1) // cols
        im = Image.new("L", (cols * 17, rows * 17), 40)
        for k in range(count):
            t = tile_rows(decode_tile(buf, base, first + k))
            x0, y0 = (k % cols) * 17, (k // cols) * 17
            for y in range(16):
                for x in range(16):
                    im.putpixel((x0 + x, y0 + y), t[y][x] * 17)
        im.save(a[4])
        print(a[4])
    else:
        print(__doc__)


if __name__ == "__main__":
    main()

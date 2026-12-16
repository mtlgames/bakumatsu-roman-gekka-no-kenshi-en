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


def main():
    a = sys.argv[1:]
    if a and a[0] == "png":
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

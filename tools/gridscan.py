"""gridscan.py: list the tile-grid records (gtile.grid_parse) in a byte range of an overlay, chained the way the
game stores them (each record right after the previous one's codes / jump list).

    python -X utf8 tools/gridscan.py FILE START END [--set HEX]   # offsets hex; --set: tile set offset (slot range check)

Prints offset, mode, cols x rows, first..last tile and the slot count, one record per line. Records the layout
walker (EXE 0x80020B..) reads: find them with tools/lua/tilecall.lua (s5 = the code byte being read).
"""
import os
import struct
import sys

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import gtile  # noqa: E402


def scan(buf, start, end, ntiles=None):
    out = []
    off = start
    while off < end - 6:
        try:
            g = gtile.grid_parse(buf, off)
        except (ValueError, struct.error):
            off += 1
            continue
        tiles = [t for t in g["slots"] if t]
        n = g["cols"] * g["rows"]
        code_len = (n + 7) // 8 if g["mode"] == 1 else 2 * (n // 8) + (2 if n % 8 else 0)
        nxt = g["data"] + 2 + code_len + 2 * g["nlist"]
        if not tiles or (ntiles and max(tiles) >= ntiles) or nxt > end:
            off += 1
            continue
        out.append((off, g, nxt))
        off = nxt
    return out


def main():
    a = sys.argv[1:]
    buf = open(a[0], "rb").read()
    start, end = int(a[1], 16), int(a[2], 16)
    nt = None
    if "--set" in a:
        base = int(a[a.index("--set") + 1], 16)
        nt = (struct.unpack_from("<I", buf, base)[0] & 0xFFFFF) // 4
    recs = scan(buf, start, end, nt)
    for off, g, nxt in recs:
        ts = [t for t in g["slots"] if t]
        print(f"{off:05X}\tm{g['mode']}\t{g['cols']}x{g['rows']}\t{min(ts)}..{max(ts)}\t{len(ts)}\tnext {nxt:05X}")
    if "--png" in a and "--set" in a:
        # --png OUT [--min-cells N]: every record of N+ slots drawn from the set (grey), labelled with its offset
        from PIL import Image, ImageDraw
        mn = int(a[a.index("--min-cells") + 1]) if "--min-cells" in a else 1
        sel = [(o, g) for o, g, _ in recs if g["cols"] * g["rows"] >= mn]
        cw = max(16 * g["cols"] for _, g in sel) + 8
        ch = max(16 * g["rows"] for _, g in sel) + 14
        per = max(1, 1024 // cw)
        im = Image.new("L", (per * cw, ((len(sel) + per - 1) // per) * ch), 30)
        d = ImageDraw.Draw(im)
        for k, (o, g) in enumerate(sel):
            x0, y0 = (k % per) * cw, (k // per) * ch
            d.text((x0 + 1, y0), f"{o:X}", fill=255)
            cl, _ = gtile.cells(f"grid:{o:X}", buf)
            for x, y, t, _ in cl:
                if t:
                    rows = gtile.tile_rows(gtile.decode_tile(buf, base, t))
                    for r in range(16):
                        for c in range(16):
                            im.putpixel((x0 + x + c, y0 + 12 + y + r), 60 + rows[r][c] * 13)
        im.save(a[a.index("--png") + 1])


if __name__ == "__main__":
    main()

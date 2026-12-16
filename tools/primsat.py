"""primsat.py: list textured GPU primitives (sprites 0x64-0x7F, quads 0x2C-0x2F) in a PS1 RAM dump that cover a
screen point or rect: which texture page / uv / CLUT draws a given on-screen element (graphics recon).

  python -X utf8 tools/primsat.py RAM.bin X,Y[,W,H]

Prints unique (kind, screen rect, tpage x,y, uv rect, CLUT x,y) with a count. Quads take the tpage from their own
word; sprites use the last draw-mode (E1) packet, which a RAM scan cannot know: shown as "page ?".
"""
import collections
import struct
import sys


def main():
    d = open(sys.argv[1], "rb").read()
    q = [int(v) for v in sys.argv[2].split(",")]
    qx, qy = q[0], q[1]
    qw, qh = (q[2], q[3]) if len(q) == 4 else (1, 1)
    w = struct.unpack_from(f"<{len(d) // 4}I", d)
    seen = collections.Counter()

    def hit(x0, y0, x1, y1):
        return x0 < qx + qw and qx < x1 and y0 < qy + qh and qy < y1

    for i in range(1, len(w) - 9):
        cmd = w[i] >> 24
        if 0x2C <= cmd <= 0x2F or 0x3C <= cmd <= 0x3F:
            # flat textured quad: cmd, (xy, uv) x4; gouraud textured quad (0x3C-0x3F): (colour, xy, uv) x4
            st = 2 if cmd < 0x30 else 3
            if i + 3 * st > len(w) - 1:
                continue
            xy = [(w[i + 1 + st * k] & 0xFFFF, w[i + 1 + st * k] >> 16) for k in range(4)]
            if any(x > 1023 or y > 511 for x, y in xy):
                continue
            uv = [(w[i + 2 + st * k] & 0xFF, (w[i + 2 + st * k] >> 8) & 0xFF) for k in range(4)]
            xs, ys = [p[0] for p in xy], [p[1] for p in xy]
            if max(xs) - min(xs) > 400 or max(ys) - min(ys) > 300 or not hit(min(xs), min(ys), max(xs), max(ys)):
                continue
            clut, tp = w[i + 2] >> 16, w[i + 2 + st] >> 16
            us, vs = [p[0] for p in uv], [p[1] for p in uv]
            key = (f"quad {cmd:#x}", f"scr {min(xs)},{min(ys)}-{max(xs)},{max(ys)}",
                   f"page {(tp & 15) * 64},{(tp >> 4 & 1) * 256} {['4bpp', '8bpp', '15bpp', '?'][tp >> 7 & 3]}",
                   f"uv {min(us)},{min(vs)}-{max(us)},{max(vs)}", f"clut {(clut & 63) * 16},{clut >> 6}")
            seen[key] += 1
        elif 0x64 <= cmd <= 0x7F and cmd & 4:
            x, y = w[i + 1] & 0xFFFF, w[i + 1] >> 16
            if x > 1023 or y > 511:
                continue
            size = {0x64: None, 0x6C: (1, 1), 0x74: (8, 8), 0x7C: (16, 16)}[cmd & 0xFC]
            ww, hh = (w[i + 3] & 0xFFFF, w[i + 3] >> 16) if size is None else size
            if not (0 < ww <= 256 and 0 < hh <= 256) or not hit(x, y, x + ww, y + hh):
                continue
            clut = w[i + 2] >> 16
            key = (f"sprite {cmd:#x}", f"scr {x},{y} {ww}x{hh}", "page ?",
                   f"uv {w[i + 2] & 0xFF},{(w[i + 2] >> 8) & 0xFF}", f"clut {(clut & 63) * 16},{clut >> 6}")
            seen[key] += 1
    for k, n in seen.most_common():
        print(n, " | ".join(k))


if __name__ == "__main__":
    main()

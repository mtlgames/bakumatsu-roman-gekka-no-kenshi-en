"""gpuprims.py: find GPU sprite / textured-quad packets in a PS1 RAM dump that use a given CLUT, to see which
rects of a texture sheet a screen draws (menu word pieces, docs/re/graphics.md).

  python -X utf8 tools/gpuprims.py work/gfx/optram/ram_000020.bin --clut 0,480 [--clut ...]

Prints per packet: RAM address, kind, screen x,y, u,v, w,h (sprites) or the quad's uv corners.
CLUT id = (y << 6) | (x >> 4).
"""
import argparse
import struct


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("ram")
    ap.add_argument("--clut", action="append", default=[], help="x,y of the CLUT in VRAM (none: every on-screen sprite)")
    a = ap.parse_args()
    d = open(a.ram, "rb").read()
    ids = set()
    for c in a.clut:
        x, y = map(int, c.split(","))
        ids.add((y << 6) | (x >> 4))
    w = struct.unpack_from(f"<{len(d) // 4}I", d)
    n = 0
    for i in range(1, len(w) - 9):
        if ids and (w[i] >> 16) not in ids:
            continue
        cmd = w[i - 2] >> 24 if i >= 2 else 0
        if not ids:  # any CLUT: keep only on-screen sprites of a sane size
            if not 0x64 <= cmd <= 0x67:
                continue
            x, y, ww, hh = w[i - 1] & 0xFFFF, w[i - 1] >> 16, w[i + 1] & 0xFFFF, w[i + 1] >> 16
            if not (x < 320 and y < 240 and 0 < ww <= 256 and 0 < hh <= 64):
                continue
            print(f"{0x80000000 + 4 * (i - 2):08X} sprite xy {x},{y} uv {w[i] & 0xFF},{(w[i] >> 8) & 0xFF} "
                  f"wh {ww},{hh} clut {w[i] >> 16:#06x} = {(w[i] >> 16 & 63) * 16},{w[i] >> 22}")
            n += 1
            continue
        cmd = w[i - 2] >> 24
        if 0x64 <= cmd <= 0x67 and i >= 2:  # sprite: cmd, xy, clut|uv, wh
            x, y = w[i - 1] & 0xFFFF, w[i - 1] >> 16
            u, v = w[i] & 0xFF, (w[i] >> 8) & 0xFF
            ww, hh = w[i + 1] & 0xFFFF, w[i + 1] >> 16
            print(f"{0x80000000 + 4 * (i - 2):08X} sprite xy {x},{y} uv {u},{v} wh {ww},{hh}")
            n += 1
        elif 0x2C <= cmd <= 0x2F:  # textured quad: cmd, v0, clut|uv0, v1, tpage|uv1, v2, uv2, v3, uv3
            uv = [w[i] & 0xFFFF, w[i + 2] & 0xFFFF, w[i + 4] & 0xFFFF, w[i + 6] & 0xFFFF]
            xy = [w[i - 1], w[i + 1], w[i + 3], w[i + 5]]
            pts = " ".join(f"({p & 0xFFFF},{p >> 16})" for p in xy)
            uvs = " ".join(f"({q & 0xFF},{q >> 8})" for q in uv)
            print(f"{0x80000000 + 4 * (i - 2):08X} quad xy {pts} uv {uvs} tpage {w[i + 2] >> 16:#06x}")
            n += 1
    print(f"{n} packets")


if __name__ == "__main__":
    main()

"""Overlay packages inside GKKOVLCD/GALOVLCD entries: header u32 id, char[4] name, u32 0, then u32 RAM pointers.

The entry is loaded whole at a base address (0x800DAB18 for most GKK entries); the pointers after the name
address code entry points and data blocks inside it. This lists the pointer words that fall inside the file.

  python tools/pkg.py FILE [BASE_HEX]
"""
import struct
import sys


def guess_base(d):
    p0 = struct.unpack_from("<I", d, 12)[0]
    # entry fn usually right after the 2 header pointers: base = p0 - 0x14, or with a longer table later
    for hdr in range(0x14, 0x100, 4):
        base = p0 - hdr
        if base & 3 == 0:
            return base
    return p0 - 0x14


def main():
    d = open(sys.argv[1], "rb").read()
    base = int(sys.argv[2], 16) if len(sys.argv) > 2 else None
    print("id=%X name=%r size=%d" % (struct.unpack_from("<I", d, 0)[0], d[4:8], len(d)))
    i = 12
    ptrs = []
    while i + 4 <= len(d):
        p = struct.unpack_from("<I", d, i)[0]
        if not (0x80000000 <= p < 0x80200000):
            break
        ptrs.append(p)
        i += 4
    if base is None:
        base = ptrs[0] - i
    print("header ptrs=%d end=0x%X base guess=0x%08X" % (len(ptrs), i, base))
    for p in ptrs:
        off = p - base
        head = d[off:off + 16].hex() if 0 <= off < len(d) else "-"
        print("  %08X off=%6X %s" % (p, off, head))


if __name__ == "__main__":
    main()

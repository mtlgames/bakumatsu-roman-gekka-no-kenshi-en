"""Absolute addresses an overlay's code builds with lui + addiu/ori/load/store (a rough scan: lui value kept per
register for 16 instructions). Used to find BSS past the file end and what points at a table or sheet.

  python -X utf8 tools/ovlrefs.py FILE BASE_HEX            # summary: file end, highest refs past the end
  python -X utf8 tools/ovlrefs.py FILE BASE_HEX --near ADDR  # references within 0x100 of ADDR
"""
import struct
import sys

LOADSTORE = {0x20, 0x21, 0x23, 0x24, 0x25, 0x28, 0x29, 0x2B, 0x22, 0x26, 0x2A, 0x2E}


def refs(d, base):
    """[(file offset of the low instruction, address)] for every lui pair in d."""
    out = []
    hi = {}
    for off in range(0, len(d) - 3, 4):
        w = struct.unpack_from("<I", d, off)[0]
        op = w >> 26
        rs = (w >> 21) & 31
        rt = (w >> 16) & 31
        imm = w & 0xFFFF
        simm = imm - 0x10000 if imm & 0x8000 else imm
        for r in list(hi):
            if off - hi[r][1] > 64:
                del hi[r]
        if op == 0x0F:                      # lui
            hi[rt] = (imm << 16, off)
            continue
        if rs in hi and (op in (0x09, 0x0D) or op in LOADSTORE):
            v = hi[rs][0]
            a = (v | imm) if op == 0x0D else (v + simm) & 0xFFFFFFFF
            out.append((off, a))
            if op in (0x09, 0x0D) and rt == rs:
                del hi[rs]
    return out


def main(argv):
    fn, base = argv[1], int(argv[2], 16)
    d = open(fn, "rb").read()
    rs = refs(d, base)
    end = base + len(d)
    if "--near" in argv:
        a0 = int(argv[argv.index("--near") + 1], 16)
        for off, a in rs:
            if abs(a - a0) < 0x100:
                print("%06X -> %08X" % (off, a))
        return
    past = sorted({a for _, a in rs if end <= a < end + 0x80000})
    print("file %X..%X (%d bytes); refs past end: %d" % (base, end, len(d), len(past)))
    for a in past[:20]:
        print("  %08X (+%X)" % (a, a - end))


if __name__ == "__main__":
    main(sys.argv)

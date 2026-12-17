"""Every jal to an EXE address, in the EXE and all GKK overlays, with the constant last put in $a0/$a1 before it.

  python -X utf8 tools/callers.py HEXADDR [--g01]      (--g01: also the player-2-side copies)

Looks at the delay slot and up to 12 instructions back; "?" = not a constant set there. Overlay bases: docs/re/disc.md.
"""
import argparse
import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BASES = {"g00": 0x800DAB18, "g01": 0x8016BD54, "g02": 0x800C10E8, "g03": 0x800BC178, "g04": 0x8009E0C8}


def images(g01=False):
    """(name, load address of byte 0, bytes) for the EXE and the overlays."""
    yield "EXE", 0x80010000 - 0x800, (ROOT / "work/disc/tree/SLPM_861.18").read_bytes()
    for f in sorted((ROOT / "work/ovl/GKK").glob("*.bin")):
        num, group, _ = f.stem.split("_")
        if group == "g01" and not g01:
            continue
        data = f.read_bytes()
        yield f"{num}:{data[4:8].decode('latin1').strip(chr(0))}", BASES[group], data


def constant(data, at, reg):
    """The value a li puts in reg before the call at `at` runs, or None."""
    for o in [at + 4] + [at - 4 * k for k in range(1, 13)]:
        if o < 0 or o + 4 > len(data):
            continue
        w = struct.unpack_from("<I", data, o)[0]
        if o < at and w >> 26 in (2, 3):  # an earlier call: registers unknown past it
            return None
        if w >> 16 in (0x2400 | reg, 0x3400 | reg):
            return w & 0xFFFF
        if w >> 26 in (8, 9, 12, 13, 15, 32, 33, 35, 36, 37) and (w >> 16) & 31 == reg:
            return None
        if w >> 26 == 0 and (w >> 11) & 31 == reg and w:
            return 0 if w & 0x03FFF800 == reg << 11 else None
    return None


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("addr")
    ap.add_argument("--g01", action="store_true")
    a = ap.parse_args()
    want = 0x0C000000 | (int(a.addr, 16) >> 2 & 0x3FFFFFF)
    for name, base, data in images(a.g01):
        hits = []
        for o in range(0, len(data) - 8, 4):
            if struct.unpack_from("<I", data, o)[0] == want:
                args = [constant(data, o, r) for r in (4, 5)]
                hits.append(f"{base + o:08X}(" + ",".join("?" if v is None else f"{v:X}" for v in args) + ")")
        if hits:
            print(name, " ".join(hits))


if __name__ == "__main__":
    main()

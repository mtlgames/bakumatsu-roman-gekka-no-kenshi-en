"""Compact MIPS listing for reading whole routines: no hex column, lui/addiu pairs resolved, calls named.

  python -X utf8 tools/mdis.py FILE BASE START END [--names FILE]   (hex; FILE may be the PS-X EXE: BASE = exe)
  python -X utf8 tools/mdis.py FILE BASE START END --refs HEX       only lines that touch that address

--names: lines "HEX name". Default docs/re/names.txt when it exists.
"""
import argparse
import re
from pathlib import Path

import capstone

ROOT = Path(__file__).resolve().parent.parent
NAMES = ROOT / "docs/re/names.txt"


def load(path, base):
    data = Path(path).read_bytes()
    if base == "exe":
        return data[0x800:], int.from_bytes(data[0x18:0x1C], "little")
    return data, int(base, 16)


def lines(data, base, start, end, names):
    md = capstone.Cs(capstone.CS_ARCH_MIPS, capstone.CS_MODE_MIPS32 | capstone.CS_MODE_LITTLE_ENDIAN)
    md.skipdata = True
    hi = {}
    for ins in md.disasm(data[start - base:end - base], start):
        op, args = ins.mnemonic, ins.op_str.replace("$", "").replace(" ", "")
        note, target = "", None
        p = args.split(",")
        if op == "lui":
            hi[p[0]] = int(p[1], 0) << 16
        elif op in ("addiu", "ori") and len(p) == 3 and p[1] in hi:
            target = (hi[p[1]] + int(p[2], 0)) & 0xFFFFFFFF
            hi.pop(p[0], None)
            if p[0] != p[1]:
                hi[p[0]] = target if target & 0xFFFF == 0 else hi.get(p[0], 0) or target
            else:
                hi[p[0]] = target
        elif (m := re.match(r"(-?\w*)\((\w+)\)$", p[-1])) and m[2] in hi:
            target = (hi[m[2]] + int(m[1] or "0", 0)) & 0xFFFFFFFF
            if op[0] == "l":
                hi.pop(p[0], None)
        elif op in ("jal", "j"):
            target = int(args, 0)
            args = ""
        elif op[0] != "s" and op[0] != "b" and p[0] in hi:
            hi.pop(p[0], None)
        if target is not None:
            note = f" ={target:08X}" + (f" {names[target]}" if target in names else "")
        yield ins.address, f"{op} {args}{note}", target


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("file")
    ap.add_argument("base")
    ap.add_argument("start")
    ap.add_argument("end")
    ap.add_argument("--names", type=Path, default=NAMES)
    ap.add_argument("--refs")
    a = ap.parse_args()
    names = {}
    if a.names.exists():
        for row in a.names.read_text(encoding="utf-8").splitlines():
            if row.strip() and not row.startswith("#"):
                addr, name = row.split(None, 1)
                names[int(addr, 16)] = name
    data, base = load(a.file, a.base)
    start, end = int(a.start, 16), min(int(a.end, 16), base + len(data))
    want = int(a.refs, 16) if a.refs else None
    buf = []
    for addr, text, target in lines(data, base, start, end, names):
        if want is not None:
            if target == want:
                print(f"{addr:08X} {text}")
            continue
        buf.append(f"{addr & 0xFFFFF:05X} {text}")
    for i in range(0, len(buf), 3):
        print(" | ".join(buf[i:i + 3]))


if __name__ == "__main__":
    main()

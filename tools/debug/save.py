"""Save editor for the game's memory-card file (one block, product code BISLPM-86118).

    python -X utf8 tools/debug/save.py show CARD.mcd
    python -X utf8 tools/debug/save.py set  CARD.mcd OUT.mcd field=value [0x16=1 ...]

The block's data (block + 0x200) is a copy of RAM 0x800718E8..0x80071967 (the game's settings and progress, in the
`$s6` global block); byte 0x7F is the XOR of bytes 0x00-0x7E (checked by the MCRD overlay, code at 0x800BE59C),
followed by the signature "Psx Gekka Check Data". Field map: tools/debug/save_layout.md. Always start from a
game-written card (work/saves/base.mcd), never zeros.
"""
import sys
from functools import reduce

PRODUCT = b"BISLPM-86118"
DATA_LEN = 0x80
FIELDS = {  # name -> offset in the data (save_layout.md; "verified" there means a game-written diff)
    "four_koma": 0x16,   # Game Settings > 4コマモード: 0 off, 1 on (verified: diff of two saves)
}


def find_block(card):
    """Offset of the game's save block in the card image (directory frames are blocks 1-15 at 0x80 each)."""
    if card[:2] != b"MC":
        sys.exit("not a PS1 memory card image (no MC header)")
    for i in range(1, 16):
        frame = card[i * 0x80:(i + 1) * 0x80]
        if frame[0] == 0x51 and PRODUCT in frame[0x0A:0x1E]:
            return i * 0x2000
    sys.exit("no BISLPM-86118 save on this card")


def checksum(data):
    return reduce(lambda a, b: a ^ b, data[:DATA_LEN - 1], 0)


def main(argv):
    if len(argv) < 2 or argv[0] not in ("show", "set"):
        sys.exit(__doc__)
    card = bytearray(open(argv[1], "rb").read())
    base = find_block(card) + 0x200
    data = card[base:base + DATA_LEN]
    if argv[0] == "show":
        print(f"block data at card+0x{base:X}; checksum {data[0x7F]:02X} (expected {checksum(data):02X})")
        for name, off in FIELDS.items():
            print(f"  {name} (0x{off:02X}) = {data[off]}")
        print("  raw:", data.hex(" "))
        return
    if len(argv) < 3:
        sys.exit("set needs CARD OUT field=value..")
    if checksum(data) != data[0x7F]:
        sys.exit("input save fails its checksum: start from a game-written card")
    for kv in argv[3:]:
        k, v = kv.split("=")
        off = FIELDS[k] if k in FIELDS else int(k, 0)
        if not 0 <= off < DATA_LEN - 1:
            sys.exit(f"offset {off:#x} outside the data")
        data[off] = int(v, 0) & 0xFF
    data[0x7F] = checksum(data)
    card[base:base + DATA_LEN] = data
    open(argv[2], "wb").write(card)
    print(f"{argv[2]}: written, checksum {data[0x7F]:02X}")


if __name__ == "__main__":
    main(sys.argv[1:])

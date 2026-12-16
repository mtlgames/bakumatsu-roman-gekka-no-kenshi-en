"""GKKOVLCD / GALOVLCD archives: .IDX of 8-byte entries + .BIN of 2048-byte-aligned files.

IDX entry (little endian): u16 start sector, u8 group, u8 index, u32 byte size.
See docs/re/archives.md.

  python -X utf8 tools/ovl.py list work/disc/tree/GKKOVLCD
  python -X utf8 tools/ovl.py unpack work/disc/tree/GKKOVLCD work/ovl/GKK
"""
import os
import struct
import sys

SECTOR = 2048


def read_idx(base):
    with open(base + ".IDX", "rb") as f:
        raw = f.read()
    out = []
    for i in range(0, len(raw) - len(raw) % 8, 8):
        sec, grp, idx, size = struct.unpack_from("<HBBI", raw, i)
        out.append((i // 8, sec, grp, idx, size))
    return out, raw[len(raw) - len(raw) % 8:]


def entries(base):
    ents, _ = read_idx(base)
    with open(base + ".BIN", "rb") as f:
        data = f.read()
    for n, sec, grp, idx, size in ents:
        yield n, sec, grp, idx, size, data[sec * SECTOR: sec * SECTOR + size]


def name(n, grp, idx):
    return "%03d_g%02X_%02X" % (n, grp, idx)


def main(argv):
    cmd, base = argv[1], argv[2]
    if cmd == "list":
        for n, sec, grp, idx, size, blob in entries(base):
            print("%3d sec=%05X grp=%02X idx=%02X size=%7d head=%s" % (n, sec, grp, idx, size, blob[:16].hex()))
    elif cmd == "unpack":
        out = argv[3]
        os.makedirs(out, exist_ok=True)
        for n, sec, grp, idx, size, blob in entries(base):
            with open(os.path.join(out, name(n, grp, idx) + ".bin"), "wb") as f:
                f.write(blob)
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv)

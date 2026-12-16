"""GKKOVLCD / GALOVLCD archives: .IDX of 8-byte entries + .BIN of 2048-byte-aligned files.

IDX entry (little endian): u16 start sector, u8 group, u8 index, u32 byte size.
See docs/re/disc.md.

  python -X utf8 tools/ovl.py list work/disc/tree/GKKOVLCD
  python -X utf8 tools/ovl.py unpack work/disc/tree/GKKOVLCD work/ovl/GKK
  python -X utf8 tools/ovl.py pack work/disc/tree/GKKOVLCD build/disc/GKKOVLCD [edit_dir...] work/ovl/GKK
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


def pack(orig_base, dirs, out_base):
    """Rebuild out_base.IDX/.BIN in the original entry order, packed back to back on sector boundaries
    with zero padding (the original layout: no gaps, zero pads). Each entry comes from the first of `dirs`
    holding NNN_gGG_II.bin, so an edit dir can sit in front of the pristine unpack. Returns the entry count."""
    ents, tail = read_idx(orig_base)
    idx = bytearray()
    sec = 0
    os.makedirs(os.path.dirname(out_base) or ".", exist_ok=True)
    with open(out_base + ".BIN", "wb") as out:
        for n, _sec, grp, i, _size in ents:
            fn = name(n, grp, i) + ".bin"
            path = next((os.path.join(d, fn) for d in dirs if os.path.isfile(os.path.join(d, fn))), None)
            if path is None:
                raise SystemExit("ovl pack: %s not in %s" % (fn, dirs))
            with open(path, "rb") as f:
                blob = f.read()
            if sec > 0xFFFF:
                raise SystemExit("ovl pack: %s starts past sector 0xFFFF (u16 in the IDX)" % fn)
            idx += struct.pack("<HBBI", sec, grp, i, len(blob))
            out.write(blob)
            pad = -len(blob) % SECTOR
            out.write(b"\0" * pad)
            sec += (len(blob) + pad) // SECTOR
    with open(out_base + ".IDX", "wb") as f:
        f.write(bytes(idx) + tail)
    return len(ents)


def main(argv):
    cmd, base = argv[1], argv[2]
    if cmd == "pack":
        print(pack(base, argv[4:], argv[3]), "entries")
        return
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

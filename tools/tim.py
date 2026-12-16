"""PS1 TIM images: find every TIM inside files, render them to PNG, index them.

  python -X utf8 tools/tim.py scan FILE_OR_DIR.. --out work/tims     # PNG per TIM + index.tsv
  python -X utf8 tools/tim.py sheet work/tims --out work/timsheets   # contact sheets of the PNGs, 2000 px max

index.tsv: png, source file, offset, bpp, image VRAM x,y, w(px),h, clut x,y, n cluts, total bytes.
"""
import argparse
import os
import struct
import sys

import numpy as np
from PIL import Image, ImageDraw

BPP = {0: 4, 1: 8, 2: 16, 3: 24}


def parse(d, o):
    """Return a TIM dict at offset o, or None."""
    if o + 20 > len(d) or struct.unpack_from("<I", d, o)[0] != 0x10:
        return None
    flags = struct.unpack_from("<I", d, o + 4)[0]
    if flags & ~0xB:
        return None
    mode = flags & 3
    p = o + 8
    clut = None
    if flags & 8:
        ln, cx, cy, cw, ch = struct.unpack_from("<IHHHH", d, p)
        if ln != 12 + cw * ch * 2 or cw == 0 or ch == 0 or cw > 1024 or cy >= 512 or cx >= 1024:
            return None
        if p + ln > len(d):
            return None
        clut = (cx, cy, cw, ch, d[p + 12:p + ln])
        p += ln
    elif mode in (0, 1):
        return None
    if p + 12 > len(d):
        return None
    ln, ix, iy, iw, ih = struct.unpack_from("<IHHHH", d, p)
    if ln != 12 + iw * ih * 2 or iw == 0 or ih == 0 or iw > 1024 or ih > 512 or ix >= 1024 or iy >= 512:
        return None
    if p + ln > len(d):
        return None
    return {"off": o, "mode": mode, "bpp": BPP[mode], "clut": clut, "x": ix, "y": iy, "w": iw, "h": ih,
            "pix": d[p + 12:p + ln], "end": p + ln, "pix_off": p + 12}


def rgb15(arr):
    a = np.asarray(arr, dtype=np.uint16)
    r = (a & 31) << 3
    g = ((a >> 5) & 31) << 3
    b = ((a >> 10) & 31) << 3
    return np.stack([r, g, b], -1).astype(np.uint8)


def render(t, pal_row=0):
    w16, h = t["w"], t["h"]
    raw = np.frombuffer(t["pix"], dtype="<u2").reshape(h, w16)
    if t["bpp"] == 4:
        idx = np.stack([(raw >> s) & 15 for s in (0, 4, 8, 12)], -1).reshape(h, w16 * 4)
    elif t["bpp"] == 8:
        idx = np.stack([raw & 255, raw >> 8], -1).reshape(h, w16 * 2)
    elif t["bpp"] == 16:
        return rgb15(raw)
    else:
        b = np.frombuffer(t["pix"], dtype=np.uint8).reshape(h, w16 * 2)
        return b[:, : (w16 * 2 // 3) * 3].reshape(h, -1, 3)
    cx, cy, cw, ch, cd = t["clut"]
    pals = np.frombuffer(cd, dtype="<u2").reshape(ch, cw)
    pal = pals[min(pal_row, ch - 1)]
    n = 16 if t["bpp"] == 4 else 256
    if len(pal) < n:
        pal = np.concatenate([pal, np.zeros(n - len(pal), np.uint16)])
    else:
        pal = pal[:n] if t["bpp"] == 8 else pal[:16]
    img = rgb15(pal)[idx]
    # palette colour 0 that is fully 0 is transparent on PS1: show it as magenta-dark for contrast
    return img


def scan_file(path):
    d = open(path, "rb").read()
    o = 0
    out = []
    while True:
        o = d.find(b"\x10\x00\x00\x00", o)
        if o < 0:
            break
        t = parse(d, o)
        if t:
            out.append(t)
            o = t["end"]
        else:
            o += 4 if o % 4 == 0 else 1
    return out


def cmd_scan(a):
    os.makedirs(a.out, exist_ok=True)
    files = []
    for p in a.src:
        if os.path.isdir(p):
            files += [os.path.join(p, f) for f in sorted(os.listdir(p))]
        else:
            files.append(p)
    rows = []
    for fn in files:
        for i, t in enumerate(scan_file(fn)):
            parent = os.path.basename(os.path.dirname(os.path.abspath(fn)))
            name = "%s_%s_%06X.png" % (parent, os.path.splitext(os.path.basename(fn))[0], t["off"])
            img = render(t)
            Image.fromarray(img).save(os.path.join(a.out, name))
            c = t["clut"]
            rows.append([name, fn.replace("\\", "/"), "%X" % t["off"], str(t["bpp"]), "%d,%d" % (t["x"], t["y"]),
                         str(img.shape[1]), str(t["h"]), "%d,%d" % (c[0], c[1]) if c else "-",
                         str(c[3]) if c else "0", str(t["end"] - t["off"])])
    with open(os.path.join(a.out, "index.tsv"), "w", encoding="utf-8", newline="\n") as f:
        f.write("png\tsource\toffset\tbpp\tvram\tw\th\tclut\tncluts\tbytes\n")
        for r in rows:
            f.write("\t".join(r) + "\n")
    print("%d TIMs from %d files -> %s" % (len(rows), len(files), a.out))


def cmd_sheet(a):
    os.makedirs(a.out, exist_ok=True)
    pngs = sorted(f for f in os.listdir(a.src[0]) if f.endswith(".png"))
    if a.match:
        pngs = [p for p in pngs if a.match in p]
    page, x, y, rowh, n = None, 0, 0, 0, 0
    W = a.width
    labels = []

    def flush():
        nonlocal page, n
        if page is not None:
            n += 1
            page.crop((0, 0, W, min(y + rowh, 2000))).save(os.path.join(a.out, "sheet_%03d.png" % n))
    for p in pngs:
        im = Image.open(os.path.join(a.src[0], p)).convert("RGB")
        if im.width > W:
            im = im.crop((0, 0, W, im.height))
        if im.height > 2000 - 12:
            im = im.crop((0, 0, im.width, 2000 - 12))
        if page is None:
            page, x, y, rowh = Image.new("RGB", (W, 2000), (40, 0, 40)), 0, 0, 0
        if x + im.width > W:
            x, y, rowh = 0, y + rowh + 2, 0
        if y + im.height + 12 > 2000:
            flush()
            page, x, y, rowh = Image.new("RGB", (W, 2000), (40, 0, 40)), 0, 0, 0
        page.paste(im, (x, y + 12))
        ImageDraw.Draw(page).text((x + 1, y), p[:-4], fill=(255, 255, 0))
        x += max(im.width, 6 * len(p)) + 4
        rowh = max(rowh, im.height + 12)
        labels.append(p)
    flush()
    print("%d sheets for %d TIMs -> %s" % (n, len(labels), a.out))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["scan", "sheet"])
    ap.add_argument("src", nargs="+")
    ap.add_argument("--out", required=True)
    ap.add_argument("--match")
    ap.add_argument("--width", type=int, default=1600)
    a = ap.parse_args()
    {"scan": cmd_scan, "sheet": cmd_sheet}[a.cmd](a)


if __name__ == "__main__":
    main()

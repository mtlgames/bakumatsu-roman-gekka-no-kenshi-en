"""gfx.py: graphics text (docs/re/graphics.md) - TIM <-> indexed PNG, and the build's re-import step.

PNG names follow work/tims (tools/tim.py scan): `<ARC>_<file stem>_<TIM offset hex>.png`, e.g.
GKK_096_g00_7F_01B1A0.png = TIM at 0x1B1A0 of work/ovl/GKK/096_g00_7F.bin. An optional `_p<N>` suffix names the
CLUT row the PNG was drawn against (default 0).

  python -X utf8 tools/gfx.py export GKK_096_g00_7F_01B1A0 [--pal N] --out x.png   # indexed PNG of the TIM
  python -X utf8 tools/gfx.py apply [--src gfx/out] [--edit build/edit]            # every PNG -> build/edit/<ARC>/

PNGs are found in every subfolder of --src (one per redraw group); two PNGs for the same TIM fail.

Import: an indexed (mode P) PNG gives the pixel indices directly; an RGB PNG must use only the colours of the
chosen CLUT row (exact match after 15-bit rounding; ties take the lowest index), else it fails. Same size as the
TIM. The edited file is read from the edit dir when the text build already wrote it, else from work/ovl.
"""
import argparse
import os
import re
import sys

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(os.path.join(ROOT, "tools"))
import tim  # noqa: E402

OVL = os.path.join(ROOT, "work", "ovl")
SRC = os.path.join(ROOT, "gfx", "out")  # gfx/out/<group>/<name>.png (docs/graphics-brief.md)
EDIT = os.path.join(ROOT, "build", "edit")
NAME = re.compile(r"(GKK|GAL)_(\d{3}_g\d\d_[0-9A-F]{2})_([0-9A-F]{6})(?:_p(\d+))?$")
# TIMs the disc stores twice, byte for byte: a redraw of the first is written into each copy too.
# GAL_063 opens with the art-gallery menu sheet (A1, names + アートギャラリー), and that copy is the one the
# アートギャラリー menu loads (found in the v1.0 release tour: the menu was still Japanese).
COPIES = {("GAL", "001_g01_00.bin", 0x0): [("GAL", "063_g01_3E.bin", 0x0)]}


def locate(name):
    m = NAME.match(name)
    if not m:
        raise SystemExit(f"{name}: not <ARC>_<file stem>_<offset hex>[_p<N>]")
    return m[1], m[2] + ".bin", int(m[3], 16), int(m[4] or 0)


def palette(t, pal):
    cx, cy, cw, ch, cd = t["clut"]
    pals = np.frombuffer(cd, dtype="<u2").reshape(ch, cw)
    n = 16 if t["bpp"] == 4 else 256
    row = pals[min(pal, ch - 1)]
    if t["bpp"] == 4 and cw > 16:
        row = row[:16]
    return tim.rgb15(np.concatenate([row, np.zeros(max(0, n - len(row)), np.uint16)])[:n])


def indices(t):
    w16, h = t["w"], t["h"]
    raw = np.frombuffer(t["pix"], dtype="<u2").reshape(h, w16)
    if t["bpp"] == 4:
        return np.stack([(raw >> s) & 15 for s in (0, 4, 8, 12)], -1).reshape(h, w16 * 4)
    if t["bpp"] == 8:
        return np.stack([raw & 255, raw >> 8], -1).reshape(h, w16 * 2)
    raise SystemExit("only 4/8 bpp TIMs carry text here")


def pack(t, idx):
    h, w = idx.shape
    idx = idx.astype(np.uint16)
    if t["bpp"] == 4:
        q = idx.reshape(h, w // 4, 4)
        raw = q[..., 0] | q[..., 1] << 4 | q[..., 2] << 8 | q[..., 3] << 12
    else:
        q = idx.reshape(h, w // 2, 2)
        raw = q[..., 0] | q[..., 1] << 8
    return raw.astype("<u2").tobytes()


def read_file(arc, fn, edit):
    for d in (os.path.join(edit, arc), os.path.join(OVL, arc)):
        p = os.path.join(d, fn)
        if os.path.isfile(p):
            return bytearray(open(p, "rb").read())
    raise SystemExit(f"{arc}/{fn} not found (run tools/build.py once to unpack)")


def export(name, pal, out):
    arc, fn, off, _ = locate(name)
    d = read_file(arc, fn, "")
    t = tim.parse(d, off)
    if not t:
        raise SystemExit(f"no TIM at {off:#x} in {arc}/{fn}")
    img = Image.fromarray(indices(t).astype(np.uint8), "P")
    img.putpalette(palette(t, pal).astype(np.uint8).reshape(-1).tolist())
    img.save(out)
    print(f"{out}: {t['bpp']}bpp {img.width}x{img.height}, CLUT row {pal}")


def to_indices(t, img, pal, name):
    w, h = indices(t).shape[1], t["h"]
    if img.size != (w, h):
        raise SystemExit(f"{name}: {img.size[0]}x{img.size[1]}, the TIM is {w}x{h}")
    if img.mode == "P":
        idx = np.array(img)
        if idx.max() >= (16 if t["bpp"] == 4 else 256):
            raise SystemExit(f"{name}: index {idx.max()} past the {t['bpp']}bpp palette")
        return idx
    rgb = np.array(img.convert("RGB")).astype(int)
    pal_rgb = palette(t, pal).astype(int)
    q = rgb >> 3 << 3
    out = np.full((h, w), -1, int)
    for i in range(len(pal_rgb) - 1, -1, -1):  # lowest index wins a tie
        out[np.all(q == pal_rgb[i] >> 3 << 3, axis=-1)] = i
    if (out < 0).any():
        y, x = np.argwhere(out < 0)[0]
        raise SystemExit(f"{name}: {int((out < 0).sum())} pixels not in CLUT row {pal}, first at {x},{y}: {rgb[y, x]}")
    return out


def apply(src, edit):
    files = {}
    pngs = sorted(os.path.join(dp, f) for dp, _, fs in os.walk(src) for f in fs
                  if f.endswith(".png") and not f.startswith(("TS_", "LOGO_")))  # TS_: gtile.apply, LOGO_: titlelogo
    seen = {}
    for p in pngs:
        name = os.path.basename(p)[:-4]
        arc, fn, off, pal = locate(name)
        if (arc, fn, off) in seen:
            raise SystemExit(f"{p}: the same TIM as {seen[arc, fn, off]}")
        seen[arc, fn, off] = p
        d = files.setdefault((arc, fn), read_file(arc, fn, edit))
        t = tim.parse(d, off)
        if not t:
            raise SystemExit(f"{name}: no TIM at {off:#x}")
        idx = to_indices(t, Image.open(p), pal, name)
        d[t["pix_off"]:t["end"]] = pack(t, idx)
        for carc, cfn, coff in COPIES.get((arc, fn, off), []):
            if (carc, cfn, coff) in seen:
                raise SystemExit(f"{p}: copy {carc}/{cfn} {coff:#x} also has its own PNG ({seen[carc, cfn, coff]})")
            c = files.setdefault((carc, cfn), read_file(carc, cfn, edit))
            ct = tim.parse(c, coff)
            if not ct or (ct["x"], ct["y"], ct["w"], ct["h"], ct["bpp"]) != (t["x"], t["y"], t["w"], t["h"], t["bpp"]):
                raise SystemExit(f"{name}: {carc}/{cfn} {coff:#x} is not a copy of this TIM")
            c[ct["pix_off"]:ct["end"]] = d[t["pix_off"]:t["end"]]
    for (arc, fn), d in files.items():
        os.makedirs(os.path.join(edit, arc), exist_ok=True)
        with open(os.path.join(edit, arc, fn), "wb") as f:
            f.write(d)
    print(f"gfx: {len(pngs)} images into {len(files)} files")
    return len(pngs)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    e = sub.add_parser("export")
    e.add_argument("name")
    e.add_argument("--pal", type=int, default=0)
    e.add_argument("--out", required=True)
    a = sub.add_parser("apply")
    a.add_argument("--src", default=SRC)
    a.add_argument("--edit", default=EDIT)
    args = ap.parse_args()
    if args.cmd == "export":
        export(args.name, args.pal, args.out)
    else:
        apply(args.src, args.edit)


if __name__ == "__main__":
    main()

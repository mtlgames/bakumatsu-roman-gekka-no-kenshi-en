"""gfx_lettering.py: big display lettering for tile-set images (TS_ rows of gfx/gtiles.tsv) that gfxtext.py cannot
draw: a vertical gradient fill, stacked outline layers, a drop shadow and a slant, like the game's brush and round
lettering (G12 VS emblem, G13 battle calls).

    python -X utf8 tools/gfx_lettering.py GROUP [--only PNG]   # gfx/GROUP.tsv -> gfx/out/GROUP/<png>.png

gfx/GROUP.tsv, tab-separated, a header line, then one row per image:

    png  text  font  box  fill  layers  shear  fit  jp / note

- text:   the lettering (`\\n` = second line).  font: a file in fonts/ (Anton-Regular.ttf, LiberationSerif-Bold.ttf..).
- box:    x0,y0,x1,y1 of the core letters (before outlines) in image pixels.
- fill:   palette indices top to bottom (a vertical gradient over the letters' height), e.g. 14,13,12,11.
- layers: outlines drawn outermost first, `index:radius` (the core grown by a disc), `index:radius+dx+dy` (also
          shifted: a drop shadow), `edge:index` (core pixels with no core below-right: a dark lower edge); `-` none.
- shear:  forward slant (0.18 = about 10 degrees).  fit: `stretch` (fill the box) or `keep` (aspect kept, centred).

Every pixel must stay inside the image's cells (strip quads, grid slots); a grid record must also fit in the tiles
it owns, which gtile.apply checks when the build cuts the image back into the set. A compare sheet (JP left, EN
right, zoom 3) goes to work/gfx/GROUP/<png>.cmp.png.
"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(os.path.join(ROOT, "tools"))
import gtile  # noqa: E402

SS = 4  # supersampling


def dilate(m, r, dx=0, dy=0):
    """Boolean mask grown by a disc of radius r, then shifted by (dx, dy)."""
    out = np.zeros_like(m)
    h, w = m.shape
    for oy in range(-r, r + 1):
        for ox in range(-r, r + 1):
            if ox * ox + oy * oy > r * r + r:
                continue
            sx, sy = ox + dx, oy + dy
            out[max(sy, 0):h + min(sy, 0), max(sx, 0):w + min(sx, 0)] |= \
                m[max(-sy, 0):h + min(-sy, 0), max(-sx, 0):w + min(-sx, 0)]
    return out


def core_mask(w, h, text, font, box, shear, fit):
    f = ImageFont.truetype(os.path.join(ROOT, "fonts", font), 64 * SS)
    lines = text.split("\\n")
    d = ImageDraw.Draw(Image.new("L", (1, 1)))
    boxes = [d.textbbox((0, 0), ln, font=f) for ln in lines]
    lh = max(b[3] - b[1] for b in boxes)
    gap = lh // 6
    tw = max(b[2] - b[0] for b in boxes)
    tmp = Image.new("L", (tw, lh * len(lines) + gap * (len(lines) - 1)), 0)
    td = ImageDraw.Draw(tmp)
    for i, (ln, b) in enumerate(zip(lines, boxes)):
        td.text(((tw - (b[2] - b[0])) // 2 - b[0], i * (lh + gap) - b[1]), ln, font=f, fill=255)
    if shear:
        sw = tmp.width + int(shear * tmp.height)
        tmp = tmp.transform((sw, tmp.height), Image.AFFINE, (1, shear, -shear * tmp.height, 0, 1, 0),
                            resample=Image.BICUBIC)
    bw, bh = (box[2] - box[0]) * SS, (box[3] - box[1]) * SS
    if fit == "keep":
        s = min(bw / tmp.width, bh / tmp.height)
        nw, nh = max(1, round(tmp.width * s)), max(1, round(tmp.height * s))
    else:
        nw, nh = bw, bh
    tmp = tmp.resize((nw, nh), Image.LANCZOS)
    big = Image.new("L", (w * SS, h * SS), 0)
    big.paste(tmp, (box[0] * SS + (bw - nw) // 2, box[1] * SS + (bh - nh) // 2))
    return np.array(big.resize((w, h), Image.BOX)) >= 128


def draw(row, idx=None):
    """Draw one row's lettering; idx = the image so far when several rows letter the same png (drawn in order)."""
    name, text, font, box, fill, layers, shear, fit = row[:8]
    layout, clut, _ = gtile.specs()[name]
    stem, _ = gtile.where(name)
    buf = open(os.path.join(gtile.OVL, stem + ".bin"), "rb").read()
    cl, (w, h) = gtile.cells(layout, buf)
    allowed = np.zeros((h, w), bool)
    for x, y, _, _ in cl:
        allowed[y:y + 16, x:x + 16] = True
    core = core_mask(w, h, text, font, [int(v) for v in box.split(",")], float(shear or 0), fit or "stretch")
    idx = np.zeros((h, w), np.uint8) if idx is None else idx
    edge = None
    for lay in ([] if layers in ("", "-") else layers.split(",")):
        if lay.startswith("edge:"):
            edge = int(lay[5:])
            continue
        i, spec = lay.split(":")
        p = spec.split("+")
        idx[dilate(core, int(p[0]), *(int(v) for v in p[1:3]))] = int(i)
    grad = [int(v) for v in fill.split(",")]
    ys = np.nonzero(core.any(axis=1))[0]
    y0, y1 = ys[0], ys[-1]
    for y in range(y0, y1 + 1):
        idx[y][core[y]] = grad[min(len(grad) - 1, (y - y0) * len(grad) // (y1 - y0 + 1))]
    if edge is not None:
        below = np.zeros_like(core)
        below[:-1, :-1] = core[1:, 1:]
        idx[core & ~below] = edge
    if (idx.astype(bool) & ~allowed).any():
        raise SystemExit(f"gfx_lettering: {name}: lettering leaves the image's cells; shrink the box")
    return name, idx, clut


def main():
    a = sys.argv[1:]
    group = a[0]
    only = a[a.index("--only") + 1] if "--only" in a else None
    out = os.path.join(ROOT, "gfx", "out", group)
    wk = os.path.join(ROOT, "work", "gfx", group)
    os.makedirs(out, exist_ok=True)
    os.makedirs(wk, exist_ok=True)
    rows = [ln.rstrip("\n").split("\t") for ln in open(os.path.join(ROOT, "gfx", group + ".tsv"), encoding="utf-8")]
    imgs = {}  # png -> (index image, clut), rows of one png drawn in order onto one image
    for row in rows[1:]:
        if not row or not row[0] or row[0].startswith("#") or (only and row[0] != only):
            continue
        prev = imgs.get(row[0])
        name, idx, clut = draw(row + [""] * (8 - len(row)), prev[0] if prev else None)
        imgs[name] = (idx, clut)
    for name, (idx, clut) in imgs.items():
        pal = [c for rgb in gtile.clut_rgb(clut) for c in rgb]
        im = Image.fromarray(idx, "P")
        im.putpalette(pal)
        im.save(os.path.join(out, name + ".png"))
        jp, _ = gtile.image(name)
        h, w = idx.shape
        cmp = Image.new("P", (w * 2 + 4, h))
        cmp.putpalette(pal)
        cmp.paste(Image.fromarray(jp, "P"), (0, 0))
        cmp.paste(im, (w + 4, 0))
        cmp.convert("RGB").resize(((w * 2 + 4) * 3, h * 3), Image.NEAREST).save(os.path.join(wk, name + ".cmp.png"))
        print(name, f"{int((idx.reshape(h // 16, 16, w // 16, 16).any(axis=(1, 3))).sum())} tiles used")


if __name__ == "__main__":
    main()

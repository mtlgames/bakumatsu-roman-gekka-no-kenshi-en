"""gfxtext.py: draw English lettering into a TIM from a translation TSV (graphics redraw groups, phase 6).

    python -X utf8 tools/gfxtext.py build GROUP [--only PNGNAME]   # gfx/GROUP.tsv -> gfx/out/GROUP/*.png
    python -X utf8 tools/gfxtext.py export PNGNAME [--pal N]        # work/gfx/jp/PNGNAME.png + a 3x zoom to look at

gfx/GROUP.tsv, tab-separated, a header line, then one row per operation, applied in order per image:

    png     op     rect      clear  text            font     size  fill  stroke  align  xscale  jp / note
    GAL_..  text   10,4,60,12  0    Kaede           sans-b   10    15    1:1     cm     1.0     楓

- png:  the TIM's work/tims name without .png (`GAL_193_g01_C0_010400`), optional `_p<N>` = CLUT row.
- op:   `text` (clear the rect, then draw), `clear` (fill the rect with index `clear`), `copy` (copy the rect from
        the source position given in `text` as `sx,sy`: restore background pattern or art over a cleared area),
        `pix` (like text, but with the game's 8x16 pixel font tools/enfont.py: crisp at small sizes; size ignored),
        `checker` (fill the rect with a dither: text `a,b` = index a where x+y is even, b where odd),
        `textv` (like text, turned 90 degrees clockwise: reads top to bottom; rect is the upright box),
        `tight` (like text, lines cut to their ink and stacked 2 px apart: a display face fills a kanji-sized box),
        `tail` (like text, for a biography's last lines: the page's left half above its right half),
        `smear` (text = sx[:i,j]: each row of the rect takes its own pixel at column sx, to rebuild a gradient;
        a pixel of index i or j takes the row above's instead),
        `copyimg` (text = OTHER:sx,sy: the rect from image OTHER of the same group, built by an earlier row),
        `src` (text = FILE:sx,sy: the rect from gfx/src/FILE, an indexed PNG on the same palette: official art).
- png may also be a tile-set image `TS_<file>_<set>_<label>` (gfx/gtiles.tsv, tools/gtile.py; built by gtile.apply).
- rect: x,y,w,h in TIM pixels.  clear: palette index to fill first, or `-` (draw over what is there).
- text: `\\n` = line break.  font: a typeset.py style (sans, sans-b, serif, serif-b, comic, comic-b, impact) or a
        fonts/ file, or `hud`: the arcade's name lettering (tools/hudfont.py, one line, size = pixel scale 1 or 2,
        stroke = the shadow index).  size: px, empty = largest that fits; `12/16` = 12 px with
        lines 16 px apart.  fill: palette index of the letters.
- stroke: `index:width` outline (`-` none).  align: two letters, horizontal l/c/r + vertical t/m/b (default cm).
- xscale: horizontal squeeze (0.8 = condensed).  The last column is free text (the Japanese, notes).

Text is rendered antialiased, then every pixel at least half covered becomes the fill or stroke index (no blends:
4-bit palettes have no in-between colours). Each image is checked with rectcover.py (no pixel changed outside the
declared rects) and a compare sheet goes to work/gfx/GROUP/<png>.cmp.png (JP left, EN right, zoom 2).
"""
import argparse
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(os.path.join(ROOT, "tools"))
import gfx  # noqa: E402
import tim  # noqa: E402
from skill import SKILL  # noqa: E402

sys.path.append(os.path.join(SKILL, "scripts"))
import typeset  # noqa: E402

typeset.FONT_DIR = os.path.join(ROOT, "fonts")
typeset.FONTS.update({"comic": "ComicNeue-Regular.ttf", "comic-b": "ComicNeue-Bold.ttf"})
COLS = ["png", "op", "rect", "clear", "text", "font", "size", "fill", "stroke", "align", "xscale", "note"]


def load(name):
    """(indexed array, RGB palette array, bpp) of a work/tims name, read from work/ovl (the original); a TS_ name is
    a tile-set image (gfx/gtiles.tsv, tools/gtile.py)."""
    if name.startswith("TS_"):
        import gtile
        idx, pal = gtile.image(name)
        return idx, pal, 4
    arc, fn, off, pal = gfx.locate(name)
    t = tim.parse(gfx.read_file(arc, fn, ""), off)
    if not t:
        raise SystemExit(f"{name}: no TIM there")
    return gfx.indices(t).astype(np.uint8), gfx.palette(t, pal).astype(np.uint8), t["bpp"]


def save(idx, pal, path):
    img = Image.fromarray(idx.astype(np.uint8), "P")
    img.putpalette(pal.reshape(-1).tolist())
    os.makedirs(os.path.dirname(path), exist_ok=True)
    img.save(path)


def rows(group):
    path = os.path.join(ROOT, "gfx", group + ".tsv")
    out = []
    with open(path, encoding="utf-8") as f:
        for n, line in enumerate(f, 1):
            line = line.rstrip("\r\n")
            if n == 1 or not line.strip() or line.startswith("#"):
                continue
            c = line.split("\t")
            c += [""] * (len(COLS) - len(c))
            r = dict(zip(COLS, c))
            r["line"] = n
            out.append(r)
    return out


def rect(r):
    try:
        x, y, w, h = (int(v) for v in r["rect"].split(","))
    except ValueError:
        raise SystemExit(f"line {r['line']}: rect {r['rect']!r} is not x,y,w,h")
    return x, y, w, h


def draw_hud(idx, r, vertical=False):
    """font `hud`: the arcade's name lettering (tools/hudfont.py), size = pixel scale (1 or 2), fill = the letters,
    stroke `index:...` = their shadow (falls right and below on screen, also when vertical)."""
    import hudfont
    x, y, w, h = rect(r)
    text = r["text"]
    img = hudfont.render(text, int(r["size"] or 1), vertical)
    ih, iw = img.shape
    if iw > w or ih > h:
        raise SystemExit(f"line {r['line']}: {text!r} needs {iw}x{ih} px at scale {r['size'] or 1}, rect is {w}x{h}")
    al = (r["align"] or "cm") + "m"
    x0 = x + {"l": 0, "c": (w - iw) // 2, "r": w - iw}[al[0]]
    y0 = y + {"t": 0, "m": (h - ih) // 2, "b": h - ih}[al[1]]
    sub = idx[y0:y0 + ih, x0:x0 + iw]
    sub[img == 3] = int(r["fill"])
    if r["stroke"] not in ("", "-"):
        sub[img == 1] = int(r["stroke"].split(":")[0])


def draw_textv(idx, r):
    """`textv`: text turned 90 degrees clockwise (reads top to bottom), for vertical banners."""
    if r["font"] == "hud":
        return draw_hud(idx, r, vertical=True)
    x, y, w, h = rect(r)
    tmp = np.zeros((w, h), np.uint8)
    rr = dict(r, rect=f"0,0,{h},{w}")
    draw_text(tmp, rr)
    rot = np.rot90(tmp, k=-1)
    sub = idx[y:y + h, x:x + w]
    sub[rot != 0] = rot[rot != 0]


def draw_text(idx, r):
    if r["font"] == "hud":
        return draw_hud(idx, r)
    x, y, w, h = rect(r)
    text = r["text"].replace("\\n", "\n")
    fill = int(r["fill"])
    sw, sidx = 0, None
    if r["stroke"] not in ("", "-"):
        a, b = r["stroke"].split(":")
        sidx, sw = int(a), int(b)
    al = (r["align"] or "cm") + "m"
    size, _, pitch = r["size"].partition("/")
    gap = 0
    if size:
        f = typeset.font(r["font"] or "sans-b", int(size))
        if pitch:  # `12/16`: lines 16 px apart whatever the font's own line height
            gap = int(pitch) - sum(f.getmetrics())
        ws, lh = typeset._measure(text.split("\n"), f, gap, 0)
        tw, th = max(ws) * float(r["xscale"] or 1) + 2 * sw, lh * len(ws) + 2 * sw
        if tw > w or th > h:
            raise SystemExit(f"line {r['line']}: {text!r} needs {tw:.0f}x{th:.0f} px, rect is {w}x{h}"
                             " (smaller size, xscale, more lines, or leave size empty to fit)")
    img = typeset.text_image(w, h, text, font_name=r["font"] or "sans-b", size=int(size) if size else None,
                             spacing=gap, fill=(255, 0, 0, 255), stroke=(sw, (0, 0, 255, 255)) if sw else None,
                             xscale=float(r["xscale"] or 1), align=al[0], valign=al[1], pad=0)
    a = np.array(img)
    on = a[..., 3] >= 128
    if not on.any():
        raise SystemExit(f"line {r['line']}: {text!r} drew nothing (rect too small?)")
    is_fill = a[..., 0].astype(int) >= a[..., 2].astype(int)
    sub = idx[y:y + h, x:x + w]
    sub[on & is_fill] = fill
    if sidx is not None:
        sub[on & ~is_fill] = sidx


def draw_tail(idx, r):
    """`tail`: text set on a page twice the rect's width and half its height; the page's left half goes in the rect's
    top half, its right half in the bottom half (how a biography's lines past the 256-row sheet are stored)."""
    x, y, w, h = rect(r)
    page = np.zeros((h // 2, 2 * w), np.uint8)
    draw_text(page, dict(r, rect=f"0,0,{2 * w},{h // 2}"))
    halves = np.vstack([page[:, :w], page[:, w:]])
    sub = idx[y:y + h, x:x + w]
    sub[halves != 0] = halves[halves != 0]


def draw_tight(idx, r):
    """`tight`: like text, but each line is cut to its own ink and the lines stack 2 px apart, so a display face with
    tall line metrics (impact) can fill a small box the way kanji do. size = px (required); xscale squeezes; a line
    still wider than the rect is squeezed to leave 1 px free at each side (cells of a name sheet abut, and the game
    draws a column of its neighbour: GAL_248); stroke = a 1-px outline all round (8 neighbours)."""
    x, y, w, h = rect(r)
    sw, sidx = 0, None
    if r["stroke"] not in ("", "-"):
        a, b = r["stroke"].split(":")
        sidx, sw = int(a), int(b)
    if sw > 1:
        raise SystemExit(f"line {r['line']}: tight draws a 1-px outline only")
    if not r["size"]:
        raise SystemExit(f"line {r['line']}: tight needs a size")
    f = typeset.font(r["font"] or "sans-b", int(r["size"]))
    lines = []
    for t in r["text"].replace("\\n", "\n").split("\n"):
        b = f.getbbox(t)
        im = Image.new("L", (b[2] + 4, b[3] + 4))
        ImageDraw.Draw(im).text((2, 2), t, font=f, fill=255)
        a = np.array(im) >= 128
        cols = np.nonzero(a.any(0))[0]
        a = a[:, cols[0]:cols[-1] + 1]
        nw = min(w - 2 * sw - 2, max(1, round(a.shape[1] * float(r["xscale"] or 1))))  # 1 px free each side
        lines.append(np.array(Image.fromarray(a.astype(np.uint8) * 255).resize((nw, a.shape[0]), Image.NEAREST)) > 0)
    tw = max(a.shape[1] for a in lines)
    stack = []
    for a in lines:
        p = np.zeros((a.shape[0], tw), bool)
        o = (tw - a.shape[1]) // 2
        p[:, o:o + a.shape[1]] = a
        rows_ = np.nonzero(p.any(1))[0]
        stack += [p[rows_[0]:rows_[-1] + 1], np.zeros((2, tw), bool)]
    g = np.vstack(stack[:-1])
    g = np.pad(g, sw)
    gh, gw = g.shape
    if gw > w or gh > h:
        raise SystemExit(f"line {r['line']}: {r['text']!r} needs {gw}x{gh} px at size {r['size']}, rect is {w}x{h}")
    al = (r["align"] or "cm") + "m"
    x0 = x + {"l": 0, "c": (w - gw) // 2, "r": w - gw}[al[0]]
    y0 = y + {"t": 0, "m": (h - gh) // 2, "b": h - gh}[al[1]]
    sub = idx[y0:y0 + gh, x0:x0 + gw]
    if sidx is not None:
        ring = np.zeros_like(g)
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                ring[max(0, dy):gh + min(0, dy), max(0, dx):gw + min(0, dx)] |= \
                    g[max(0, -dy):gh - max(0, dy), max(0, -dx):gw - max(0, dx)]
        sub[ring & ~g] = sidx
    sub[g] = int(r["fill"])


def draw_pix(idx, r):
    import enfont
    x, y, w, h = rect(r)
    font = enfont.load()
    lines = r["text"].replace("\\n", "\n").split("\n")
    fill = int(r["fill"])
    sidx = int(r["stroke"].split(":")[0]) if r["stroke"] not in ("", "-") else None
    al = (r["align"] or "cm") + "m"
    th = 16 * len(lines)
    y0 = y + {"t": 0, "m": (h - th) // 2, "b": h - th}[al[1]]
    for i, ln in enumerate(lines):
        lw = 8 * len(ln)
        if lw > w:
            raise SystemExit(f"line {r['line']}: {ln!r} is {lw} px, rect {w}")
        x0 = x + {"l": 0, "c": (w - lw) // 2, "r": w - lw}[al[0]]
        for j, ch in enumerate(ln):
            g = font.get(ch)
            if g is None:
                raise SystemExit(f"line {r['line']}: no {ch!r} in fonts/en8x16.txt")
            sub = idx[y0 + 16 * i:y0 + 16 * i + 16, x0 + 8 * j:x0 + 8 * j + 8]
            sub[g == 3] = fill
            if sidx is not None:
                sub[g == 1] = sidx


def build(group, only=None):
    rs = rows(group)
    by = {}
    for r in rs:
        by.setdefault(r["png"], []).append(r)
    bad = 0
    done = set()
    for name, ops in by.items():
        if only and name != only:
            continue
        idx, pal, bpp = load(name)
        jp = idx.copy()
        rects = []  # rects that replace Japanese: each must cover the strokes it cuts (rectcover)
        inside = np.zeros(idx.shape, bool)  # every op's rect: no pixel may change outside them
        for r in ops:
            x, y, w, h = rect(r)
            if x < 0 or y < 0 or x + w > idx.shape[1] or y + h > idx.shape[0]:
                raise SystemExit(f"line {r['line']}: rect past the {idx.shape[1]}x{idx.shape[0]} image")
            inside[y:y + h, x:x + w] = True
            if r["op"] != "smear":  # a smear repaints a few pixels (a nub, a gradient) and may cut a stroke
                rects.append(f"{x},{y},{w},{h}")
            if r["clear"] not in ("", "-"):
                idx[y:y + h, x:x + w] = int(r["clear"])
            if r["op"] == "text":
                draw_text(idx, r)
            elif r["op"] == "pix":
                draw_pix(idx, r)
            elif r["op"] == "copy":
                sx, sy = (int(v) for v in r["text"].split(","))
                idx[y:y + h, x:x + w] = jp[sy:sy + h, sx:sx + w]
            elif r["op"] == "copyimg":  # text = OTHER:sx,sy: the rect from OTHER as built earlier in this group
                other, _, pos = r["text"].partition(":")
                sx, sy = (int(v) for v in pos.split(","))
                op = os.path.join(ROOT, "gfx", "out", group, other + ".png")
                if other not in done:
                    raise SystemExit(f"line {r['line']}: copyimg from {other}, not built before this row")
                idx[y:y + h, x:x + w] = np.array(Image.open(op))[sy:sy + h, sx:sx + w]
            elif r["op"] == "src":  # text = FILE:sx,sy: the rect from gfx/src/FILE, an indexed PNG on this palette
                fn, _, pos = r["text"].partition(":")
                sx, sy = (int(v) for v in pos.split(","))
                im = Image.open(os.path.join(ROOT, "gfx", "src", fn))
                if im.mode != "P":
                    raise SystemExit(f"line {r['line']}: gfx/src/{fn} is not an indexed PNG")
                idx[y:y + h, x:x + w] = np.array(im)[sy:sy + h, sx:sx + w]
            elif r["op"] == "textv":
                draw_textv(idx, r)
            elif r["op"] == "tight":
                draw_tight(idx, r)
            elif r["op"] == "tail":
                draw_tail(idx, r)
            elif r["op"] == "smear":  # text = sx[:i,j..]: each row takes its pixel at column sx (skip i, j: row above)
                sx, _, skip = r["text"].partition(":")
                skip = {int(v) for v in skip.split(",") if v}
                last = None
                for yy in range(y, y + h):
                    v = int(idx[yy, int(sx)])
                    if v in skip and last is not None:
                        v = last
                    idx[yy, x:x + w] = v
                    last = v
            elif r["op"] == "checker":  # text = "a,b": index a where (x + y) is even, b where odd (image coords)
                a, b = (int(v) for v in r["text"].split(","))
                yy, xx = np.mgrid[y:y + h, x:x + w]
                idx[y:y + h, x:x + w] = np.where((xx + yy) % 2 == 0, a, b)
            elif r["op"] != "clear":
                raise SystemExit(f"line {r['line']}: op {r['op']!r}")
        out = os.path.join(ROOT, "gfx", "out", group, name + ".png")
        save(idx, pal, out)
        done.add(name)
        wk = os.path.join(ROOT, "work", "gfx", group)
        save(jp, pal, os.path.join(wk, name + ".jp.png"))
        subprocess.run([sys.executable, "-X", "utf8", os.path.join(SKILL, "scripts", "sheet.py"), out, "--compare",
                        os.path.join(wk, name + ".jp.png"), "--zoom", "2", "--out", os.path.join(wk, name + ".cmp.png")],
                       capture_output=True)
        msg = ""
        if rects:
            rc = subprocess.run([sys.executable, "-X", "utf8", os.path.join(SKILL, "scripts", "rectcover.py"),
                                 os.path.join(wk, name + ".jp.png"), *rects, "--new", out] if len(rects) == len(ops)
                                else [sys.executable, "-X", "utf8", os.path.join(SKILL, "scripts", "rectcover.py"),
                                      os.path.join(wk, name + ".jp.png"), *rects], capture_output=True, text=True)
            if rc.returncode:
                msg = "RECTCOVER FAILED: " + (rc.stdout + rc.stderr).strip()[-400:]
        outside = int(((idx != jp) & ~inside).sum())
        if outside:
            msg += f" {outside} pixels changed outside the rects"
        status = msg.strip() or "ok"
        bad += bool(msg)
        print(f"{name}: {len(ops)} ops -> {os.path.relpath(out, ROOT)}  {status}")
    return 1 if bad else 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    b = sp.add_parser("build")
    b.add_argument("group")
    b.add_argument("--only")
    e = sp.add_parser("export")
    e.add_argument("png")
    e.add_argument("--pal", type=int)
    a = ap.parse_args()
    if a.cmd == "build":
        return build(a.group, a.only)
    name = a.png + (f"_p{a.pal}" if a.pal is not None else "")
    idx, pal, bpp = load(name)
    out = os.path.join(ROOT, "work", "gfx", "jp", name + ".png")
    save(idx, pal, out)
    subprocess.run([sys.executable, "-X", "utf8", os.path.join(SKILL, "scripts", "sheet.py"), out, "--zoom", "3",
                    "--out", out[:-4] + ".z3.png"], capture_output=True)
    print(f"{out} ({bpp}bpp {idx.shape[1]}x{idx.shape[0]}); zoom: {out[:-4]}.z3.png; palette:")
    for i, c in enumerate(pal[:16 if bpp == 4 else 256]):
        print(f"  {i:3d} #{c[0]:02x}{c[1]:02x}{c[2]:02x}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

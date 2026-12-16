"""titlelogo.py: the G1 title logo in English (D5): "Bakumatsu Roman" plate + "The Last Blade" lettering, drawn in
screen space and written back into the title's texture page (docs/re/graphics.md "Title logo").

    python -X utf8 tools/titlelogo.py draw     # -> gfx/out/titlelogo/LOGO_page768.png (+ work/logo/en_cmp.png)
    build step: titlelogo.apply(edit)           # page PNG -> tiles 843.. of 212_g04_F5 set 0x3174, repacked in place

The title draws the logo as 16x16 / 16x32 quads from texture page 768,0 (4bpp), one CLUT per logo row (a vertical
gradient: the same index is a different red / shadow colour on each row). `gfx/titlelogo_quads.tsv` lists every quad
(screen rect, page uv, CLUT row) and the CLUTs. `draw` renders the English logo as RGBA in screen space, then for each
quad pixel writes the nearest colour of that quad's CLUT (transparent -> index 0) into the page. Six quads (the
game's blank cells, listed with v = 239) are drawn flipped vertically: they show tile row 15 of their column, page
rows 255 (top) down to 240 (seen in a VRAM dump of the English title: their top row showed page row 255).
Page pixels no quad shows keep their original value. `apply` cuts the page into tiles 843 + 16*column + row and
repacks the tile set (gtile.repack: fails if the set would grow).
"""
import os
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
sys.path.append(str(ROOT / "tools"))
import gtile  # noqa: E402

QUADS = ROOT / "gfx" / "titlelogo_quads.tsv"
PAGE = ROOT / "gfx" / "out" / "titlelogo" / "LOGO_page768.png"  # LOGO_: gfx.apply skips it
FILE = "212_g04_F5.bin"
SET = 0x3174
FIRST = 843  # tile at page (0, 0); tile 843 + 16*col + row covers page pixels (16*col.., 16*row..)
COLS = 7  # page columns the logo quads use (u < 112)
FONT = ROOT / "fonts" / "Anton-Regular.ttf"


def rgb(w):
    return ((w & 31) << 3, ((w >> 5) & 31) << 3, ((w >> 10) & 31) << 3)


def load_quads():
    quads, cluts = [], {}
    for ln in QUADS.read_text(encoding="utf-8").splitlines():
        c = ln.split("\t")
        if not ln.strip() or ln.startswith("#") or c[0] == "x":
            continue
        if c[0] == "clut":
            cluts[int(c[1])] = [int(w, 16) for w in c[2].split()]
        else:
            quads.append(tuple(int(v) for v in c))
    return quads, cluts


def src_buf(edit=None):
    p = Path(edit) / "GKK" / FILE if edit else None
    if p and p.is_file():
        return p.read_bytes()
    return (ROOT / "work" / "ovl" / "GKK" / FILE).read_bytes()


def page_from_set(buf):
    """Page pixels (256 rows x 16*COLS) from the set's tiles."""
    pg = np.zeros((256, 16 * COLS), np.uint8)
    for c in range(COLS):
        for r in range(16):
            pg[16 * r:16 * r + 16, 16 * c:16 * c + 16] = gtile.tile_rows(gtile.decode_tile(buf, SET, FIRST + 16 * c + r))
    return pg


def lettering(size, text, box, font, fill, outline, edge, shadow, shear=0.0):
    """RGBA layer: text stretched into box (x0, y0, x1, y1), fill colour, red outline of `outline` px, a 1-px dark
    edge round that and a drop shadow (dx, dy, colour)."""
    f = ImageFont.truetype(str(font), 200)
    l, t, r, b = f.getbbox(text)
    m = Image.new("L", (r - l + 20, b - t + 20), 0)
    ImageDraw.Draw(m).text((10 - l, 10 - t), text, font=f, fill=255)
    m = m.crop(m.getbbox())
    if shear:
        w, h = m.size
        m = m.transform((w + int(shear * h), h), Image.AFFINE, (1, shear, -shear * h, 0, 1, 0), Image.BICUBIC)
    x0, y0, x1, y1 = box
    m = m.resize((x1 - x0, y1 - y0), Image.LANCZOS).point(lambda v: 255 if v >= 110 else 0)
    core = Image.new("L", size, 0)
    core.paste(m, (x0, y0))
    red = core.filter(ImageFilter.MaxFilter(2 * outline + 1))
    dark = red.filter(ImageFilter.MaxFilter(3))
    out = Image.new("RGBA", size, (0, 0, 0, 0))
    dx, dy, sc = shadow
    sh = Image.new("L", size, 0)
    sh.paste(dark, (dx, dy))
    out.paste(Image.new("RGBA", size, sc + (255,)), (0, 0), sh)
    out.paste(Image.new("RGBA", size, edge + (255,)), (0, 0), dark)
    out.paste(Image.new("RGBA", size, (232, 0, 0, 255)), (0, 0), red)
    # fill: cream, with a light top and a warmer bottom like the original brush strokes
    a = np.array(core)
    ys = np.nonzero(a.any(axis=1))[0]
    g = Image.new("RGBA", size, (0, 0, 0, 0))
    ga = np.array(g)
    for y in range(ys.min(), ys.max() + 1):
        k = (y - ys.min()) / max(1, ys.max() - ys.min())
        ga[y, :] = (int(fill[0][0] + (fill[1][0] - fill[0][0]) * k), int(fill[0][1] + (fill[1][1] - fill[0][1]) * k),
                    int(fill[0][2] + (fill[1][2] - fill[0][2]) * k), 255)
    out.paste(Image.fromarray(ga), (0, 0), core)
    return out


def design():
    """The English logo, RGBA 320x240 (screen space)."""
    size = (320, 240)
    im = Image.new("RGBA", size, (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    # "Bakumatsu Roman" plate where the four 幕末浪漫 plates were (quads x 96-224, y 16-48, CLUT 491)
    d.rectangle((99, 19, 220, 44), fill=rgb(0x0421))
    d.rectangle((100, 20, 219, 43), fill=rgb(0x3B3A))
    d.rectangle((101, 21, 218, 42), outline=rgb(0x2610))
    f = ImageFont.truetype(str(FONT), 200)
    t = "BAKUMATSU ROMAN"
    l, tp, r, b = f.getbbox(t)
    m = Image.new("L", (r - l + 20, b - tp + 20), 0)
    ImageDraw.Draw(m).text((10 - l, 10 - tp), t, font=f, fill=255)
    m = m.crop(m.getbbox()).resize((108, 14), Image.LANCZOS).point(lambda v: 255 if v >= 100 else 0)
    im.paste(Image.new("RGBA", m.size, rgb(0x14E5) + (255,)), (106, 25), m)
    cream = ((255, 250, 225), (240, 210, 150))
    # "THE" small, top left (row y 42 quads exist from x 48 to 144)
    im.alpha_composite(lettering(size, "THE", (55, 45, 89, 58), FONT, cream, 1, (8, 8, 8), (2, 2, (0, 0, 120)), 0.15))
    # "LAST BLADE" big, inside the full rows y 58-122, x 48-272 (row y 122 and the TM mark stay clear)
    im.alpha_composite(lettering(size, "LAST BLADE", (54, 62, 263, 107), FONT, cream, 2, (8, 8, 8),
                                 (3, 3, (0, 0, 170)), 0.15))
    return im


BIG = 10 ** 9


def cost(px, pal, i):
    """How far CLUT index i (0 = transparent) shows from the wanted RGBA pixel."""
    if px[3] < 128:
        return 0 if i == 0 else BIG
    if i == 0 or pal[i] == 0:
        return BIG
    c, p = [int(v) for v in px[:3]], rgb(pal[i])
    return (c[0] - p[0]) ** 2 * 3 + (c[1] - p[1]) ** 2 * 4 + (c[2] - p[2]) ** 2 * 2


def texel(v, dy):
    """Page row a quad with listed v shows on its screen row dy (v % 16 == 15: flipped, rows v+16 .. v+1)."""
    return v + 16 - dy if v % 16 == 15 else v + dy


def paint(page, quads, cluts, im):
    """Write the RGBA screen image into the page: each page pixel a quad shows gets the index whose colours, under
    every quad (and CLUT) that shows it, are nearest to what those screen pixels want (transparent -> 0)."""
    a = np.array(im)
    want = {}
    for x, y, w, h, u, v, cy in quads:
        for dy in range(h):
            for dx in range(w):
                want.setdefault((texel(v, dy), u + dx), []).append((a[y + dy, x + dx], cluts[cy]))
    pg = page.copy()
    for (pv, pu), ws in want.items():
        pg[pv, pu] = min(range(16), key=lambda i: sum(cost(px, pal, i) for px, pal in ws))
    return pg


def screen(page, quads, cluts, bg=None):
    """Render the quads from the page as the title shows them (over bg, an RGB screenshot, if given)."""
    out = Image.new("RGB", (320, 240), (60, 90, 70)) if bg is None else bg.convert("RGB").copy()
    a = np.array(out)
    for x, y, w, h, u, v, cy in quads:
        for dy in range(h):
            for dx in range(w):
                i = page[texel(v, dy), u + dx]
                if i:
                    a[y + dy, x + dx] = rgb(cluts[cy][i])
    return Image.fromarray(a)


def draw():
    quads, cluts = load_quads()
    page = page_from_set(src_buf())
    want = design()
    en = paint(page, quads, cluts, want)
    a = np.array(want)
    miss = []
    for x, y, w, h, u, v, cy in quads:
        for dy in range(h):
            for dx in range(w):
                if (a[y + dy, x + dx, 3] >= 128) != bool(en[texel(v, dy), u + dx]):
                    miss.append((x + dx, y + dy))
    print(f"{len(miss)} screen pixels drawn opaque/transparent against the design: {miss[:12]}")
    PAGE.parent.mkdir(parents=True, exist_ok=True)
    p = Image.fromarray(en, "P")
    p.putpalette(sum(([17 * i] * 3 for i in range(16)), []))
    p.save(PAGE)
    os.makedirs(ROOT / "work" / "logo", exist_ok=True)
    jp = screen(page, quads, cluts)
    new = screen(en, quads, cluts)
    cmp = Image.new("RGB", (640, 150))
    cmp.paste(jp.crop((0, 0, 320, 150)), (0, 0))
    cmp.paste(new.crop((0, 0, 320, 150)), (320, 0))
    cmp.resize((1280, 300), Image.NEAREST).save(ROOT / "work" / "logo" / "en_cmp.png")
    print(PAGE, ROOT / "work" / "logo" / "en_cmp.png")


def apply(edit):
    """Build step: tiles of gfx/out/titlelogo/page768.png into 212_g04_F5's set 0x3174, repacked in place."""
    if not PAGE.is_file():
        return 0
    buf = src_buf(edit)
    pg = np.array(Image.open(PAGE))
    if pg.shape != (256, 16 * COLS):
        raise SystemExit(f"titlelogo: {PAGE} is {pg.shape[1]}x{pg.shape[0]}, not {16 * COLS}x256")
    tiles = {}
    for c in range(COLS):
        for r in range(16):
            t = pg[16 * r:16 * r + 16, 16 * c:16 * c + 16]
            tiles[FIRST + 16 * c + r] = bytes(int(t[y, 2 * k]) | int(t[y, 2 * k + 1]) << 4
                                              for y in range(16) for k in range(8))
    out = gtile.repack(buf, SET, tiles)
    for i, t in tiles.items():
        if gtile.decode_tile(bytes(out), SET, i) != t:
            raise SystemExit(f"titlelogo: tile {i} does not decode back")
    dst = Path(edit) / "GKK" / FILE
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_bytes(bytes(out))
    return len(tiles)


if __name__ == "__main__":
    if sys.argv[1:] == ["draw"]:
        draw()
    else:
        print(__doc__)

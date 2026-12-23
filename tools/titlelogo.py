"""titlelogo.py: the G1 title logo in English (D29): the official "The Last Blade" logo (gfx/src, the western
release's logo art), scaled into the title's logo cells and written back into the title's texture page and the
overlay's two cell lists (docs/re/graphics.md "Title logo").

    python -X utf8 tools/titlelogo.py draw     # -> gfx/out/titlelogo/LOGO_page768.png + gfx/titlelogo_cells.tsv
                                               #    (+ work/logo/en_cmp.png: the original | English, as the quads show)
    build step: titlelogo.apply(edit)           # page PNG -> tiles 843.. of 212_g04_F5 set 0x3174, repacked in place;
                                               #    cells -> the plate list (cells from 0x1B1C) and the grid list (0x2434)

The title draws the logo from two cell lists in 212_g04_F5 (8-byte header, then 8-byte cells, ff ff ff ff ends the
list): the plate list (8 cells of 16x32 at screen x 96 + 16*col, y 16) and the grid list (16x16 cells at x 32 +
16*col, y 42 + 16*row; 16 x 6, up to 83 cells). A cell is [order, col (| 0x80: drawn flipped vertically), row,
size (0 16x16, 1 16x32), u, v, CLUT row - 315, 0]: texture page 768,0 (4bpp), CLUT x 32, rows 485-491 (a5-ab).
`draw` puts the logo (LOGO_TOP..LOGO_BOTTOM, centred) in screen space, keeps every cell with an opaque pixel, gives
each its own page tiles (column-major, row 15 of a page column skipped: a 16-px cell from v 0xF0 would wrap) and the
CLUT row that draws its pixels nearest, writes the indices into the page and the cells to gfx/titlelogo_cells.tsv.
Only the page tiles the original logo used are reused; those no cell needs are cleared to 0 (they compress to
almost nothing); the rest of the page (column 6 rows 3-15: the TM mark and other art) is kept. `apply` cuts the page into tiles
843 + 16*column + row, repacks the tile set (gtile.repack: fails if the set would grow) and rewrites both lists in
place (gfx/titlelogo_quads.tsv keeps the original quads and the 7 CLUTs).
"""
import os
import struct
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path.append(str(ROOT / "tools"))
import gtile  # noqa: E402

QUADS = ROOT / "gfx" / "titlelogo_quads.tsv"
CELLS = ROOT / "gfx" / "titlelogo_cells.tsv"
SRC = ROOT / "gfx" / "src" / "the_last_blade_logo.png"
PAGE = ROOT / "gfx" / "out" / "titlelogo" / "LOGO_page768.png"  # LOGO_: gfx.apply skips it
FILE = "212_g04_F5.bin"
SET = 0x3174
FIRST = 843  # tile at page (0, 0); tile 843 + 16*col + row covers page pixels (16*col.., 16*row..)
COLS = 7  # page columns the logo cells may use (u < 112)
LOGO_TOP, LOGO_BOTTOM = 16, 112  # the title menu's first item starts at y 113
# cell lists in 212_g04_F5: (offset of the first cell, max cells, screen x0, y0, cell w, h, size byte)
PLATE = (0x1B1C, 8, 96, 16, 16, 32, 1)
GRID = (0x2434, 83, 32, 42, 16, 16, 0)
CLUT0 = 485  # CLUT byte a5 = row 485
# The TM mark (a list of its own, 2 cells of page column 8 from 0x30B8) is drawn at a fixed screen position, two
# `addiu v0,zero,imm`. The original's 269,117 is the corner of the wide Japanese logo; the English logo ends at x 228,
# so the mark moves to the place it has beside the arcade's logo (just under the right end of "BLADE").
TM_CODE = ((0xF880, 269, 209), (0xF888, 117, 77))  # (offset of the instruction, original, English): x, y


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


def official(height):
    """The official logo, RGBA, scaled to `height` px (aspect kept)."""
    src = Image.open(SRC).convert("RGBA")
    src = src.crop(src.getbbox())
    return src.resize((round(src.width * height / src.height), height), Image.LANCZOS)


def design():
    """The English logo, RGBA 320x240 (screen space): the official logo, centred, LOGO_TOP..LOGO_BOTTOM."""
    lg = official(LOGO_BOTTOM - LOGO_TOP)
    im = Image.new("RGBA", (320, 240), (0, 0, 0, 0))
    im.paste(lg, (160 - lg.width // 2, LOGO_TOP))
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


def fit(blk, cluts):
    """(CLUT row, index block) that draws the RGBA block nearest."""
    best = None
    for cy, pal in sorted(cluts.items()):
        idx = np.zeros(blk.shape[:2], np.uint8)
        tot = 0
        for y in range(blk.shape[0]):
            for x in range(blk.shape[1]):
                cs = [cost(blk[y, x], pal, i) for i in range(16)]
                idx[y, x] = int(np.argmin(cs))
                tot += min(cs)
        if best is None or tot < best[0]:
            best = (tot, cy, idx)
    return best[1], best[2]


def logo_tiles(quads):
    """Page tiles (col, row) the original logo quads draw from (the rest of the page holds other art: the TM mark)."""
    out = set()
    for x, y, w, h, u, v, cy in quads:
        v0 = v + 1 if v % 16 == 15 else v
        out.update((u // 16, v0 // 16 + k) for k in range(h // 16))
    return out


def layout(im, cluts, quads, jp_page):
    """Cells of the English logo: [(list, col, row, u, v, clut row)], and the page: the original logo's tiles
    reused (cleared to 0 where no cell needs them), every other tile kept."""
    a = np.array(im)
    own = logo_tiles(quads)
    page = jp_page.copy()
    for c, r in own:
        page[16 * r:16 * r + 16, 16 * c:16 * c + 16] = 0
    free = sorted((c, r) for c, r in own if r < 15)  # column-major; row 15 skipped
    cells = []
    for name, (off, cap, x0, y0, w, h, size) in (("plate", PLATE), ("grid", GRID)):
        n = 0
        for col in range(256 // w if name == "grid" else cap):
            for row in range(6 if name == "grid" else 1):
                x, y = x0 + w * col, y0 + h * row
                blk = a[y:y + h, x:x + w]
                if not (blk[..., 3] >= 128).any():
                    continue
                n += 1
                if n > cap:
                    raise SystemExit(f"titlelogo: the {name} list holds {cap} cells")
                if h == 32:  # two tiles of one page column
                    c, r = next((c, r) for c, r in free if r < 14 and (c, r + 1) in free)
                    free.remove((c, r + 1))
                else:
                    c, r = free[0]
                free.remove((c, r))
                cy, idx = fit(blk, cluts)
                page[16 * r:16 * r + h, 16 * c:16 * c + w] = idx
                cells.append((name, col, row, 16 * c, 16 * r, cy))
    return cells, page


def cell_quads(cells):
    """The quads the cells draw: (x, y, w, h, u, v, clut row), as gfx/titlelogo_quads.tsv lists them."""
    out = []
    for name, col, row, u, v, cy in cells:
        off, cap, x0, y0, w, h, size = PLATE if name == "plate" else GRID
        out.append((x0 + w * col, y0 + h * row, w, h, u, v, cy))
    return out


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


def load_cells():
    cells = []
    for ln in CELLS.read_text(encoding="utf-8").splitlines():
        c = ln.split("\t")
        if not ln.strip() or ln.startswith("#") or c[0] == "list":
            continue
        cells.append((c[0],) + tuple(int(v) for v in c[1:]))
    return cells


def draw():
    quads, cluts = load_quads()
    jp_page = page_from_set(src_buf())
    cells, page = layout(design(), cluts, quads, jp_page)
    PAGE.parent.mkdir(parents=True, exist_ok=True)
    p = Image.fromarray(page, "P")
    p.putpalette(sum(([17 * i] * 3 for i in range(16)), []))
    p.save(PAGE)
    lines = ["# G1 title logo cells (tools/titlelogo.py draw, D29): list (plate: 16x32 at x 96 + 16*col, y 16; grid:"
             " 16x16 at x 32 + 16*col, y 42 + 16*row), page u v of the cell's tiles, CLUT row (x 32)",
             "list\tcol\trow\tu\tv\tclut"]
    lines += ["\t".join(str(v) for v in c) for c in cells]
    CELLS.write_text("\n".join(lines) + "\n", encoding="utf-8")
    os.makedirs(ROOT / "work" / "logo", exist_ok=True)
    jp = screen(jp_page, quads, cluts)
    new = screen(page, cell_quads(cells), cluts)
    cmp = Image.new("RGB", (640, 150))
    cmp.paste(jp.crop((0, 0, 320, 150)), (0, 0))
    cmp.paste(new.crop((0, 0, 320, 150)), (320, 0))
    cmp.resize((1280, 300), Image.NEAREST).save(ROOT / "work" / "logo" / "en_cmp.png")
    print(f"{sum(c[0] == 'plate' for c in cells)} plate cells, {sum(c[0] == 'grid' for c in cells)} grid cells")
    print(PAGE, CELLS, ROOT / "work" / "logo" / "en_cmp.png")


def list_bytes(cells, name):
    """The cell list bytes (cells + ff ff ff ff) for one list, in the game's order (column-major)."""
    off, cap, x0, y0, w, h, size = PLATE if name == "plate" else GRID
    out = bytearray()
    for _, col, row, u, v, cy in sorted((c for c in cells if c[0] == name), key=lambda c: (c[1], c[2])):
        order = 1 if name == "plate" else 6 - row
        out += bytes((order, col, row, size, u, v, cy - CLUT0 + 0xA5, 0))
    return bytes(out) + b"\xff" * 4


def list_spans():
    """(offset, length) of the two original lists' cells + terminator, for romcheck."""
    return [(PLATE[0], 8 * PLATE[1] + 4), (GRID[0], 8 * GRID[1] + 4)]


def tm_spans():
    """(offset, length) of the TM mark's two position immediates, for romcheck."""
    return [(o, 2) for o, _, _ in TM_CODE]


def apply(edit):
    """Build step: tiles of gfx/out/titlelogo/LOGO_page768.png into 212_g04_F5's set 0x3174, repacked in place,
    the cells of gfx/titlelogo_cells.tsv into the plate and grid lists, and the TM mark's position."""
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
    out = bytearray(gtile.repack(buf, SET, tiles))
    for i, t in tiles.items():
        if gtile.decode_tile(bytes(out), SET, i) != t:
            raise SystemExit(f"titlelogo: tile {i} does not decode back")
    cells = load_cells()
    orig = src_buf()
    for name, (off, cap, *_rest) in (("plate", PLATE), ("grid", GRID)):
        end = orig.index(b"\xff" * 4, off)
        if (end - off) // 8 != cap:
            raise SystemExit(f"titlelogo: the original {name} list at {off:X} has {(end - off) // 8} cells, not {cap}")
        lb = list_bytes(cells, name)
        out[off:off + len(lb)] = lb
    for off, old, new in TM_CODE:
        if orig[off:off + 4] != struct.pack("<HH", old, 0x2402):  # addiu v0,zero,old
            raise SystemExit(f"titlelogo: {off:X} is not the TM mark's `addiu v0,zero,{old}`")
        struct.pack_into("<H", out, off, new)
    dst= Path(edit) / "GKK" / FILE
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_bytes(bytes(out))
    return len(tiles)


if __name__ == "__main__":
    if sys.argv[1:] == ["draw"]:
        draw()
    else:
        print(__doc__)

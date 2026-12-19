"""gfx_galmenus.py: build the galmenus group (gfx/galmenus.tsv) and finish what gfxtext.py cannot draw.

    python -X utf8 tools/gfx_galmenus.py

1. runs gfxtext.build("galmenus"): the English lettering, rows with clear=15 leave index 15 where the Japanese was;
2. plates over a mottled background (GAL_247 0x71E0 menu plates, GAL_245 特典 plate): every index-15 pixel of a text
   rect gets the background back: the original pixel if it was not lettering, else the nearest background pixel in
   its row ('h', mottled plates) or column ('v', striped plate);
3. GAL_248 000000 (name glyphs drawn as a green-to-white vertical gradient in a 50% checkerboard, with a black
   outline; Extras > Character Biographies plates): the English letters (Anton, D39) get the same 4-step gradient
   6/5/4/3 over their height, each step's dark tone on the strokes' lower-right edges, and the same checkerboard
   parity ((x+y) even) as the original;
4. rewrites the compare sheets and re-runs rectcover.
"""
import os
import subprocess
import sys

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(os.path.join(ROOT, "tools"))
import gfxtext  # noqa: E402
from skill import SKILL  # noqa: E402

GROUP = "galmenus"
SENT = 15
# png -> (fill direction, lettering indices of the original, indices that count as lettering only next to the core)
INPAINT = {
    "GAL_247_g01_F6_0071E0": ("h", [2, 3, 15], [11, 12, 13, 14]),
    "GAL_245_g01_F4_000000": ("v", [1, 3, 11, 12], []),
}
DITHER = "GAL_248_g01_F7_000000"
GREEN = 6  # the fill gfxtext draws; recoloured below
BANDS = [6, 5, 4, 3]  # the kanji's gradient, top to bottom: green, light green, pale, white
SHADE = {6: 10, 5: 9, 4: 8, 3: 7}  # each band's dark tone, on the strokes' lower-right edges


def near(core, n):
    out = core.copy()
    for dy in range(-n, n + 1):
        for dx in range(-n, n + 1):
            out |= np.roll(np.roll(core, dy, 0), dx, 1)
    return out


def inpaint(jp, en, r, mode, core_ix, soft_ix):
    x, y, w, h = (int(v) for v in r.split(","))
    sub = jp[y:y + h, x:x + w]
    core = np.isin(sub, core_ix)
    mask = core | (np.isin(sub, soft_ix) & near(core, 2)) if soft_ix else core
    todo = en[y:y + h, x:x + w] == SENT
    full = np.zeros(jp.shape, bool)
    full[y:y + h, x:x + w] = mask
    for yy, xx in zip(*np.where(todo)):
        Y, X = y + yy, x + xx
        if not full[Y, X]:
            en[Y, X] = jp[Y, X]
            continue
        got = None
        if mode == "v":
            for d in range(1, h):
                for Y2 in (Y - d, Y + d):
                    if y <= Y2 < y + h and not full[Y2, X]:
                        got = jp[Y2, X]
                        break
                if got is not None:
                    break
        if got is None:
            row = full[Y]
            for d in range(1, jp.shape[1]):
                for X2 in (X - d, X + d):
                    if 0 <= X2 < jp.shape[1] and not row[X2]:
                        got = jp[Y, X2]
                        break
                if got is not None:
                    break
        en[Y, X] = got


def gradient_dither(en, r):
    x, y, w, h = (int(v) for v in r.split(","))
    sub = en[y:y + h, x:x + w]
    ink = sub == GREEN
    rows = np.nonzero(ink.any(1))[0]
    if not len(rows):
        return
    top, n = rows[0], rows[-1] - rows[0] + 1
    # lower-right edge of a stroke (no letter pixel diagonally below right): the band's dark tone, as the kanji have
    below_right = np.zeros_like(ink)
    below_right[:-1, :-1] = ink[1:, 1:]
    edge = ink & ~below_right
    for yy in range(h):
        for xx in range(w):
            if sub[yy, xx] == 0:
                continue
            if (x + xx + y + yy) % 2:
                sub[yy, xx] = 0
            elif ink[yy, xx]:
                band = BANDS[min(len(BANDS) - 1, (yy - top) * len(BANDS) // n)]
                sub[yy, xx] = SHADE[band] if edge[yy, xx] else band


def main():
    rc = gfxtext.build(GROUP)
    by = {}
    for r in gfxtext.rows(GROUP):
        by.setdefault(r["png"], []).append(r)
    wk = os.path.join(ROOT, "work", "gfx", GROUP)
    for name, ops in by.items():
        if name not in INPAINT and name != DITHER:
            continue
        out = os.path.join(ROOT, "gfx", "out", GROUP, name + ".png")
        jp, pal, bpp = gfxtext.load(name)
        en = np.array(Image.open(out)).astype(np.uint8)
        for r in ops:
            if name in INPAINT and r["op"] == "text" and r["clear"] == str(SENT):
                inpaint(jp, en, r["rect"], *INPAINT[name])
            if name == DITHER and r["op"] == "tight":
                gradient_dither(en, r["rect"])
        gfxtext.save(en, pal, out)
        subprocess.run([sys.executable, "-X", "utf8", os.path.join(SKILL, "scripts", "sheet.py"), out, "--compare",
                        os.path.join(wk, name + ".jp.png"), "--zoom", "2", "--out", os.path.join(wk, name + ".cmp.png")],
                       capture_output=True)
        rects = [r["rect"] for r in ops]
        p = subprocess.run([sys.executable, "-X", "utf8", os.path.join(SKILL, "scripts", "rectcover.py"),
                            os.path.join(wk, name + ".jp.png"), *rects, "--new", out], capture_output=True, text=True)
        print(f"{name}: finished, rectcover exit {p.returncode}")
        rc |= p.returncode != 0 and 1
    return rc


if __name__ == "__main__":
    sys.exit(main())

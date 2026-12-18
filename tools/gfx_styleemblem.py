"""gfx_styleemblem.py: the 力 / 技 style emblems (Power / Speed style) redrawn as the letters P / S (D15, per D5).

Three places draw them (docs/re/graphics.md "Style emblems"):
1. player select, big emblem above the POWER / SPEED caption: grid records 67C99 / 67CA3 of the PSEL tile set
   0x67E48 (gfx/gtiles.tsv TS_019_g00_13_67E48_epower / _espeed), 48x48. Now the arcade's own Power / Speed
   badges (D34, tools/gfx_neogeo.py); `--psel` still draws the old P / S letters (gold diamond, diagonal gradient).
2. player select, small emblem left of the style description: gfx/g8style.tsv rows (gfxtext.py), not here.
3. battle HUD, beside each power gauge: a 32x32 badge drawn as 8x8 sprites from the INIT sheet GKK_096 0x4C
   (VRAM page 960,256, CLUT 0,452 for P1 / 0,454 for P2). Cell (u, v) lists below come from primsat.py on battle
   RAM dumps; the badge's top row (cells 8,104 and 16,104) is shared by both emblems and holds only the badge rim,
   so it is left alone. Rows 8-31 are rebuilt: the octagonal rim, the badge fill and the letter. Now the arcade's
   fix-layer Power / Speed badges, Max-gauge forms included (D34, tools/gfx_neogeo.py); `--hud` still draws P / S.

    python -X utf8 tools/gfx_styleemblem.py      # -> gfx/out/g8emblem/*.png (+ work/gfx/g8emblem/*.cmp.png)

gtile.apply (TS_ images) and gfx.apply (the TIM) take the PNGs into the build like any other group.
"""
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageFont, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(os.path.join(ROOT, "tools"))
import gfxtext  # noqa: E402
from skill import SKILL  # noqa: E402

GROUP = "g8emblem"
FONT = os.path.join(ROOT, "fonts", "Anton-Regular.ttf")
OUT = os.path.join(ROOT, "gfx", "out", GROUP)
WORK = os.path.join(ROOT, "work", "gfx", GROUP)

# battle HUD badge: 4x4 cells of 8x8, row-major; None = a cell this tool does not touch
HUD_TIM = "GKK_096_g00_7F_00004C"
HUD = {
    "P": [None, None, None, None] + [(24 + 8 * i, 104) for i in range(12)],
    "S": [None, None, None, None] + [(168 + 8 * i, 112) for i in range(11)] + [(0, 120)],
}
# right end of the badge rim per row (rows 8-31); the badge is symmetric about x = 15.5 and y = 19.5
HUD_RIGHT = {8: 23, 9: 24, 10: 25, 11: 26, 12: 27, 13: 28, 14: 29, 15: 30, 16: 31, 17: 30, 18: 29, 19: 29}
RIM, FILL, OUTLINE, GRAD = 10, 9, 8, (4, 5, 6)


def letter_mask(ch, w, h):
    """Boolean h x w mask of one capital, scaled to fill the box."""
    f = ImageFont.truetype(FONT, 200)
    im = Image.new("L", (400, 400), 0)
    ImageDraw.Draw(im).text((100, 50), ch, font=f, fill=255)
    im = im.crop(im.getbbox()).resize((w, h), Image.LANCZOS)
    return np.array(im) >= 128


def dilate(m, r):
    out = m.copy()
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            if dx * dx + dy * dy <= r * r + r:
                out |= np.roll(np.roll(m, dy, 0), dx, 1)
    return out


def place(canvas_shape, mask, x, y):
    big = np.zeros(canvas_shape, bool)
    big[y:y + mask.shape[0], x:x + mask.shape[1]] = mask
    return big


def psel(name, ch, caption_x, reverse):
    """Big player-select emblem: gold diamond, letter with a dark outline and the diagonal gradient (1 bottom-left
    .. 6 top-right for Power; reversed for Speed); the caption (rows 35+, x >= caption_x) stays as drawn."""
    jp, pal, _ = gfxtext.load(name)
    h, w = jp.shape
    yy, xx = np.mgrid[0:h, 0:w]
    keep = (yy >= 35) & (xx >= caption_x)
    en = np.zeros_like(jp)
    diamond = np.abs(xx - 23.5) + np.abs(yy - 23.5) <= 23
    en[diamond] = 9
    rim = diamond & ~(np.abs(xx - 23.5) + np.abs(yy - 23.5) <= 21.5)
    en[rim] = 10  # 'a': the darker gold edge
    core = place(jp.shape, letter_mask(ch, 22, 29), 13, 4)
    outline = dilate(core, 2) & ~core
    en[outline] = 11
    t = ((xx - 13) - (yy - 4) + 29) / (22 + 29)  # 0 bottom-left .. 1 top-right
    if reverse:
        t = 1 - t
    g = 1 + np.clip((t * 6).astype(int), 0, 5)
    en[core] = g[core]
    en[keep] = jp[keep]
    return jp, en, pal


def hud_badge(ch):
    """32x32 badge rows 8-31 (rows 0-7 are left to the shared cells)."""
    b = np.zeros((32, 32), np.uint8)
    for y in range(8, 32):
        r = HUD_RIGHT[y] if y in HUD_RIGHT else HUD_RIGHT[39 - y]
        lft = 31 - r
        b[y, lft:r + 1] = FILL
        b[y, lft:lft + 3] = RIM
        b[y, r - 2:r + 1] = RIM
    # row 8 (as drawn) and its mirror row 31 carry the rim's two inner notches
    b[8, 8:24] = b[31, 8:24] = [RIM] * 3 + [FILL] * 3 + [RIM] * 4 + [FILL] * 3 + [RIM] * 3
    core = place((32, 32), letter_mask(ch, 14, 18), 9, 11)
    outline = dilate(core, 1) & ~core
    b[outline] = OUTLINE
    yy = np.mgrid[0:32, 0:32][0]
    g = np.choose(np.clip((yy - 11) * 3 // 18, 0, 2), GRAD)
    b[core] = g[core]
    return b


def hud():
    jp, pal, _ = gfxtext.load(HUD_TIM)
    en = jp.copy()
    rects = []
    for ch, cells in HUD.items():
        b = hud_badge(ch)
        for n, c in enumerate(cells):
            if c is None:
                continue
            u, v = c
            cy, cx = 8 * (n // 4), 8 * (n % 4)
            en[v:v + 8, u:u + 8] = b[cy:cy + 8, cx:cx + 8]
            rects.append(f"{u},{v},8,8")
    return jp, en, pal, rects


def finish(name, jp, en, pal, rects):
    out = os.path.join(OUT, name + ".png")
    gfxtext.save(en, pal, out)
    gfxtext.save(jp, pal, os.path.join(WORK, name + ".jp.png"))
    subprocess.run([sys.executable, "-X", "utf8", os.path.join(SKILL, "scripts", "sheet.py"), out, "--compare",
                    os.path.join(WORK, name + ".jp.png"), "--zoom", "3", "--out", os.path.join(WORK, name + ".cmp.png")],
                   capture_output=True)
    rc = subprocess.run([sys.executable, "-X", "utf8", os.path.join(SKILL, "scripts", "rectcover.py"),
                         os.path.join(WORK, name + ".jp.png"), *rects, "--new", out], capture_output=True, text=True)
    ok = rc.returncode == 0
    print(f"{name}: -> {os.path.relpath(out, ROOT)}  {'ok' if ok else 'RECTCOVER FAILED ' + rc.stdout[-300:]}")
    return ok


def main():
    good = True
    if "--psel" in sys.argv:  # superseded by the arcade's Power / Speed badges (D34, tools/gfx_neogeo.py)
        for name, ch, cx, rev in (("TS_019_g00_13_67E48_epower", "P", 16, False),
                                  ("TS_019_g00_13_67E48_espeed", "S", 21, True)):
            jp, en, pal = psel(name, ch, cx, rev)
            good &= finish(name, jp, en, pal, ["0,0,48,48"])
    if "--hud" in sys.argv:  # superseded by the arcade's fix-layer Power / Speed badges (D34, tools/gfx_neogeo.py)
        good &= finish(HUD_TIM, *hud())
    if not {"--psel", "--hud"} & set(sys.argv):
        print("gfx_styleemblem: superseded by tools/gfx_neogeo.py (D34); --psel / --hud draw the old P / S letters")
    return 0 if good else 1


if __name__ == "__main__":
    sys.exit(main())

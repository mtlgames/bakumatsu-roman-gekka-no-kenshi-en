"""G10 loading screen: the 幕末浪漫 seal behind the "Bakumatsu Roman" script becomes a THE LAST BLADE stamp (D5, D19).

    python -X utf8 tools/gfx_loadseal.py     # -> gfx/out/g10seal/<the 3 copies>.png (+ work/qa/p8/loadseal_cmp.png)

The "Now Loading" page TIM (272x128) is in three overlays (GKK 067 g00, 165 g01, 195 g02; identical pixels).
The script lettering uses colours the seal's kanji never use (SCRIPT below), so inside the seal frame every pixel
that isn't script is wiped to the paper colour and the English is drawn in the kanji's own brown ramp, under the
script. Only colours of the TIM's CLUT are used, as gfx.py apply requires.
"""
import os
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NAMES = ["GKK_067_g00_43_00100C", "GKK_165_g01_43_00100C", "GKK_195_g02_E4_00100C"]
SRC = os.path.join(ROOT, "work", "tims", NAMES[0] + ".png")
OUT = os.path.join(ROOT, "gfx", "out", "g10seal")
FONT = os.path.join(ROOT, "fonts", "LiberationSerif-Bold.ttf")
PAPER = (224, 216, 176)
SCRIPT = {(80, 40, 0), (168, 144, 96), (136, 104, 56), (192, 176, 136)}
INNER = (91, 13, 181, 114)  # x0, y0, x1, y1 inside the seal frame (exclusive end)
# the kanji's brown ramp, darkest first, by ink coverage
RAMP = [(0.85, (80, 48, 16)), (0.68, (96, 56, 16)), (0.52, (120, 80, 40)), (0.38, (136, 96, 48)),
        (0.25, (152, 120, 72)), (0.14, (176, 144, 96)), (0.06, (216, 200, 152))]
LINES = [("THE LAST", 15, 40), ("BLADE", 76, 111)]  # text, top, bottom (script runs over rows 43-72)
SS = 4


def ink(text, w, h):
    """Coverage (0..1) of `text` fitted into w x h, centred."""
    size = 8
    while True:
        f = ImageFont.truetype(FONT, size * SS)
        x0, y0, x1, y1 = f.getbbox(text)
        if (x1 - x0) > w * SS or (y1 - y0) > h * SS:
            size -= 1
            break
        size += 1
    f = ImageFont.truetype(FONT, size * SS)
    x0, y0, x1, y1 = f.getbbox(text)
    im = Image.new("L", (w * SS, h * SS), 0)
    ImageDraw.Draw(im).text(((w * SS - (x1 - x0)) // 2 - x0, (h * SS - (y1 - y0)) // 2 - y0), text, 255, font=f)
    return np.asarray(im.resize((w, h), Image.BOX), dtype=float) / 255


def draw():
    a = np.array(Image.open(SRC).convert("RGB"))
    x0, y0, x1, y1 = INNER
    script = np.zeros(a.shape[:2], bool)
    for c in SCRIPT:
        script |= (a == c).all(2)
    for y in range(y0, y1):
        for x in range(x0, x1):
            if not script[y, x]:
                a[y, x] = PAPER
    rnd = random.Random(19)
    w = x1 - x0 - 4
    for text, top, bot in LINES:
        cov = ink(text, w, bot - top)
        for dy in range(cov.shape[0]):
            for dx in range(cov.shape[1]):
                y, x = top + dy, x0 + 2 + dx
                c = cov[dy, dx] * rnd.uniform(0.82, 1.0)  # a little stamp texture
                if script[y, x]:
                    continue
                for t, col in RAMP:
                    if c >= t:
                        a[y, x] = col
                        break
    os.makedirs(OUT, exist_ok=True)
    out = Image.fromarray(a)
    for n in NAMES:
        out.save(os.path.join(OUT, n + ".png"))
    cmp_dir = os.path.join(ROOT, "work", "qa", "p8")
    os.makedirs(cmp_dir, exist_ok=True)
    orig = Image.open(SRC).convert("RGB")
    both = Image.new("RGB", (orig.width * 2 + 8, orig.height), (0, 0, 0))
    both.paste(orig, (0, 0))
    both.paste(out, (orig.width + 8, 0))
    both.resize((both.width * 2, both.height * 2), Image.NEAREST).save(os.path.join(cmp_dir, "loadseal_cmp.png"))
    print("wrote", len(NAMES), "PNGs to", OUT)


if __name__ == "__main__":
    draw()

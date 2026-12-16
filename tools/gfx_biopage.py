"""Character Biographies page (おまけ > キャラクター列伝, GAL_248): the logo panel and the 再停戻語終 buttons (D20).

    python -X utf8 tools/gfx_biopage.py    # -> gfx/out/biopage/GAL_248_g01_F7_{013480,007C60}.png
                                           #    + work/qa/p8/biopage_cmp.png (before | after)

Logo (GAL_248 0x13480, 8 bpp, 160x240): the panel's left half is rows 0-119, its right half rows 120-239 (cols 0-79
each). The 幕末浪漫 plate and the 月華の剣士 brush lettering are masked by colour (red / white / near-black) inside
the lettering box, inpainted from the gold panel around them, then THE LAST BLADE is lettered in the title logo's
style (tools/titlelogo.py lettering(), D16) with a small BAKUMATSU ROMAN plate, and every pixel is mapped to the
nearest colour of the TIM's own CLUT.
Buttons (GAL_248 0x7C60, 4 bpp): five brush kanji, twice (row 1 the highlight sprites on black, row 2 baked into the
page background). Indices 4-7 are the kanji, 2-3 the glow cross behind them: the kanji pixels are cleared (to 0 on
row 1, to the background's dark teal on row 2) and media symbols drawn in the kanji's colours: 再 play, 停 stop,
戻 back, 語 text (narration), 終 exit.
"""
import os
import subprocess
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(os.path.join(ROOT, "tools"))
from titlelogo import FONT, lettering  # noqa: E402

OUT = os.path.join(ROOT, "gfx", "out", "biopage")
LOGO = "GAL_248_g01_F7_013480"
BTN = "GAL_248_g01_F7_007C60"
TMP = os.path.join(ROOT, "work", "qa", "p8")


def export(name):
    p = os.path.join(TMP, name + "_idx.png")
    subprocess.check_call([sys.executable, "-X", "utf8", os.path.join(ROOT, "tools", "gfx.py"), "export", name,
                           "--out", p], stdout=subprocess.DEVNULL)
    return Image.open(p)


def logo():
    im = export(LOGO)
    pal = np.array(im.getpalette()[:256 * 3]).reshape(-1, 3)
    a = np.array(im)
    rgb = pal[a]
    panel = np.concatenate([rgb[0:120, 0:80], rgb[120:240, 0:80]], axis=1).astype(np.uint8)  # 160x120
    r, g, b = [panel[:, :, i].astype(int) for i in range(3)]
    red = (r > 140) & (g < 100) & (b < 100)
    white = (r > 215) & (g > 215) & (b > 200)
    dark = (r < 70) & (g < 60) & (b < 50)
    box = np.zeros(r.shape, bool)
    box[8:112, 4:156] = True
    mask = (red | white | dark) & box
    mask = cv2.dilate(mask.astype(np.uint8) * 255, np.ones((3, 3), np.uint8))
    clean = cv2.inpaint(panel[:, :, ::-1].copy(), mask, 4, cv2.INPAINT_TELEA)[:, :, ::-1]
    base = Image.fromarray(clean).convert("RGBA")
    size = base.size
    t1 = lettering(size, "THE LAST", (22, 34, 138, 64), FONT, ((255, 248, 224), (232, 200, 120)), 2, (40, 16, 8),
                   (2, 2, (64, 32, 16)))
    t2 = lettering(size, "BLADE", (18, 66, 142, 104), FONT, ((255, 248, 224), (232, 200, 120)), 2, (40, 16, 8),
                   (2, 2, (64, 32, 16)))
    base.alpha_composite(t1)
    base.alpha_composite(t2)
    # the BAKUMATSU ROMAN plate: dark red bar with cream letters, where 幕末浪漫 was
    d = ImageDraw.Draw(base)
    f = ImageFont.truetype(os.path.join(ROOT, "fonts", "LiberationSans-Bold.ttf"), 10)
    l, t, rr, bb = f.getbbox("BAKUMATSU ROMAN")
    x0 = 80 - (rr - l) // 2
    d.rectangle((x0 - 4, 14, x0 + (rr - l) + 3, 29), fill=(120, 24, 16, 255), outline=(40, 16, 8, 255))
    d.text((x0 - l, 22 - (bb + t) // 2), "BAKUMATSU ROMAN", font=f, fill=(255, 240, 200, 255))
    new = np.array(base.convert("RGB")).astype(int)
    # nearest CLUT colour
    used = pal[:256].astype(int)
    d2 = ((new[:, :, None, :] - used[None, None, :, :]) ** 2).sum(-1)
    idx = d2.argmin(-1).astype(np.uint8)
    out = a.copy()
    out[0:120, 0:80] = idx[:, 0:80]
    out[120:240, 0:80] = idx[:, 80:160]
    o = Image.fromarray(out, "P")
    o.putpalette(im.getpalette())
    return panel, pal[idx].astype(np.uint8), o


def symbol(kind, w, h):
    """Boolean mask of a media symbol in w x h."""
    s = 4
    m = Image.new("L", (w * s, h * s), 0)
    d = ImageDraw.Draw(m)
    W, H = w * s, h * s
    cx, cy = W / 2, H / 2
    if kind == "play":
        d.polygon([(W * 0.28, H * 0.15), (W * 0.28, H * 0.85), (W * 0.82, H * 0.5)], fill=255)
    elif kind == "stop":
        d.rectangle((W * 0.24, H * 0.22, W * 0.76, H * 0.78), fill=255)
    elif kind == "back":  # return arrow: head pointing left, shaft curling up and over to the right
        d.polygon([(W * 0.12, H * 0.62), (W * 0.42, H * 0.36), (W * 0.42, H * 0.88)], fill=255)
        d.rectangle((W * 0.40, H * 0.54, W * 0.70, H * 0.70), fill=255)
        d.rectangle((W * 0.62, H * 0.18, W * 0.80, H * 0.70), fill=255)
        d.rectangle((W * 0.36, H * 0.18, W * 0.80, H * 0.34), fill=255)
    elif kind == "text":
        for k in range(3):
            y = H * (0.2 + 0.24 * k)
            d.rectangle((W * 0.18, y, W * (0.82 if k < 2 else 0.6), y + H * 0.13), fill=255)
    elif kind == "exit":
        t = W * 0.1
        d.line((W * 0.2, H * 0.2, W * 0.8, H * 0.8), fill=255, width=int(2 * t))
        d.line((W * 0.8, H * 0.2, W * 0.2, H * 0.8), fill=255, width=int(2 * t))
    return np.array(m.resize((w, h), Image.BOX)) >= 128


def buttons():
    im = export(BTN)
    a = np.array(im)
    out = a.copy()
    kinds = ["play", "stop", "back", "text", "exit"]
    cells = [(2, 27), (34, 59), (66, 91), (98, 123), (130, 155)]
    for y0, y1, bg in ((140, 190, 0), (190, 235, None)):
        for (x0, x1), kind in zip(cells, kinds):
            sub = out[y0:y1, x0:x1 + 1]
            kan = np.isin(sub, [4, 5, 6, 7])
            ys, xs = np.nonzero(kan)
            if not len(ys):
                continue
            by0, by1, bx0, bx1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
            fill_bg = bg
            if fill_bg is None:  # the page pattern's most common colour round the glyph
                ring = sub[max(0, by0 - 2):by1 + 2, max(0, bx0 - 2):bx1 + 2]
                vals = [v for v in ring.ravel() if v >= 9]
                fill_bg = max(set(vals), key=vals.count) if vals else 13
            sub[kan] = fill_bg
            h, w = by1 - by0, bx1 - bx0
            core = symbol(kind, w - 2, h - 2)
            m = np.zeros((h, w), bool)
            m[1:h - 1, 1:w - 1] = core
            outline = cv2.dilate(m.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool) & ~m
            region = sub[by0:by1, bx0:bx1]
            region[outline] = 4
            body = np.where(m)
            for yy, xx in zip(*body):
                region[yy, xx] = 5 if yy < h * 0.4 else 6
    o = Image.fromarray(out, "P")
    o.putpalette(im.getpalette())
    return a, out, o


def main():
    os.makedirs(OUT, exist_ok=True)
    before, after, lo = logo()
    lo.save(os.path.join(OUT, LOGO + ".png"))
    _, _, bo = buttons()
    bo.save(os.path.join(OUT, BTN + ".png"))
    bi = Image.open(os.path.join(TMP, BTN + "_idx.png")).convert("RGB").crop((0, 140, 160, 235))
    ba = bo.convert("RGB").crop((0, 140, 160, 235))
    sheet = Image.new("RGB", (330, 220), (0, 0, 0))
    sheet.paste(Image.fromarray(before), (0, 0))
    sheet.paste(Image.fromarray(after), (170, 0))
    sheet.paste(bi.resize((160, 95)), (0, 122))
    sheet.paste(ba.resize((160, 95)), (170, 122))
    sheet.resize((660, 440), Image.NEAREST).save(os.path.join(TMP, "biopage_cmp.png"))
    print("wrote", OUT)


if __name__ == "__main__":
    main()

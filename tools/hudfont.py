"""hudfont.py: the arcade's character-name lettering (fonts/hudname.txt) as a pixel font (D38).

    python -X utf8 tools/hudfont.py check              # re-render the HUD sheet's name words, compare pixel for pixel
    python -X utf8 tools/hudfont.py show TEXT OUT.png  # a preview at 1x and 2x

gfxtext.py uses it as font `hud` (ops `text` / `textv`, size = pixel scale 1 or 2): the player-select names
(gfx/g14names.tsv) and the VS name plates (gfx/g12vs.tsv).
"""
import os
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONT = os.path.join(ROOT, "fonts", "hudname.txt")
ROWS = 7
SPACE = 4  # the gap between a given name and a family name
SHEET = "GKK_096_g00_7F_00004C"  # the PS1 HUD sheet (= arcade fix ROM from row 7 on)


def load(path=FONT):
    """({char: (stroke mask (7, w) bool, advance)}, {pair: kern})."""
    glyphs, kern, cur = {}, {}, None
    with open(path, encoding="utf-8") as f:
        for n, line in enumerate(f, 1):
            line = line.rstrip("\n")
            if line.startswith("# ") or line == "#" or not line:  # comments; glyph rows have no spaces
                continue
            if line.startswith("== "):
                _, ch, adv = line.split(" ")
                if len(ch) != 1 or ch in glyphs:
                    raise ValueError(f"{path}:{n}: bad or repeated glyph {ch!r}")
                cur = glyphs[ch] = ([], int(adv))
            elif line.startswith("kern "):
                _, pair, d = line.split(" ")
                kern[pair] = int(d)
            elif cur is not None:
                if set(line) - set("#."):
                    raise ValueError(f"{path}:{n}: glyph rows are '#' and '.' only")
                cur[0].append(line)
    out = {}
    for ch, (rows, adv) in glyphs.items():
        if len(rows) != ROWS or len({len(r) for r in rows}) != 1:
            raise ValueError(f"{path}: glyph {ch!r} needs {ROWS} rows of one width")
        out[ch] = (np.array([[c == "#" for c in r] for r in rows]), adv)
    return out, kern


def strokes(text, font=None):
    """The stroke mask (7, w) of one line of text, letters placed by their advances and kern pairs."""
    glyphs, kern = font or load()
    pos, x, prev = [], 0, None
    for ch in text:
        if ch == " ":
            x += SPACE
            prev = None
            continue
        if ch not in glyphs:
            raise SystemExit(f"hudfont: no {ch!r} in fonts/hudname.txt")
        if prev:
            x += kern.get(prev + ch, 0)
        pos.append((x, glyphs[ch][0]))
        x += glyphs[ch][1]
        prev = ch
    w = max(px + m.shape[1] for px, m in pos) if pos else 0
    out = np.zeros((ROWS, w), bool)
    for px, m in pos:
        out[:, px:px + m.shape[1]] |= m
    return out


def shade(s):
    """Strokes -> 3 (stroke) / 1 (shadow right, below and below-right) / 0, one pixel larger each way."""
    h, w = s.shape
    out = np.zeros((h + 1, w + 1), np.uint8)
    for dy, dx in ((0, 1), (1, 0), (1, 1)):
        out[dy:dy + h, dx:dx + w][s] = 1
    out[:h, :w][s] = 3
    return out


def render(text, scale=1, vertical=False, font=None):
    """Index image (3 stroke, 1 shadow) of text at an integer scale; vertical = turned to read top to bottom, its
    shadow still falling right and below on screen."""
    s = strokes(text, font)
    if vertical:
        s = np.rot90(s, k=-1)
    img = shade(s)
    return np.kron(img, np.ones((scale, scale), np.uint8))


def words():
    """(text, sheet strip) of the names on the HUD sheet the font was cut from."""
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    import gfxtext
    a, _, _ = gfxtext.load(SHEET)
    line = np.concatenate([a[48:56, 8:], a[56:64], a[64:72], a[72:80, :8]], axis=1)
    out = []
    names = "Kaede Moriya Yuki Okina Akari Juzoh Washizuka Shikyoh Amano Lee Zantetsu Shigen Musashi Kagami".split()
    blank = (line == 0).all(0)
    x = 145
    for n in names:
        while blank[x]:
            x += 1
        s = x
        while not blank[x:x + 2].all():
            x += 1
        out.append((n, line[:, s:x]))
    ex = a[176:184]
    out += [("Kojiroh", ex[:, 133:168]), ("Deku", ex[:, 168:191])]
    return out


TOLERANCE = 12  # px per word: SNK placed each name by hand (the i's dot, a letter's lean vary between words)


def check():
    """Every sheet word re-rendered from the font: within a pixel of its width and TOLERANCE pixels of its art."""
    font = load()
    bad = 0
    ws = words()
    for text, want in ws:
        got = render(text, font=font)
        nz = (want != 0).any(0).nonzero()[0]
        w = want[:, nz.min():nz.max() + 1]
        n = min(got.shape[1], w.shape[1])
        diff = int((got[:, :n] != w[:, :n]).sum()) + 8 * abs(got.shape[1] - w.shape[1])
        if abs(got.shape[1] - w.shape[1]) > 1 or diff > TOLERANCE:
            print(f"hudfont: {text}: {diff} px off the sheet's (width {got.shape[1]} vs {w.shape[1]})")
            bad += 1
    print(f"hudfont: {len(font[0])} glyphs, {len(ws)} sheet words, {bad} past {TOLERANCE} px")
    return bad


def main():
    if len(sys.argv) < 2 or sys.argv[1] not in ("check", "show"):
        raise SystemExit(__doc__)
    if sys.argv[1] == "check":
        sys.exit(1 if check() else 0)
    from PIL import Image
    text, out = sys.argv[2], sys.argv[3]
    pal = np.array([[60, 30, 20], [16, 16, 24], [0, 0, 0], [255, 255, 255]], np.uint8)
    a, b = render(text), render(text, 2)
    img = np.zeros((a.shape[0] + b.shape[0] + 4, max(a.shape[1], b.shape[1])), np.uint8)
    img[:a.shape[0], :a.shape[1]] = a
    img[a.shape[0] + 4:, :b.shape[1]] = b
    Image.fromarray(pal[img]).resize((img.shape[1] * 3, img.shape[0] * 3), Image.NEAREST).save(out)


if __name__ == "__main__":
    main()

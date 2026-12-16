"""English 8x16 font for the half-width cells of the glyph-cell engine (docs/re/text.md "Half-width cells").

fonts/en8x16.txt holds the strokes; this adds the outline the game's glyphs have (pixel value 3 = stroke,
1 = outline, 0 = clear) and returns 8x16 tiles of 2-bit values.

  python -X utf8 tools/enfont.py preview out.png [text]   # the font (or a text) drawn like the game: zoomed
"""
import os
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONT = os.path.join(ROOT, "fonts", "en8x16.txt")
ROW0, COL0 = 2, 1          # font row 0 = cell row 2, font column 0 = cell column 1


def load(path=FONT):
    """{char: (16, 8) uint8 tile} with strokes 3 and the outline 1."""
    glyphs = {}
    cur = None
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.rstrip("\n")
            if line.startswith("#") and cur is None:
                continue
            if line.startswith("@ "):
                cur = line[2:]
                if len(cur) != 1 or cur in glyphs:
                    raise ValueError("font: bad or repeated glyph line %r" % line)
                glyphs[cur] = []
                continue
            if cur is not None:
                glyphs[cur].append(line)
    out = {" ": np.zeros((16, 8), np.uint8)}
    for ch, rows in glyphs.items():
        if len(rows) > 13 or any(len(r) > 6 for r in rows):
            raise ValueError("font: glyph %r larger than 13 rows x 6 columns" % ch)
        s = np.zeros((16, 8), bool)
        for y, r in enumerate(rows):
            for x, c in enumerate(r):
                if c == "#":
                    s[ROW0 + y, COL0 + x] = True
        out[ch] = outline(s)
    return out


def outline(stroke):
    """bool stroke (16, 8) -> 2-bit tile: 3 on the stroke, 1 on its 8 neighbours."""
    pad = np.pad(stroke, 1)
    near = np.zeros_like(stroke)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            near |= pad[1 + dy:17 + dy, 1 + dx:9 + dx]
    t = np.where(near, 1, 0).astype(np.uint8)
    t[stroke] = 3
    return t


PALETTE = np.array([[40, 40, 60], [16, 16, 16], [150, 150, 150], [240, 240, 240]], np.uint8)


def render(text, font=None, zoom=3):
    """RGB image of text (\\n for new lines) in 8x16 cells."""
    font = font or load()
    lines = text.split("\n")
    w = max(len(s) for s in lines)
    img = np.zeros((16 * len(lines), 8 * w), np.uint8)
    for y, s in enumerate(lines):
        for x, ch in enumerate(s):
            img[16 * y:16 * y + 16, 8 * x:8 * x + 8] = font[ch]
    rgb = PALETTE[img]
    return rgb.repeat(zoom, 0).repeat(zoom, 1)


def main(argv):
    if len(argv) >= 3 and argv[1] == "preview":
        from PIL import Image
        font = load()
        if len(argv) > 3:
            text = argv[3].replace("\\n", "\n")
        else:
            chars = sorted(font)
            text = "\n".join("".join(chars[i:i + 32]) for i in range(0, len(chars), 32))
            text += "\nThe quick brown fox jumps over the lazy dog.\nKaede, Moriya, Yuki: \"Who goes there?!\""
        Image.fromarray(render(text, font)).save(argv[2])
        print(argv[2])
    else:
        print(__doc__)


if __name__ == "__main__":
    main(sys.argv)

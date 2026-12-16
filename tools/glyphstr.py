"""Render one table's strings as images with the game's own glyphs (check a reading against the pixels).
usage: python -X utf8 tools/glyphstr.py TABLE_ID OUT.png [FIRST [COUNT]]     e.g. glyphstr.py E00 work/e00.png
Glyph lookup is tools/gcell.py's (verified: E00, TEMP); one row per text line, a blank row between strings.
"""
import os
import sys

import numpy as np
from PIL import Image

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import gcell  # noqa: E402

tid, out = sys.argv[1], sys.argv[2]
first = int(sys.argv[3]) if len(sys.argv) > 3 else 0
count = int(sys.argv[4]) if len(sys.argv) > 4 else 64
t = next(t for t in gcell.tables() if t["id"] == tid)
with open(os.path.join(gcell.OVL, t["file"]), "rb") as f:
    d = f.read()
gl = gcell.glyph_list(t)
lines = []
for _ptr, codes in gcell.table_strings(d, t)[first:first + count]:
    cur = []
    for c in codes:
        if c == 0xFF00:
            lines.append(cur)
            cur = []
        elif gcell.is_glyph(c):
            cur.append(gl[gcell.glyph_index(c)])
        elif c >> 8 == 0x84:
            cur.append(None)
    lines.append(cur)
    lines.append([])
W = 40
canvas = np.zeros((16 * len(lines), 16 * W), np.uint8)
for y, row in enumerate(lines):
    for x, g in enumerate(row[:W]):
        if g is not None:
            canvas[y * 16:y * 16 + 16, x * 16:x * 16 + 16] = g * 80
Image.fromarray(canvas).save(out)
print(out, len(lines), "rows")

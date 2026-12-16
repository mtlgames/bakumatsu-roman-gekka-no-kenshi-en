"""Render cell-code strings with a 2-layer 4bpp glyph sheet (recon helper).
usage: python tools/glyphstr.py FILE TIMOFF STROFF NWORDS OUT.png MODE   (offsets hex)
MODE 'd' is the verified one (docs/re/text.md): g = code/2 - 1, cell = g % C, layer = g // C (single bank).
Other modes are the rejected hypotheses, kept for comparison: 'a' idx=code/2, cell=idx>>1, layer=idx&1;
'b' cell=idx%C, layer=idx//C; 'c' like 'a' with idx-1.
"""
import os, sys, struct
import numpy as np
from PIL import Image
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import tim
fn, toff, soff, n, out, mode = sys.argv[1], int(sys.argv[2], 16), int(sys.argv[3], 16), int(sys.argv[4]), sys.argv[5], sys.argv[6]
d = open(fn, 'rb').read()
t = tim.parse(d, toff)
raw = np.frombuffer(t['pix'], dtype='<u2').reshape(t['h'], t['w'])
idx = np.stack([(raw >> s) & 15 for s in (0, 4, 8, 12)], -1).reshape(t['h'], t['w'] * 4)
cols = idx.shape[1] // 16
ncell = cols * (idx.shape[0] // 16)
canvas = np.zeros((16 * 32, 16 * 40), np.uint8)
x = y = 0
for i in range(n):
    c = struct.unpack_from('<H', d, soff + 2 * i)[0]
    hi = c >> 8
    if hi == 0xff:
        if (c & 0xff) in (0x00, 0xff):
            x, y = 0, y + 1 + ((c & 0xff) == 0xff)
        continue
    if hi & 0x80:
        x += 1
        continue
    k = (c & 0xff) // 2
    if mode == 'c':
        cell, layer = (k - 1) >> 1, (k - 1) & 1
    elif mode == 'd':
        cell, layer = (k - 1) % ncell, (k - 1) // ncell
    elif mode == 'a':
        cell, layer = k >> 1, k & 1
    else:
        cell, layer = k % ncell, k // ncell
    sx, sy = (cell % cols) * 16, (cell // cols) * 16
    g = idx[sy:sy + 16, sx:sx + 16]
    g = (g >> (2 * layer)) & 3
    if y < 32:
        canvas[y * 16:y * 16 + 16, x * 16:x * 16 + 16] = g * 80
    x += 1
    if x >= 40:
        x, y = 0, y + 1
Image.fromarray(canvas).resize((canvas.shape[1] * 2, canvas.shape[0] * 2)).save(out)

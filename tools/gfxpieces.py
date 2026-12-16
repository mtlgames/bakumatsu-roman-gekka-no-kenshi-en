"""gfxpieces.py: English menu word pieces in the game's own pixel style (proportional, outlined), drawn into a TIM.

    python -X utf8 tools/gfxpieces.py build GROUP        # gfx/GROUP.tsv -> gfx/out/GROUP/<TIM>.png + widths

Strokes come from fonts/en8x16.txt (tools/enfont.py), packed proportionally: each glyph trimmed to its inked
columns, 1 empty column between glyphs (3 for a space), then the outline drawn round the whole word (8-neighbour),
so a word is about 5-6 px per letter instead of 8. Used for the white word-piece sheet GKK_096 0xA0D4 (G3) and any
sheet with the same fill + outline style.

gfx/GROUP.tsv (tab-separated, header line; rows applied in order):

    png  op  rect  clear  text  fill  outline  align  note
    GKK_096_g00_7F_00A0D4  text  0,0,66,16  0  Story  2  3  l  ストーリー

- op `text` clears the rect (index `clear`, `-` = no clear) and draws text; `clear` only clears; `copy` copies the
  rect from `sx,sy` given in text (from the original image), to move a JP piece that stays as it is (ON, OFF).
- align l/c/r. The word is vertically placed like the en8x16 cell (caps on rows 3-12 of a 16-px row).
- A word wider than its rect fails. The build prints each text row's ink span `x0-x1 (w)` for record widths
  (gfx/menurec.tsv) and checks rectcover.py like tools/gfxtext.py.
"""
import argparse
import os
import subprocess
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(os.path.join(ROOT, "tools"))
import enfont  # noqa: E402
import gfxtext  # noqa: E402
from skill import SKILL  # noqa: E402

COLS = ["png", "op", "rect", "clear", "text", "fill", "outline", "align", "note"]


def strokes():
    out = {}
    for ch, g in enfont.load().items():
        m = g == 3
        cols = np.flatnonzero(m.any(axis=0))
        out[ch] = m[:, cols[0]:cols[-1] + 1] if len(cols) else np.zeros((16, 2), bool)
    out[" "] = np.zeros((16, 2), bool)
    return out


def word(text, font):
    parts = []
    for i, ch in enumerate(text):
        if ch not in font:
            raise SystemExit(f"no {ch!r} in fonts/en8x16.txt")
        if i:
            parts.append(np.zeros((16, 1), bool))
        parts.append(font[ch])
    m = np.concatenate(parts, axis=1)
    m = np.pad(m, ((0, 0), (1, 1)))  # room for the outline
    o = np.zeros_like(m)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            o |= np.roll(np.roll(m, dy, 0), dx, 1)
    return m, o & ~m


def build(group):
    font = strokes()
    rows = []
    with open(os.path.join(ROOT, "gfx", group + ".tsv"), encoding="utf-8") as f:
        for n, line in enumerate(f, 1):
            line = line.rstrip("\r\n")
            if n == 1 or not line.strip() or line.startswith("#"):
                continue
            c = line.split("\t")
            c += [""] * (len(COLS) - len(c))
            r = dict(zip(COLS, c))
            r["line"] = n
            rows.append(r)
    bad = 0
    for name in dict.fromkeys(r["png"] for r in rows):
        idx, pal, _ = gfxtext.load(name)
        jp = idx.copy()
        rects = []
        for r in (r for r in rows if r["png"] == name):
            x, y, w, h = (int(v) for v in r["rect"].split(","))
            if r["clear"] not in ("", "-") or r["op"] == "copy":
                # a text row with clear `-` draws over an area an earlier `clear` row emptied: checking its own
                # rect would flag the old glyphs it cuts through; --new still fails if it inks outside them
                rects.append(f"{x},{y},{w},{h}")
            if r["clear"] not in ("", "-"):
                idx[y:y + h, x:x + w] = int(r["clear"])
            if r["op"] == "copy":
                sx, sy = (int(v) for v in r["text"].split(","))
                idx[y:y + h, x:x + w] = jp[sy:sy + h, sx:sx + w]
                continue
            if r["op"] != "text":
                continue
            m, o = word(r["text"], font)
            ww = m.shape[1]
            if ww > w or h < 16:
                raise SystemExit(f"line {r['line']}: {r['text']!r} is {ww} px, rect {w}x{h}")
            x0 = x + {"l": 0, "c": (w - ww) // 2, "r": w - ww}[(r["align"] or "l")[0]]
            y0 = y + (h - 16) // 2
            sub = idx[y0:y0 + 16, x0:x0 + ww]
            sub[o] = int(r["outline"])
            sub[m] = int(r["fill"])
            print(f"  line {r['line']}: {r['text']!r}: {x0}-{x0 + ww - 1} ({ww}) at v {y}")
        out = os.path.join(ROOT, "gfx", "out", group, name + ".png")
        gfxtext.save(idx, pal, out)
        wk = os.path.join(ROOT, "work", "gfx", group)
        gfxtext.save(jp, pal, os.path.join(wk, name + ".jp.png"))
        subprocess.run([sys.executable, "-X", "utf8", os.path.join(SKILL, "scripts", "sheet.py"), out, "--compare",
                        os.path.join(wk, name + ".jp.png"), "--zoom", "2", "--out",
                        os.path.join(wk, name + ".cmp.png")], capture_output=True)
        rc = subprocess.run([sys.executable, "-X", "utf8", os.path.join(SKILL, "scripts", "rectcover.py"),
                             os.path.join(wk, name + ".jp.png"), *rects, "--new", out], capture_output=True, text=True)
        tail = (rc.stdout + rc.stderr).strip().splitlines()[-1:] or [""]
        print(f"{name}: -> {os.path.relpath(out, ROOT)}  rectcover rc={rc.returncode} {tail[0]}")
        bad += rc.returncode != 0
    return 1 if bad else 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    sp.add_parser("build").add_argument("group")
    a = ap.parse_args()
    return build(a.group)


if __name__ == "__main__":
    sys.exit(main())

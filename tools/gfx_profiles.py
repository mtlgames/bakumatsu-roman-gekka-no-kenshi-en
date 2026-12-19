"""gfx_profiles.py: build the profiles group (gfx/profiles.tsv) and rebuild the name banners' plate under the letters.

    python -X utf8 tools/gfx_profiles.py [--plain DIR]   # --plain: also write each banner's rebuilt plate, no letters

1. runs gfxtext.build("profiles"); the banner wipes (GAL_230-243 0x000000, the 名前 plate above each profile) clear
   to index 15 (SENT) instead of a black box, the English is drawn over that;
2. every SENT pixel left gets the plate back: the original pixel where the Japanese was not lettering, else a pixel
   rebuilt from the plate's own pattern (exemplar fill: the plate pixel whose known 5x5 neighbourhood matches best,
   nearest columns first so the colour bands stay put). The lettering of the original is white 1, grey 2 and its
   black outline 3 on plate rows 3-19 (row 20 is the black rule, 0-2 and 21-22 the gold frame);
3. rewrites the compare sheets and re-runs rectcover.
"""
import argparse
import os
import subprocess
import sys

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(os.path.join(ROOT, "tools"))
import gfxtext  # noqa: E402
from skill import SKILL  # noqa: E402

GROUP = "profiles"
SENT = 15
LETTERING = [1, 2, 3]
TOP, BOT = 3, 19  # plate rows (inclusive)
R = 2  # neighbourhood radius


def banners(rs):
    return sorted({r["png"] for r in rs if r["op"] == "clear" and r["clear"] == str(SENT)})


def rebuild(jp, en):
    """Fill every SENT pixel of en: the original where it was plate, else from the plate's pattern."""
    hole = en == SENT
    lett = np.zeros(jp.shape, bool)
    lett[TOP:BOT + 1] = np.isin(jp[TOP:BOT + 1], LETTERING)
    keep = hole & ~lett
    en[keep] = jp[keep]
    # off the plate rows (black rule, gold frame) a white or grey stroke pixel takes its row's nearest other pixel
    for y, x in zip(*np.where(keep & np.isin(jp, [1, 2]))):
        row = jp[y]
        for d in range(1, jp.shape[1]):
            got = [row[x2] for x2 in (x - d, x + d) if 0 <= x2 < jp.shape[1] and row[x2] not in (1, 2)]
            if got:
                en[y, x] = got[0]
                break
    todo = hole & lett
    # the plate as known so far: original pixels that are not lettering, on plate rows
    plate = np.full(jp.shape, -1, int)
    plate[TOP:BOT + 1] = np.where(lett[TOP:BOT + 1], -1, jp[TOP:BOT + 1].astype(int))
    H, W = jp.shape
    # exemplar sources: plate pixels whose whole window lies on known plate
    srcs = [(y, x) for y in range(TOP + R, BOT - R + 1) for x in range(R, W - R)
            if (plate[y - R:y + R + 1, x - R:x + R + 1] >= 0).all()]
    if not srcs:
        raise SystemExit("no clean plate to copy from")
    sy = np.array([s[0] for s in srcs])
    sx = np.array([s[1] for s in srcs])
    wins = np.stack([plate[y - R:y + R + 1, x - R:x + R + 1] for y, x in srcs])  # (n, 5, 5)
    pad = np.pad(plate, R, constant_values=-1)
    while todo.any():
        known = np.zeros(jp.shape, int)
        k = np.pad(plate >= 0, R)
        for dy in range(2 * R + 1):
            for dx in range(2 * R + 1):
                known += k[dy:dy + H, dx:dx + W]
        ys, xs = np.where(todo)
        best = known[ys, xs].max()
        for y, x in zip(ys[known[ys, xs] == best], xs[known[ys, xs] == best]):
            win = pad[y:y + 2 * R + 1, x:x + 2 * R + 1]
            m = win >= 0
            miss = ((wins != win) & m).sum(axis=(1, 2))
            # same row band first, then near columns: plates are vertical colour bands with motifs
            cost = miss * 100 + np.abs(sy - y) * 4 + np.abs(sx - x)
            i = int(np.argmin(cost))
            v = wins[i, R, R]
            plate[y, x] = v
            pad[y + R, x + R] = v
            en[y, x] = v
            todo[y, x] = False
    return en


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--plain", help="also write each banner's rebuilt plate without letters here")
    a = ap.parse_args()
    rc = gfxtext.build(GROUP)
    rs = gfxtext.rows(GROUP)
    wk = os.path.join(ROOT, "work", "gfx", GROUP)
    for name in banners(rs):
        out = os.path.join(ROOT, "gfx", "out", GROUP, name + ".png")
        jp, pal, bpp = gfxtext.load(name)
        en = rebuild(jp, np.array(Image.open(out)).astype(np.uint8))
        gfxtext.save(en, pal, out)
        if a.plain:
            bare = jp.copy()
            for r in rs:
                if r["png"] == name and r["op"] == "clear" and r["clear"] == str(SENT):
                    x, y, w, h = gfxtext.rect(r)
                    bare[y:y + h, x:x + w] = SENT
            gfxtext.save(rebuild(jp, bare), pal, os.path.join(a.plain, name + ".png"))
        subprocess.run([sys.executable, "-X", "utf8", os.path.join(SKILL, "scripts", "sheet.py"), out, "--compare",
                        os.path.join(wk, name + ".jp.png"), "--zoom", "2", "--out", os.path.join(wk, name + ".cmp.png")],
                       capture_output=True)
        rects = [r["rect"] for r in rs if r["png"] == name and r["op"] != "smear"]
        p = subprocess.run([sys.executable, "-X", "utf8", os.path.join(SKILL, "scripts", "rectcover.py"),
                            os.path.join(wk, name + ".jp.png"), *rects], capture_output=True, text=True)
        print(f"{name}: plate rebuilt, rectcover exit {p.returncode}")
        rc |= p.returncode != 0 and 1
    return rc


if __name__ == "__main__":
    sys.exit(main())

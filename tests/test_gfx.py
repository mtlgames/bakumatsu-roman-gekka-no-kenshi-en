"""tools/gfx.py: an exported TIM (indexed or RGB PNG) re-imports to the same bytes; a wrong colour fails."""
import os
import sys
import tempfile
import unittest

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(os.path.join(ROOT, "tools"))
import gfx  # noqa: E402

CASES = ["GKK_096_g00_7F_01B1A0", "GAL_193_g01_C0_002860"]  # 4bpp menu sheet, 8bpp illustration


def have(name):
    arc, fn, _, _ = gfx.locate(name)
    return os.path.isfile(os.path.join(gfx.OVL, arc, fn))


@unittest.skipUnless(all(have(n) for n in CASES), "needs work/ovl (run tools/build.py once)")
class GfxTest(unittest.TestCase):
    def roundtrip(self, rgb):
        with tempfile.TemporaryDirectory() as tmp:
            src, edit = os.path.join(tmp, "png"), os.path.join(tmp, "edit")
            os.makedirs(src)
            for n in CASES:
                p = os.path.join(src, n + ".png")
                gfx.export(n, 0, p)
                if rgb:
                    Image.open(p).convert("RGB").save(p)
            gfx.apply(src, edit)
            for n in CASES:
                arc, fn, off, _ = gfx.locate(n)
                new = open(os.path.join(edit, arc, fn), "rb").read()
                old = open(os.path.join(gfx.OVL, arc, fn), "rb").read()
                if rgb:  # duplicate palette colours may swap indices: compare the rendered pixels
                    t_new, t_old = gfx.tim.parse(new, off), gfx.tim.parse(old, off)
                    self.assertTrue((gfx.tim.render(t_new) == gfx.tim.render(t_old)).all(), n)
                else:
                    self.assertEqual(new, old, n)

    def test_indexed(self):
        self.roundtrip(False)

    def test_rgb(self):
        self.roundtrip(True)

    def test_foreign_colour_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = os.path.join(tmp, "png")
            os.makedirs(src)
            p = os.path.join(src, CASES[0] + ".png")
            gfx.export(CASES[0], 0, p)
            img = Image.open(p).convert("RGB")
            img.putpixel((0, 0), (1, 254, 3))
            img.save(p)
            with self.assertRaises(SystemExit):
                gfx.apply(src, os.path.join(tmp, "edit"))


if __name__ == "__main__":
    unittest.main()

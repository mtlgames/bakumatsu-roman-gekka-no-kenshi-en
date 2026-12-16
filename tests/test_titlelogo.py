"""tools/titlelogo.py (G1 title logo): the build step writes the committed page into the title's tile set, every
logo tile decodes back to the page, tiles outside the logo page and bytes outside the set stay as they were, and the
flipped blank-cell quads read tile row 15 bottom-up."""
import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(os.path.join(ROOT, "tools"))
import gtile  # noqa: E402
import titlelogo  # noqa: E402

SRC = os.path.join(ROOT, "work", "ovl", "GKK", titlelogo.FILE)


class TestTexel(unittest.TestCase):
    def test_flip(self):
        self.assertEqual([titlelogo.texel(239, d) for d in (0, 15)], [255, 240])
        self.assertEqual([titlelogo.texel(224, d) for d in (0, 15)], [224, 239])


@unittest.skipUnless(os.path.isfile(SRC) and titlelogo.PAGE.is_file(), "needs work/ovl and gfx/out/titlelogo")
class TestApply(unittest.TestCase):
    def test_apply(self):
        import numpy as np
        from PIL import Image
        orig = open(SRC, "rb").read()
        with tempfile.TemporaryDirectory() as d:
            n = titlelogo.apply(d)
            out = open(os.path.join(d, "GKK", titlelogo.FILE), "rb").read()
        self.assertEqual(n, 16 * titlelogo.COLS)
        self.assertEqual(len(out), len(orig))
        self.assertEqual(out[:titlelogo.SET], orig[:titlelogo.SET])
        pg = np.array(Image.open(titlelogo.PAGE))
        got = titlelogo.page_from_set(out)
        self.assertTrue((got == pg).all())
        count = gtile.set_count(orig, titlelogo.SET)
        last = titlelogo.FIRST + 16 * titlelogo.COLS
        for i in list(range(0, titlelogo.FIRST, 37)) + list(range(last, count, 11)):
            self.assertEqual(gtile.decode_tile(out, titlelogo.SET, i), gtile.decode_tile(orig, titlelogo.SET, i), i)


if __name__ == "__main__":
    unittest.main()

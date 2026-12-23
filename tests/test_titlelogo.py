"""tools/titlelogo.py (G1 title logo): the build step writes the committed page into the title's tile set and the
committed cells into the two cell lists, every logo tile decodes back to the page, tiles outside the logo page and
bytes outside the set and the lists stay as they were, each cell has its own tile, and the original's flipped
quads read tile row 15 bottom-up."""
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
        spans = titlelogo.list_spans()
        changed = [i for i in range(titlelogo.SET) if out[i] != orig[i]]
        self.assertTrue(all(any(o <= i < o + k for o, k in spans) for i in changed), "bytes outside the cell lists")
        for off, old, new in titlelogo.TM_CODE:  # the TM mark's position: only the immediates change
            self.assertEqual(int.from_bytes(orig[off:off + 2], "little"), old)
            self.assertEqual(out[off:off + 4], new.to_bytes(2, "little") + orig[off + 2:off + 4])
        cells = titlelogo.load_cells()
        for name, (off, k) in zip(("plate", "grid"), spans):
            lb = titlelogo.list_bytes(cells, name)
            self.assertLessEqual(len(lb), k)
            self.assertEqual(out[off:off + len(lb)], lb)
        for _, col, row, u, v, cy in cells:  # own tiles, inside the page, not the wrapping row 15
            self.assertTrue(u < 16 * titlelogo.COLS and v % 16 == 0 and v < 240, (col, row, u, v))
        self.assertEqual(len({(u, v) for _, _, _, u, v, _ in cells}), len(cells))
        pg = np.array(Image.open(titlelogo.PAGE))
        got = titlelogo.page_from_set(out)
        self.assertTrue((got == pg).all())
        count = gtile.set_count(orig, titlelogo.SET)
        last = titlelogo.FIRST + 16 * titlelogo.COLS
        for i in list(range(0, titlelogo.FIRST, 37)) + list(range(last, count, 11)):
            self.assertEqual(gtile.decode_tile(out, titlelogo.SET, i), gtile.decode_tile(orig, titlelogo.SET, i), i)


if __name__ == "__main__":
    unittest.main()

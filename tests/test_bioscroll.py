"""tools/bioscroll.py (issue #1): the biography pages' text sits on the 16-px grid the game scrolls by, and the scroll
limits it writes are the English line counts, in the two tables of MOVI and nowhere else."""
import os
import struct
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(os.path.join(ROOT, "tools"))
import bioscroll  # noqa: E402

SRC = os.path.join(ROOT, "work", "ovl", bioscroll.REL)
OUT = os.path.join(ROOT, "gfx", "out", "profiles")


class TestSheets(unittest.TestCase):
    def test_no_ink_between_lines(self):
        """No glyph crosses a 16-px line boundary, so no scroll stop cuts one."""
        import numpy as np
        from PIL import Image
        n = 0
        for f in sorted(os.listdir(OUT)):
            if f.endswith(("_007120.png", "_00F160.png", "_0171A0.png")):
                a = np.array(Image.open(os.path.join(OUT, f)))
                # rows 15 | 16: a glyph across the boundary has ink in the same column on both sides
                for y in range(16, a.shape[0], 16):
                    self.assertFalse(((a[y - 1] != 0) & (a[y] != 0)).any(), f"{f}: ink across row {y}")
                n += 1
        self.assertEqual(n, 32)


@unittest.skipUnless(os.path.isfile(SRC), "needs work/ovl")
class TestApply(unittest.TestCase):
    def test_apply(self):
        orig = bioscroll.orig()
        jp = struct.unpack_from("<14H", orig, bioscroll.TABLES["00F160"])
        self.assertEqual(jp, (160, 96, 144, 160, 0, 96, 0, 48, 48, 32, 64, 64, 16, 0))  # the tables are where we think
        with tempfile.TemporaryDirectory() as d:
            bioscroll.apply(d)
            out = open(os.path.join(d, *bioscroll.REL.split("/")), "rb").read()
        self.assertEqual(len(out), len(orig))
        spans = [(a, b) for _, a, b in bioscroll.ranges()]
        self.assertTrue(all(any(a <= i < b for a, b in spans) for i in range(len(orig)) if out[i] != orig[i]))
        ls = bioscroll.lines()
        for off, table in bioscroll.TABLES.items():
            for i, v in enumerate(struct.unpack_from("<14H", out, table)):
                k = ls[bioscroll.FIRST + i, off]
                self.assertEqual(v, max(0, 16 * k - 144))


if __name__ == "__main__":
    unittest.main()

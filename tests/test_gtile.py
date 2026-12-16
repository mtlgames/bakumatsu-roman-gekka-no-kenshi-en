"""tools/gtile.py: the compressed tile-set codec. The encoder gives the original payload sizes, and a repack with
redrawn tiles decodes to the new pixels and leaves every other tile and every byte outside the set unchanged."""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(os.path.join(ROOT, "tools"))
import gtile  # noqa: E402

PSEL = os.path.join(ROOT, "work", "ovl", "GKK", "019_g00_13.bin")
SET = 0x72558  # style panels, 剣質選択 (docs/re/graphics.md "Compressed tile sets")


@unittest.skipUnless(os.path.isfile(PSEL) and os.path.isfile(gtile.EXE), "needs work/ovl (tools/ovl.py) and work/disc")
class TestGtile(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.buf = open(PSEL, "rb").read()
        cls.n = gtile.set_count(cls.buf, SET)
        cls.tiles = [gtile.decode_tile(cls.buf, SET, i) for i in range(cls.n)]

    def test_identity_repack(self):
        self.assertEqual(gtile.repack(self.buf, SET, {}), self.buf)

    def test_redraw(self):
        new = {300: bytes([0x11]) * 128, 411: bytes(128), 35: bytes(range(128))}
        nb = gtile.repack(self.buf, SET, new)
        self.assertEqual(nb[:SET], self.buf[:SET])
        for i in range(self.n):
            self.assertEqual(gtile.decode_tile(nb, SET, i), new.get(i, self.tiles[i]), i)

    def test_huffman_roundtrip(self):
        for i in range(0, self.n, 9):
            t = self.tiles[i]
            if any(t):
                self.assertEqual(gtile.huff(gtile.huff_encode(t) + bytes(4), 0, 128), t, i)


if __name__ == "__main__":
    unittest.main()

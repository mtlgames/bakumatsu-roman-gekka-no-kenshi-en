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

    def test_encoder_modes(self):
        # only the modes the game's sets use; mode 2 at most 16 words (its scratchpad buffer, gtile.encode_tile)
        dense = bytes((i * 37 + 11) & 0xFF or 1 for i in range(128))
        half = bytes(dense[:80]) + bytes(48)
        for t in (dense, half, bytes(128), bytes([0x30]) * 8 + bytes(120)):
            mode, cnt, data = gtile.encode_tile(t)
            self.assertIn(mode, (0, 1, 2))
            if mode == 2:
                self.assertLessEqual(cnt, gtile.MODE2_MAX)

    def test_huffman_roundtrip(self):
        for i in range(0, self.n, 9):
            t = self.tiles[i]
            if any(t):
                self.assertEqual(gtile.huff(gtile.huff_encode(t) + bytes(4), 0, 128), t, i)

    def test_strips_layout(self):
        cl, size = gtile.cells("strips:118x4@0,145x5@0,150x4@16")
        self.assertEqual(size, (48, 80))
        self.assertEqual(cl[0], (0, 0, 118, False))
        self.assertEqual(cl[4], (16, 0, 145, False))
        self.assertEqual(cl[9], (32, 16, 150, False))
        self.assertEqual(len(cl), 13)

    def test_grid_records(self):
        # 楓 (mode 1 mask) and 紫鏡 (mode 2 codes with two jumps to shared tiles), traced in session 5
        g = gtile.grid_parse(self.buf, 0x67D57)
        self.assertEqual((g["mode"], g["cols"], g["rows"]), (1, 3, 6))
        self.assertEqual(g["slots"], [0, 162, 163, 164, 0, 0, 0, 165, 166, 167, 168, 0, 0, 169, 170, 171, 0, 0])
        s = gtile.grid_parse(self.buf, 0x67DAB)["slots"]
        self.assertEqual((s[5], s[6], s[7], s[12], s[13]), (248, 265, 266, 183, 271))
        for off in (0x67D57, 0x67DAB):  # rewrite: the filled slots take start+1.. in order
            filled = [k % 3 == 1 for k in range(18)]
            nb = gtile.grid_write(self.buf, off, filled)
            g2 = gtile.grid_parse(nb, off)
            st = g2["start"]
            self.assertEqual(g2["slots"], [st + 1 + k // 3 if f else 0 for k, f in enumerate(filled)])
            self.assertEqual(len(nb), len(self.buf))


if __name__ == "__main__":
    unittest.main()

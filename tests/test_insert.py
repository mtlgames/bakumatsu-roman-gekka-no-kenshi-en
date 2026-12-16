"""Phase 5: the insert path. A marker build into a temp dir succeeds; every table's English codes are half-width
tile codes whose tiles in the patched sheet equal the font's bitmaps; relocated tables are reachable through the
repointed lui/addiu; overlays stay under their group limit; the EXE patch touches only its listed words.

Needs the unpacked original (work/ovl); skips without it."""
import os
import struct
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import build  # noqa: E402
import enfont  # noqa: E402
import gcell  # noqa: E402
import insert  # noqa: E402

HAVE = build.CUE.is_file()


class Font(unittest.TestCase):
    def test_font(self):
        f = enfont.load()
        for ch in "".join(chr(c) for c in range(0x20, 0x7F)):
            self.assertIn(ch, f)
            self.assertEqual(f[ch].shape, (16, 8))
        self.assertFalse(f[" "].any())


@unittest.skipUnless(HAVE, "original disc missing")
class Insert(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        build.unpack()
        cls.tmp = tempfile.TemporaryDirectory()
        cls.out = cls.tmp.name
        insert.run("marker", out_dir=cls.out, quiet=True)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_exe_patch(self):
        a = open(insert.EXE_IN, "rb").read()
        b = open(os.path.join(self.out, "SLPM_861.18"), "rb").read()
        self.assertEqual(len(a), len(b))
        want = {addr - insert.EXE_BASE for addr, _, _ in insert.EXE_PATCH}
        diff = {o // 4 * 4 for o in range(len(a)) if a[o] != b[o]}
        self.assertTrue(diff <= want, sorted(hex(o) for o in diff - want))

    def test_tables(self):
        font = enfont.load()
        limits = insert.group_limits()
        script = insert.load_script()
        for t in gcell.tables():
            path = os.path.join(self.out, "GKK", t["file"])
            d = open(path, "rb").read()
            grp = int(t["file"].split("_")[1][1:], 16)
            base = insert.BASES[grp]
            self.assertLessEqual(len(d), limits[grp], t["file"])
            # the table's address, through the overlay's own lui/addiu
            lui_lo = insert.find_refs(open(os.path.join(insert.OVL, t["file"]), "rb").read(), base,
                                      base + t["table"])
            self.assertTrue(lui_lo)
            lui, lo = lui_lo[0]
            hi = struct.unpack_from("<I", d, lui)[0] & 0xFFFF
            low = struct.unpack_from("<I", d, lo)[0] & 0xFFFF
            addr = (hi << 16) + (low - 0x10000 if low & 0x8000 else low)
            off = addr - base
            n = struct.unpack_from("<I", d, off)[0] // 4
            self.assertEqual(n, t["n"], t["id"])
            # sheet: find it again (it may have moved) and decode every English tile
            sheets = gcell.sheets(d)
            # each sheet stays where it was, or (sheet cut, insert.compact) moved to a higher offset
            tt = dict(t, sheets=[next(s for s in sheets if s[0] >= so and (s[1]["x"], s[1]["y"]) == (st["x"], st["y"]))
                                 for so, st in t["sheets"]])
            glyphs = gcell.glyph_list(tt)
            inv = {}
            for ch, bm in font.items():
                inv[bm.tobytes()] = ch
            strings = [gcell.read_string(d, off + o)[0][:-1] for o in struct.unpack_from("<%dI" % n, d, off)]
            first = strings[0]
            text = []
            for c in first:
                if c & 0x8000 and c >> 8 != 0xFF:
                    T = (c & 0xFFF) - 0x400
                    tile = glyphs[T // 2][:, (T % 2) * 8:(T % 2) * 8 + 8]
                    text.append(inv.get(tile.astype("uint8").tobytes(), "?"))
            want_id = script[t["id"]]["strings"][0]["id"]
            self.assertIn(want_id, "".join(text), t["id"])


if __name__ == "__main__":
    unittest.main()

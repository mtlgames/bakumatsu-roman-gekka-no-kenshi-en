"""Phase 4: every glyph-cell string roundtrips (encode(decode(codes)) == codes, and every rebuilt table equals
the original bytes), script/*.json is in sync with the disc, and no glyph string exists outside the tables.

Needs the unpacked original (work/ovl, made by tools/build.py from rom/); skips without it. ~8 s."""
import os
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import build  # noqa: E402
import gcell  # noqa: E402

HAVE = build.CUE.is_file()


@unittest.skipUnless(HAVE, "original disc missing")
class Extract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        build.unpack()
        import extract
        cls.extract = extract

    def test_tables_found(self):
        ids = [t["id"] for t in gcell.tables()]
        self.assertEqual(len(ids), 40)
        ends = ["E%02X" % i for i in range(0x0E)] + ["E0F", "E10", "E14", "E16", "E1B"]
        for want in ["TEMP", "TEMP_g01", "KGM", "MSD", "MSB", "MSR", "B00_0", "B0B"] + ends:
            self.assertIn(want, ids)

    def test_roundtrip_and_coverage(self):
        fails = self.extract.check()
        self.assertEqual(fails, [])

    def test_codec_tokens(self):
        t = next(t for t in gcell.tables() if t["id"] == "E00")
        c = gcell.Codec(gcell.glyph_list(t), gcell.load_labels())
        codes = [0xFF03, 0xFF13, 0x8400, 0x0402, 0xFF00, 0x8401, 0x0404]
        text = c.decode(codes)
        self.assertEqual(text, "[FF03][FF13]　目\n[8401]覚")
        self.assertEqual(c.encode(text), codes)
        self.assertEqual(c.encode("{0402}"), [0x0402])


if __name__ == "__main__":
    unittest.main()

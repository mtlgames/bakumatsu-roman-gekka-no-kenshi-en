"""fonts/hudname.txt (D38): loads, draws every name the graphics tables use, and still matches the HUD sheet."""
import csv
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import hudfont  # noqa: E402


class HudFont(unittest.TestCase):
    def test_table_names_render(self):
        font = hudfont.load()
        for group in ("g12vs", "g14names"):
            with open(os.path.join(ROOT, "gfx", group + ".tsv"), encoding="utf-8") as f:
                for r in csv.DictReader(f, delimiter="\t"):
                    if r["font"] == "hud":
                        img = hudfont.render(r["text"], int(r["size"]), True, font)
                        w, h = (int(v) for v in r["rect"].split(",")[2:])
                        self.assertLessEqual(img.shape[0], h, r["text"])
                        self.assertLessEqual(img.shape[1], w, r["text"])

    def test_vertical_shadow_falls_right_and_below(self):
        img = hudfont.render("Lee", 1, True)
        ys, xs = (img == 1).nonzero()
        sy, sx = (img == 3).nonzero()
        self.assertGreater(xs.max(), sx.max())
        self.assertGreater(ys.max(), sy.max())

    def test_matches_hud_sheet(self):
        try:
            words = hudfont.words()
        except (FileNotFoundError, SystemExit, OSError):
            self.skipTest("HUD sheet not extracted (needs the original disc)")
        self.assertTrue(words)
        self.assertEqual(hudfont.check(), 0)


if __name__ == "__main__":
    unittest.main()

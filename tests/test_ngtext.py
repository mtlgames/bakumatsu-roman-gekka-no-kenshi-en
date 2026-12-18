"""Neo Geo text (neogeo/ngtext.py, D35): layout helpers, the script's encodability, and a build round trip."""
import os
import sys
import unittest
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "neogeo"))
import ngtext  # noqa: E402


class TestLayout(unittest.TestCase):
    def test_encode_round_trip(self):
        t = "[FF03][FF14]KAEDE~ IT'S HIM!!\n\"WHY?\" (1999), -6789."
        self.assertEqual(ngtext.en_text(ngtext.encode_en(t)), t)

    def test_encode_rejects_lowercase(self):
        with self.assertRaises(ValueError):
            ngtext.encode_en("Kaede")

    def test_wrap_is_balanced(self):
        ls = ngtext.wrap("...PLEASE ANSWER ME. WHY DID YOU KILL MASTER?", 32)
        self.assertEqual(len(ls), 2)
        self.assertLessEqual(max(map(len, ls)) - min(map(len, ls)), 6)

    def test_speaker_hangs(self):
        t, _ = ngtext.from_ps1("Okina: What's the matter, my boy?\nYour Master's weeping, eh...\nKaede: ...Old master",
                               [0xFF03, 0xFF12], "[FF03][FF12]a\nb", "[FF03][FF12]A")
        lines = ngtext.body(t).split("\n")
        self.assertTrue(lines[0].startswith("OKINA~ "))
        self.assertTrue(all(ln.startswith(" " * 7) for ln in lines[1:-1]))
        self.assertTrue(lines[-1].startswith("KAEDE~ "))

    def test_not_a_speaker(self):
        t, _ = ngtext.from_ps1("A gifted onmyoji: Akari Ichijo...", [0xFF03, 0xFF13], "[FF03][FF13]a", "[FF03][FF13]A")
        self.assertNotIn("~", t)

    def test_pages_follow_the_japanese(self):
        # a long line before a blank takes the blank's room; the [FF14] page still starts on line 7
        jp = "[FF03][FF11]a\n\n[FF12]b\n\n\n\n[FF14]c"
        en = "Now...... once more......\n\n[FF12]Rise again in this mortal world...\n\n\n\n[FF14]...O legendary one!!"
        t, fits = ngtext.from_ps1(en, [0xFF03, 0xFF11], jp, "[FF03][FF11]X")
        self.assertTrue(fits)
        self.assertEqual(ngtext.body(t).split("\n").index("[FF14]...O LEGENDARY ONE!!"), 6)
        self.assertEqual(ngtext.pages(t), ngtext.pages(jp))


class TestIps(unittest.TestCase):
    def test_round_trip(self):
        old = bytes(range(256)) * 300
        new = bytearray(old)
        new[10:20] = b"x" * 10
        new[23:30] = b"y" * 7  # 3 equal bytes between: bridged
        new[70000:70001] = b"z"
        new[-1:] = b"!"
        self.assertEqual(ngtext.apply_ips(old, ngtext.ips(old, bytes(new))), bytes(new))


class TestScript(unittest.TestCase):
    def test_every_line_fits(self):
        rows = ngtext.read_script()
        self.assertEqual(len(rows), ngtext.N)
        for r in rows:
            if r["status"] == "empty":
                continue
            self.assertNotEqual(r["status"], "todo", r["id"])
            ngtext.encode_en(r["en"])
            self.assertLessEqual(max(ngtext.line_widths(r["en"])), ngtext.box_width(r["en"]), r["id"])
            if r["status"] != "fit":  # "fit": still over its page budget, to be fitted by hand
                self.assertLessEqual(ngtext.pages(r["en"]), ngtext.page_budget(r["jp"], r["snk"]), r["id"])


@unittest.skipUnless(os.path.exists(ngtext.ZIP), "rom/lastblad.zip missing")
class TestBuild(unittest.TestCase):
    def test_only_english_changes(self):
        ngtext.cmd_build()
        s, _ = ngtext.load()
        a = ngtext.messages(s)
        b2 = ngtext.swap(zipfile.ZipFile(os.path.join(ngtext.OUT, "lastblad.zip")).read(ngtext.P2))
        b = ngtext.messages(b2)
        for i, (x, y, r) in enumerate(zip(a, b, ngtext.read_script())):
            self.assertEqual((x[0], x[2], x[3]), (y[0], y[2], y[3]), i)
            self.assertEqual(y[1], x[1] if r["status"] == "empty" else ngtext.encode_en(r["en"]), i)


if __name__ == "__main__":
    unittest.main()

"""Phase 7 ROM-level check: every edit step, run into a temp dir, writes only inside the ranges romcheck.py allows;
and romcheck catches a stray byte (skipped on a clone without the unpacked disc)."""
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))


class RomCheckTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not (ROOT / "work" / "ovl" / "GKK").is_dir():
            raise unittest.SkipTest("work/ovl not unpacked (run tools/build.py once)")
        import build
        cls.tmp = tempfile.mkdtemp()
        cls.edit = os.path.join(cls.tmp, "edit")
        build.make_edit(cls.edit)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def test_build_writes_only_allowed_ranges(self):
        import romcheck
        bad, lines = romcheck.run(self.edit)
        self.assertEqual(bad, 0, "\n".join(lines))

    def test_stray_byte_fails(self):
        import romcheck
        p = os.path.join(self.edit, "SLPM_861.18")
        orig = open(p, "rb").read()
        d = bytearray(orig)
        d[0x1000] ^= 0xFF  # EXE code, no step owns it
        try:
            open(p, "wb").write(bytes(d))
            bad, lines = romcheck.run(self.edit)
        finally:
            open(p, "wb").write(orig)
        self.assertEqual(bad, 1, "\n".join(lines))
        self.assertIn("0x001000", "\n".join(lines))


if __name__ == "__main__":
    unittest.main()

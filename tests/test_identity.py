"""Phase 3: unpack -> repack with no edits gives the dump byte for byte, and an edit dir really reaches the disc.

Needs the original disc in rom/ and mkpsxiso in tools/; skips without them. ~10 s (writes two 670 MB images)."""
import shutil
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import build  # noqa: E402

HAVE = build.CUE.is_file() and build.MKPSXISO.is_dir()


@unittest.skipUnless(HAVE, "original disc or mkpsxiso missing")
class Identity(unittest.TestCase):
    def test_identical(self):
        self.assertTrue(build.identity())

    def test_edit_dir_reaches_disc(self):
        """A poisoned entry in an edit dir must show up in Track 1: proves the layout packs the rebuilt
        archive, not the pristine work/disc/tree copy."""
        build.unpack()
        out = ROOT / "build" / "poison"
        edit = out / "edit"
        name = sorted((build.OVL / "GKK").iterdir())[-1].name
        blob = bytearray((build.OVL / "GKK" / name).read_bytes())
        marker = b"IDENTITY-POISON-MARKER-7f3a"
        blob[0x100:0x100 + len(marker)] = marker  # inside the first 2048-byte sector: not split by raw headers
        (edit / "GKK").mkdir(parents=True, exist_ok=True)
        (edit / "GKK" / name).write_bytes(bytes(blob))
        try:
            t1, _ = build.build(out, "poison", [edit])
            data = t1.read_bytes()
            self.assertIn(marker, data)
        finally:
            shutil.rmtree(out, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()

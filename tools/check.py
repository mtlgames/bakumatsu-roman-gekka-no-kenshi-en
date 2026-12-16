"""check.py: the repo's one-command check (the pre-commit hook runs it).

Runs every unittest under tests/ (incl. test_romcheck: no build step writes outside its ranges), then
`batches.py lint` and `boxes_check.py`. The phase-7 check (docs/status.json).
Exit 1 on any failure. Tests that need the original disc skip themselves when rom/ is missing.
"""
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    ok = True
    tests = ROOT / "tests"
    if tests.is_dir():
        suite = unittest.defaultTestLoader.discover(str(tests))
        result = unittest.TextTestRunner(verbosity=1).run(suite)
        ok &= result.wasSuccessful()
    # text lint (control codes, encodability, glossary, every JP line translated or keep-listed), then the width
    # gate (docs/boxes.tsv); the ROM-level range check runs as tests/test_romcheck.py on a build of its own
    for cmd in (["tools/batches.py", "lint"], ["tools/boxes_check.py"]):
        if (ROOT / cmd[0]).is_file():
            r = subprocess.run([sys.executable, "-X", "utf8", *cmd], cwd=ROOT)
            print(f"{' '.join(cmd)}: {'ok' if r.returncode == 0 else 'FAILED'}")
            ok &= r.returncode == 0
    print("check ok" if ok else "check FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())

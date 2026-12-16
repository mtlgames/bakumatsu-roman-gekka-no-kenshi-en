"""check.py: the repo's one-command check (the pre-commit hook runs it).

Runs every unittest under tests/ and, once tools/batches.py exists, `batches.py check`.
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
    batches = ROOT / "tools" / "batches.py"
    if batches.is_file():
        r = subprocess.run([sys.executable, "-X", "utf8", str(batches), "check"], cwd=ROOT)
        ok &= r.returncode == 0
    print("check ok" if ok else "check FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())

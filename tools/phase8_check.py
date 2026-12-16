"""Phase-8 check: every tour sheet has a passing visual-QA verdict on the current build, and every string was shown.

    python -X utf8 tools/phase8_check.py

1. qa_gate.py check work/qa/manifest.tsv work/qa/verdicts (sheets from tools/tour.py: flow scenes, whole stories,
   string-viewer pages; MANIFEST.build must be the current build/gekka_en.bin).
2. tools/tour.py cover: textcover.py over the string ids the tour logged (docs/text_unshown.tsv waives, with reasons).
Exit 0 only when both pass.
"""
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(os.path.join(ROOT, "tools"))
from skill import SCRIPTS  # noqa: E402


def run(*args):
    print("+", " ".join(args), flush=True)
    return subprocess.call([sys.executable, "-X", "utf8", *args], cwd=ROOT)


def main():
    rc = run(os.path.join(SCRIPTS, "qa_gate.py"), "check", "work/qa/manifest.tsv", "work/qa/verdicts")
    rc2 = run(os.path.join(ROOT, "tools", "tour.py"), "cover")
    print("phase 8:", "ok" if rc == 0 and rc2 == 0 else "FAIL (gate %d, cover %d)" % (rc, rc2))
    sys.exit(1 if rc or rc2 else 0)


if __name__ == "__main__":
    main()

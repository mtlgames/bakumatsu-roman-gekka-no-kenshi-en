"""Phase 6 done-when, one command (docs/status.json):

1. `tools/batches.py lint`: every JP line has checked English (or a keep_jp.txt line);
2. the story pass: `qa_gate.py check work/qa/story/manifest.tsv work/qa/story/verdicts`;
3. every graphics-text survey row (`docs/re/graphics.md`, ids G<n> and A<n>) is in `gfx/rows.tsv` as
   `id<TAB>status<TAB>evidence`: status `done` (evidence = the group's folder under gfx/out/, which must hold PNGs)
   or `keep` (evidence = why it stays: already English, a decision number...);
4. `gfx/comics_left.tsv` (A2, D17: every Japanese mark left in the English comics after pass 2) has one row per
   leftover, `png rect jp kind action note`: kind sfx or words, action redrawn or kept; words are kept only with a
   D17 reason (note `gag: ..`, `illegible: ..` or `signature: ..`).

    python -X utf8 tools/phase6_check.py [--skip lint,story,gfx]
"""
import argparse
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.append(str(ROOT / "tools"))
from skill import SKILL  # noqa: E402


def gfx_rows():
    ids = re.findall(r"^\| ([GA]\d+) \|", (ROOT / "docs/re/graphics.md").read_text(encoding="utf-8"), re.M)
    rows = {}
    f = ROOT / "gfx/rows.tsv"
    if f.exists():
        for line in f.read_text(encoding="utf-8").splitlines():
            if line and not line.startswith("#"):
                c = line.split("\t")
                rows[c[0]] = c[1:]
    bad = []
    for i in ids:
        r = rows.get(i)
        if not r or len(r) < 2 or not r[1].strip():
            bad.append(f"{i}: not in gfx/rows.tsv (or no evidence)")
        elif r[0] == "done":  # evidence: one folder, or several separated by commas
            for f in r[1].split(","):
                d = ROOT / f.strip()
                if not d.is_dir() or not any(d.rglob("*.png")):
                    bad.append(f"{i}: done, but {f.strip()} holds no PNG")
        elif r[0] != "keep":
            bad.append(f"{i}: status {r[0]!r}")
    left = ROOT / "gfx/comics_left.tsv"
    if not left.exists():
        bad.append("A2: gfx/comics_left.tsv (D17 leftover inventory) missing")
    else:
        for n, line in enumerate(left.read_text(encoding="utf-8").splitlines()[1:], 2):
            c = line.split("\t")
            if not line.strip() or line.startswith("#"):
                continue
            if len(c) < 6 or c[3] not in ("sfx", "words") or c[4] not in ("redrawn", "kept"):
                bad.append(f"A2: comics_left.tsv line {n}: want png rect jp sfx|words redrawn|kept note")
            elif c[3] == "words" and c[4] == "kept" and c[5].split(":")[0] not in ("gag", "illegible", "signature"):
                bad.append(f"A2: comics_left.tsv line {n}: words kept Japanese ({c[0]} {c[2]}) without a D17 "
                           "reason (note starting gag: / illegible: / signature:)")
    return ids, bad


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--skip", default="")
    a = ap.parse_args()
    skip = set(filter(None, a.skip.split(",")))
    fail = 0
    if "lint" not in skip:
        r = subprocess.run([sys.executable, "-X", "utf8", "tools/batches.py", "lint"], cwd=ROOT,
                           capture_output=True, text=True, encoding="utf-8")
        print("lint:", "ok" if r.returncode == 0 else "FAILED\n" + (r.stdout + r.stderr)[-1500:])
        fail |= r.returncode != 0
    if "story" not in skip:
        # The gate hashes the chapter files on disk: regenerate them from script/ first, so a script edit
        # after the story pass shows up as a changed chapter instead of a stale pass.
        with tempfile.TemporaryDirectory() as tmp:
            g = subprocess.run([sys.executable, "-X", "utf8", "tools/batches.py", "chapters", "--out", tmp], cwd=ROOT,
                               capture_output=True, text=True, encoding="utf-8")
            stale = []
            if g.returncode != 0:
                stale.append("batches.py chapters failed: " + (g.stdout + g.stderr)[-500:])
            else:
                cur = ROOT / "work/qa/story/chapters"
                for f in sorted(Path(tmp).glob("*.txt")):
                    old = cur / f.name
                    if not old.exists() or old.read_bytes() != f.read_bytes():
                        stale.append(f"{f.name}: differs from script/ (regenerate with batches.py chapters, "
                                     "re-run qa_gate.py init and the story pass)")
        for s in stale:
            print("story: STALE", s)
        fail |= bool(stale)
        r = subprocess.run([sys.executable, "-X", "utf8", str(Path(SKILL) / "scripts/qa_gate.py"), "check",
                            "work/qa/story/manifest.tsv", "work/qa/story/verdicts"], cwd=ROOT,
                           capture_output=True, text=True, encoding="utf-8")
        print("story:", "ok" if r.returncode == 0 else "FAILED\n" + (r.stdout + r.stderr)[-1500:])
        fail |= r.returncode != 0
    if "gfx" not in skip:
        ids, bad = gfx_rows()
        print(f"gfx: {len(ids) - len(bad)}/{len(ids)} survey rows done or kept")
        for b in bad:
            print("  " + b)
        fail |= bool(bad)
    return 1 if fail else 0


if __name__ == "__main__":
    sys.exit(main())

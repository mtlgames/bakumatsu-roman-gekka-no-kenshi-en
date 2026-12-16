"""Story pass: one review_agent.py run per chapter file, N at a time, reports to work/qa/story/reports/<chapter>.md.

    python -X utf8 tools/story_pass.py [--spec claude] [--jobs 4] [--only NAME ..] [--chapters work/qa/story/chapters]

Then: qa_gate.py verdict <report> work/qa/story/verdicts/<chapter>.tsv for each report.
Skips chapters whose report already exists unless --only names them.
"""
import argparse
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.append(str(ROOT / "tools"))
from skill import SKILL  # noqa: E402

PROMPT = """Repo: {root}. You are the story reviewer: follow docs/story-reviewer-brief.md (read it first).
Chapter file: {chapter}. Also read docs/synopsis.md, docs/style-reference.md and glossary.md.
A whole-file Read above ~4 KB may return a stub: read every file in parts with offset/limit (about 80 lines each)
until you reach the chapter's last line `## END - N entries`, and state N.
Return only the report in the brief's format as your final message, ending with the Assessment line
(`ok` or `issue` - one sentence why). For each finding give the id, the current EN and a suggested EN
(keep \\n line breaks and the box width).
"""


def run(ch, spec, out_dir):
    out = out_dir / (ch.stem + ".md")
    prompt = PROMPT.format(root=ROOT.as_posix(), chapter=ch.relative_to(ROOT).as_posix())
    r = subprocess.run([sys.executable, "-X", "utf8", str(Path(SKILL) / "scripts" / "review_agent.py"), spec,
                        "--out", str(out)], input=prompt, text=True, encoding="utf-8",
                       capture_output=True, cwd=ROOT)
    return ch.stem, r.returncode, (r.stderr or "")[-300:]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--spec", default="claude")
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--only", nargs="*")
    ap.add_argument("--chapters", default="work/qa/story/chapters")
    a = ap.parse_args()
    out_dir = ROOT / "work/qa/story/reports"
    out_dir.mkdir(parents=True, exist_ok=True)
    chs = sorted((ROOT / a.chapters).glob("*.txt"))
    if a.only:
        chs = [c for c in chs if any(o in c.stem for o in a.only)]
    else:
        chs = [c for c in chs if not (out_dir / (c.stem + ".md")).exists()]
    bad = 0
    with ThreadPoolExecutor(a.jobs) as ex:
        for stem, rc, err in ex.map(lambda c: run(c, a.spec, out_dir), chs):
            print(stem, "ok" if rc == 0 else f"FAILED {rc} {err}", flush=True)
            bad += rc != 0
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())

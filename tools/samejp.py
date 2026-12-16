"""List strings whose Japanese is identical but whose English differs (copies translated apart).

    python -X utf8 tools/samejp.py [--out FILE]

Exit 1 when any group disagrees. Reads script/*.json only.
"""
import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def groups():
    by_jp = defaultdict(list)
    for f in sorted((ROOT / "script").glob("*.json")):
        data = json.loads(f.read_text(encoding="utf-8"))
        rows = data["strings"] if isinstance(data, dict) else data
        for r in rows:
            if r.get("same_as"):
                continue
            jp, en = r.get("jp", ""), r.get("en", "")
            if jp and en:
                by_jp[jp].append((r["id"], en))
    return {jp: v for jp, v in by_jp.items() if len({e for _, e in v}) > 1}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out")
    a = ap.parse_args()
    g = groups()
    lines = []
    for jp, v in g.items():
        lines.append(f"## {jp}")
        for i, en in v:
            lines.append(f"{i}\t{en}")
    text = "\n".join(lines) + "\n"
    if a.out:
        Path(a.out).write_text(text, encoding="utf-8")
    else:
        sys.stdout.write(text)
    print(f"{len(g)} JP strings with differing English", file=sys.stderr)
    return 1 if g else 0


if __name__ == "__main__":
    sys.exit(main())

"""fulltext.py: one readable line per string (id TAB JP without header codes, centring blanks collapsed, " / " for a
line break) for synopsis writers and reviewers: python -X utf8 tools/fulltext.py [--en] > work/tl/fulltext.txt

g01 copies (same_as) are left out. --en adds the English after a second tab.
"""
import glob
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def flat(text):
    text = re.sub(r"^(\[FF[0-9A-F]{2}\])+", "", text)
    text = re.sub("　+", " ", text)
    return " / ".join(line.strip() for line in text.split("\n"))


def main():
    en = "--en" in sys.argv
    sys.stdout.reconfigure(encoding="utf-8", newline="\n")
    for path in sorted(glob.glob(os.path.join(ROOT, "script", "*.json"))):
        with open(path, encoding="utf-8") as f:
            doc = json.load(f)
        for s in doc["strings"]:
            if s.get("same_as"):
                continue
            row = [s["id"], flat(s["jp"])] + ([flat(s.get("en") or "")] if en else [])
            print("\t".join(row))


if __name__ == "__main__":
    main()

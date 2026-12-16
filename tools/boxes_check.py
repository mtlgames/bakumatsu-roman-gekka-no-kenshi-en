"""boxes_check.py: width gate (phase 5 check). Writes work/text.tsv (id, group, jp, en as drawn) from script/ and
runs the skill's boxes.py on it with docs/boxes.tsv.

Group = the box a string opens with its header code (tools/insert.py BOX: FF01/FF02/FF03 centred 36-cell boxes,
FF04 the win-quote box, FF09/FF0D the story-battle boxes). Cells as drawn: a JP glyph 2, a half-width blank
(0x8400, shown as "　" in script/) 1, an 84xx code 1, FFxx codes 0.

  python -X utf8 tools/boxes_check.py            # exit 0 when every group has a measured row + shot and fits
  python -X utf8 tools/boxes_check.py --widest 3 # widest English per group
"""
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(os.path.join(ROOT, "tools"))
import insert  # noqa: E402
from skill import SKILL  # noqa: E402

TEXT = os.path.join(ROOT, "work", "text.tsv")


def drawn(s, half_blank=" "):
    s = re.sub(r"\[FF[0-9A-F]{2}\]", "", s)
    s = re.sub(r"\[84[0-9A-F]{2}\]", "-", s)
    s = re.sub(r"[\[{][0-9A-F]{4}[\]}]", "?", s)
    return s.replace("　", half_blank)


def export():
    rows = []
    script = insert.load_script()
    for tid, j in sorted(script.items()):
        if tid.endswith("_g01"):
            continue                      # same text as the g00 table, same boxes
        for s in j["strings"]:
            box = insert.box_of(s["jp"])
            group = "FF%02X" % (box & 0xFF) if box else "none"
            en = s["en"]
            rows.append("\t".join([s["id"], group, drawn(s["jp"]).replace("\n", "\\n"),
                                   drawn(en).replace("\n", "\\n")]))
    os.makedirs(os.path.dirname(TEXT), exist_ok=True)
    with open(TEXT, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(rows) + "\n")
    return TEXT


def main(argv):
    export()
    cmd = [sys.executable, "-X", "utf8", os.path.join(SKILL, "scripts", "boxes.py"), TEXT,
           os.path.join(ROOT, "docs", "boxes.tsv"), "--root", ROOT] + argv[1:]
    return subprocess.run(cmd).returncode


if __name__ == "__main__":
    sys.exit(main(sys.argv))

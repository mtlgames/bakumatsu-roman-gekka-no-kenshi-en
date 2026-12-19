"""measure_boxes.py: width-gate stress builds (phase 5). Each case builds with --qa overrides that fill a box to
its full width, boots the string-viewer scene from a cold boot and keeps the proof shot in work/qa/shots/boxes/.

Boxes whose real scene the debug tool does not reach yet (FF02, FF09, FF0D) are drawn in the KGM viewer slot: the
box geometry comes only from the header code's EXE handler (docs/re/text.md "Boxes"), not from the scene.
The torture case puts every font glyph and double spaces into the win-quote box.

  python -X utf8 tools/measure_boxes.py [case ...]     # cases: ff02 ff09 ff0d torture torture2 (default: all)
Ends with a marker build in build/ again.
"""
import os
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(os.path.join(ROOT, "tools"))
from skill import SKILL  # noqa: E402

OUT = os.path.join(ROOT, "work", "qa", "measure")
SHOTS = os.path.join(ROOT, "work", "qa", "shots", "boxes")


def full(label, n):
    s = "<" + label
    return s + "." * (n - len(s) - 1) + ">"


# The win-quote box re-wraps at spaces into 3 lines of 31 cells (insert.wq_layout, D40): two torture strings
TORT = "\n".join(['!"#$%&\'()*+,-./0123456789:;<=>', "?@ABCDEFGHIJKLMNOPQRSTUVWXYZ[\\]",
                  "^_`abcdefghijklmnopqrstuvwxyz{|"])
TORT2 = "}~…—♪ |  a  b  c  d  e  f  gj"
CASES = {
    "ff02": ("story_00_kgm_v7", {"KGM.007": "[FF02][FF12]" + full("FF02 box 36 cells line 1", 36) + "\n"
                                 + full("line 2", 36)}),
    "ff09": ("story_00_kgm_v7", {"KGM.007": "[FF09][FF12]" + full("FF09 20 cells", 20) + "\n" + full("line 2", 20)}),
    "ff0d": ("story_00_kgm_v7", {"KGM.007": "[FF0D][FF12]" + full("FF0D 20 cells", 20) + "\n" + full("line 2", 20)}),
    "torture": ("story_00_winquote_v100", {"TEMP.100": "[FF04][FF14]" + TORT}),
    "torture2": ("story_00_winquote_v100", {"TEMP.100": "[FF04][FF14]" + TORT2}),
}


def run_case(name):
    scene, qa = CASES[name]
    args = [sys.executable, "-X", "utf8", os.path.join(ROOT, "tools", "build.py"), "--marker"]
    for k, v in qa.items():
        args += ["--qa", "%s=%s" % (k, v.replace("\n", "\\n"))]
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, name + ".build.log"), "w", encoding="utf-8") as f:
        if subprocess.call(args, cwd=ROOT, stdout=f, stderr=subprocess.STDOUT):
            return "build failed"
    tsv = os.path.join(OUT, "scenes_%s.tsv" % name)
    with open(os.path.join(ROOT, "tools", "debug", "scenes.tsv"), encoding="utf-8") as f:
        rows = [ln for ln in f if ln.split("\t")[0] == scene]
    with open(tsv, "w", encoding="utf-8") as f:
        f.writelines(rows)
    states = os.path.join(OUT, name)
    with open(os.path.join(OUT, name + ".regen.log"), "w", encoding="utf-8") as f:
        rc = subprocess.call([sys.executable, "-X", "utf8", os.path.join(SKILL, "scripts", "scene_states.py"), "regen",
                              tsv, "--rom", os.path.join(ROOT, "build", "gekka_en.cue"), "--warp",
                              os.path.join(ROOT, "tools", "debug", "warp.lua"), "--out", states, "--jobs", "1"],
                             cwd=ROOT, stdout=f, stderr=subprocess.STDOUT)
    if rc:
        return "scene run failed"
    os.makedirs(SHOTS, exist_ok=True)
    shutil.copy(os.path.join(states, scene + ".png"), os.path.join(SHOTS, name + ".png"))
    return "ok"


def main(argv):
    cases = argv[1:] or list(CASES)
    bad = 0
    for c in cases:
        r = run_case(c)
        print(c, r, flush=True)
        bad += r != "ok"
    subprocess.call([sys.executable, "-X", "utf8", os.path.join(ROOT, "tools", "build.py"), "--marker"], cwd=ROOT,
                    stdout=subprocess.DEVNULL)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))

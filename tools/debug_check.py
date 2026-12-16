"""Phase 2 check: the debug tool reaches every scene from a cold boot, and edited saves load.

  python -X utf8 tools/debug_check.py [--rom CUE] [--jobs N] [--resume]

1. Makes sure work/saves/base.mcd exists (a game-written card: tools/routes/save_base.txt), then writes the edited
   case work/saves/edit_4koma.mcd with tools/debug/save.py (4-koma mode on, checksum fixed).
2. Runs scene_states.py regen over tools/debug/scenes.tsv with tools/debug/warp.lua: every scene from a cold boot
   with its RAM flag and a proof shot (work/states/<scene>.png), plus the edited card booted with --sav and its
   4-koma byte (RAM 0x800718FE) checked. Includes the string-viewer scenes (*_v<N>: string N in the game's box).
Exits with scene_states.py's code (0 = every scene and save case passed).
"""
import argparse
import os
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(os.path.join(ROOT, "tools"))
from skill import SCRIPTS  # noqa: E402

CUE = os.path.join(ROOT, "rom", "Bakumatsu Roman - Gekka no Kenshi (Japan).cue")


def run(*args):
    print("+", " ".join(args), flush=True)
    return subprocess.call([sys.executable, "-X", "utf8", *args], cwd=ROOT)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rom", default=CUE)
    ap.add_argument("--jobs", default="6")
    ap.add_argument("--resume", action="store_true")
    a = ap.parse_args()
    saves = os.path.join(ROOT, "work", "saves")
    os.makedirs(saves, exist_ok=True)
    base = os.path.join(saves, "base.mcd")
    if not os.path.exists(base):
        out = os.path.join(ROOT, "work", "qa", "save_base")
        if run(os.path.join(SCRIPTS, "emu.py"), a.rom, "--out", out, "--route",
               os.path.join(ROOT, "tools", "routes", "save_base.txt")):
            sys.exit("could not write the base save")
        shutil.copy(os.path.join(out, "memcard1.mcd"), base)
    if run(os.path.join(ROOT, "tools", "debug", "save.py"), "set", base, os.path.join(saves, "edit_4koma.mcd"),
           "four_koma=1"):
        sys.exit("save.py failed (is base.mcd game-written?)")
    args = [os.path.join(SCRIPTS, "scene_states.py"), "regen", os.path.join(ROOT, "tools", "debug", "scenes.tsv"),
            "--rom", a.rom, "--warp", os.path.join(ROOT, "tools", "debug", "warp.lua"),
            "--out", os.path.join(ROOT, "work", "states"), "--jobs", a.jobs,
            "--sav-cases", os.path.join(saves, "edit_*.mcd").replace("\\", "/"), "--sav-flag", "800718FE=01",
            "--frames", "3000"]
    if a.resume:
        args.append("--resume")
    sys.exit(run(*args))


if __name__ == "__main__":
    main()

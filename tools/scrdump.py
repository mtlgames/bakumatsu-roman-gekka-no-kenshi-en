"""scrdump.py: dump RAM + VRAM of a screen from a savestate and list its on-screen sprites (graphics recon).

  python -X utf8 tools/scrdump.py STATE OUTDIR [--rom build/gekka_en.cue] [--frames 20] [--clut X,Y]..

Runs emu.py from STATE for --frames frames with tools/lua/dump_at.lua dumping at the last-but-one frame, then
tools/gpuprims.py over the RAM dump -> OUTDIR/sprites.txt (every on-screen sprite, or those with --clut).
VRAM dump: OUTDIR/*.vram.bin (tools/vramview.py), RAM: OUTDIR/ram_<n>.bin.
"""
import argparse
import glob
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(os.path.join(ROOT, "tools"))
from skill import SCRIPTS  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("state")
    ap.add_argument("out")
    ap.add_argument("--rom", default=os.path.join(ROOT, "build", "gekka_en.cue"))
    ap.add_argument("--frames", type=int, default=20)
    ap.add_argument("--clut", action="append", default=[])
    a = ap.parse_args()
    out = os.path.abspath(a.out)
    os.makedirs(out, exist_ok=True)
    n = a.frames - 2
    rel = os.path.relpath(out, ROOT).replace("\\", "/") + "/"
    log = open(os.path.join(out, "emu.log"), "w")
    rc = subprocess.call([sys.executable, "-X", "utf8", os.path.join(SCRIPTS, "emu.py"), a.rom, "--out", out,
                          "--state-in", os.path.abspath(a.state), "--frames", str(a.frames),
                          "--script", os.path.join(ROOT, "tools", "lua", "dump_at.lua"),
                          "--var", f"DUMP_FRAMES={{{n}}}", "--var", f"DUMP_DIR='{rel}'"],
                         cwd=ROOT, stdout=log, stderr=subprocess.STDOUT)
    log.close()
    if rc:
        sys.exit(f"emu.py exit {rc}, see {out}/emu.log")
    ram = os.path.join(out, f"ram_{n}.bin")
    if not os.path.exists(ram):
        sys.exit(f"no RAM dump {ram}")
    args = [sys.executable, "-X", "utf8", os.path.join(ROOT, "tools", "gpuprims.py"), ram]
    for c in a.clut:
        args += ["--clut", c]
    with open(os.path.join(out, "sprites.txt"), "w") as f:
        rc = subprocess.call(args, stdout=f)
    print(out, "vram:", [os.path.basename(p) for p in glob.glob(os.path.join(out, "**", "*vram*"), recursive=True)])
    sys.exit(rc)


if __name__ == "__main__":
    main()

"""Phase 0 check: the skill's doctor with --guard and the smoke command, runnable from any shell.

`python -X utf8 tools/doctor_check.py` -- no "$(...)" in the command itself, so a harness that runs it
without a POSIX shell (cmd.exe, plain exec) still finds doctor.py. The smoke command is run by doctor
through git's sh, so it keeps the documented "$(python tools/skill.py)" form.
"""
import os, subprocess, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from skill import SCRIPTS

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SMOKE = ('python -X utf8 "$(python tools/skill.py)/scripts/emu.py" '
         '"rom/Bakumatsu Roman - Gekka no Kenshi (Japan).cue" --out work/qa/smoke '
         '--route tools/routes/boot.txt --smoke')

if __name__ == "__main__":
    sys.exit(subprocess.run([sys.executable, "-X", "utf8", os.path.join(SCRIPTS, "doctor.py"), REPO,
                             "--guard", "--smoke", SMOKE], cwd=REPO).returncode)

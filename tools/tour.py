"""Phase-8 QA tour: cold-boot runs through tools/debug/warp.lua, sheets for the visual-QA gate, text coverage.

    python -X utf8 tools/tour.py flow   [--rom CUE] [--out work/qa/tour] [--only S ..] [--jobs 6] [--resume]
    python -X utf8 tools/tour.py story  [--rom CUE] [--out work/qa/tour] [--only 00 ..] [--jobs 6] [--resume]
    python -X utf8 tools/tour.py view   [--rom CUE] [--out work/qa/tour] [--ids TEMP.100 ..|--unshown] [--jobs 6]
    python -X utf8 tools/tour.py sheets [--out work/qa/tour]
    python -X utf8 tools/tour.py cover  [--out work/qa/tour]       -> work/qa/cover (textcover.py input), exit 1 if
                                                                       any string unshown (minus docs/text_unshown.tsv)

flow:  every scene of tools/debug/scenes.tsv except the string-viewer ones (*_v<N>): shots every 30 frames, kept
       from 150 frames before the scene flag last held to the end of the run. Run dirs OUT/_run/flow/<scene>.
story: each selectable character's whole story with no stage jump (warp scene storyq_<id>, KO on, NOSTOP): every
       stage's battle dialogue (B00-B0B), the win quotes, MSR/MSB/KGM cutscenes, the ending and credits.
       tools/lua/pageshot.lua shoots every distinct text page and logs the string ids it shows ("TEXT B02_0.003").
       Run dirs OUT/_run/story/storyq_<id>.
view:  the string viewer (warp scene <scene>_v<N>) for strings the story runs did not show: one cold boot per id,
       its pages shot by pageshot.lua (PS_CYCLE). Run dirs OUT/_run/view/<id>.
sheets: OUT/<kind>/<name>/sheet*.png from the run dirs (flow: frames, --changed 0.02; story and view: pages),
       2 columns of 6 frames at 1x: under 900 px wide, so vqa.py zooms them 2x (3-column 1x sheets came back
       "unreadable at sheet scale"). JP twins: run the same on the original into
       work/qa/tour_jp (vqa.py --jp pairs same-id sheets).
cover: TEMP_g01 / MSD_g01 count with their g00 twin (byte-identical strings, `same_as` in script/).
A run is skipped with --resume when its dir has a final.png newer than the ROM.
"""
import argparse
import glob
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(os.path.join(ROOT, "tools"))
from skill import SCRIPTS  # noqa: E402

EMU = os.path.join(SCRIPTS, "emu.py")
SHEET = os.path.join(SCRIPTS, "sheet.py")
WARP = os.path.join(ROOT, "tools", "debug", "warp.lua")
PAGESHOT = os.path.join(ROOT, "tools", "lua", "pageshot.lua")
SCENES = os.path.join(ROOT, "tools", "debug", "scenes.tsv")
CUE = os.path.join(ROOT, "build", "gekka_en.cue")
STORY_IDS = ["00", "01", "02", "03", "04", "05", "06", "07", "08", "09", "10", "11"]
STORY_FRAMES = 84000
# string viewer: the scene whose overlay holds each table, and the nth flag hit where its text comes up
VIEW_SCENE = {"TEMP": ("story_00_winquote", 2), "KGM": ("story_00_kgm", 1), "MSD": ("story_00_win", 1)}
for _i, _e in enumerate(["E00", "E01", "E02", "E03", "E04", "E05", "E06", "E07", "E08", "E09", "E0A", "E0B"]):
    VIEW_SCENE[_e] = ("story_%02d_ending" % _i, 1)
for _e, _x in zip(["E0C", "E0D", "E0F", "E10", "E14", "E16", "E1B"], ["55", "56", "57", "58", "59", "5A", "5B"]):
    VIEW_SCENE[_e] = ("ending_" + _x, 1)


def scenes():
    out = {}
    for line in open(SCENES, encoding="utf-8"):
        if line.startswith("#") or not line.strip():
            continue
        f = line.rstrip("\n").split("\t")
        addr, val = f[1].split("=")
        out[f[0]] = (int(addr, 16), int(val, 16), int(f[2]) if len(f) > 2 and f[2] else 3000)
    return out


def fresh(d, rom):
    p = os.path.join(d, "final.png")
    b = rom[:-4] + ".bin" if rom.endswith(".cue") else rom
    return os.path.exists(p) and os.path.getmtime(p) > os.path.getmtime(b if os.path.exists(b) else rom)


def emu(rom, out, frames, vars_, extra=(), every=None):
    if os.path.isdir(out):
        shutil.rmtree(out)
    args = [sys.executable, "-X", "utf8", EMU, rom, "--out", out, "--script", WARP, *extra, "--frames", str(frames),
            "--stall", "240"]
    if every:
        args += ["--shot-every", str(every)]
    for k, v in vars_.items():
        args += ["--var", "%s=%s" % (k, v)]
    log = out + ".log"
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(log, "w", encoding="utf-8") as fh:
        rc = subprocess.call(args, cwd=ROOT, stdout=fh, stderr=subprocess.STDOUT)
    return rc


def pool(jobs, items, fn):
    bad = []
    with ThreadPoolExecutor(jobs) as ex:
        for name, rc in ex.map(lambda it: (it, fn(it)), items):
            print("%-28s %s" % (name, "ok" if rc == 0 else "exit %s" % rc), flush=True)
            if rc:
                bad.append(name)
    return bad


def cmd_flow(a):
    sc = scenes()
    names = [s for s in sc if not re.search(r"_v\d+$", s)]
    if a.only:
        names = [s for s in names if s in a.only]
    base = os.path.join(a.out, "_run", "flow")

    def one(s):
        d = os.path.join(base, s)
        if a.resume and fresh(d, a.rom):
            return 0
        addr, val, frames = sc[s]
        return emu(a.rom, d, frames + 300, {"SCENE": "'%s'" % s, "SCENE_FLAG": hex(addr), "SCENE_VAL": hex(val)},
                   every=30)
    return 1 if pool(a.jobs, names, one) else 0


def cmd_story(a):
    ids = a.only or STORY_IDS
    base = os.path.join(a.out, "_run", "story")

    def one(i):
        d = os.path.join(base, "storyq_" + i)
        if a.resume and fresh(d, a.rom):
            return 0
        return emu(a.rom, d, STORY_FRAMES, {"SCENE": "'storyq_%s'" % i, "NOSTOP": 1, "PS_MAX": 600,
                                             "PS_AFTER": 400000}, extra=["--script", PAGESHOT])
    return 1 if pool(a.jobs, ids, one) else 0


def shown_ids(out):
    ids = set()
    for log in glob.glob(os.path.join(out, "_run", "*", "*", "log.txt")):
        for line in open(log, encoding="utf-8", errors="replace"):
            if line.startswith("TEXT "):
                ids.add(line.split()[1])
    for i in list(ids):
        t, n = i.rsplit(".", 1)
        if t in ("TEMP", "MSD"):
            ids.add("%s_g01.%s" % (t, n))
        elif t in ("TEMP_g01", "MSD_g01"):
            ids.add("%s.%s" % (t[:-4], n))
    return ids


B_OVL = {"B00": 0x1A, "B01": 0x1B, "B02": 0x1C, "B03": 0x1D, "B04": 0x1E, "B05": 0x1F, "B06": 0x20, "B07": 0x21,
         "B0B": 0x25}


def b_route(out, table):
    """A story run that showed `table` (B??_k): (character id, frame of its first page there)."""
    for log in sorted(glob.glob(os.path.join(out, "_run", "story", "storyq_*", "log.txt"))):
        frame = None
        for line in open(log, encoding="utf-8", errors="replace"):
            m = re.match(r"PAGE \d+ frame (\d+) sig \S+ ids (\S*)", line)
            if m and any(x.rsplit(".", 1)[0] == table for x in m.group(2).split(",") if x):
                frame = int(m.group(1))
                break
        if frame:
            return os.path.basename(os.path.dirname(log))[-2:], frame
    return None


def all_ids():
    ids = []
    for f in sorted(glob.glob(os.path.join(ROOT, "script", "*.json"))):
        d = json.load(open(f, encoding="utf-8"))
        ids += [s["id"] for s in d["strings"]]
    return ids


def cmd_view(a):
    sc = scenes()
    ids = a.ids or []
    if a.unshown:
        seen = shown_ids(a.out)
        ids = [i for i in all_ids() if i not in seen and (i.rsplit(".", 1)[0] in VIEW_SCENE or i[:3] in B_OVL)]
    base = os.path.join(a.out, "_run", "view")

    def one(i):
        t, n = i.rsplit(".", 1)
        d = os.path.join(base, i)
        if a.resume and fresh(d, a.rom):
            return 0
        if t[:3] in B_OVL:  # battle dialogue: the story run that reached it, viewer on that stage's overlay
            r = b_route(a.out, t)
            if not r:
                print(i, "no story run shows", t)
                return 1
            ovl = B_OVL[t[:3]]
            return emu(a.rom, d, r[1] + 4000, {"SCENE": "'storyq_%s'" % r[0], "NOSTOP": 1, "VIEW": int(n),
                                                "VIEW_ID": hex(ovl), "VIEW_TAB": 2 if t.endswith("_1") else 1,
                                                "SCENE_FLAG": "0x800C10E8", "SCENE_VAL": hex(ovl), "PS_CYCLE": 1,
                                                "PS_MAX": 8, "PS_AFTER": 2400, "PS_ID": "'%s'" % i},
                       extra=["--script", PAGESHOT])
        scene, nth = VIEW_SCENE[t]
        addr, val, frames = sc[scene]
        # NOSTOP: the warp's own stop (flag + settle) came before long win quotes finished drawing; pageshot.lua
        # ends the run once the page comes round again
        return emu(a.rom, d, frames + 2500, {"SCENE": "'%s_v%d'" % (scene, int(n)), "NOSTOP": 1,
                                              "SCENE_FLAG": hex(addr),
                                              "SCENE_VAL": hex(val), "PS_NTH": nth, "PS_CYCLE": 1, "PS_MAX": 8,
                                              "PS_AFTER": 2400, "PS_ID": "'%s'" % i}, extra=["--script", PAGESHOT])
    print(len(ids), "ids")
    return 1 if pool(a.jobs, ids, one) else 0


def sheet(srcs, out, extra=()):
    if not srcs:
        return
    os.makedirs(os.path.dirname(out), exist_ok=True)
    for old in glob.glob(os.path.join(os.path.dirname(out), "sheet*.png")):
        os.remove(old)
    tmp = None
    if sum(len(s) + 1 for s in srcs) > 20000:
        # Windows caps a command line at 32767 chars (TEMP's viewer pages run past it): pass one dir of copies
        tmp = tempfile.mkdtemp(prefix="tour_sheet_")
        for k, s in enumerate(srcs):
            shutil.copy(s, os.path.join(tmp, "f%06d.png" % k))
        srcs = [tmp]
    subprocess.call([sys.executable, "-X", "utf8", SHEET, *srcs, "--cols", "2", "--max", "6", "--div", "1",
                     "--out", out, *extra], cwd=ROOT, stdout=subprocess.DEVNULL)
    if tmp:
        shutil.rmtree(tmp)


def last_ok(log):
    f = None
    for line in open(log, encoding="utf-8", errors="replace"):
        m = re.match(r"SCENE_OK \S+ frame (\d+)", line)
        if m:
            f = int(m.group(1))
    return f


def fix_raw_pages(out):
    """Runs from before pageshot.lua named its shots .png left raw PCSX dumps named page_NN: convert them."""
    sys.path.append(SCRIPTS)
    from emu import to_png
    for p in glob.glob(os.path.join(out, "_run", "*", "*", "page_[0-9][0-9]")):
        os.replace(p, p + ".psx")
        to_png(p + ".psx")
        if os.path.exists(p + ".png") and os.path.exists(p + ".psx"):
            os.remove(p + ".psx")


def cmd_sheets(a):
    fix_raw_pages(a.out)
    for d in sorted(glob.glob(os.path.join(a.out, "_run", "flow", "*"))):
        if not os.path.isdir(d) or not os.path.exists(os.path.join(d, "log.txt")):
            continue
        f = last_ok(os.path.join(d, "log.txt")) or 0
        sheet([d], os.path.join(a.out, "flow", os.path.basename(d), "sheet.png"),
              ["--from", str(max(0, f - 150)), "--changed", "0.02"])
    for d in sorted(glob.glob(os.path.join(a.out, "_run", "story", "*"))):
        pages = sorted(glob.glob(os.path.join(d, "page_*.png")))
        sheet(pages, os.path.join(a.out, "story", os.path.basename(d), "sheet.png"))
    # viewer pages: one sheet per table, every id's pages in id order
    by_table = {}
    for d in sorted(glob.glob(os.path.join(a.out, "_run", "view", "*"))):
        by_table.setdefault(os.path.basename(d).rsplit(".", 1)[0], []).extend(
            sorted(glob.glob(os.path.join(d, "page_*.png"))))
    for t, pages in by_table.items():
        sheet(pages, os.path.join(a.out, "view", t, "sheet.png"))
    return 0


def cmd_cover(a):
    cover = os.path.join(ROOT, "work", "qa", "cover")
    if os.path.isdir(cover):
        shutil.rmtree(cover)
    os.makedirs(cover)
    ids = all_ids()
    code = {i: "%06X" % (k + 1) for k, i in enumerate(ids)}
    with open(os.path.join(cover, "strings.tsv"), "w", encoding="utf-8", newline="\n") as fh:
        for i in ids:
            fh.write("%s\t%s\n" % (i, code[i]))
    seen = shown_ids(a.out)
    with open(os.path.join(cover, "log.txt"), "w", encoding="utf-8", newline="\n") as fh:
        for i in sorted(seen):
            if i in code:
                fh.write("TEXT %s\n" % code[i])
    print("%d of %d strings shown" % (len([i for i in ids if i in seen]), len(ids)))
    args = [sys.executable, "-X", "utf8", os.path.join(SCRIPTS, "textcover.py"), cover,
            os.path.join(cover, "strings.tsv")]
    waive = os.path.join(ROOT, "docs", "text_unshown.tsv")
    if os.path.exists(waive):
        args += ["--waive", waive]
    return subprocess.call(args, cwd=ROOT)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["flow", "story", "view", "sheets", "cover"])
    ap.add_argument("--rom", default=CUE)
    ap.add_argument("--out", default=os.path.join(ROOT, "work", "qa", "tour"))
    ap.add_argument("--only", nargs="+")
    ap.add_argument("--ids", nargs="+")
    ap.add_argument("--unshown", action="store_true")
    ap.add_argument("--jobs", type=int, default=6)
    ap.add_argument("--resume", action="store_true")
    a = ap.parse_args()
    a.rom = os.path.abspath(a.rom)
    a.out = os.path.abspath(a.out)
    sys.exit({"flow": cmd_flow, "story": cmd_story, "view": cmd_view, "sheets": cmd_sheets,
              "cover": cmd_cover}[a.cmd](a))


if __name__ == "__main__":
    main()

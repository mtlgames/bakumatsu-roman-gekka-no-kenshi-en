"""build.py: original disc -> build/gekka_en.bin (Track 1) + build/gekka_en (Track 2).bin + build/gekka_en.cue.

Steps (docs/re/disc.md):
  1. tools/check_rom.py: refuse a dump that isn't the one in rom.sha1.
  2. Unpack once: dumpsxiso -> work/disc/tree + work/disc/layout.xml (relative -x, so the layout names the
     pristine tree, never an absolute path), then tools/ovl.py unpack -> work/ovl/GKK, work/ovl/GAL.
  3. Repack GKKOVLCD/GALOVLCD (tools/ovl.py pack) into build/<stem>/ from the edit dirs in front of work/ovl.
  4. Write build/<stem>/layout.xml: the dumped layout with the tree read from work/disc/tree and every
     rebuilt file given its own source=, then mkpsxiso it.
  5. Split mkpsxiso's single image at Track 2's INDEX 00 into two track files like the dump, and write a cue.

  python -X utf8 tools/build.py              # the translated build (no edit dirs yet: same bytes as the dump)
  python -X utf8 tools/build.py --identity   # unedited repack into build/identity/, exit 1 unless every
                                             # track is byte-identical to the dump (phase 3 check)
"""
import argparse
import hashlib
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import check_rom  # noqa: E402
import ovl  # noqa: E402

CUE = ROOT / "rom" / "Bakumatsu Roman - Gekka no Kenshi (Japan).cue"
MKPSXISO = ROOT / "tools" / "mkpsxiso" / "mkpsxiso-2.30-win64"
DISC = ROOT / "work" / "disc"
OVL = ROOT / "work" / "ovl"
ARCHIVES = {"GKKOVLCD": "GKK", "GALOVLCD": "GAL"}
SECTOR_RAW = 2352


def exe(name):
    for cand in (MKPSXISO / (name + ".exe"), MKPSXISO / name):
        if cand.is_file():
            return str(cand)
    sys.exit(f"{name} missing: python -X utf8 \"$(python tools/skill.py)/scripts/fetch_emu.py\" mkpsxiso")


def run(cmd, log):
    with open(log, "w", encoding="utf-8") as f:
        r = subprocess.run(cmd, cwd=ROOT, stdout=f, stderr=subprocess.STDOUT)
    if r.returncode:
        sys.exit(f"{Path(cmd[0]).name} failed ({r.returncode}), see {log}")


def unpack():
    """work/disc and work/ovl, made once from the checked dump."""
    if not (DISC / "layout.xml").is_file():
        DISC.mkdir(parents=True, exist_ok=True)
        run([exe("dumpsxiso"), "-x", "work/disc/tree", "-s", "work/disc/layout.xml", str(CUE.relative_to(ROOT))],
            DISC / "dumpsxiso.log")
    for arc, sub in ARCHIVES.items():
        if not (OVL / sub).is_dir():
            ovl.main(["ovl.py", "unpack", str(DISC / "tree" / arc), str(OVL / sub)])


def layout(out_dir, overrides):
    """The dumped layout, rooted at work/disc/tree, with overrides {iso name: file in out_dir}."""
    xml = (DISC / "layout.xml").read_text(encoding="utf-8")
    tree = Path(os.path.relpath(DISC / "tree", out_dir)).as_posix()  # mkpsxiso resolves from the XML's folder
    xml = xml.replace('source="tree"', f'source="{tree}"')
    xml = xml.replace('file="tree/', f'file="{tree}/').replace('source="tree/', f'source="{tree}/')
    for name, path in overrides.items():
        pat = re.compile(r'(<file name="%s")' % re.escape(name))
        xml, n = pat.subn(r'\1 source="%s"' % path, xml)
        if n != 1:
            sys.exit(f"layout: {name} found {n} times")
    (out_dir / "layout.xml").write_text(xml, encoding="utf-8")


def msf(s):
    m, sec, f = (int(x) for x in s.split(":"))
    return (m * 60 + sec) * 75 + f


def split(image, cue, stem, out_dir):
    """mkpsxiso image -> <stem>.bin (Track 1) + <stem> (Track 2).bin + <stem>.cue, laid out like the dump."""
    text = cue.read_text(encoding="utf-8")
    m = re.search(r"TRACK 02 AUDIO\s+INDEX 00 (\d+:\d+:\d+)\s+INDEX 01 (\d+:\d+:\d+)", text)
    if not m:
        sys.exit(f"{cue}: no Track 2 pregap")
    cut = msf(m.group(1)) * SECTOR_RAW
    pregap = msf(m.group(2)) - msf(m.group(1))
    t1, t2 = out_dir / f"{stem}.bin", out_dir / f"{stem} (Track 2).bin"
    with open(image, "rb") as src:
        with open(t1, "wb") as f:
            left = cut
            while left:
                buf = src.read(min(left, 1 << 24))
                if not buf:
                    sys.exit("image shorter than Track 1")
                f.write(buf)
                left -= len(buf)
        with open(t2, "wb") as f:
            shutil.copyfileobj(src, f, 1 << 24)
    image.unlink()
    cue.unlink()
    (out_dir / f"{stem}.cue").write_text(
        f'FILE "{t1.name}" BINARY\n  TRACK 01 MODE2/2352\n    INDEX 01 00:00:00\n'
        f'FILE "{t2.name}" BINARY\n  TRACK 02 AUDIO\n    INDEX 00 00:00:00\n'
        f'    INDEX 01 00:{pregap // 75:02d}:{pregap % 75:02d}\n', encoding="utf-8")
    return t1, t2


def build(out_dir, stem, edit_dirs=()):
    check_rom.check()
    unpack()
    out_dir.mkdir(parents=True, exist_ok=True)
    overrides = {}
    for arc, sub in ARCHIVES.items():
        dirs = [str(Path(d) / sub) for d in edit_dirs] + [str(OVL / sub)]
        ovl.pack(str(DISC / "tree" / arc), dirs, str(out_dir / arc))
        overrides[arc + ".BIN"] = arc + ".BIN"
        overrides[arc + ".IDX"] = arc + ".IDX"
    for d in edit_dirs:
        exe_edit = Path(d) / "SLPM_861.18"
        if exe_edit.is_file():
            overrides["SLPM_861.18"] = Path(os.path.relpath(exe_edit, out_dir)).as_posix()
            break
    layout(out_dir, overrides)
    image, cue = out_dir / "image.bin", out_dir / "image.cue"
    run([exe("mkpsxiso"), "-y", "-o", str(image), "-c", str(cue), str(out_dir / "layout.xml")],
        out_dir / "mkpsxiso.log")
    return split(image, cue, stem, out_dir)


def sha1(path):
    with open(path, "rb") as f:
        return hashlib.file_digest(f, "sha1").hexdigest()


def dump_hashes():
    """{track number: sha1} from rom.sha1."""
    out = {}
    for line in (ROOT / "rom.sha1").read_text(encoding="utf-8").splitlines():
        m = re.match(r"([0-9a-f]{40})\s+\*?.*\(Track (\d)\)\.bin$", line.strip())
        if m:
            out[int(m.group(2))] = m.group(1)
    return out


def identity():
    """Unedited unpack -> repack -> mkpsxiso; 0 when both tracks match the dump byte for byte."""
    out = ROOT / "build" / "identity"
    t1, t2 = build(out, "identity")
    want = dump_hashes()
    ok = True
    for n, path in ((1, t1), (2, t2)):
        got = sha1(path)
        same = got == want[n]
        ok &= same
        print(f"Track {n}: {got} {'identical' if same else 'DIFFERS from ' + want[n]}")
    return ok


def make_edit(edit, mode="en", qa=None):
    """Every edit step into the directory `edit` (wiped first): the changed EXE and overlay entries.
    work/ must be unpacked (unpack())."""
    import insert
    shutil.rmtree(edit, ignore_errors=True)  # no stale overlay from an earlier text or graphics run
    insert.run(mode, qa or {}, out_dir=str(edit))
    import gfx
    gfx.apply(gfx.SRC, str(edit))  # redrawn graphics text (gfx/out/*/*.png) over the text build's files
    import gtile
    gtile.apply(str(edit))  # redrawn tile-set images (gfx/out/*/TS_*.png, gfx/gtiles.tsv): PSEL style panel..
    import gfx_neogeo
    gfx_neogeo.apply(str(edit))  # draw offsets of the arcade's English battle calls (gfx/neogeo_frames.tsv, D34)
    import menurec
    menurec.apply(str(edit))  # word-piece records re-pointed at the English pieces (gfx/menurec.tsv)
    import comicplate
    comicplate.apply(str(edit))  # 4-koma viewer: title / author plates sized to the English strips
    import bioscroll
    bioscroll.apply(str(edit))  # Character Biographies: scroll limits for the English line counts (gfx/profiles.tsv)
    import mcmsg
    mcmsg.apply(str(edit))  # memory-card messages re-pointed at the English fragments (gfx/mcmsgs.tsv)
    import cmdlist
    cmdlist.apply(str(edit))  # command-list strings re-pointed at the English cells (gfx/cmdlist.tsv)
    import titlelogo
    titlelogo.apply(str(edit))  # G1 title logo: the official English logo (gfx/out/titlelogo, gfx/titlelogo_cells.tsv)
    import subs
    subs.apply(str(edit))  # voice subtitles: engine in the EXE, cues from script/voice.tsv; last, it grows the EXE


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--identity", action="store_true", help="unedited repack; exit 1 unless byte-identical")
    ap.add_argument("--marker", action="store_true", help="marker build: every string -> its id + filler")
    ap.add_argument("--qa", action="append", default=[], help="ID=text: override one string (stress lines)")
    a = ap.parse_args()
    if a.identity:
        ok = identity()
        print("identity build: " + ("identical" if ok else "FAILED"))
        return 0 if ok else 1
    import insert
    unpack()
    qa = dict(q.split("=", 1) for q in a.qa)
    make_edit(insert.EDIT, "marker" if a.marker else "en", {k: v.replace("\\n", "\n") for k, v in qa.items()})
    import romcheck
    bad, lines = romcheck.run(insert.EDIT)  # no step wrote outside the ranges it owns
    print(lines[-1])
    if bad:
        print("\n".join(lines[:-1]))
        return 1
    t1, t2 = build(ROOT / "build", "gekka_en", [insert.EDIT])
    print(f"{t1.relative_to(ROOT)} {sha1(t1)}")
    print(f"{t2.relative_to(ROOT)} {sha1(t2)}")
    print(f"{(ROOT / 'build' / 'gekka_en.cue').relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

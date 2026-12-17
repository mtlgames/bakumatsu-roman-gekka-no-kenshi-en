"""Disc audio: survey and export of the XA ADPCM in XA/*.XA and STR/*.STR.

  python -X utf8 tools/voice_xa.py survey            sectors per file / channel / submode / coding
  python -X utf8 tools/voice_xa.py export OUTDIR [NAME...]   one .wav per file, channel and clip

The unpacked files (work/disc/tree) hold 2336-byte sectors: 8 subheader bytes (file, channel, submode,
coding, twice) and 2328 data bytes. A clip ends at a sector whose submode has the EOR or EOF bit.
Export hands each clip's sectors to ffmpeg's psxstr demuxer as 2352-byte sectors (sync + header added).
Output names: STEM_cCC_NNN_sSSSSSS.wav (channel, clip number, first sector in the file).
"""
import argparse
import collections
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TREE = ROOT / "work/disc/tree"
SEC = 2336
SYNC = b"\0" + b"\xff" * 10 + b"\0"
AUDIO, EOR, EOF = 0x04, 0x01, 0x80


def files(names):
    all_files = sorted((TREE / "XA").glob("*.XA")) + sorted((TREE / "STR").glob("*.STR"))
    # SNK_LOGO.STR is plain 2048-byte data sectors: video only, no XA audio.
    return [f for f in all_files if (not names or f.stem in names) and f.stat().st_size % SEC == 0]


def sectors(path):
    data = path.read_bytes()
    for i in range(len(data) // SEC):
        yield i, data[i * SEC:(i + 1) * SEC]


def clips(path):
    """[(channel, number, first sector, last sector, coding, [sector bytes])] in start order."""
    open_, out, count = {}, [], collections.Counter()
    for i, s in sectors(path):
        if not s[2] & AUDIO:
            continue
        key = (s[0], s[1])
        clip = open_.get(key)
        if clip is None:
            clip = open_[key] = [s[1], count[key], i, i, s[3], []]
            count[key] += 1
            out.append(clip)
        clip[3] = i
        clip[5].append(s)
        if s[2] & (EOR | EOF):
            del open_[key]
    return out


def survey(names):
    for f in files(names):
        kinds = collections.Counter((s[1], s[2], s[3]) for _, s in sectors(f))
        print(f"{f.name}: {f.stat().st_size // SEC} sectors, rest {f.stat().st_size % SEC}")
        for (ch, sub, cod), n in sorted(kinds.items()):
            print(f"  ch {ch:2} submode {sub:02x} coding {cod:02x}: {n}")


def wav(clip, out):
    # One file number and channel 0 for every sector: ffmpeg keys its streams on the channel.
    raw = bytearray()
    for n, s in enumerate(clip[5]):
        raw += SYNC + bytes([0, 2 + n // 4500, (n // 75) % 60, 2])
        raw += bytes([1, 0, s[2], s[3]]) * 2 + s[8:]
    tmp = out.with_suffix(".str")
    tmp.write_bytes(raw)
    r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "psxstr", "-i", str(tmp), str(out)],
                       capture_output=True, text=True)
    tmp.unlink()
    if r.returncode or not out.exists():
        sys.exit(f"{out.name}: ffmpeg failed: {r.stderr.strip()[:400]}")


def export(outdir, names):
    outdir.mkdir(parents=True, exist_ok=True)
    total = 0
    for f in files(names):
        found = clips(f)
        for c in found:
            wav(c, outdir / f"{f.stem}_c{c[0]:02}_{c[1]:03}_s{c[2]:06}.wav")
        total += len(found)
        print(f"{f.name}: {len(found)} clips")
    print(f"{total} clips in {outdir}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["survey", "export"])
    ap.add_argument("args", nargs="*")
    a = ap.parse_args()
    if a.cmd == "survey":
        survey(a.args)
    else:
        if not a.args:
            ap.error("export needs OUTDIR")
        export(Path(a.args[0]), a.args[1:])


if __name__ == "__main__":
    main()

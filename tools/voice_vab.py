"""SPU sample banks (VAB, 'pBAV') inside the GKK overlays: list and export every sample as .wav.

  python -X utf8 tools/voice_vab.py list [ENTRY...]             bank, program, tone, sample, note, centre, rate, seconds
  python -X utf8 tools/voice_vab.py export OUTDIR [ENTRY...]    NNN_NAME_vVVV.wav per sample

ENTRY = archive entry number (036 = V000). The rate is the pitch the sample has when its tone's lowest note is
played (44100 * 2^((note - centre - fine/128)/12)); tools/voice_vab.py prints it so odd ones stand out.
"""
import argparse
import struct
import sys
import wave
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
GKK = ROOT / "work/ovl/GKK"
FILTERS = ((0, 0), (60, 0), (115, -52), (98, -55), (122, -60))


def banks(entries):
    for f in sorted(GKK.glob("*_g00_*.bin")):
        if entries and f.name[:3] not in entries:
            continue
        data = f.read_bytes()
        at = data.find(b"pBAV")
        if at >= 0:
            yield f.name[:3], data[4:8].decode("latin1").strip("\0"), data[at:]


def parse(vab):
    """({sample number: [(program, tone, low note, centre, fine)]}, [sample bytes]) - samples count from 1."""
    ps, _, vs = struct.unpack_from("<HHH", vab, 0x12)
    tones = {}
    slot = 0
    for p in range(128):
        count = vab[0x20 + p * 16]
        if not count:
            continue
        for t in range(16):
            o = 0x820 + slot * 0x200 + t * 0x20
            vag = struct.unpack_from("<H", vab, o + 0x16)[0]
            if t < count and 0 < vag <= vs:
                tones.setdefault(vag, []).append((p, t, vab[o + 6], vab[o + 4], vab[o + 5]))
        slot += 1
    if slot != ps:
        sys.exit(f"{slot} programs found, header says {ps}")
    table = 0x820 + ps * 0x200
    sizes = [v * 8 for v in struct.unpack_from("<256H", vab, table)]
    at, out = table + 0x200, []
    for n in range(vs + 1):
        if n:
            out.append(vab[at:at + sizes[n]])
        at += sizes[n]
    return tones, out


def decode(raw):
    out, h1, h2 = [], 0, 0
    for i in range(0, len(raw) - 15, 16):
        shift, filt = raw[i] & 15, raw[i] >> 4
        f0, f1 = FILTERS[min(filt, 4)]
        for b in raw[i + 2:i + 16]:
            for nib in (b & 15, b >> 4):
                s = (nib - 16 if nib > 7 else nib) << 12
                v = (s >> min(shift, 12)) + ((h1 * f0 + h2 * f1 + 32) >> 6)
                v = max(-32768, min(32767, v))
                h2, h1 = h1, v
                out.append(v)
        if raw[i + 1] & 1:
            break
    return np.array(out, np.int16)


def rate(tone):
    _, _, note, centre, fine = tone
    return 44100 * 2 ** ((note - centre - fine / 128) / 12)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["list", "export"])
    ap.add_argument("args", nargs="*")
    a = ap.parse_args()
    outdir = Path(a.args.pop(0)) if a.cmd == "export" else None
    if outdir:
        outdir.mkdir(parents=True, exist_ok=True)
    for num, name, vab in banks(a.args):
        tones, samples = parse(vab)
        for n, raw in enumerate(samples, 1):
            use = tones.get(n, [])
            hz = round(rate(use[0])) if use else 22050
            secs = len(raw) // 16 * 28 / hz
            print(num, name, f"v{n:03}", f"{secs:.2f}s", hz, " ".join(":".join(map(str, u)) for u in use[:3]))
            if outdir:
                pcm = decode(raw)
                with wave.open(str(outdir / f"{num}_{name}_v{n:03}.wav"), "wb") as w:
                    w.setnchannels(1)
                    w.setsampwidth(2)
                    w.setframerate(min(max(hz, 4000), 48000))
                    w.writeframes(pcm.tobytes())


if __name__ == "__main__":
    main()

"""Voice subtitles: script/voice.tsv -> the resident engine (asm/subs.asm) in the EXE and the movie scripts in MOVI.

  python -X utf8 tools/subs.py check            cue order, width, lines, reading speed; exit 1 on an error
  python -X utf8 tools/subs.py preview OUT.png [CLIP...]    the cues drawn with the subtitle font

voice.tsv columns: clip, start, end, who, note, jp, en
  clip   a movie (KAEDE), an XA track (xa43) or a sample bank (V000, names as tools/voice_vab.py list prints them)
  start  seconds; for a bank: the sample number, or 19+20 for a line the game plays as two samples in a row
  end    seconds; for a bank: empty (the samples' length and a bit)
  who    speaker; the colour comes from COLOURS
  en     "\\n" = line break. Empty = no subtitle (a shout, noise: say so in note)
Engine, hooks, RAM and VRAM: docs/re/voice.md. build.py runs apply() after the text steps.
"""
import argparse
import collections
import struct
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.append(str(ROOT / "tools"))

TSV = ROOT / "script/voice.tsv"
ASM = ROOT / "asm/subs.asm"
FONT = ROOT / "fonts/en8x16.txt"
EXE = "SLPM_861.18"
MOVI = "GKK/097_g00_80.bin"
EXE_BASE, EXE_END = 0x8000F800, 0x80072000
MOVI_BASE, MOVI_LIMIT = 0x800DAB18, 0x8016BD54
MOVIES, MOVIE_COUNT = 0x800E2D0C, 17    # {name, first, soft end, end} x 17
XA_TABLE = 0x80066F78                   # 12 bytes a track
RESIDENT, RESIDENT_END = 0x801FCF90, 0x801FEC00
HOOKS = [  # file, address of the jal, its old target, new target (label in subs.asm)
    (EXE, 0x8001BEA8, 0x8001C920, "tick"),
    (EXE, 0x8004FB18, 0x8004FC08, "on_sound"),
    (EXE, 0x8004FB04, 0x8004FBC8, "on_later"),
    (MOVI, 0x800DD3C8, 0x8005D2AC, "on_frame"),
]
SOUND_IDS, SOUND_COUNT = 0x8006D54C, 0x76A      # {tone, bank} per sound id
BANK_FILES = 0x8006E420                 # {archive entry, the same for the other memory layout} per bank number
# Aka-Tanuki's and Kojiroh's banks have no ids: the game plays them with the ids of the characters they are built on.
BORROWED = {0x10: 4, 0x11: 6}
HZ = 15                                 # cue clock: the movies' frame rate
WIDTH, LINES = 254, 2                   # pixels a line (a 256-pixel texture), lines a cue
BATTLE_WIDTH = 214                      # between the two style emblems
BIO_MOVIES = 14                         # movies 0-13 play on the biography page (asm/subs.asm)
MAX_CPS = 22                            # characters a second before the check complains
FIRST, SPECIAL = 0x1E, {"—": 0x1E, "♪": 0x1F, "…": 0x7F}
COLOURS = {"Akari": 1, "Narrator": 2}
FONT_ROWS = 13
SPACE = 3


def jal(target):
    return 0x0C000000 | (target >> 2 & 0x3FFFFFF)


# ---------------------------------------------------------------- font
def font():
    """{char: (width, [13 rows of bits, bit 7 = leftmost pixel])}, strokes moved to the left edge."""
    raw, cur = {}, None
    for line in FONT.read_text(encoding="utf-8").splitlines():
        if line.startswith("@ "):
            cur = line[2:]
            raw[cur] = []
        elif cur is not None and line and set(line) <= set(".#"):
            raw[cur].append(line)
    out = {" ": (SPACE, [0] * FONT_ROWS)}
    for ch, rows in raw.items():
        if not any("#" in r for r in rows):
            continue
        rows = rows + [""] * (FONT_ROWS - len(rows))
        left = min(r.index("#") for r in rows if "#" in r)
        width = max(len(r.rstrip(".")) for r in rows) - left
        bits = [sum(0x80 >> (x - left) for x, p in enumerate(r) if p == "#") for r in rows]
        if width > 6 or len(rows) > FONT_ROWS:
            raise SystemExit(f"font: {ch!r} is {width} x {len(rows)}, the engine holds 6 x {FONT_ROWS}")
        out[ch] = (width, bits)
    return out


def font_bin(glyphs):
    back = {v: k for k, v in SPECIAL.items()}
    out = bytearray()
    for code in range(FIRST, 0x80):
        width, rows = glyphs.get(back.get(code, chr(code)), (SPACE, [0] * FONT_ROWS))
        rows = list(rows)
        rows[0] |= width & 3
        rows[1] |= width >> 2
        out += bytes(rows)
    return bytes(out)


def width(line, glyphs):
    return 1 + sum(glyphs[c][0] + 1 for c in line)


# ---------------------------------------------------------------- source
Cue = collections.namedtuple("Cue", "row clip start end who note jp en")


def load():
    rows = TSV.read_text(encoding="utf-8").splitlines()
    cues = []
    for n, line in enumerate(rows[1:], 2):
        if not line.strip() or line.startswith("#"):
            continue
        col = line.split("\t")
        if len(col) != 7:
            raise SystemExit(f"voice.tsv:{n}: {len(col)} columns, expected 7")
        cues.append(Cue(n, *col[:6], col[6].replace("\\n", "\n")))
    return cues


def movie_ids():
    """{movie number: file stem} from the game's own table."""
    data = (ROOT / "work/ovl" / MOVI).read_bytes()
    out = {}
    for i in range(MOVIE_COUNT):
        at = struct.unpack_from("<I", data, MOVIES - MOVI_BASE + 16 * i)[0] - MOVI_BASE
        out[i] = data[at:data.index(b"\0", at)].decode("ascii").split("\\")[-1].split(".")[0]
    return out


def is_bank(clip):
    return clip.startswith("V")


def bank_samples():
    """{bank name: (bank number or None, [(seconds, {tones that play it}) of sample 1, 2, ..])}. The number comes from
    the game's table: it is not always the one in the name (V002 is bank 3, V003 bank 2)."""
    import voice_vab
    data = (ROOT / "work/disc/tree" / EXE).read_bytes()
    number = {}
    for bank in range(0x24):
        number.setdefault(data[BANK_FILES - EXE_BASE + 2 * bank], bank)
    out = {}
    for entry, name, vab in voice_vab.banks([]):
        tones, samples = voice_vab.parse(vab)
        out[name.strip()] = number.get(int(entry)), [
            (len(raw) // 16 * 28 / (voice_vab.rate(tones[n][0]) if n in tones else 22050),
             {p * 16 + t for p, t, *_ in tones.get(n, [])}) for n, raw in enumerate(samples, 1)]
    return out


def playable():
    """{(bank number, tone)} some sound id plays"""
    data = (ROOT / "work/disc/tree" / EXE).read_bytes()
    at = SOUND_IDS - EXE_BASE
    out = {(data[at + 2 * i + 1], data[at + 2 * i]) for i in range(SOUND_COUNT)}
    return out | {(bank, t) for bank, base in BORROWED.items() for b, t in out if b == base}


def samples_of(cue):
    return [int(n) for n in cue.start.split("+")]


def seconds_of(cue, banks):
    """How long a bank line stays after one of its samples starts; longer if a second one follows (0.4 s pauses)."""
    parts = [banks[cue.clip][1][n - 1][0] for n in samples_of(cue)]
    return max(1.4, sum(parts) + (0.7 if len(parts) == 1 else 1.2))


def keys_of(cue, banks, played):
    """What on_sound looks for: bank number << 8 | tone."""
    bank, samples = banks[cue.clip]
    return [bank << 8 | t for n in samples_of(cue) for t in sorted(samples[n - 1][1]) if (bank, t) in played]


def problems(cues):
    """(errors, warnings)"""
    glyphs, names = font(), set(movie_ids().values())
    page = {name for n, name in movie_ids().items() if n < BIO_MOVIES}
    banks, played = bank_samples(), playable()
    err, warn = [], []
    last = {}
    for c in cues:
        at = f"voice.tsv:{c.row} {c.clip} {c.start}"
        if is_bank(c.clip):
            if c.clip not in banks or max(samples_of(c)) > len(banks[c.clip][1]):
                err.append(f"{at}: no such sample")
                continue
            for n in samples_of(c):
                if n in last.setdefault(c.clip, set()):
                    err.append(f"{at}: sample {n} is listed twice")
                last[c.clip].add(n)
            keys = keys_of(c, banks, played)
            if c.en and not keys:
                err.append(f"{at}: no sound id plays it")
            if 0 in keys:
                err.append(f"{at}: bank 0 tone 0 is the engine's end mark")
            secs = seconds_of(c, banks)
        else:
            if c.clip not in names and not c.clip.startswith("xa"):
                err.append(f"{at}: unknown clip")
            a, b = float(c.start), float(c.end)
            secs = b - a
            if a < last.get(c.clip, 0) or secs <= 0:
                err.append(f"{at}: starts before the previous cue ends, or ends before it starts")
            last[c.clip] = b
        if not c.en:
            if not c.note:
                err.append(f"{at}: no English and no note saying why")
            continue
        missing = {ch for ch in c.en if ch != "\n" and ch not in glyphs}
        if missing:
            err.append(f"{at}: no glyph for {''.join(sorted(missing))}")
            continue
        lines = c.en.split("\n")
        if len(lines) > LINES:
            err.append(f"{at}: {len(lines)} lines")
        if c.clip in page and len(lines) > 1:
            err.append(f"{at}: the biography page has room for one line, under the name plate")
        fit = BATTLE_WIDTH if is_bank(c.clip) else WIDTH
        for line in lines:
            if width(line, glyphs) > fit:
                err.append(f"{at}: {width(line, glyphs)} px, {fit} fit: {line}")
        if len(c.en) / secs > MAX_CPS:
            warn.append(f"{at}: {len(c.en) / secs:.0f} characters a second: {c.en!r}")
    return err, warn


# ---------------------------------------------------------------- text
def encode(cue):
    colour = COLOURS.get(cue.who, 0)
    out = bytearray()
    for line in cue.en.split("\n"):
        if out:
            out.append(0x0A)
        if colour:
            out.append(colour)
        out += bytes(SPECIAL.get(ch, ord(ch)) for ch in line)
    return bytes(out)


def train(texts, size=128):
    """Byte-pair codes for the resident texts: [(a, b)], code 0x80 + index. Control codes never join a pair."""
    work, pairs = [list(t) for t in texts], []
    while len(pairs) < size:
        count = collections.Counter(p for t in work for p in zip(t, t[1:]) if min(p) >= FIRST)
        if not count:
            break
        pair, n = max(count.items(), key=lambda kv: (kv[1], kv[0]))
        if n < 3:
            break
        pairs.append(pair)
        work = [join(t, pair, 0x7F + len(pairs)) for t in work]
    return pairs


def join(text, pair, code):
    out, i = [], 0
    while i < len(text):
        if tuple(text[i:i + 2]) == pair:
            out.append(code)
            i += 2
        else:
            out.append(text[i])
            i += 1
    return out


def squeeze(text, pairs):
    text = list(text)
    for n, pair in enumerate(pairs):
        text = join(text, pair, 0x80 + n)
    return bytes(text) + b"\0"


def record(a, b, text):
    if len(text) + 5 > 255:
        raise SystemExit(f"cue text too long: {len(text)} bytes")
    return struct.pack("<HHB", a, b, len(text) + 5) + text


def frames(seconds):
    return round(float(seconds) * HZ)


def script(cues, pairs):
    """One movie's or track's cue list."""
    return b"".join(record(frames(c.start), frames(c.end), squeeze(encode(c), pairs))
                    for c in cues if c.en) + b"\xff\xff\xff\xff\x05"


# ---------------------------------------------------------------- build
def assemble(out, defs, parts):
    """Assemble asm/subs.asm in `out`; returns {label: address}."""
    out.mkdir(parents=True, exist_ok=True)
    for name, blob in parts.items():
        (out / name).write_bytes(blob)
    (out / "subs_defs.inc").write_text("".join(f"{k} equ 0x{v:08X}\n" for k, v in defs.items()), encoding="ascii")
    armips = next((ROOT / "tools/armips").rglob("armips.exe" if sys.platform == "win32" else "armips"))
    r = subprocess.run([str(armips), str(ASM), "-root", str(out), "-sym2", "subs.sym"], capture_output=True, text=True)
    if r.returncode:
        raise SystemExit("armips: " + (r.stdout + r.stderr).strip())
    labels = {}
    for line in (out / "subs.sym").read_text(encoding="latin1").splitlines():
        col = line.split()
        if len(col) >= 2 and not col[1].startswith(("@", ".")):
            labels[col[1].split(",")[0]] = int(col[0], 16)
    return labels


def movi_block(cues, pairs, at):
    """(bytes appended to MOVI at address `at`: 17 script pointers, then the scripts; {xa track: address})"""
    by_clip = collections.defaultdict(list)
    for c in cues:
        by_clip[c.clip].append(c)
    body, where = bytearray(), {}
    for clip, rows in by_clip.items():
        if is_bank(clip) or clip in RESIDENT_TRACKS or not any(c.en for c in rows):
            continue
        where[clip] = at + 4 * MOVIE_COUNT + len(body)
        body += script(rows, pairs)
    table = b"".join(struct.pack("<I", where.get(name, 0)) for _, name in sorted(movie_ids().items()))
    return table + bytes(body), where


RESIDENT_TRACKS = ("xa31", "xa38")      # played outside MOVI


def apply(edit):
    cues = load()
    err, _ = problems(cues)
    if err:
        raise SystemExit("\n".join(err))
    edit = Path(edit)
    glyphs = font()
    sounds = [c for c in cues if is_bank(c.clip) and c.en]
    resident = sounds + [c for c in cues if c.clip in RESIDENT_TRACKS and c.en]
    pairs = train([encode(c) for c in resident])

    def source(rel):
        for p in (edit / rel, ROOT / "work/ovl" / rel, ROOT / "work/disc/tree" / rel):
            if p.is_file():
                return bytearray(p.read_bytes())
        raise SystemExit(f"no {rel}")

    movi = source(MOVI)
    movi += bytes(-len(movi) % 16)
    movie_dir = MOVI_BASE + len(movi)
    block, where = movi_block(cues, pairs, movie_dir)
    movi += block
    if MOVI_BASE + len(movi) > MOVI_LIMIT:
        raise SystemExit("MOVI would run into the next overlay group")

    snd, banks, played = bytearray(), bank_samples(), playable()
    by_text = {}
    for c in sounds:
        by_text.setdefault((c.en, c.who in COLOURS and c.who), []).append(c)
    for rows in by_text.values():
        keys = [(k, frames(seconds_of(c, banks))) for c in rows for k in keys_of(c, banks, played)]
        for k, hold in keys[:-1]:
            snd += record(k, hold, b"")
        snd += record(*keys[-1], squeeze(encode(rows[0]), pairs))
    snd += bytes(5)
    scripts = {t: script([c for c in cues if c.clip == t], pairs) for t in RESIDENT_TRACKS
               if any(c.clip == t and c.en for c in cues)}
    # tracks.bin sits before sounds.bin, whose address the first pass gives
    names = sorted(scripts) + sorted(t for t in where if t.startswith("xa"))
    parts = {
        "font.bin": font_bin(glyphs),
        "bpe.bin": b"".join(bytes(p) for p in pairs).ljust(256, b"\0"),
        "sounds.bin": bytes(snd) + b"".join(scripts[t] for t in sorted(scripts)),
        "tracks.bin": bytes(8 * len(names) + 4),
    }
    defs = {"MOVIE_DIR": movie_dir, "RESIDENT": RESIDENT, "RESIDENT_END": RESIDENT_END,
            "ENTRY": struct.unpack_from("<I", source(EXE), 0x10)[0]}
    out = edit.parent / "subs"
    labels = assemble(out, defs, parts)
    at = labels["sounds"] + len(snd)
    for t in sorted(scripts):
        where[t] = at
        at += len(scripts[t])
    parts["tracks.bin"] = b"".join(struct.pack("<II", XA_TABLE + 12 * int(t[2:]), where[t]) for t in names) + bytes(4)
    labels = assemble(out, defs, parts)

    exe = source(EXE)
    if len(exe) != EXE_END - EXE_BASE:
        raise SystemExit(f"EXE is {len(exe)} bytes: grown twice?")
    boot = (out / "boot.bin").read_bytes() + (out / "resident.bin").read_bytes()
    boot += bytes(-len(boot) % 0x800)
    exe += boot
    struct.pack_into("<I", exe, 0x10, labels["boot"])
    struct.pack_into("<I", exe, 0x1C, len(exe) - 0x800)
    images = {EXE: (exe, EXE_BASE), MOVI: (movi, MOVI_BASE)}
    for rel, addr, old, label in HOOKS:
        data, base = images[rel]
        found = struct.unpack_from("<I", data, addr - base)[0]
        if found != jal(old):
            raise SystemExit(f"hook {addr:08X}: found {found:08X}, expected {jal(old):08X}")
        struct.pack_into("<I", data, addr - base, jal(labels[label]))
    for rel, (data, _) in images.items():
        p = edit / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(data)
    used = labels["block_end"] - RESIDENT
    print(f"subs: {sum(bool(c.en) for c in cues)} cues; resident {used} of {RESIDENT_END - RESIDENT} bytes, "
          f"MOVI +{len(block)}, EXE +{len(boot)}")
    return labels


def spans():
    """romcheck: {file: [(start, end, why)]} of the original bytes this step may change."""
    out = {EXE: [(0x10, 0x14, "subs entry point"), (0x1C, 0x20, "subs EXE size")]}
    for rel, addr, _, label in HOOKS:
        o = addr - (EXE_BASE if rel == EXE else MOVI_BASE)
        out.setdefault(rel, []).append((o, o + 4, "subs hook " + label))
    return out


def preview(path, clips):
    import numpy as np
    from PIL import Image
    glyphs = font()
    cues = [c for c in load() if c.en and (not clips or c.clip in clips)]
    img = np.full((34 * len(cues) + 4, 264), 96, np.uint8)
    for i, c in enumerate(cues):
        for k, line in enumerate(c.en.split("\n")):
            x, y = 132 - width(line, glyphs) // 2, 4 + i * 34 + k * 15
            for ch in line:
                w, rows = glyphs[ch]
                for r, bits in enumerate(rows):
                    for b in range(w):
                        if bits & 0x80 >> b:
                            box = img[y + r - 1:y + r + 2, x + b - 1:x + b + 2]
                            box[box != 255] = 0
                            img[y + r, x + b] = 255
                x += w + 1
    Image.fromarray(img).resize((528, img.shape[0] * 2), 0).save(path)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["check", "preview"])
    ap.add_argument("args", nargs="*")
    a = ap.parse_args()
    if a.cmd == "preview":
        preview(a.args[0], a.args[1:])
        return 0
    cues = load()
    err, warn = problems(cues)
    for w in warn:
        print("warning:", w)
    for e in err:
        print("ERROR:", e)
    print(f"voice.tsv: {len(cues)} rows, {sum(bool(c.en) for c in cues)} subtitled, {len(err)} errors, {len(warn)} warnings")
    return 1 if err else 0


if __name__ == "__main__":
    sys.exit(main())

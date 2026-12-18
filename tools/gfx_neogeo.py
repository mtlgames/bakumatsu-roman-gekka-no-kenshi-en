"""gfx_neogeo.py: the official English lettering of the Neo Geo version (The Last Blade, MAME set `lastblad`,
rom/lastblad.zip) put in place of our own redraws (D34). docs/re/graphics.md "Neo Geo English lettering".

The PS1 port uses the arcade art pixel for pixel, palette indices included, and its layout records are the
arcade's (id, mode, cols, rows, palette, tiles, column masks). The battle overlay even keeps the arcade's
per-frame draw offsets for the English words (213 frame table, FRAMES below), though the PS1 dropped their art.
So each English word is copied from the arcade ROMs onto its own arcade grid, as the TS_ image of the PS1 record it
replaces (gfx/gtiles.tsv `@CxR` gives the PS1 record that size), and the PS1 frame takes the English frame's offset:

  battle calls (gfx/out/g13battle): 真剣|勝負 -> Re|ady, 最終|決戦 -> Fi|nal, 斬 -> Slash, 決 -> Victory,
      時間切れ -> Time Up, 引き分け -> Draw, 完全勝利 -> Great
  player select style emblems (gfx/out/g8emblem): 力 -> Power, 技 -> Speed (same 3x3 grid, no frame entry)
  battle-HUD style badges (gfx/out/g8emblem, the INIT sheet TIM): 力 / 技 and their Max-gauge forms -> the arcade
      fix-layer Power / Speed badges (HUD below)
  player-select style panels: the arcade's English panels -> gfx/src/neogeo, for their small emblem (PANELS below)

The arcade's English version keeps 一閃, 相殺 and 一本目..五本目 in kanji: those stay our own redraws
(gfx/g13battle.tsv). A word may sit a few px off its arcade grid to fit the PS1 record's tiles; its frame offset
is moved back by the same amount, so it lands where the arcade draws it.

    python -X utf8 tools/gfx_neogeo.py            # -> gfx/out/<group>/TS_*.png, gfx/neogeo_frames.tsv
    python -X utf8 tools/gfx_neogeo.py --sheet    # also every arcade layout record of the table, work/gfx/neogeo
Build step: apply(edit) writes the frame offsets of gfx/neogeo_frames.tsv into the battle overlay.
"""
import hashlib
import os
import struct
import sys
import zipfile

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(os.path.join(ROOT, "tools"))
import gfxtext  # noqa: E402
import gtile  # noqa: E402

ZIP = os.path.join(ROOT, "rom", "lastblad.zip")
SHA1 = {  # the arcade files this tool reads (MAME lastblad, 234-*)
    "234-p2.sp2": "1ff31c0b0f4f9ddbedaf4bcf927faaae81892ec7",
    "234-c3.c3": "e3cf9133784bef2c8f1bfe45f277ccf82cc6f6a1",
    "234-c4.c4": "78a50233bcd19e92c7b6f7ee1a53417d9db21f6a",
    "234-c5.c5": "0c59057183b5279b747e73213b4cd3c6d7ad9eb1",
    "234-c6.c6": "55df9cc128eb0f00856de3996c946e3efe8f09a5",
    "234-s1.s1": "995de272f572fd08d909d3d0af4251b9957b3640",
}
C34_FIRST = 0x20000  # sprite tile number of the first tile in 234-c3 / c4 (c1 / c2 hold 0x20000 tiles; c5 / c6 follow)
TABLE = (0x1AF590, 0x1B0600)  # P2 (big-endian) span of the battle-lettering / select layout records
WORK = os.path.join(ROOT, "work", "gfx", "neogeo")
FRAMES_TSV = os.path.join(ROOT, "gfx", "neogeo_frames.tsv")

# Battle overlay frame table: per frame id an 8-byte entry `u16 id, s16 dx, s16 dy, u16 0` (the sprite's top-left
# relative to its object's position); entry of id f at FRAME_TABLE + 8 * (f - FRAME0). The ids follow the arcade's
# record order (0x214 真剣, 0x215 勝負, 0x216 Re, 0x217 ady, ...), seen in RAM on the lettering objects.
FRAME_FILE = "213_g04_F6"
FRAME_TABLE, FRAME0 = 0x18E00, 0x20F

# (group, PS1 image, arcade record (P2 offset), PS1 frame id, arcade English frame id, tile budget or None)
JOBS = [
    ("g13battle", "TS_213_g04_F6_1524_start1", 0x1AF644, 0x214, 0x216, None),   # 真剣 -> Re
    ("g13battle", "TS_213_g04_F6_1524_start2", 0x1AF652, 0x215, 0x217, None),   # 勝負 -> ady
    ("g13battle", "TS_213_g04_F6_1524_final1", 0x1AF680, 0x218, 0x21A, None),   # 最終 -> Fi
    ("g13battle", "TS_213_g04_F6_1524_final2", 0x1AF68E, 0x219, 0x21B, None),   # 決戦 -> nal
    # 斬's record lends its last 2 tiles (768, 769) to Victory (gtiles.tsv `+768,769`): 26 of its 28 left
    ("g13battle", "TS_213_g04_F6_1524_zan", 0x1AF6D2, 0x21C, 0x21F, 26),        # 斬 -> Slash
    ("g13battle", "TS_213_g04_F6_1524_ketsu", 0x1AF6E6, 0x21D, 0x220, None),    # 決 -> Victory
    ("g13battle", "TS_213_g04_F6_1524_timeup", 0x1AF9EC, 0x230, 0x238, None),   # 時間切れ -> Time Up
    ("g13battle", "TS_213_g04_F6_1524_draw", 0x1AFA12, 0x231, 0x239, None),     # 引き分け -> Draw
    ("g13battle", "TS_213_g04_F6_1524_perfect", 0x1AFA32, 0x23A, 0x23B, None),  # 完全勝利 -> Great
    ("g8emblem", "TS_019_g00_13_67E48_epower", 0x1B01C0, None, None, None),     # 力 -> Power
    ("g8emblem", "TS_019_g00_13_67E48_espeed", 0x1B01CE, None, None, None),     # 技 -> Speed
]

# Battle-HUD style badge beside each power gauge: 8x8 sprites of the INIT sheet GKK_096 0x4C, which holds the
# arcade fix ROM (234-s1) tiles; from row 7 on, sheet cell (u, v) is fix tile 0xD9F + v / 8 * 32 + u / 8 (rows 0-6
# are the port's own arrangement, so a cell there is named by that formula too: it is where the sprite reads).
# Each badge is a shared top row (fix 0xF40 0xF41, or 0xF4E 0xF4F at Max for 力) over 4x3 tiles; the arcade stores
# each English badge right after its kanji one. (PS1 cells as fix tile numbers, the arcade English tiles):
HUD_TIM = "GKK_096_g00_7F_00004C"
HUD_GROUP = "g8emblem"
HUD = [
    (0xF42, range(0xF68, 0xF74)),  # 力 -> Power (italic)
    (0xF50, range(0xF5C, 0xF68)),  # 力 at Max gauge -> Power (upright, white)
    (0xF74, range(0xF80, 0xF8C)),  # 技 -> Speed (italic)
    # 技 at Max gauge (fix 0xDC9.., kept at sheet cells "0xE18") -> Speed (upright, white). The ROM holds only 11
    # tiles of it (0xDE0 is other art): its bottom-right rim corner is upright Power's 0xF67, whose left neighbour
    # 0xF66 equals Speed's 0xDDF.
    (0xE18, list(range(0xDD5, 0xDE0)) + [0xF67]),
]
HUD_FIX0 = 0xD9F

# Player-select style panels (emblem + description, set 0x72558, gfx/out/g8style): P2 tilemaps of (u16 tile low word,
# u16 attr = palette << 8 | tile bits 16-19 << 4 | vflip 2 | hflip 1), 3 tiles a column, 16 columns: columns 0-7
# the Japanese panel (the PS1's), 8-15 the English one ("Power  The Ultimate Attack Mode!!",
# "Speed  The Offensive Orgy Mode!!"). The user keeps the arcade's small emblem but our description text (D34):
# the English panels' emblems go to gfx/src/neogeo/<name>_emblem.png, and gfx/g8style.tsv draws our text, then pastes the
# emblem from there (gfxtext `src`). The header map 剣質選択 / "Ability Select" (0x38782E / 0x387922) is wider
# than the PS1's 4-tile header record, so the header stays ours.
PANEL_SRC = os.path.join(ROOT, "gfx", "src", "neogeo")
PANELS = [  # (group, PS1 image, P2 map offset)
    ("g8style", "TS_019_g00_13_72558_power", 0x387A2E),
    ("g8style", "TS_019_g00_13_72558_speed", 0x387AEE),
]


def load():
    """(P2 bytes big-endian, C3/C4 tiles as (n, 16, 16) uint8)."""
    if not os.path.exists(ZIP):
        raise SystemExit(f"gfx_neogeo: {os.path.relpath(ZIP, ROOT)} missing (MAME set lastblad)")
    z = zipfile.ZipFile(ZIP)
    data = {}
    for name, want in SHA1.items():
        b = z.read(name)
        got = hashlib.sha1(b).hexdigest()
        if got != want:
            raise SystemExit(f"gfx_neogeo: {name} SHA-1 {got}, expected {want}")
        data[name] = b
    p2 = np.frombuffer(data["234-p2.sp2"], np.uint8).reshape(-1, 2)[:, ::-1].tobytes()
    t = np.concatenate([sprite_tiles(data[a], data[b]) for a, b in (("234-c3.c3", "234-c4.c4"),
                                                                     ("234-c5.c5", "234-c6.c6"))])
    return p2, t, fix_tiles(data["234-s1.s1"])


def sprite_tiles(odd, even):
    """A C-ROM pair as (n, 16, 16) uint8: 64 bytes a tile per ROM, bitplanes 0-1 in the odd ROM, 2-3 in the even
    one, bit 0 = the left pixel; quadrants right-top, right-bottom, left-top, left-bottom."""
    c1 = np.frombuffer(odd, np.uint8).reshape(-1, 4, 8, 2)
    c2 = np.frombuffer(even, np.uint8).reshape(-1, 4, 8, 2)
    bits = np.arange(8)
    px = np.zeros(c1.shape[:3] + (8,), np.uint8)
    for i, p in enumerate((c1[..., 0], c1[..., 1], c2[..., 0], c2[..., 1])):
        px |= (((p[..., None] >> bits) & 1) << i).astype(np.uint8)
    t = np.zeros((len(px), 16, 16), np.uint8)
    t[:, 0:8, 8:16], t[:, 8:16, 8:16], t[:, 0:8, 0:8], t[:, 8:16, 0:8] = px[:, 0], px[:, 1], px[:, 2], px[:, 3]
    return t


def fix_tiles(b):
    """Fix ROM as (n, 8, 8) uint8: 32 bytes a tile, byte groups 0x10 / 0x18 / 0x00 / 0x08 hold pixel columns 0-1 /
    2-3 / 4-5 / 6-7 of rows 0-7, low nibble = the left pixel."""
    d = np.frombuffer(b, np.uint8).reshape(-1, 32)
    out = np.zeros((len(d), 8, 8), np.uint8)
    for pair, g in enumerate((0x10, 0x18, 0x00, 0x08)):
        out[:, :, 2 * pair] = d[:, g:g + 8] & 15
        out[:, :, 2 * pair + 1] = d[:, g:g + 8] >> 4
    return out


def hud(fx):
    """The battle-HUD badges: each PS1 kanji badge's 12 cells take the arcade English badge's 12 fix tiles."""
    jp, pal, _ = gfxtext.load(HUD_TIM)
    en = jp.copy()
    for cell0, tiles in HUD:
        for i, t in enumerate(tiles):
            k = cell0 + i - HUD_FIX0
            u, v = k % 32 * 8, k // 32 * 8
            en[v:v + 8, u:u + 8] = fx[t]
    out = os.path.join(ROOT, "gfx", "out", HUD_GROUP, HUD_TIM + ".png")
    gfxtext.save(en, pal, out)
    gfxtext.save(jp, pal, os.path.join(WORK, HUD_TIM + ".jp.png"))
    print(f"{HUD_TIM}: {len(HUD)} badges, {12 * len(HUD)} cells")


def record(d, o):
    """Arcade layout record at P2 offset o: id, mode, cols, rows, u16 palette, then
    mode 0 / 1: u32 first tile, a u16 (0) / u8 (1) slot mask per column (MSB = top row), tiles consecutive;
    mode 3: u16 bank field, a u16 tile per slot (0 = blank);
    mode 7 / 8: u16 bank field, masks u16 / u8, then a u16 tile per filled slot;
    mode 9 / 10: u8 high byte + u8 bank field, masks u16 / u8, then a u8 tile (low byte) per filled slot.
    Slots column-major. Returns dict(cols, rows, slots [(col, row)], tiles, end)."""
    mode, cols, rows = d[o + 1], d[o + 2], d[o + 3]
    if mode not in (0, 1, 3, 7, 8, 9, 10) or not (1 <= cols <= 32 and 1 <= rows <= 32):
        return None
    if mode == 3:
        bank, p, slots, tiles = (d[o + 7] >> 4) << 16, o + 8, [], []
        for c in range(cols):
            for r in range(rows):
                w = struct.unpack_from(">H", d, p)[0]
                p += 2
                if w:
                    slots.append((c, r))
                    tiles.append(bank + w)
        return dict(cols=cols, rows=rows, slots=slots, tiles=tiles, end=p)
    wide = mode in (0, 7, 9)
    if mode in (0, 1):
        t0, p = struct.unpack_from(">I", d, o + 6)[0], o + 10
    else:
        hi, bank, p = d[o + 6], (d[o + 7] >> 4) << 16, o + 8
    masks = []
    for _ in range(cols):
        masks.append(struct.unpack_from(">H", d, p)[0] if wide else d[p])
        p += 2 if wide else 1
    p += p & 1
    nb = 16 if wide else 8
    slots = [(c, r) for c, m in enumerate(masks) for r in range(rows) if m >> (nb - 1 - r) & 1]
    if mode in (0, 1):
        tiles = [t0 + i for i in range(len(slots))]
    elif mode in (7, 8):
        tiles = [bank + struct.unpack_from(">H", d, p + 2 * i)[0] for i in range(len(slots))]
        p += 2 * len(slots)
    else:
        tiles = [bank + (hi << 8) + d[p + i] for i in range(len(slots))]
        p += len(slots) + (len(slots) & 1)
    return dict(cols=cols, rows=rows, slots=slots, tiles=tiles, end=p)


def render(d, t, o):
    r = record(d, o)
    a = np.zeros((16 * r["rows"], 16 * r["cols"]), np.uint8)
    for (c, rr), k in zip(r["slots"], r["tiles"]):
        a[16 * rr:16 * rr + 16, 16 * c:16 * c + 16] = t[k - C34_FIRST]
    return a


def tile_map(d, t, o, cols, rows, first_col=0):
    """Columns first_col.. of a P2 tilemap of (tile, attr) word pairs, `rows` tiles a column, as an image."""
    a = np.zeros((16 * rows, 16 * cols), np.uint8)
    for c in range(cols):
        for r in range(rows):
            tile, attr = struct.unpack_from(">HH", d, o + 4 * ((first_col + c) * rows + r))
            if not tile:
                continue
            x = t[(tile | (attr >> 4 & 0xF) << 16) - C34_FIRST]
            if attr & 1:
                x = x[:, ::-1]
            if attr & 2:
                x = x[::-1]
            a[16 * r:16 * r + 16, 16 * c:16 * c + 16] = x
    return a


def tiles_used(a):
    h, w = a.shape
    return int(a.reshape(h // 16, 16, w // 16, 16).any(axis=(1, 3)).sum())


def fit(a, budget):
    """Shift the image a (inside its own grid) by the smallest (sx, sy) that needs at most `budget` tiles.
    Returns (shifted image, sx, sy)."""
    ys, xs = np.nonzero(a)
    h, w = a.shape
    best = None
    for sy in range(-int(ys.min()), h - int(ys.max())):
        for sx in range(-int(xs.min()), w - int(xs.max())):
            b = np.roll(np.roll(a, sy, 0), sx, 1)
            if tiles_used(b) <= budget and (best is None or sx * sx + sy * sy < best[0]):
                best = (sx * sx + sy * sy, b, sx, sy)
    if best is None:
        raise SystemExit(f"gfx_neogeo: a {w}x{h} image fits no shift in {budget} tiles")
    return best[1:]


def ps1_record(name):
    """(original JP image, its record's tile count, the gtiles layout's size (cols, rows), tiles it may borrow)."""
    jp, _ = gtile.image(name)
    lay = gtile.specs()[name][0]
    stem, _ = gtile.where(name)
    buf = open(os.path.join(gtile.OVL, stem + ".bin"), "rb").read()
    g = gtile.grid_parse(buf, gtile.grid_off(lay)[0])
    return jp, sum(1 for s in g["slots"] if s), gtile.grid_dims(lay) or (g["cols"], g["rows"]), len(gtile.grid_off(lay)[1])


def frame_entry(buf, f):
    o = FRAME_TABLE + 8 * (f - FRAME0)
    fid, dx, dy = struct.unpack_from("<Hhh", buf, o)
    if fid != f:
        raise SystemExit(f"gfx_neogeo: frame table entry {o:#x} holds id {fid:#x}, not {f:#x}")
    return o, dx, dy


def save(a, name, group, jp):
    clut = gtile.specs()[name][1]
    pal = [c for rgb in gtile.clut_rgb(clut) for c in rgb]
    out = os.path.join(ROOT, "gfx", "out", group, name + ".png")
    im = Image.fromarray(a, "P")
    im.putpalette(pal)
    im.save(out)
    h = max(a.shape[0], jp.shape[0])
    c = np.zeros((h, jp.shape[1] + 4 + a.shape[1]), np.uint8)
    c[:jp.shape[0], :jp.shape[1]] = jp
    c[:a.shape[0], jp.shape[1] + 4:] = a
    ci = Image.fromarray(c, "P")
    ci.putpalette(pal)
    ci.convert("RGB").resize((c.shape[1] * 3, h * 3), Image.NEAREST).save(os.path.join(WORK, name + ".cmp.png"))


def main():
    os.makedirs(WORK, exist_ok=True)
    d, t, fx = load()
    hud(fx)
    for _, name, o in PANELS:
        jp, _ = gtile.image(name)
        if tile_map(d, t, o, 8, 3).tobytes() != jp.tobytes():
            raise SystemExit(f"gfx_neogeo: {name}: the P2 map at {o:#x} is not the PS1's Japanese panel")
        en = tile_map(d, t, o, 8, 3, 8)
        ink = en.any(axis=0)
        gap = next(x for x in range(ink.argmax(), en.shape[1]) if not ink[x])  # first blank column after the emblem
        en[:, gap:] = 0  # the emblem alone: the arcade's line right of it is not used
        im = Image.fromarray(en, "P")
        im.putpalette([c for rgb in gtile.clut_rgb(gtile.specs()[name][1]) for c in rgb])
        os.makedirs(PANEL_SRC, exist_ok=True)
        im.save(os.path.join(PANEL_SRC, name + "_emblem.png"))
        print(f"{name}: emblem (x < {gap}) of P2 map {o:#x} -> {os.path.relpath(PANEL_SRC, ROOT)}")
    if "--sheet" in sys.argv:
        o = TABLE[0]
        while o < TABLE[1]:
            r = record(d, o)
            if not r:
                break
            if r["tiles"] and all(C34_FIRST <= k < C34_FIRST + len(t) for k in r["tiles"]):
                Image.fromarray((render(d, t, o) * 17).astype(np.uint8)).save(os.path.join(WORK, f"rec_{o:06X}.png"))
            o = r["end"]
        print(f"records up to P2 {o:#x} -> {os.path.relpath(WORK, ROOT)}")
    ovl = open(os.path.join(gtile.OVL, FRAME_FILE + ".bin"), "rb").read()
    rows = ["file\toffset\tframe\tdx\tdy\tnote"]
    for group, name, rec, frame, en_frame, budget in JOBS:
        a = render(d, t, rec)
        jp, n, dims, extra = ps1_record(name)
        if (a.shape[1] // 16, a.shape[0] // 16) != tuple(dims):
            raise SystemExit(f"gfx_neogeo: {name}: arcade grid {a.shape[1] // 16}x{a.shape[0] // 16}, gfx/gtiles.tsv "
                             f"gives {dims[0]}x{dims[1]}")
        a, sx, sy = fit(a, budget or n + extra)
        save(a, name, group, jp)
        note = f"{name}: {tiles_used(a)} tiles"
        if frame is not None:
            o, jdx, jdy = frame_entry(ovl, frame)
            _, edx, edy = frame_entry(ovl, en_frame)
            rows.append(f"{FRAME_FILE}\t{o:#x}\t{frame:#x}\t{edx - sx}\t{edy - sy}\t{name[19:]}: was {jdx},{jdy}; "
                        f"arcade English frame {en_frame:#x} {edx},{edy}, image shifted {sx},{sy}")
            note += f", frame {frame:#x} offset {edx - sx},{edy - sy} (was {jdx},{jdy})"
        print(note)
    with open(FRAMES_TSV, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(rows) + "\n")
    print(f"-> {os.path.relpath(FRAMES_TSV, ROOT)}")
    return 0


def frames():
    """Rows of gfx/neogeo_frames.tsv: (file stem, entry offset, frame id, dx, dy)."""
    out = []
    for ln in open(FRAMES_TSV, encoding="utf-8").read().splitlines()[1:]:
        if ln.strip() and not ln.startswith("#"):
            fn, off, fr, dx, dy = ln.split("\t")[:5]
            out.append((fn, int(off, 0), int(fr, 0), int(dx), int(dy)))
    return out


def apply(edit):
    """Build step: the frame offsets of gfx/neogeo_frames.tsv into the battle overlay under edit/GKK."""
    files = {}
    for fn, off, fr, dx, dy in frames():
        path = os.path.join(edit, "GKK", fn + ".bin")
        if fn not in files:
            files[fn] = bytearray(open(path if os.path.exists(path) else os.path.join(gtile.OVL, fn + ".bin"),
                                       "rb").read())
        if struct.unpack_from("<H", files[fn], off)[0] != fr:
            raise SystemExit(f"gfx_neogeo: {fn} {off:#x} is not frame {fr:#x}")
        struct.pack_into("<hh", files[fn], off + 2, dx, dy)
    for fn, b in files.items():
        with open(os.path.join(edit, "GKK", fn + ".bin"), "wb") as f:
            f.write(b)
    print(f"gfx_neogeo: {sum(1 for _ in frames())} frame offsets")


if __name__ == "__main__":
    sys.exit(main())

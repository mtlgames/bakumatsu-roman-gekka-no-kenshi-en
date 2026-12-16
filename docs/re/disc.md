# Disc layout, archives and overlays

Dump: `rom/Bakumatsu Roman - Gekka no Kenshi (Japan).cue` (SLPM-86118), Track 1 MODE2/2352 data + Track 2 audio.
Unpack: `tools/mkpsxiso/.../dumpsxiso.exe -x work/disc/tree -s work/disc/layout.xml <cue>` (relative `-x`, see
platform notes). `tools/build.py` does it once, repacks both archives (`ovl.py pack`, edit dirs in front of
`work/ovl`), writes `build/<stem>/layout.xml` with the tree at `work/disc/tree` and the rebuilt files as `source=`
overrides, runs mkpsxiso and splits its one image at Track 2's INDEX 00 into two track files like the dump.
Identity (phase 3, `build.py --identity`, `tests/test_identity.py`): both tracks byte-identical; a poisoned
entry in an edit dir shows up in Track 1. The archives are packed back to back with zero padding, as the
original is (verified: no gaps, all pads zero, IDX in sector order, no trailing IDX bytes).

## Files (ISO9660)

| File | Size | What |
|---|---|---|
| `SLPM_861.18` | 403456 | PS-X EXE: pc 0x8001B9D0, text 0x80010000 + 0x62000 (ends 0x80072000). No Shift-JIS text (verified: scan, see below). |
| `GKKOVLCD.IDX` / `.BIN` | 1736 / 43.6 MB | Game archive: 217 entries (overlays with code, text and TIMs). |
| `GALOVLCD.IDX` / `.BIN` | 2000 / 20.3 MB | Art gallery (おまけ → アートギャラリー): 250 entries of TIMs (fan manga panels + captions). |
| `STR/*.STR` | 16 movies | `OPENING`, `SNK_LOGO`, one per character (`KAEDE`, `MORIYA`, `YUKI`, `OKINA`, `AKARI`, `JUZOH`, `SHIGEN`, `SHIKYOH`, `LEE`, `ZANTETSU`, `AMANO`, `KAGAMI`, `WASIZUKA`, `MUSASHI`) - not yet checked for burned-in text (guess: animation only; the ending text is in the `E??` overlays). |
| `XA/00-10.XA` | | Voice/music streams. |
| `TRACK-02.WAV` | | CD audio track 2. |

## Archive index (`*.IDX`) - verified

8-byte entries, little endian: `u16 start_sector, u8 group, u8 index, u32 byte_size`. The entry's data is
`BIN[start_sector*2048 : +byte_size]`; entries are sector aligned (slack up to the next sector is padding).
Verified: every entry's start sector is past the previous entry's end; the INIT entry's TIMs decode correctly.
Tool: `tools/ovl.py list|unpack` (unpacked to `work/ovl/GKK`, `work/ovl/GAL`, named `NNN_gGG_II.bin`).

GKK groups: g00 98 entries, g01 69, g02 29, g03 16, g04 5. GAL: g00 1, g01 249.

## Overlay package header - verified for LOAD (067)

`u32 id, char[4] name, u32 0, u32 ptr[...]` - the pointers are RAM addresses: entry points (init/exit functions)
and, for data-only packages (INIT, CLST), each sub-file (TIMs). Code follows the pointer list. The whole entry is
loaded at one base per group (base = first pointer - 0x14 for code overlays; verified for LOAD: its code's
`lui/addiu` data reference lands on the data after `jr ra`):

| Group | Base | Contents |
|---|---|---|
| g00 | 0x800DAB18 | `000`-`01D` (per-character battle overlays), `MSD`, `PSEL`, `TEMP`, `B00R`-`B0ER`, `V***` (VS screens), `LOAD`, `CLST`, `MSB/MSM/MSR`, `KGM`, `E00`-`E1B` (endings), `RANK`, `INIT`, `MOVI` |
| g01 | 0x8016BD54 | a second copy of the character overlays, `MSD`, `PSEL`, `TEMP`, `B??R`, `V***`, `LOAD`, `CLST` linked at the higher base (player 2 side, guess) |
| g02 | 0x800C10E8 | `B00`-`B0E` (story battles), `SD00`-`SD0B`, `LOAD` |
| g03 | 0x800BC178 | `SQ00`-`SQ0D`, `MCRD` (memory card), `END` |
| g04 | 0x8009E0C8 | `TINY`, `00F`, `DEMO`, `PSEL` |

`tools/pkg.py FILE BASE` lists a package's pointers. g00 base + the largest g00 entry (594492 bytes) ends exactly at
the g01 base, so **a g00 overlay cannot grow past 0x8016BD54** (guess that both are resident at once; check with a
RAM watch before using the gap). Smaller overlays (E??: 340-480 KB, TEMP 319 KB) have room up to that limit.

## Free space candidates (guess, not yet trap-tested)

- Archive: the disc can be rebuilt with mkpsxiso, so `GKKOVLCD.BIN` may grow; the IDX start sector is u16
  (max 65535 sectors = 128 MB) so moving entries is fine. Rewrite IDX sectors and sizes on rebuild.
- RAM: per-overlay headroom up to the next group base (see above). EXE BSS gaps not yet surveyed.

# Text engine

No Shift-JIS, EUC or UTF-16 text anywhere on the disc (verified: kana-run scan of the EXE and every unpacked
archive entry, and a search for known menu strings such as ストーリー/オプション/メモリーカード in the EXE, the
entries and two RAM dumps: no hits). All Japanese is either pre-rendered graphics (`graphics.md`) or **glyph-cell
strings** drawn from a per-scene glyph sheet, described here.

## Glyph-cell strings - verified on E00 (Kaede's ending)

Strings are arrays of little-endian u16 codes. Byte 0 = low, byte 1 = high:

| Code (LE value) | Meaning | State |
|---|---|---|
| `0x04xx`..`0x09xx`, xx even | glyph: bank = high-4, glyph = bank*128 + xx/2 - 1 | verified for bank 4 (E00); banks 5-9 guess |
| `0x8400` | full-width blank (16 px) | verified (layout of E00 matches) |
| `0x8401` | narrower blank (guess: half-width) | guess |
| `0xFF00` | new line | verified |
| `0xFFFF` | end of string / page (wait for button, guess) | verified as terminator |
| `0xFF03`, `0xFF04` | first word of each string (guess: window/style) | guess |
| `0xFF11`, `0xFF12`, `0xFF13`, `0xFF14` | second word of each string (guess: x position or speed) | guess |

Glyph sheets are 4bpp TIMs, 256 px wide, loaded to VRAM 768,0 (scene sheets) or 960,256 (shared font). Each
pixel holds **two 2bpp glyph layers** (bits 0-1 = layer 0, bits 2-3 = layer 1; a CLUT picks the layer). Glyphs are
16x16 cells, 16 per row. Glyph n of a sheet with C cells = layer `n // C`, cell `n % C`. Scene sheets are in
first-use order, so the first string reads 0, 1, 2, ... (E00: `：目覚めよ…我が青龍の力をつぐ…`).
Verified by rendering E00's first strings from the TIM at file offset 0x72A80 (`python tools/glyphstr.py work/ovl/GKK/073_g00_68.bin 72A80 7248C 200 out.png d`) and
reading them.

The shared font (TEMP 0x407D8 and INIT 0x4C, 256x256 at VRAM 960,256) is a fixed-order font: layer 0 starts
`ABCDEFGHIJKLMNOPQRSTUVWXYZ012345`, `’¡¿ÀÄÕÖÜ`, then hiragana, katakana and ~300 kanji; layer 1 continues with
`6789?!"::—.,-` accented Latin capitals (`ÀÄÄÉÈÎÔÛÇ`), more kana and kanji. **The Latin glyphs suggest the engine
can already draw A-Z/0-9 from this font** (guess; useful for English).

## String tables - verified layout, per overlay

`u32 offset[n]` relative to the table start; `offset[0] == 4n`; strings follow the table back to back, each ending
in `0xFFFF`. Found with `python tools/findtab.py work/ovl/GKK` (rule: increasing offsets, first string starts with an `0xFF??` code):

| Entry | Name | Table @ | Strings | Glyph TIM(s) | State |
|---|---|---|---|---|---|
| 018 / 116 | MSD | 0x15204 | 2 | 0x152A0 | layout |
| 020 / 118 | TEMP | 0x3AB68 / 0x3500C | 481 | 0x407D8 (font) + 0x48818 | layout; **bank->sheet mapping not solved** (tried 4 orders, all garbled) |
| 069 | MSB | 0xC744 | 2 | 0xC828 | layout |
| 071 | MSR | 0x2E500 | 3 | 0x2EFCC | layout |
| 072 | KGM | 0x51788 | 42 | ? | layout |
| 073-091 | E00-E1B (endings, 19) | per file (073: 0x72444) | 2-24 each | one per file | verified on E00 |
| 167-174, 178 | B00-B07, B0B (story battles) | 1-2 tables each | 3-11 | 1-2 per file | layout |

Entries without a table: B08-B0A, B0C-B0E (no glyph TIM either: probably no dialogue). The g01 copies (116, 118)
have their own tables at different offsets (TEMP g01 is 23 KB smaller: different content? check in phase 4).

Not yet found (open):
- **TEMP bank mapping**: settle by hooking the glyph-draw routine (phase 2/4) or by reading the code that turns a
  code into a sprite UV.
- **CLST (068)**: 14 per-character glyph sheets (move names for the command list); its strings are not in a
  table of this form (search the character overlays `000`-`01D` and INIT).
- **INIT/PSEL menu text** is pre-rendered (graphics.md), not strings.
- Win quotes: probably TEMP's 481 strings (13 characters x ~37); unconfirmed.

## English plan notes (for phase 5)

Each scene ships its own glyph sheet, so English needs a new sheet per scene (Latin font cells, 2 layers x C
cells) and re-encoded strings; the table offsets are relative, so strings can change length as long as the
overlay stays under its RAM limit (`disc.md`). 16 px fixed cells give 20 chars per 320 px line: a narrower cell
or VWF is the engine question for phase 5.

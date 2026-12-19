# Text engine

No Shift-JIS, EUC or UTF-16 text anywhere on the disc (verified: kana-run scan of the EXE and every unpacked
archive entry, and a search for known menu strings such as ストーリー/オプション/メモリーカード in the EXE, the
entries and two RAM dumps: no hits). All Japanese is either pre-rendered graphics (`graphics.md`) or **glyph-cell
strings** drawn from a per-scene glyph list, described here. Code: `tools/gcell.py` (tables, sheets, codec),
`tools/extract.py` (dump/check), `tools/glyphstr.py TABLE out.png` (render a table with the game's glyphs).

## Glyph-cell strings - verified (phase 4: every string of every table decodes to readable Japanese and roundtrips)

Strings are arrays of little-endian u16 codes ending in `0xFFFF`:

| Code (LE value) | Meaning | State |
|---|---|---|
| `0x04xx`..`0x09xx`, xx even | glyph `g = (hi - 4) * 128 + xx / 2` in the table's glyph list | verified (all tables) |
| `0x8400` | full-width blank (16 px) | verified (layout of E00) |
| `0x8401`-`0x8405`, `0x8447` | other blanks (guess: narrower widths / a filler; 8447 only in TEMP) | guess |
| `0xFF00` | new line | verified |
| `0xFFFF` | end of string | verified |
| `0xFF03`/`0xFF04`/`0xFF09`/`0xFF0D` + `0xFF10`-`0xFF14` | string header (guess: window/style, then position or speed); FF0x also mid-string | guess |

**Glyph list** = the 4bpp sheets the scene loads, concatenated in code order: the sheet TIM that follows the table
in the same file (VRAM 768,0, or 960,256 for E09), and for TEMP the shared font (960,256, 512 glyphs: banks 4-7)
followed by TEMP's own sheet (banks 8-9). Inside a sheet, **glyph g sits at row `g // 32`, layer `(g // 16) % 2`,
column `g % 16`**: each 16-px row of the TIM holds 32 glyphs, 16 in the low 2 bits of each 4-bit pixel (layer 0)
then 16 in the high 2 bits (layer 1); a CLUT picks the layer. Pixel value 3 = stroke, 1 = outline. (The phase-1
note "glyph n = layer n // C, cell n % C" was wrong past the first 16 glyphs: it is what made E00 look half right
and TEMP "garbled". Verified by rendering E00 and TEMP: `python -X utf8 tools/glyphstr.py E00 out.png`.)

Scene sheets are in first-use order. The shared font has hiragana, katakana, kanji and **vertical-writing forms**
of 、…ー「」～ (labelled ︑︙︱﹁﹂︴), so the win quotes (TEMP) are probably drawn vertically (guess; see them in
phase 5). It also has Latin A-Z 0-9 (layer 0 starts `ABCDEFGHIJKLMNOPQRSTUVWXYZ012345`).

## Glyph labels (`tbl/glyphs.tsv`)

Glyphs are bitmaps, not character codes, so the Japanese text comes from a label table: `key` = sha1 (10 hex) of
the 16x16 2-bit bitmap, `char` = the character it shows, `uses`. The same bitmap is shared by every sheet that
has it, so all 22,555 glyph uses on the disc are **672 distinct bitmaps**. Labels were read by eye from rendered
pages (no Japanese OCR on this machine), fixed by context, then one reviewer pass over the decoded text
(2026-12-17; ~20 fixes such as 太->大, 抜->技, 尊->鷲, small ェ/ュ/ォ/ョ). Expect a few rare kanji still misread:
`python -X utf8 tools/extract.py glyphs` writes numbered pages (glyph beside its label) to `work/glyphs/` for
re-checking; after editing a label, `extract.py dump --force` (only while `en` is empty) and `extract.py check`.
Deliberate oddities in the original: one character's lines use symbols ♨☺☞♪♀ in place of words; シユミ-style
large kana are not ours (they are small ュ glyphs: labelled so).

## String tables - verified, per overlay

`u32 offset[n]` relative to the table start; `offset[0] == 4n`; strings follow back to back, each ending in
`0xFFFF`; then (after 0 or 2 zero bytes) the glyph sheet. `gcell.find_tables` finds them. 40 tables, 1273
strings:

| Entry | Table id | Table @ | Strings | Sheets |
|---|---|---|---|---|
| 018 / 116 | MSD / MSD_g01 | 0x15204 | 2 | 0x152A0 |
| 020 / 118 | TEMP / TEMP_g01 (win quotes, same text) | 0x3AB68 / 0x3500C | 481 | font 0x407D8 + 0x48818 / font 0x3AC7C + 0x42CBC |
| 069 | MSB | 0xC744 | 2 | 0xC828 |
| 071 | MSR | 0x2E500 | 3 | 0x2E5FC |
| 072 | KGM | 0x51788 | 42 | 0x52734 |
| 073-091 | E00-E0D, E0F, E10, E14, E16, E1B (endings; 19 files; ids = the package name in each header) | per file (073: 0x72444) | 2-24 each | the TIM after the table |
| 167-174, 178 | B00-B07, B0B (story battles; 167-169, 171, 174 have two tables: `B00_0`, `B00_1`) | per file | 3-11 | the TIM after each table |

TEMP_g01 and MSD_g01 carry `same_as` per string in `script/` (identical codes to the g00 string).

## Coverage - verified (`tools/extract.py check`, `tests/test_extract.py`)

- Every table range `[table, end)` is rebuilt byte for byte from the decoded text (`gcell.build_table`).
- Between a table's last string and its sheet: at most 2 zero bytes.
- Every GKK and GAL entry and the EXE are scanned for glyph-string-like runs (>= 3 codes, >= 3 distinct
  non-monotonic glyphs, ending in FFFF) outside the tables and TIMs: 14 hits, all checked by hand as data
  (increasing frame/offset tables and code bytes; `KNOWN_DATA` in `extract.py`). Any new hit fails the check.

What the check does not cover:
- **Command-list move names (CLST, 068)**: 15 per-character sheets (VRAM 0,0, relocated) whose cells read as move
  names in first-use order (`晨明東風雷霆疾牙...`); the pause menu shows e.g. `一刀・東風` (一刀・ from the G5 sheet
  in 096). Their strings are not glyph-cell codes anywhere on the disc (searched every GKK entry and the EXE for
  the cell pairs as u16 codes in any bank, x1/x2): the format is unknown. Treated as graphics (G9) until phase 5
  traces the draw (watch the command-list screen, `cmdlist_00` state).
- Text drawn as graphics: `graphics.md`.

## Interpreter and half-width cells - verified (phase 5: EXE disassembly + marker build in the emulator)

Text task: `0x80037C98(slot, index)` starts it; the string is `table[0x80064814[slot]] + offset[index]` (overlays
store their table and sheet addresses into `0x80064814[]` / `0x80064820[]`, with one lui/addiu pair each).
The interpreter at **EXE 0x80037E84** lays codes into a cell grid at `$s6+0x14EC` (u16 header `h | w << 8`, then
w x h cells, cleared to 0x14, at most 256 cells), and `0x8002EFAC` copies the grid into a 40-column screen
tilemap of **8-px cells** (rows 8 px; each cell draws an 8x16 tile) at the box position.

- A glyph code c (no bit 0x8000) fills **two** cells, c and c + 1: the left and right halves of glyph (c-0x400)/2.
- A code with bit 0x8000 fills **one** cell with tile `(c & 0xFFF) - 0x400`: 0x8400 = left half of glyph 0
  (blank in every scene sheet, not in TEMP's shared font), 8401-8405 = punctuation and the long-dash pieces.
- So tile T of the glyph list (half T % 2 of glyph T // 2) is code `0x8000 | (0x400 + T)`: English draws
  **one 8x16 tile per letter**, 40 per screen line, with no engine change. `tools/insert.py` does this.
- FFxx: FF00 new line, FFFF end, FF01-FF04/FF09/FF0D open a box (below), FF06/FF07/FF08 colour (attribute
  0xD000/0xC000/0xE000 OR'd into each cell), FF10-FF14 page time 60/90/120/180/300 frames, FF15/FF16 start a task
  (effect). New line: next line = line start + the box's line step; after N lines a page ends (wait, clear).

## Boxes - verified (handlers at 0x80038038-0x800381A8; values after the `insert.py` EXE patch)

| Code | Used by | Grid w x h (cells) | Line step | Lines/page | Position (cell x, row y) | English |
|---|---|---|---|---|---|---|
| FF01 | MSD | 36 x 5 (was 32) | 3 rows | 2 | 2,3 (was 4,3): top | centred by the encoder |
| FF02 | E07, E08 | 36 x 5 | 3 rows | 2 | 2,15: middle | centred |
| FF03 | endings, KGM, MSB, MSR | 36 x 5 | 3 rows | 2 | 2,23: bottom | centred |
| FF04 | TEMP win quotes | 31 x 8 (was 16 x 16 vertical) | 3 rows | 3 (was 5 columns) | 4,20 on both sides (was 21,8 or 3,8 by side flag `$s6+0x4492`): bottom | left, re-wrapped |
| FF09 / FF0D | B00-B0B story battles | 20 x 5 | 2 rows | 2 | 13,7 or 5,19 by side flag `$s6+0x42D3` (FF0D the other way round) | left |

The original FF04 was the only vertical box (flag `$s7+0x16A`, column step -3 cells); the patch turns it into a
horizontal band along the bottom, laid out as SNK's English arcade win quotes (FF03 there, D40). The grid buffer
runs s6+0x14EE..0x16EC (255 cells), so 31 x 8 is its limit at a 3-row line step. The win screen is up a fixed
~300 frames from its first text and never pages, whatever the FF10-FF14 page times say (tested with FF03 and two
pages: page 2 never drew), so `insert.py` re-wraps each quote (balanced, breaks after . ! ? preferred) and fails
past 3 lines. Line step and grid width are in bytes / cells: 0xBA = 3 rows x 31 cells x 2 bytes. Box widths are
the width gate's budgets (`docs/boxes.tsv`).

## Insertion (`tools/insert.py`, run by `tools/build.py`)

Per table: the characters the English uses get tiles of `fonts/en8x16.txt` (`tools/enfont.py`: strokes + 1-px
outline) written into the table's own (last) sheet over tiles no kept JP code uses; the table is rebuilt in place
when it fits, else appended to the overlay and its lui/addiu repointed. Overlays may not outgrow the largest entry
of their load group: groups sit back to back in RAM (g04 0x8009E0C8, g03, g02, g00, g01 up to 0x801FCF90). No
overlay references memory past its file end (`tools/ovlrefs.py`: 0 refs for every text overlay), so appending is
safe. When appending would pass the limit (B02 in the marker build), the sheet after the table is cut to the glyph
rows in use and moved down, and the table grows into the freed bytes. The overlay index is read from disc (no copy
in the EXE), so entry sizes may change.

Still unreached in-game: the B00-B0B dialogues (started by a per-stage script in each B?? overlay, e.g. B03
0x800D8724 shows strings 0-3; they pair specific fighters: B03 and B0B are the same scene from both sides).

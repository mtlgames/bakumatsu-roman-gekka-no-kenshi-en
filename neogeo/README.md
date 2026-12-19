# Neo Geo patch: faithful English for The Last Blade (D35)

A second patch, for the MAME set `lastblad` (`rom/lastblad.zip`): our English replaces SNK's English lines.
Japanese, Spanish and Portuguese stay as shipped. Only `234-p2.sp2` changes.

    python -X utf8 neogeo/ngtext.py align      # glyph codes <- PS1 script: neogeo/glyphs.tsv, work/neogeo/match.tsv
    python -X utf8 neogeo/ngtext.py extract    # neogeo/script.tsv (rows not `auto`/`todo`/`empty` are kept)
    python -X utf8 neogeo/ngtext.py check      # charset, line width
    python -X utf8 neogeo/ngtext.py build      # build/neogeo/lastblad.zip (the set with our P2)

## The text (P2, byte-swapped in MAME's files)

- Table at 0x2C0000: 674 messages x 4 big-endian pointers (Japanese, English, Spanish, Portuguese). The strings
  follow at 0x2C2A20..0x2FC5F4, in table order.
- A string is u16 codes ending in 0xFFFF. 0xFF00 is a new line. 0xFF01-0xFF14 are controls: FF10-FF14 page time
  as on PS1, FF06/FF07/FF08 wrap special lines. A header such as `[FF03][FF14]` starts each string; SNK's English
  uses FF03 where the Japanese win quotes use FF04. Other codes are fix-layer glyphs (234-s1).
- English glyphs are 8x16 (tile `code`, tile `code+0x20`), capitals only: A = 0x300, 0-5 = 0x31A, 6-9 = 0x340,
  `? ! " : ~ - . , ( ) '` (`~` 0x348 is the colon after a speaker's name). Japanese glyphs are 16x16.
- The text task maps bank 2 once (`jsr $4633c`, d0 = 2, P1 0x3E5D8) and then reads the string frame by frame, so
  every string must stay in bank 2 (0x200000-0x2FFFFF).

## The boxes (measured in MAME, `preview`)

- Text is left-aligned (x = 32 in the bottom box) and the game wraps by itself past the box width: 32 characters
  for FF01 (top), FF02 / FF03 (bottom); 20 for the FF09 / FF0D speech bubbles of the story battles.
- Every box shows 2 lines, then pages; blank lines count. FF10-FF14 set each page's time. FF04 (the Japanese win
  quotes) writes vertically; SNK's English win quotes use FF03.
- `~` (0x348) shows as a colon. FF07 / FF08 colour the next glyphs red / green until FF06 (Akari's mock English, and
  the A / B buttons in Amano's ending, which the PS1 shows as ○ / ×).

## Our English

- The Japanese is the PS1's text: `align` labels the arcade's glyph codes from our PS1 script, and 571 messages
  take our PS1 English as it is (`auto`): capitals, laid out page by page against the Japanese (its page times
  and pauses kept), speakers as SNK writes them (`KAEDE~ ...`, the rest of the speech indented under it). Win
  quotes get one page, as SNK's.
- 99 are by hand (`done`): 15 arcade-only or changed lines, and 84 of our lines condensed to fit their pages
  (translator agents, `fitprep` / `fitcheck` / `fitapply`), then reviewed (4 fixes).
- Ours is ~20% longer than SNK's. Identical strings are stored once; what the block can't hold (~10 KB) goes to
  bank 2's 0xFF padding at the ends of other sections (`SPILL` in ngtext.py). In 30000 frames of the original
  (attract, How to Play, fights, continues) none of it was read with bank 2 mapped (`SPILL_TAP=1`, lua/spilltap.lua;
  the same tap on the text table does see bank 2).

## QA in MAME (tools/mame, BIOS rom/neogeo.zip)

- `sh neogeo/preview.sh NAME ID ...` puts up to 5 messages (or `TEXT:...`) in the How to Play slots, which show a
  few seconds after Start on every run -> `work/neogeo/qa/NAME.png`.
- `neogeo/lua/play.lua` (scripted inputs, pokes, shots), `winquote.lua` (plays until a round is won, then watches),
  `shots.lua`; `neogeo/sheet.py` contact sheets. Runs are not repeatable (the RTC seeds the game), so scripts react
  to RAM, not to frame numbers. P2 health: u16 0x1006F4 (0x100 full); the KO check runs only on a hit.
- The attract narration (太古の昔より...) is art, Japanese in SNK's English release too: not in this patch.

## Patch

`python -X utf8 neogeo/ngtext.py patch` -> `release/neogeo/lastblad_234-p2_en.xdelta`, against MAME's
`234-p2.sp2` (sha1 1ff31c0b...), checked by applying it. xdelta, not IPS: the build moves the Japanese, Spanish and
Portuguese strings, which an IPS would carry; xdelta copies them from the player's file (patchaudit: no original
data). `tools/release.py` makes it, audits it and ships it in the PS1 zip's `NeoGeo/` folder with
`neogeo/patch-readme.md` (D36). Publishing is the owner's step.

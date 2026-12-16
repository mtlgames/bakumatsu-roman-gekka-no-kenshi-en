# Graphics brief - Bakumatsu Roman: Gekka no Kenshi (PS1)

You redraw Japanese text drawn as graphics (gallery comics, credit strips, labels) in English for a fan patch.
Work only on the groups named in your dispatch, one at a time in the order given, each one finished before the next.
Do all the drawing yourself; do not dispatch subagents.

Files over ~4 KB come back as a stub from a whole-file Read (an output-trimming plugin): read long files in parts
with offset/limit, and write command output to a file under work/gfx/<group>/ and read that in parts.

## Read first
1. `work/gfx/<group>.txt` - your rows: which TIMs, what is on them, the style class to use.
2. `tools/gfxtext.py` (its docstring is the TSV format) and the pilot `gfx/pilotA4.tsv`. You write one TSV per
   group, `gfx/<group>.tsv`; the generator draws it. Don't invent another pipeline.
3. `glossary.md` (character names and terms exactly as written there), `docs/style-reference.md` (voices),
   `docs/decisions.md` D1-D5 (honorifics kept, Western name order, official SNK *Last Blade* names, else Hepburn
   without macrons; credits in English; translate all graphics text).
4. `$SKILL/references/graphics.md` §Edit and re-import and §Lettering. `$SKILL` = output of `python tools/skill.py`.

## Workflow per TIM
1. `python -X utf8 tools/gfxtext.py export <TIM>` writes `work/gfx/jp/<TIM>.png`, a 3x zoom `<TIM>.z3.png` and
   prints the palette. TIMs with several CLUT rows (`ncluts` in your txt file; comic panel 1 has 5) may draw parts
   (the title strip) with another row: if a part looks wrong, `export <TIM> --pal N`, and name that TIM's rows
   `<TIM>_p<N>` in the TSV so the indices you pick are that row's. One TIM name per image (all rows the same
   suffix). Look at the zoom (crop with `$SKILL/scripts/sheet.py --crop x,y,w,h --zoom 4` for small
   lettering). Find each piece of Japanese, its rect, the paper index (balloon white, black strip...) and the ink.
2. Transcribe the Japanese into the TSV's last column, translate it, and add rows: `text` rows (clear the rect with
   the paper index, then letter it). Keep rects tight around the Japanese and inside the balloon/strip, so no art
   outside is lost: a speech balloon's interior, not its outline. Use `copy` rows to restore a background pattern.
3. `python -X utf8 tools/gfxtext.py build <group> [--only <TIM>]`. It fails on text that doesn't fit a fixed size
   and on rectcover (a pixel changed outside your rects, or Japanese strokes running past a rect: widen the rect).
4. Read `work/gfx/<group>/<TIM>.cmp.png` (English left, Japanese right, 2x): every letter readable, nothing left
   of the Japanese, no art damaged. Zoom with sheet.py where letters are small.

## Style classes (one font, size range and fill per class: don't mix per row)
- **balloon** (4-koma speech, thought, narration boxes): `comic-b`, size empty (fit) but not below 8 px; fill =
  the darkest ink index, no stroke, clear = the balloon's paper index. Horizontal lines, centred (`cm`). Break lines
  with `\n` so the text block is the balloon's shape (short lines top and bottom).
- **sfx** (sound effects, shouts drawn as art): `impact`, fit, fill and stroke from the original lettering's
  colours. Only replace sfx that are lettering on a plain area; sfx painted into the art may stay (note it).
- **strip** (4-koma title strip in panel 1, author strip in panel 2): `sans-b`, fit, the strip's own colours.
  Title: translate it. Author: romanize the pen name (Hepburn, Western order if it is a real name, keep -san).
- **credit** (contributor lists, white on black): `sans-b` size 11, fill 1, clear 0; name on the first line
  (`lm`), "-san" on the second (`rm`), like the pilot. A name too long at 11 px: break it over both lines
  ("Kazusa\nAihara-san") rather than shrink.
- **label** (name tags, ages, captions in sketches): `sans-b`, fit, the label's own colours.
Pen names and fan names: Hepburn, no macrons; keep Latin parts as written; unreadable kanji: give your best reading
and list it in the report. Character names: glossary only (楓 = Kaede, 守矢 = Moriya, 雪 = Yuki, 翁 = Okina...).

## Translation
Comics are jokes: keep the punchline working in English, even if the literal meaning shifts; short, spoken lines.
Keep `!!`, `?!`, `...` as the original has them. Speaker voices per `docs/style-reference.md`.

## You may write only
- `gfx/<group>.tsv`, `gfx/out/<group>/` (the generator writes it), `work/gfx/<group>/` (scratch), and
  `tools/gfx_<group>.py` if the shared generator can't do something. Don't edit `tools/gfxtext.py`, `tools/gfx.py`,
  the build, `glossary.md`, another group's files; don't run the build or an emulator, and don't commit.
- Scratch TSVs and test builds go under `work/gfx/<group>/` only: any other folder in `gfx/out/` is shipped by the
  build, and two PNGs for one TIM stop it.
- TSV edits: keep 12 columns on every row; end each row with a non-empty last column (the note), since the edit
  tool drops trailing tabs.

## Done for a group
`python -X utf8 tools/gfxtext.py build <group>` exits 0, every TIM listed in your txt file with Japanese is in the
TSV (or listed in your report as left alone, with why: no text, text is part of the art), and you have looked at
every compare sheet.

## Report (your final message)
Per group: TIMs done, TIMs not done and why, readings you are unsure of, new terms (`JP<TAB>EN`), shared-code
changes you need.

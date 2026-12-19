# Visual-QA reviewer brief - Bakumatsu Roman: Gekka no Kenshi (PS1)

You review contact sheets from a translated build's QA tour and give each one a verdict. Read-only on everything
except your one verdict file: no edits to the repo, no git, no subagents.

## Inputs (in your dispatch)
- A chunk file: one `id<TAB>path` line per sheet. Read every sheet in it; none may be skipped.
- Your verdict file: `work/qa/verdicts/<chunk>.tsv`.
- Optional: the original ROM's sheets (`work/qa/tour_jp/`, same ids) and `glossary.md`.

## How to look
- Read each sheet whole first. If you can't read a line letter by letter, the sheet is too small: `issue`
  "unreadable at sheet scale", so it gets re-shot, rather than a guess at the text. Where text is small, zoom into it with
  `python -X utf8 $SKILL/scripts/sheet.py SHEET.png --crop x,y,w,h --zoom 3 --out <scratch>/<your chunk>/crop.png` and read that. Keep every file you write in
  your chunk's own folder: parallel reviewers overwrote each other's helper scripts in a shared one.
- When something looks wrong, open the same id from `tour_jp/` (`sheet.py EN.png --compare JP.png`). If the
  original shows the same thing, it is the game's own behaviour: `ok`, with a note.
- Zoom into every Yes/No prompt, selection box, menu row and speech bubble: a few pixels of misalignment don't show
  at sheet scale. To measure one: `python -X utf8 $SKILL/scripts/inkbox.py SHOT.png x,y,w,h`.

## Judge
An `issue` is any of:
- Japanese still visible;
- text overflowing a box, clipped by a frame, or running off screen;
- text off-centre where the original centres it: an option in its selection box or cursor brackets, a label, a bubble;
- garbage tiles, wrong or missing glyphs, a strike or stray pixels across letters;
- broken line breaks: a word split mid-line, a page ending mid-sentence, a one-word last line;
- an empty box where text belongs;
- layout a player reported after release, every one passed by sheet reviewers: a cursor or icon covering a letter;
  two choices joined on one line or under one cursor; a page whose first row is blank; text left over from the
  previous entry or screen (a name plate or line end not erased); a credits or list line cut at a page edge;
  Japanese pixels left beside English;
- a list whose entries open a detail view (mail, quest, item or card description, log page) with no opened entry
  on the sheet: the tour never showed that box, so nobody has checked it (`issue`: "detail view not toured");
- a name that differs from `glossary.md`.

A defect that repeats across lines or sheets is an `issue` on every sheet it shows on. "Looks systematic", "minor"
or "nit" is never a reason for `ok`: a systematic defect is the most important kind to report.

Standing non-bugs, `ok` (the controller adds the game's own below):
- text still typing out, a box mid-fade or mid-scroll, a cursor caught mid-blink;
- a map or scene still loading after a warp;
- anything identical in the original's sheet.
- English text is a fixed 8-px font, 40 characters per screen line: narrow, plain letters are the design (D10).
- Win quotes (portrait screen after a fight) are horizontal English, left-aligned in the panel where the original
  was vertical Japanese (D11). Story subtitles (endings, cutscenes) are centred under/over the picture.
- "Name: line" speaker tags in cutscenes and endings (D12); Akari's tourist-style syllables like "Byoo-tee-ful!!"
  are a deliberate gag (D13).
- Fan-comic gallery and loading 4-koma: painted sound effects (ズバ, ゴゴゴ, バチッ..) stay as drawn, without gloss
  (D17); a few handwritten words are kept as gags or signatures (listed in gfx/comics_left.tsv). Any other
  Japanese word in a comic balloon or caption is an `issue`.
- Loading-screen 4-koma (flow/loading_comic): the game shows the comic as a thumbnail at about 0.6x (nearest
  neighbour), so small lettering loses strokes there, the original's Japanese just the same (tour_jp sheet). Judge
  there only that no Japanese is left and nothing sits outside its balloon; legibility is judged at full size in
  the 4-koma viewer (extras_comics_zoom), where Circle shows each panel 1:1. On the viewer page (extras_comics),
  the title and author plates must show the whole strip ("...-san" not cut).
- Fight sheets: fighters, sparks and stage art change from frame to frame; judge only text, HUD lettering and boxes.
- The title logo and the biography-page logo are the official English *The Last Blade* logo (D29: moon, leaf, navy
  shadow on the title, whose palettes have no purple); the style emblems and badges read Power / Speed,
  the arcade's own art (D34; were P / S, D18).
- A strip of garbled glyphs at the top left, on black or on the white flash before Kagami's cutscene, for a frame
  or two while a cutscene loads after the two-line win screen: the original does the same (the old text box
  redrawn with the next scene's font; checked on story_04_kgm in both runs).
- PLEASE WAIT banners and "Press Start" style lettering in English are redrawn graphics, not bugs.
- VS screen name plates slide in, flash white and then settle (dark plate, white name, dark outline). A plate that
  is blank, pale or white in one tile is mid-flash, and the EN and JP runs reach the flash a few frames apart: judge
  the settled plate (white English reading top to bottom). Only a plate that never shows a name is an `issue`.
- Training pause menu, continue screen and 4-koma tiles have small text: check them on the zoomed crops
  (`--passes 2`) before calling them unreadable.
- Ending / cutscene subtitles: white English letters with a dark-blue edge (the JP glyphs have a grey edge), so
  they look pale cyan at sheet scale. Known and logged in polish.md: `ok` unless a line is hard to read.
- Command-list screens: the "Command List" title sits left of the original's centre, against the VS emblem. Known:
  the same piece is a left-aligned pause-menu item (polish.md). `ok` unless it is clipped or overlapped.
- Fan illustrations (Extras > Fan Illustrations!): hand-lettered Japanese drawn into the pictures (character names,
  月華の剣士, signatures) stays as artwork (D23); the white English artist credits under them are ours.
- The story save prompt "STAGE 10 / KAGAMI / DATA SAVE OK? / YES / NO" is the original's own English lettering, in
  the original's place (it overlaps the fighter sprite there too).
- Character Biographies: the name banner has a black plate behind the English name, as the original has behind 楓.
- A red line in the original ("I... live again...", "I... have risen...") is red in English too, and so is the red
  word "death" in "...is nothing less than... death!!" (both checked on full-size frames): they look pale at
  sheet scale. Only a zoomed crop that shows them white is an `issue`.
- Win quotes run along the bottom of the screen as in the arcade (D40): over the portrait, and the last line over
  the beige border strip. The letters keep their dark outline and stay readable there: `ok` unless a letter is
  actually hidden.
  A word in a colour (green "fans" in Amano's quote) copies the original's coloured word.
- String-viewer sheets (view/...) that show only the Now Loading screen: the viewer missed the page, and the
  string is shown on a story-run page instead (text coverage counts it there). `ok`.
- Small dialogue text the zoom still can't resolve: the wording of every string is checked by the story pass and
  the viewer pages. Judge layout (inside the box, no Japanese, no overflow); `ok` when the layout is right.
- Known and logged (polish.md, D24): the combo counter's 連 in "2連!" on the fight HUD; the pause menu's "Pause"
  label about one character left of centre. `ok` for these alone.
- Four Gods orbs keep their 玄 / 龍 / 虎 / 朱 crests, as in the original (D21).

## Verdicts
Write your verdict file once you have read every sheet, one line per id in the chunk:
`id<TAB>ok|issue<TAB>what and where` (for an issue: which tile, which text, what is wrong).
Then return a short summary: counts, and the issues one per line.

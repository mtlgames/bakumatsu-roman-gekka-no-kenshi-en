# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 6. Translate (phase 5 engine spike + marker build passed 2026-12-17: `tools/boxes_check.py`). Last
  build: `python -X utf8 tools/build.py --marker` (every string = its id + filler), smoke ok.
- **Done:**
  - Phase 6 (in progress, 2026-12-17): `tools/batches.py` fitted (box widths from each string's header code,
    `BOXES`; header + centring blanks cut from the JP shown to translators, `jp_body`; g01 copies skipped;
    `TEMP.json[a:b]` slices in synopsis `scripts:` lines). Glossary seeded with the official Last Blade names.
    Briefs: `docs/translator-brief.md`, `reviewer-brief.md`, `story-reviewer-brief.md`. Batches b001-b007
    (776 strings; 14 dots-only lines set by hand, `work/tl/dots.tsv`). `tools/fulltext.py` (one line per string).
    Graphics: `tools/gfx.py` (TIM <-> indexed PNG; `apply` = build step, PNGs in `gfx/png/` named like
    `work/tims`, `tests/test_gfx.py`), wired into `tools/build.py` (build/edit is now wiped first).
    `tools/pieces.py` segments a word-piece sheet into pieces (rect search with --find is too noisy: trace the
    draw calls instead).
  - Phase 5 (`docs/re/text.md` "Interpreter", "Boxes", "Insertion"): the EXE text interpreter (0x80037E84) fills
    8-px cells; codes with bit 0x8000 draw one 8x16 tile, so English = one tile per letter, 40 per screen line,
    no renderer change (D10). Font `fonts/en8x16.txt` (drawn here, MIT) + `tools/enfont.py` (outline).
    `tools/insert.py` (run by `tools/build.py`; `--marker`, `--qa ID=text`): per table, tiles for the English
    characters go into its own sheet; tables rebuilt in place or appended + lui/addiu repointed; sheet cut when an
    overlay would pass its group's RAM limit (B02). EXE patch (immediates, checked): win quotes (FF04) horizontal
    20 x 6 in the quote panel (D11); FF01-FF03 boxes 32 -> 36 cells. Width gate `tools/boxes_check.py` ->
    `work/text.tsv` + `docs/boxes.tsv` (6 groups, shots in `work/qa/shots/boxes/`, stress builds
    `tools/measure_boxes.py`), torture line ok (`torture.png`). `tests/test_insert.py`. The string viewer in
    `warp.lua` now reads table addresses from the overlays' lui/addiu, so it follows relocated tables.
  - Phase 4 extract (`docs/re/text.md`): `tools/gcell.py` (tables, glyph sheets, codec), `tools/extract.py`
    (dump/check/glyphs), `script/<table>.json` (40 tables, 1273 strings; ids `<table>.<NNN>`, `jp` decoded,
    `en` empty; g01 copies carry `same_as`). Glyph lookup fixed: per 16-px sheet row, 16 glyphs in layer 0 then 16
    in layer 1 (TEMP bank mapping solved: shared font = banks 4-7, own sheet 8-9). Labels: `tbl/glyphs.tsv`
    (672 distinct glyph bitmaps, read by eye + one reviewer pass). Check: every string roundtrips, every table
    rebuilds byte for byte, no glyph strings outside the tables on the whole disc (14 data hits allowlisted).
    `tests/test_extract.py` runs in `tools/check.py`.
  - Phase 3 identity: `tools/build.py` unpacks once (dumpsxiso -> `work/disc`, `ovl.py unpack` -> `work/ovl`),
    repacks GKKOVLCD/GALOVLCD (`ovl.py pack`, edit dirs in front of `work/ovl`), mkpsxiso with `source=`
    overrides, splits into Track 1/Track 2 files + cue. `tests/test_identity.py`: both tracks byte-identical,
    and a poisoned entry in an edit dir reaches Track 1. Runs in `tools/check.py` (~14 s).
  - Phase 0: repo wired, PCSX-Redux 1065 + SCPH-5500, mkpsxiso 2.30, armips, xdelta3; smoke route ends on the title.
  - Phase 1 recon (`docs/re/`): disc = EXE + two archives (`GKKOVLCD` 217 entries of overlays/TIMs, `GALOVLCD`
    250 entries of gallery TIMs) + 16 STR movies + XA. No Shift-JIS. Text = glyph-cell strings in per-overlay
    relative-offset tables (TEMP, MSD/MSB/MSR, KGM, E00-E1B, B00-B0B). Menus etc. are graphics (`graphics.md`).
  - Phase 2 debug tool (`docs/re/state.md`): `tools/debug/warp.lua` (pokes only, no debugger) reaches from a cold
    boot: title, title menu, all options screens incl. memory-card save/load prompts, extras (列伝, イラスト発表!),
    the four player selects, training + its menu, story fight, pause menu, command list for all 12 characters,
    continue screen, and per character (12): VS screen, win quote, MSD intermission, KGM cutscene, rival VS screen,
    ending (E00-E0B); hidden endings E0C-E1B via the ending table; Kaede's results and "The End"; the 4-koma
    loading comic. String viewer: scene `<scene>_v<N>` (KGM, TEMP, MSD rows in scenes.tsv). Save editor
    `tools/debug/save.py` (XOR checksum; `save_layout.md`). States + proof shots: `work/states/`.
- **Next (phase 6, translate):** set up `tools/batches.py` (skill asset) over `script/*.json` with the box
  budgets of `docs/boxes.tsv` (FF01-FF03 36 cells, centred by the encoder: no leading spaces; FF04 20 x 6;
  FF09/FF0D 20 x 2 per page), the glossary (names per D2), translator dispatches, reviewer and story passes.
  Translator rules: keep `[FFxx]` codes mid-string where the JP has them (timing, colour), mirror the JP page
  breaks (2 lines per page except win quotes), ASCII plus … — ♪ only (`fonts/en8x16.txt`). The graphics-text
  redraws of `docs/re/graphics.md` also belong to phase 6. Still open from phase 5: trace the CLST command-list
  move names (format unknown, `text.md` "Coverage"); reach the B00-B0B dialogues in battle (FF09/FF0D measured in
  the KGM viewer slot only; per-stage script e.g. B03 0x800D8724, pairs of fighters).
- **Debug-tool gaps to close by phase 8** (not in the done-when list; add scenes when needed): character profile
  pages in キャラクター列伝 (GAL_230-243: the warp reaches the 列伝 intro and one art page only), the illustration
  viewer's full-size view, which 4-koma the loading screen picks (61 comics), locked extras (アートギャラリー,
  4コマ漫画鑑賞, デモ鑑賞: unlock unknown), hidden characters (L1+L2+R1+R2 at select, untried), VS / sudden-death
  fights and their win screens, STR movies, MSB/MSM/MSR cutscenes (no character path loaded them; find which mode
  does), B00-B0B story-battle strings (where they show is unknown), game-over after declining a continue.
- **Open bugs:** none.
- **Waiting on the user:** (not blocking) the PCSX-Redux GUI keyboard check was not done by hand in this unattended
  run; headless input works (selfcheck). Redump hash not cross-checked online. Title logo: D5 says keep the Japanese
  logo only if there is no official English one; *The Last Blade* logo exists - decide in phase 6 (default: keep
  the Japanese 幕末浪漫 月華の剣士 logo as the game's own title art and add nothing, since the English logo belongs
  to a different release).

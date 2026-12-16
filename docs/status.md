# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 4. Extract (phase 3 identity build passed 2026-12-16: `tools/build.py --identity`). Last build:
  `build/gekka_en.bin` 4593b5f8... = the dump (no edits yet), smoke ok.
- **Done:**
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
- **Next (phase 4, extract):** extract the glyph-cell strings of every text overlay (TEMP, MSD/MSB/MSM/MSR, KGM,
  E00-E1B, B00-B0B; `tools/glyphstr.py`, `docs/re/`) to `script/`, with a roundtrip test (`encode(decode())` =
  original bytes) and full coverage of the text ranges. The build's edit hook: write changed entries into an edit
  dir (e.g. `build/edit/GKK/NNN_gGG_II.bin`) and pass it to `build.build()`.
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

# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 9, released. Current version: v1.1 (2026-12-23, owner approved; the issue #1 fixes, D41). Patched Track 1
  SHA-1 3a6e3ff3cb48a642e1a83b9ddba2b0562c1e4d6f, patch SHA-1 4b4e33ea9a69ec98e39bcd2df574ddb18e006e1b. Release QA:
  `release.py --version 1.1` exits 0; a disc diff against v1.0 shows only the edited art, the scroll tables and the
  reset prompt changed, so the changed screens and 20 flow scenes that load those files were re-toured and the rest of
  the v1.0 verdicts carried over with `qa_gate.py waive` (no full re-tour). Not tested on DuckStation or a console.
  Any later change needs a new version (v1.2).
- **v1.0:** re-cut with everything through D40 and published on 2026-12-19 (user: "publish as
  v1.0"), replacing the earlier v1.0 asset (0 downloads). Patched Track 1 SHA-1 d83b12f22c731dfbde3ed2f080fa836395415a1f,
  patch SHA-1 72c7ff117b7a2b750f37d88d88c1ee146f9d8400; the Neo Geo patch rides in the zip (`NeoGeo/`). Release QA:
  full re-tour (flow, story, all 522 viewer ids), vqa 2 passes, controller verdicts `work/qa/verdicts/manual_r5.tsv`,
  chapter 08 story re-review ok. `docs/jp_kept.txt` gained 14 OPENING.STR video-data runs. The repo was made public the same day (user: "Make repo public"), after
  checks: no ROM/save/image in history, no secrets, README filled in.
- **Session 19 (2026-12-23), issue #1 (D41), released as v1.1:** TM mark moved beside
  the English logo; reset prompt "Reset game?" over Yes / No; Character Biographies text on the 16-px grid the page
  scrolls by, in the regular face (at 13 / 14 px every scroll stop cut a line), with scroll limits from
  `tools/bioscroll.py`; Extras menu plates without the 0.9 squeeze. Not faults: Akari's mock English, the turned
  player-select names. Shots: `work/issue1/ba1.png` - `ba4.png` (v1.0 | fixed). Seen in game: Kaede, Moriya, Yuki,
  Okina, Akari, then for v1.1 the other nine, story and profile, top and end of scroll. Still squeezed (0.62-0.7,
  too narrow otherwise): the names in the Art Gallery list (GAL_249) and the same names on GAL_001. The Extras
  labels "Demo Viewer" and "Back to Title" are leftover art the game never shows (`docs/re/state.md`).
- **Session 18 (2026-12-19), win quotes in the arcade's layout (D40):** FF04 is now a 31x3 band along the bottom
  (x 32 px, lines 24 px apart, both sides), and `insert.py wq_layout` re-wraps every quote (balanced; 1-2 lines on
  the lower two positions) and fails the build past 3 lines; TEMP.076 reworded to fit. Seen in game for 1-3 line
  quotes, colour codes and a 31x3 stress quote (`work/qa/shots/wq_arcade_before_after.png`, `boxes/ff04.png`),
  right-hand side only: the left-hand position (side flag) is patched to the same band but not yet seen. The win
  screen never pages (tested: FF03 with two pages drew page 1 only). A `<scene>_winquote` warp from the command
  line needs `--var SCENE_FLAG=0x800DAB18 --var SCENE_VAL=0x4B`, or it never stops and runs into stage 4.
- **Session 18 (2026-12-19), biography select plates (D39):** the user found the names on Extras > Character
  Biographies' wooden plate ugly (small Liberation Sans, two flat colours, 50% checker). Shown four mockups, they
  chose Anton (gfxtext style `impact`) with the kanji's own 4-step gradient 6/5/4/3, each step's dark tone on the
  strokes' lower-right edges, the black outline and the checker (`tools/gfx_galmenus.py`). New gfxtext op `tight`:
  lines cut to their ink, stacked 2 px apart, 1 px free at each side (the game shows a column of the neighbour
  cell: Washizuka's outline showed on Shikyoh's plate until then). Seen in game for the 13 reachable names
  (`work/qa/shots/plates_ingame.png`, `plates_ingame2.png`); Musashi and Kagami only as built images
  (work/gfx/galmenus/GAL_248_g01_F7_000000.cmp.png). check.py ok.
- **Session 17 (2026-12-19), profile name banners:** the user saw "Kaede" in a black box on the 列伝 page's name
  plate. The 14 banner wipes (GAL_230-243 0x0) now clear to index 15 and `tools/gfx_profiles.py` (the group's
  builder now) rebuilds the plate under the letters from its own pattern; only the letters and their 1-px black
  outline sit on it, as the kanji did. Seen in game for Kaede (`work/qa/shots/banner/`, warp `extras_retsuden_page`);
  the other 13 checked as built images (work/gfx/profiles/*.cmp.png).
- **Session 17 (2026-12-19), name lettering (D38):** player-select big names and VS name plates now use the
  arcade's HUD name lettering (`fonts/hudname.txt`, `tools/hudfont.py check`, gfxtext font `hud`), vertical, 2x,
  short names (Aka-Tanuki's plate: "Akari", as its HUD). Seen in game from a cold boot (`work/qa/shots/names_ingame.png`:
  Kaede select, Kaede vs Juzoh); the other 15 characters were checked only as built images
  (work/gfx/g12vs, g14names *.cmp.png), not in game.
- **Session 16 (2026-12-19), subtitle timing (D37):** the user saw subtitles appear before the voice. Cause: the
  starts were Whisper segment starts, which run early (often the previous segment's end). Each movie/XA cue start was
  measured against the audio (silero VAD onset, checked by eye on spectrogram strips; method in docs/re/voice.md):
  180 starts moved later, median +0.5 s, max +1.8 s (xa38 narration ~+0.85 s); ends kept, or moved by the same amount
  where the next cue leaves room; 6 split lines re-split so both halves read at the same speed. Battle and select
  voices are keyed to the sample itself and were already exact. In game (fresh `ret.sstate`; the old one held the
  old MOVI scripts in RAM): Kaede's first cues now show at movie frames 104/154 = 6.9/10.2 s. `subs.py check`: 0
  errors, 2 warnings (SHIGEN rows 168-169, 22.2 cps, at the limit). check.py ok.
- **Session 15 (2026-12-18), release re-cut:** `release.py` gained EXTRAS (each extra is built, audited and zipped).
  The Neo Geo patch is now `release/neogeo/lastblad_234-p2_en.xdelta` (an IPS carried SNK's moved strings; the
  xdelta audits clean). Full re-tour on the new build (443 sheets stale), 12 visual-qa agents, then fixes:
  Musashi's "Farewell." subtitle dropped (the printed "Farewell!!" says it, and it touched the picture), B00_0.007
  re-broken, warp settle for `comic` and `rival` raised (the comic and Kagami's plate are now on the sheets), comic
  GAL_020's small lettering redrawn legibly, and Musashi's ending caption そして時代は流れ—— (art, G16) found and
  redrawn "And so time flowed on" (user: "Fix it first"; `gfx/g16caption.tsv`, seen in game at ~f17040 of
  `ending_57`, `work/qa/shots/g16_e0f_caption.png`). New debug aids `tools/lua/loadimage.lua` (LoadImage rects and
  sources) and `tools/lua/writewatch.lua` (writes to a RAM range, with the caller's args), both need `--debugger`.
  The loading-comic review then showed the loading 4-koma is a ~0.6x thumbnail (the original's too): brief rule
  added, legibility judged in the 4-koma viewer. The viewer and the Art Gallery are locked on a fresh card and had
  never been seen; poking the save block to 0xFF unlocks them (warp `extras_all`, `extras_comics[_zoom]`
  (`--var COMIC=n`), `extras_gallery[_view]`, all in scenes.tsv and the tour). Found and fixed there: the viewer's
  title/author plates cut every longer English strip (59 of 61; MOVI table, new build step `tools/comicplate.py`,
  long author names narrowed to the 100-px plate), the Art Gallery menu was all Japanese (it loads GAL_063's copy
  of the GAL_001 sheet: `gfx.COPIES`), and the 14 name banners kept the old glyphs' outline nubs on their trim
  (smear rows in `gfx/profiles.tsv`; gfxtext no longer runs the stroke-cover check on smear rows). Shots
  `work/qa/shots/a2_viewer_plates.png`, `a1_gallery_menu.png`. The real unlock byte is still unmapped.
  Gate: 473 sheets ok; story chapter 01 re-reviewed after the B00_0.007 change (ok, `verdicts/..._r2.tsv`).
  **`release.py --version 1.0 --force` exits 0**: `release/Gekka_no_Kenshi_EN_v1.0.zip` = PS1 xdelta (1.4 MB) +
  patch-readme.md + `NeoGeo/lastblad_234-p2_en.xdelta` + `NeoGeo/README.md`; both audits "no original data found".
  Not published: replacing the GitHub v1.0 assets is the owner's step. Polish notes left from the chapter-01
  review (Minor): "our Master" vs "Master" (B00_0.003 / B01_0.002), Moriya's "Hinder me no more." (B02_1.004).
- **Session 14 (2026-12-18):** the user pointed at the Neo Geo version (`rom/lastblad.zip`) for official English
  assets (D34). Its art is the PS1's pixel for pixel, and the PS1 battle overlay still holds the arcade's English
  draw offsets (graphics.md "Neo Geo English lettering"). Now in the build: battle calls Ready, Final, Slash,
  Victory, Time Up, Draw, Great (were our Cross Swords!, Final Battle, Slash!, Finish!, Time Up, Draw, Perfect!) and
  the player-select Power / Speed badges (were P / S), by `tools/gfx_neogeo.py` (gtile grid resize `@CxR`, frame
  offsets `gfx/neogeo_frames.tsv`). Then the battle-HUD badges (normal and Max gauge, from the arcade fix ROM: this
  fixes the Max-gauge 力 / 技 bug below) and the player-select style panels' small emblem (the arcade's Power /
  Speed, with our description text kept, user's choice: D34). Debug aids:
  `tools/lua/gaugepoke.lua` (full gauges), warp `--var "PSTYLE='speed'"`. Seen in game from cold-boot warps (`work/qa/ng/`; shots `work/qa/shots/g13_ng_*.png`, `g8_ng_*.png`): all 7 calls and both badges,
  each where the arcade puts it. Kept ours where the arcade's English keeps kanji: Flash!, Clash!, Round 1-5,
  VS banners, and the "Choose Style" header (the arcade's "Ability Select" is a tile too wide). The player-select
  badges overlap so the dimmed back one's last letter peeks out: the arcade's own offsets do the same.
  Re-toured on the release build (session 15).
  Then the user asked for a faithful English patch for the Neo Geo version itself (D35): `neogeo/` (README there).
  All 670 arcade messages with text have our English (4 are empty). 571 come as they are from the PS1 script (the
  arcade's Japanese is the PS1's). 99 are by hand: 15 arcade-only lines, plus 84 condensed by two translator
  agents to fit the arcade boxes. In MAME (BIOS supplied by the user) the boxes are left-aligned and show 2 lines a
  page; text wraps at 32 characters, or 20 in the story-battle bubbles. Win quotes get one page.
  A reviewer passed 95 of the 99 hand rows; the other 4 are fixed (165's colour code, 500, 507, 645). Seen in game:
  How to Play slots (`neogeo/preview.sh`, all box types), real win screens (`lua/winquote.lua`), a 30000-frame
  play-through of our build. The spill regions were never read with bank 2 mapped in 30000 frames of the original.
  `neogeo/ngtext.py patch` -> `release/neogeo/lastblad_234-p2_en.xdelta` (verified by applying; not published).
  Not covered in game yet: endings and story-battle dialogue on a real route (shown only in the preview slots).
  The attract narration is art, Japanese in SNK's release too: out of scope.
- **Session 13 (2026-12-18):** the user asked for the voice lines in English with a subtitle engine (D31, D32). Done:
  `script/voice.tsv` (352 lines: 14 biography movies, XA tracks 31/38/43/44, battle and select voices), engine
  `asm/subs.asm` + `tools/subs.py` (a build step), notes `docs/re/voice.md`. Reviewed by one reviewer agent (4 Important,
  fixed or declined with a reason). Seen in game, no foreign write into the engine's RAM: all 12 story routes to the boss,
  Musashi / Kagami / Aka-Tanuki / Kojiroh forced in (`tools/lua/forcechar.lua`). Biography subtitles moved under the
  name plate with no box (D33, 415 cues now); all 14 biography movies then watched to the end on that build
  (`work/voice/mv_all.sh`; Musashi and Kagami, hidden on the select, via `tools/lua/biocursor.lua`): every cue shown,
  page clean after, nothing over the plate. `check.py`, romcheck and the boot smoke test pass. **In the build, not in
  release v1.0.** Before a v1.1 release: have a Japanese speaker check the transcript (it was made by ear), reword the
  split biography lines that break mid-phrase, re-run the phase 8 tour on this build, then `release.py --version 1.1`.
  - **Fixed in session 14 (still in v1.0):** the style emblem showed 力 / 技 at Max gauge (seen at
    `work/qa/v/story_03_rival/sub_015931.png`); now the arcade's Max Power / Speed badges (`work/qa/shots/g8_ng_hud_max.png`).
- **Session 12 (2026-12-17):** the user asked for the official logo (D29): title (G1) and biography page (A7) now
  show SNK's English *The Last Blade* logo (`gfx/src/the_last_blade_logo.png`). The title logo's two cell lists in
  212_g04_F5 are now rewritten too (graphics.md "Title logo"; `gfx/titlelogo_cells.tsv`, romcheck covers them).
  Seen in game: `work/qa/shots/g1_title_en.png`, `g1_title_menu_en.png`, `a7_biopage_en.png`. QA gate waived for
  this build (only those two files changed); release v1.0 zip rebuilt and verified, still unpublished.
- **Session 11 (2026-12-17, phases 8-9):** polish pass (D25): the 626 Minors in `docs/polish.md` split into 6
  translator chunks (`work/tl/pol_N.*`, dispatch `work/tl/polish-dispatch.md`), 130 strings fixed, the rest waived
  with a reason each; the story re-review's 148 Minors in a second round (29 strings, E00.011 Important fixed);
  the third and fourth reviews' Minors (145 + 82) ticked as deferred to v1.1. Story pass 12/12 ok. Full re-tour
  (446 sheets, 2-column) plus scoped re-tours of the scenes that showed each later change (flow logs carry no ids,
  so every ending/kgm/winquote/rival flow scene was re-toured with them); visual QA rounds 3-4 (`vqa.py claude
  --passes 2`): fixed the stray ゲ before "Sound Setup" (g4titles clear op), "Makoto Yabuki" credit (order, fit),
  page breaks (Kagami's shared block on one page in all 11 copies, E0C.000, E0D.002, E14.003), TEMP.175/320 and
  B00_0.005 reflows; false alarms checked at full size and added to `docs/visual-qa-brief.md` (red subtitle words,
  win-quote lines over weapon art, cutscene-load strip on the white flash, viewer pages that caught Now Loading).
  Hand verdicts with evidence: `work/qa/verdicts/manual_r4.tsv`, story `work/qa/story/verdicts/*.tsv`.
  `tools/release.py` (from the skill template: xdelta on Track 1, Shift-JIS `jp_left.py` scan, `tour.py cover`,
  `boxes_check.py`; D27), `docs/patch-readme.md` (zip README), README status table. D25-D27. Release audit
  (D28): `docs/jp_kept.txt` lists the 32 Shift-JIS-looking binary runs the original has too; the skill's
  `patchaudit.py` drifted off 2352-byte sectors after each 16 MiB read (false "verbatim" hits; `tools/patchaudit_aligned.py`
  runs it with a whole-sector read size); `XDELTA_FLAGS` `-C 32,2,...` copies the last 13 fill sectors from the player's dump.
- **Session 10 (2026-12-17, phase 8):** `tools/tour.py` (flow = every scenes.tsv scene; story = each
  character's whole story with no stage jump, `tools/lua/pageshot.lua` shooting every text page and logging string
  ids; view = string viewer per unshown id, B tables via the story run that reached them; sheets; cover ->
  work/qa/cover + textcover.py), `tools/phase8_check.py` (the phase check: qa_gate + cover), `docs/visual-qa-brief.md`.
  EN + JP flow/story tours done; view run in progress. Round 1 (264 sheets, vqa.py claude): 63 issues in
  `work/qa/p8/issues1.tsv`. Fixed so far (not yet built): G10 loading seal -> THE LAST BLADE (D19,
  `tools/gfx_loadseal.py`), move names 東風 Tabakaze / 疾風 Hayate. To do from round 1: Character Biographies
  viewer buttons 再停戻語終 + JP logo there (missed survey rows), Command List / Options headers off-centre,
  story_08 choice prompt icons over "Man"/"Woman", VS opponent name plates (missing on story_06_rival, pale
  elsewhere), story_09_kgm missing subtitle, subtitle colour (cyan vs white), pages ending mid-sentence (B dialogue,
  endings), one-word last lines (TEMP), fan-illustration handwritten JP, story_00_kgm "she" (Kaede is male). Then
  re-sheet story pages zoomed (reviewers could not read 1x), rebuild, re-tour, round 2.
- **Session 9 (2026-12-17) did:** phase-6 review fixes (`.harness/reviews/...-phase6.md`): chapter 05 story pass
  re-run on the regenerated chapter (ok), `tools/phase6_check.py` now fails on a stale chapter; 力 / 技 style
  emblems redrawn as P / S in all three places (D18; graphics.md "Style emblems", `tools/gfx_styleemblem.py`,
  shots `work/qa/shots/g8_emblem_*`). Phase 7: `tools/romcheck.py` (allowed ranges per file, derived from the
  originals and repo sources, checked with `tools/romdiff.py`; build.py runs it and fails on a stray write),
  `build.make_edit(dir)` for tests, check.py now runs `batches.py lint` + `boxes_check.py`.
- **Session 8 (2026-12-17) did** (phase-6 review fixes, `.harness/reviews/...-phase6.md`): G1 title logo redrawn in
  English (D16 replaces D14, which had gone against D5): `tools/titlelogo.py`, graphics.md "Title logo", seen in game
  `work/qa/shots/g1_title_en.png`, `g1_title_menu_en.png`. A2 comics pass 2 by 3 graphics agents: 250 leftovers
  inventoried in `gfx/comics_left.tsv` (108 words + 10 sfx redrawn; 117 painted sfx and 15 words kept under D17:
  gag / signature / illegible), phase6_check enforces it. Fixed clipped "Ryuzo Hattori-san" author strips and
  GAL_054 p4's squashed balloons. Minors: G3/G5 partial keeps as rows in gfx/rows.tsv; polish.md review headings;
  glossary move-name rule + katakana note; E0B.003 glyph 晃 checked and retranslated (fix5.tsv).
  `tools/lua/loadwatch.lua` gained LW_FROM / LW_SKIP.
- **Session 7 (2026-12-17) did:** settled G3 and G5 (`gfx/rows.tsv`; evidence and reasoning in graphics.md "Battle
  word records"): no reached screen draws the leftover glyph cells (training/story pause, training Button Setup,
  continue, 2P VS select -> VS: `work/qa/s7/`); the 0xA0D4 name pieces belong to a debug-style setup menu not loaded in
  VS mode, kept in place. `tools/lua/p2press.lua` now plugs pad 2 in (`PCSX.settings.pads[2].Connected = true`): VS
  mode with two players works headless.
- History below (sessions 1-6) is kept for reference; its "resume here" items are all done.
- **Session 6 (2026-12-17) did** (`docs/re/graphics.md` "VS emblem and battle lettering", "Command list"): G12 done
  (対 emblem -> brush "VS", seen `work/qa/s6/vs2/f005100.png`), G13 done (16 battle calls in `213_g04_F6` 0x1524
  grid records: Cross Swords!, Round 1-5, Slash!, Flash!, Perfect!.. seen in `work/qa/s6/fight2`, `ko2`; Round 2-5,
  Final Battle, Time Up, Draw, Clash!, Finish! not yet seen: phase 8, VS mode + `tools/lua/roundpoke.lua`). New tools:
  `tools/gfx_lettering.py` (gradient display lettering, `gfx/g12emblem.tsv`, `gfx/g13battle.tsv`), `tools/gridscan.py`.
  G9/G5 command list: format cracked (byte strings in each character's battle overlay, drawn by EXE 0x8001D07C);
  redraw not started.
- **Session 6 end state:** G9 done (19 command lists English, `gfx/cmdlist.tsv`, seen for Kaede/Akari/Amano in
  `work/qa/s6/cl00z.png`, `cl0408z.png`); G12, G13 done; phase-6 check fails only on G3 and G5.
  **Left (resume here):** the code-built leftover cells of GKK_096 0x08090 (プレイヤー ゲム, 弾き立屈同時, 中段攻撃,
  オショ) and 0x231E4 (コンティニュ, リセット, セレクトボタンで) are single 16-px kana/kanji glyph cells
  (`work/qa/s6/g3left.png`), so whatever draws them composes words glyph by glyph: find the screen (continue after a
  loss: warp with {"lose", on}; training hints; 2P handicap), then the code (watch the sprite packet writer like
  0x8001D07C in session 6: `scrdump.py` + RAM packet walk, `probes/watch.lua` on the packet's uv word), then re-point
  or redraw. The 0xA0D4 name pieces (G3) are on a 2P-only screen: `tools/lua/p2press.lua` presses pad 2, but P2 did
  not join in VS mode (pad 2 may be unplugged in this PCSX-Redux setup: check `PCSX.SIO0.slots[2]` / settings).
  When G3 and G5 are settled, add them to `gfx/rows.tsv` and flip phase 6 once `tools/phase6_check.py` exits 0.
- **G9/G5 pipeline (session 6):** `tools/cmdlist.py render DIR` (JP lists as
  images: `work/cmdlist/jp/`), `plan`/`draw` (English cells packed per CLST sheet + shared rows 1-6 of page 960,0,
  deduped, narrow-advance codes avoided, kept bytes reserved) -> `gfx/out/g9cmdlist/`, build step `cmdlist.apply`
  (rewrites each list in place in 000-017 and 098-115; fails if a list grows or a name > 9 cells). Input
  `gfx/cmdlist.tsv` (list, index, jp, en, note) from a translator agent's `work/cmdlist/names.tsv`.
- **Resume here (phase 6 graphics):** (1) G9/G5: `tools/cmdlist.py scan` lists all 19 move lists (overlays
  000-017, g01 copies 098-115 at the same offsets: patch both). CLST sheet k (`work/tims/GKK_068_*`, sorted) belongs
  to overlay k (0 Kaede .. 13; 014/015/016 reuse 4/6/11's lists; 017 uses sheet 14); render: `work/qa/s6/clst_a.png`,
  `clst_b.png`. Capacity problem: names may use only the character's 32 CLST cells (+ shared rows 1-7 of page
  960,0, which the training screen also draws) at 15 px a cell; Akari/Shikyoh/Amano already use ~30 cells, so long
  romanized names will not fit as-is. Next: render each JP name to an image (sheets + 096 battle sheets), get the
  official English move names (D2) or translations from a translator agent, measure with a 6-px font, then choose:
  shared word cells (prefixes like "Itto:"), free icon rows (A-F: only □✕○△ and arrows used?), or an EXE patch to
  0x8001D07C. (2) G3 leftover code-built cells.
- **Session 5 (2026-12-17) did** (`docs/re/graphics.md` "Tile-set redraws"): G8 and G14 done and seen in game
  (`work/qa/s5/psel1.png`: big names, "Choose Style", Hidden Arts / Frenzy Arts panels; 対戦 TIM -> "Versus", not
  yet seen: VS-mode player select). G12's 17 VS name banners redrawn (full names, rotated, `gfx/g12vs.tsv`), seen
  for Kaede / Hyo Amano (`work/qa/s5/vs4.png`). Fixed a crash my first redraw caused (mode-2 tiles > 16 words).
  D15: 力/技 emblems kept. Tools: `gtile.py map/page/clut`, grid records, `gtile.apply` build step, TS_ images in
  `gfx/gtiles.tsv`, `tools/lua/tilecall.lua`, gfxtext ops checker/textv/smear/copyimg.
- **Resume here (phase 6 graphics, in order):** (1) G12's 対 emblem on the VS screen (set 020 0xC260, page 704,0:
  steps in graphics.md "Tile-set redraws"; add a strip layout to gtile.cells for its 5 strips), then G12 -> done in
  `gfx/rows.tsv`; (2) G13 round-start / win lettering (likely the same 0xC260 set: "Results" strip, brush kanji);
  (3) G9/G5 command-list move names (CLST 068 sheets, draw not traced: start from `work/qa/s4/en/cmdlist_00.sstate`
  with `tools/scrdump.py` + `primsat.py`); (4) G3 leftover code-built cells (graphics.md "Battle word records").
  Then flip phase 6 in status.json once `tools/phase6_check.py` exits 0.
- **Session 4 (2026-12-17) did** (`docs/re/graphics.md` "Compressed tile sets"): cracked the player-select art
  format. G8's style panel (剣質選択, description lines), G14's big name and very likely G12's VS banners are 16x16
  tiles from compressed tile sets decoded by the EXE (0x80020FD4). `tools/gtile.py` decodes, encodes (the original
  sizes to ~0.3 byte a tile) and repacks a set in place; `tests/test_gtile.py`. New debugger probes
  `tools/lua/loadwatch.lua` (VRAM uploads), `tilewatch.lua` (tile decodes), `dmawatch.lua`; `tools/stripfind.py`.
  Current EN shots of the remaining rows: `work/qa/s4/sheet.png` (cmdlist, VS, PSEL, fight), `work/qa/s4/style.png`
  (style panel).
  (Session 4's resume list: steps 1-4 done in session 5; the 力/技 emblems are kept, D15.)
- **Session 3 (2026-12-17) did** (`docs/re/graphics.md` "Battle word records", "Memory-card messages"): title menu
  verified English (G2 done: 212 records + g3pieces); pause menu, training menu, reset prompt, command-list title and
  Options > Button Setup in English (EXE records 0xB450.., `gfx/g3battle.tsv`, menurec.py patches the EXE); every
  memory-card message in English (`tools/mcmsg.py` build step, `gfx/mcmsg.tsv` + `gfx/mcmsgs.tsv`). New recon tools:
  `tools/scrdump.py` (state -> RAM/VRAM dump + sprite list), `tools/timfind.py` (where a TIM sits in VRAM),
  `tools/primsat.py` (primitives covering a screen point). EN scene states for this work: `work/qa/p6g/en*/`.
- **Left for phase 6** (what each still shows in Japanese, from EN-build warps `work/qa/p6g/en.png`, `en2.png`):
  - G3: 0xA0D4 character-name pieces (screen unknown: handicap / VS setup?); code-built cells left in place in
    0x08090 / 0x231E4 (list in graphics.md "Battle word records": continue screen, training hint, command-list notes?).
  - G14 player-select big name (楓) and G12 VS banners + 対 emblem: page 768,256, compressed or GPU-composed; trace
    plan in graphics.md "Player-select name and VS banners". The 剣質選択 (power/speed) step after picking: G8.
  - G9 + G5 command list: move names (一刀・東風...) are glyph cells from per-character CLST sheets (GKK_068), notes
    from 0x25A6C / 0x272B0; the strings are not found yet (text.md "Coverage").
  - G13 round-start / win lettering; the 力 / 技 style emblems in the battle HUD (not yet traced).
- **Next (phase 6, in order):**
  1. Graphics redraws (`docs/re/graphics.md` "Redraw state"). Done: G4 (orange titles), G3 sheet 0xA0D4 except the
     name pieces; 212's records re-pointed (`gfx/menurec.tsv`, build step `menurec.py apply`). Pipeline:
     `tools/gfxtext.py` (TSV -> TrueType lettering, OFL fonts in `fonts/`), `tools/gfxpieces.py` (pixel words),
     `docs/graphics-brief.md` (filled), groups `work/gfx/<group>.txt`. Gallery all done by graphics agents and
     committed: A2 comics (`gfx/comics1-3.tsv`), A3 sketches, A4 credits, A5 profiles (built by `tools/gfx_profiles.py`),
     A1/A6/G15 galmenus (built by `tools/gfx_galmenus.py`; plain `gfxtext.py build` of either drops its finishing). Painted sfx and
     handwriting inside comic art left Japanese on purpose (agents' reports; listed per comic in the TSV notes is
     not complete - a phase-8 `jp_left` look at the gallery will show them). Not yet seen in the emulator: any
     gallery redraw (warp to the extras menu, 列伝 pages, comic viewer). Check GAL_248's two-line name split
     (Mori / ya) in game: wrong if the game draws a name glyph by glyph. Still to redraw: G3 rest (0x08090 button/pause words,
     0x12118 memory-card messages, 0xA0D4 names: code-built, trace each screen with `gpuprims.py`), G2 title menu
     (records 1-7 of 212 are the title-menu items: check the title menu in game; the `title_menu` warp ended on Now
     Loading with 4900 frames), G5 training, G8/G14 player select, G9 move names, G12 VS banners, G13 round
     lettering, G15/A6 extras menu, A1, A5 profiles (typeset). Dispatch A5 and A1/A6 to graphics agents.
  2. Polish pass (`docs/polish.md`, ~300 lines of Minors incl. the story pass's) can wait for phase 7/9.
- **Done:**
  - Phase 6 reviews (2026-12-17, session 2): b002/b003 reviewed (Important E07.003 fixed; minors in polish.md);
    Kagami defeat block unified in all 12 endings (`tools/samejp.py` = identical JP with differing English: 0 now);
    story pass on all 12 chapters (`tools/story_pass.py` runs `review_agent.py claude` per chapter, reports in
    `work/qa/story/reports/`, verdicts in `work/qa/story/verdicts/`; KGM.017 and TEMP.000 fixed and chapters 03/07
    re-reviewed). `override_none.tsv` corrects 4 `ok` reports the verdict parser misread (skill-gotchas).
    Fix files: `work/review/fix2.tsv` (Kagami block), `fix3.tsv`, `fix4.tsv`.
  - Phase 6 text (2026-12-17): synopsis + chapter map `docs/synopsis.md` (TEMP speaker ranges), voices
    `docs/style-reference.md`, glossary grown from translator reports, rulings D12-D14. 7 batches translated by 4
    translator agents, all merged (`batches.py check`: 0 problems); reviews b001, b004-b007 done (Sonnet 5.5),
    Important fixes in `work/review/fix1.tsv`, Minors in `docs/polish.md`. `tools/gpuprims.py` lists on-screen
    GPU sprites in a RAM dump (found the menu piece records).
  - Phase 6 setup (2026-12-17): `tools/batches.py` fitted (box widths from each string's header code,
    `BOXES`; header + centring blanks cut from the JP shown to translators, `jp_body`; g01 copies skipped;
    `TEMP.json[a:b]` slices in synopsis `scripts:` lines). Glossary seeded with the official Last Blade names.
    Briefs: `docs/translator-brief.md`, `reviewer-brief.md`, `story-reviewer-brief.md`. Batches b001-b007
    (776 strings; 14 dots-only lines set by hand, `work/tl/dots.tsv`). `tools/fulltext.py` (one line per string).
    Graphics: `tools/gfx.py` (TIM <-> indexed PNG; `apply` = build step, PNGs in `gfx/out/<group>/` named like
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
- **Still open from phase 5:** trace the CLST command-list
  move names (format unknown, `text.md` "Coverage"); reach the B00-B0B dialogues in battle (FF09/FF0D measured in
  the KGM viewer slot only; per-stage script e.g. B03 0x800D8724, pairs of fighters).
- **Debug-tool gaps to close by phase 8** (not in the done-when list; add scenes when needed): character profile
  pages in キャラクター列伝 (GAL_230-243: the warp reaches the 列伝 intro and one art page only), the illustration
  viewer's full-size view, which 4-koma the loading screen picks (61 comics), locked extras (アートギャラリー,
  4コマ漫画鑑賞, デモ鑑賞: unlock unknown), hidden characters (L1+L2+R1+R2 at select, untried), VS / sudden-death
  fights and their win screens, STR movies, MSB/MSM/MSR cutscenes (no character path loaded them; find which mode
  does), B00-B0B story-battle strings (where they show is unknown), game-over after declining a continue.
- **Open bugs:** none.
- **QA notes for phase 8:** the `title_menu` warp on the EN build ends on "Now Loading" even with 7000 frames
  (`work/qa/g2`); check it on the original, then fix the warp, to see the G2 title menu (212 records 1-7).
  Graphics agents may leave scratch groups in `gfx/out/` (a `zz` folder broke the build: two PNGs for one TIM):
  delete any group folder that has no `gfx/<group>.tsv` before building. warping `story_00_winquote` on the English build with the scenes.tsv budget (11000)
  ended on the "Now Loading" screen (`work/qa/warp_wq`): give it more frames or check the warp on the EN build.
  Check in game: E08.006 (○/× prompts written as O/X, aligned with spaces in a centred box), E0B.003 (JP その晃を
  read as a typo for 骸), E07.000 (Shikyoh's ☞♀♪ read as "a woman?!").
- **Waiting on the user** (none blocking; defaults in place):
  - Published (D30): release v1.0 is on GitHub, on the repo that stays **private**
    (https://github.com/mtlgames/bakumatsu-roman-gekka-no-kenshi-en/releases/tag/v1.0). Going public is your call.
  - 力 / 技 style emblems are now the letters P / S (D18, per D5) on player select and in the battle HUD. Say if
    you'd rather keep the kanji.
  - Loading screen (D19): the 幕末浪漫 seal behind "Bakumatsu Roman" is now a "THE LAST BLADE" stamp. Say if you'd
    rather keep the seal.
  - Comics (D17): painted sound effects stay Japanese inside the art (no English glosses); every one is listed in
    `gfx/comics_left.tsv`. Ask if you want small glosses added.
  - The PCSX-Redux GUI keyboard check was not done by hand in this unattended run; headless input works
    (selfcheck). Redump hash not cross-checked online.
  - Skill bug (D28): the skill's `patchaudit.py` reads 16 MiB chunks, not whole 2352-byte sectors, so on PS1
    discs it reports false "verbatim" hits. This repo works around it (`tools/patchaudit_aligned.py`); the fix
    (`CHUNK - CHUNK % bs` per read) belongs upstream in translate-retro-game.
  - Deferred wording (D25): 227 Minor wording preferences from the third and fourth story reviews are ticked
    "deferred to v1.1" in `docs/polish.md` (sections "Story review 3/4"). Skim them if you want some in 1.0.
  - Move names (command lists): readings are Hepburn by a translator agent. Only Kaede's Tabakaze / Hayate were
    checked against a source; the move-list sites refuse automated fetches (polish.md "Command list").
  - Rare fan-name readings in the illustration credits (蒼桑せつ, 永瀬霜女, 風都霜, やぶ?真 "Makoto Yabuki",
    ボン助 "Ponsuke") are guesses.
  - Known and kept for this release: combo counter 連 (D24), the "Command List" title left of centre (D22), the
    pause menu's "Pause" label about one character left. Each needs more RE of the HUD sheet or the records.
  - Win quotes: on some portraits, lines 3-4 start over the weapon art at the panel's left edge (readable, outlined).
    Moving the text box needs the win-quote layout RE'd.
  - No agent playtest was run on the release candidate. The QA tours cover every story, ending, menu and string,
    but not free play.

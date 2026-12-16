# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 2. Debug tool (phase 1 recon passed 2026-12-16: `tools/recon_check.py`). Last build: none yet.
- **Done:**
  - Phase 0: repo wired, PCSX-Redux 1065 + SCPH-5500, mkpsxiso 2.30, armips, xdelta3; smoke route ends on the title.
  - Phase 1 recon (`docs/re/`): disc = EXE + two archives (`GKKOVLCD` 217 entries of overlays/TIMs, `GALOVLCD`
    250 entries of gallery TIMs) + 16 STR movies + XA. No Shift-JIS anywhere. Text is **glyph-cell strings**: u16
    codes into a per-scene 2-layer 4bpp glyph sheet (first-use order), in relative-offset string tables in ~35
    overlays (endings E00-E1B, story battles B00-B0B, TEMP 481 strings, MSD/MSB/MSR, KGM). E00 decode verified.
    Menus, player select, gallery manga (~240 panels), credits and character profiles are graphics
    (`docs/re/graphics.md`). No earlier fan patch exists.
- **Next (phase 2, debug tool):** find the game-state variables (mode, stage/opponent index, story progress, selected
  character) with RAM search across story fights; build `tools/debug/warp.lua` to reach each story battle's
  dialogue, every ending (E00-E1B), the ranking/continue/game-over screens, VS screens, options/memory-card/extras
  screens and the gallery; write `tools/debug/scenes.tsv`; then `scene_states.py regen`. A string viewer = load an
  overlay's table and show string N in the game's own box (needed for the done-when).
  While there, settle the open text items: TEMP's bank->sheet mapping (hook the glyph draw routine: find code that
  reads the `0xFF..` control codes in E00/TEMP), control-code meanings, where CLST move names and win quotes live,
  title-menu/VS-banner sprite sources.
- **Open bugs:** none.
- **Waiting on the user:** (not blocking) the PCSX-Redux GUI keyboard check was not done by hand in this unattended
  run; headless input works (selfcheck). Redump hash not cross-checked online. Title logo: D5 says keep the Japanese
  logo only if there is no official English one; *The Last Blade* logo exists - decide in phase 6 (default: keep
  the Japanese 幕末浪漫 月華の剣士 logo as the game's own title art and add nothing, since the English logo belongs
  to a different release).

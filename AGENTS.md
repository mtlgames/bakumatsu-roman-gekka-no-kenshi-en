# Bakumatsu Roman: Gekka no Kenshi (PS1) English translation

Skill: translate-retro-game (Claude Code: plugin, enabled in .claude/settings.json; other agents: `~/.claude/plugins/marketplaces/retro-translation/skills/translate-retro-game/SKILL.md`; the skill directory is what `python tools/skill.py` prints). Read it before ROM, text or QA work. One-time after cloning: `git config core.hooksPath tools/hooks`.

## Commands (run from repo root)
- Build:    `python -X utf8 tools/build.py`        -> build/gekka_en.bin + .cue (checks the dump against `rom.sha1` first)
- Insert:   build.py runs `tools/insert.py` (script/ `en` -> build/edit; `--marker` id+filler build, `--qa ID=text` stress lines); width gate `python -X utf8 tools/boxes_check.py` (budgets `docs/boxes.tsv`)
- Voices:   `python -X utf8 tools/subs.py check|preview OUT.png` (subtitles of the spoken lines: `script/voice.tsv`; engine `asm/subs.asm`, `docs/re/voice.md`)
- Check:    `python -X utf8 tools/check.py`  (tests + lint + width gate; the pre-commit hook runs this). `tools/romcheck.py`: no build step writes outside its ranges (build.py runs it too)
- Smoke:    `python -X utf8 "$(python tools/skill.py)/scripts/emu.py" build/gekka_en.cue --out work/qa/smoke --route tools/routes/boot.txt --smoke` (ends on the title screen; on the original: `rom/Bakumatsu Roman - Gekka no Kenshi (Japan).cue`)
- Warp:     `python -X utf8 "$(python tools/skill.py)/scripts/emu.py" build/gekka_en.cue --out work/qa/warp --script tools/debug/warp.lua --var "SCENE='<name>'" --frames <budget> --sheet` (scenes and frame budgets: `tools/debug/scenes.tsv`, from `tools/debug/gen_scenes.py`; `<scene>_v<N>` = string viewer on string N; never ask the user to play to a scene)
- States:   `python -X utf8 tools/debug_check.py [--rom build/gekka_en.cue]` (phase-2 check: every scene from a cold boot -> `work/states/<scene>.sstate/.png`, plus edited saves; ~15 min). Save editor: `tools/debug/save.py` (layout `tools/debug/save_layout.md`). RAM facts: `docs/re/state.md`.
- Release:  `python -X utf8 tools/release.py --version X.Y` (xdelta patch against Track 1 .bin + verify; never publish without the user)
- Clean:    `python -X utf8 "$(python tools/skill.py)/scripts/clean.py"` (published projects: lists rebuildable/downloadable files; `--yes` deletes)

## Paths
- Original disc: `rom/Bakumatsu Roman - Gekka no Kenshi (Japan).cue` + Track 1 (data, MODE2/2352) + Track 2 (audio) (gitignored; SHA-1s in `rom.sha1`, checked by `tools/check_rom.py`). Neo Geo version (MAME `lastblad`): `rom/lastblad.zip`, source of the official English lettering (D34, `tools/gfx_neogeo.py`; only that tool reads it, the build does not), and target of the second patch, faithful English for the arcade (D35: `neogeo/`, see its README; MAME in `tools/mame/`, BIOS `rom/neogeo.zip`). Emulator: PCSX-Redux in `tools/pcsx/` (nightly build 1065, see `tools/pcsx/SOURCE.txt`; gitignored), BIOS `tools/bios/scph5500.bin` (`fetch_emu.py psx-bios`). Disc tools: `tools/mkpsxiso/` (v2.30), `tools/armips/` (v0.11.0), `tools/xdelta3/` (v3.1.0). Savestates: `work/states/`. Proof shots: `work/qa/shots/`; `docs/screenshots/` holds only the 4 project-page images.
- Text: `script/<table>.json` (one per string table; `tools/extract.py dump|check|glyphs`, codec `tools/gcell.py`). Glyph labels: `tbl/glyphs.tsv`. Glossary: `glossary.md`. RE notes index: `docs/re/README.md`. Fonts and their licences: `docs/fonts.md`.

## Rulings
- Edit source files (.py .lua .asm .tbl .json) only with the file-edit tool; scripts here read and analyse, never `.replace()` and write back.
- Subagents: dispatch the agent types (translator, reviewer, visual-qa, playtester, graphics) shipped by the plugin as `translate-retro-game:<type>` (Claude Code), `.codex/agents/` (Codex) or `.opencode/agents/` (opencode), never general-purpose: their short tool list cuts each agent's start-up context from ~43k to ~9k tokens.
- The user's decisions, with the options and reasons: `docs/decisions.md`. Read it before asking the user anything; add each new ruling there the same session.
- Player bug reports: GitHub issues (`gh issue list --label bug`). Copy the attached save into `work/states/`, reproduce in the emulator, fix, commit with `Fixes #N`, and update `docs/status.md`.
- Cold boot runs a memory-card check, "no save data" and the intro movie: the title takes Start from about frame 2400. Japanese games confirm with circle (`--mash-key circle`).
- Don't pipe `emu.py` through tail/head: redirect to a file and read the exit code.
- Don't edit `tools/debug/warp.lua` while a regen or tour runs: every scene re-reads it (a mid-run edit failed one).
- PS1 exec/read hooks need `--debugger` (~7 fps here): debug tooling uses RAM pokes only.

## Status
`docs/status.md`: done, next, open bugs. `docs/status.json`: each phase's check and whether it passed (rules inside); flip `passes` only after its check exits 0. Update both at the end of every session.

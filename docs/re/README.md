# Reverse-engineering notes

One file per subsystem (text engine, pointers, compression, font, graphics). Mark every finding with how far it is
proven, so a later session doesn't build on a guess:

- **verified** - and how: a decoded known string, a corrupt-and-boot test, a breakpoint hit on the drawing path, a
  passing roundtrip test. Name the test or savestate.
- **guess** - and why it seems likely (byte pattern, another game, an earlier patch's notes). Promote it to verified
  before code depends on it.

Addresses are for the dump in `rom.sha1` unless a note says otherwise. `python -X utf8 tools/recon_check.py`
re-checks the core claims against the disc.

| File | Covers | State |
|---|---|---|
| [disc.md](disc.md) | disc files, GKK/GAL archive index, overlay packages and load bases, RAM limits, free-space candidates | index and package layout verified; load bases partly guessed |
| [text.md](text.md) | glyph-cell string encoding, glyph lists, labels (`tbl/glyphs.tsv`), 40 string tables, coverage, CLST gap | encoding + tables verified by roundtrip; control-code meanings guessed |
| [state.md](state.md) | RAM globals (HP, timer, stage counter), overlay ids at the group bases, ending tables, menu-screen byte, story path timeline, debug tool | verified by runs (named there) except where marked guess |
| [graphics.md](graphics.md) | graphics-text survey: GKK menus, gallery manga/credits/profiles, untraced sprite lettering | sweep complete; sprite lettering to trace |
| [voice.md](voice.md) | spoken lines (movies, XA tracks, VAB banks), sound request path, bank-to-file table, the subtitle engine and its hooks, RAM and VRAM | verified by runs; track 38 never seen playing |

Recon tools: `tools/ovl.py` (archives), `tools/pkg.py` (package pointers), `tools/tim.py` + `tools/timdedupe.py`
(TIM sweep), `tools/findtab.py` (string tables), `tools/gcell.py` + `tools/extract.py` (codec, dump, check),
`tools/glyphstr.py TABLE out.png` (render a table with the game's glyphs),
`tools/vramview.py` / `tools/vramsrc.py` (VRAM dumps from `tools/lua/dump_at.lua`).

Prior work: no earlier fan translation found (web search, 2026-12-16). Official English names come from SNK's
*The Last Blade* (Neo Geo English release), per D2.

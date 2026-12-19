# Bakumatsu Roman: Gekka no Kenshi English translation

Unofficial English fan translation of **Bakumatsu Roman: Gekka no Kenshi** (*The Last Blade*; PlayStation, SNK, 1998): the source text and tools
that build the patch.

**Just want to play?** Download the patch from [Releases](../../releases) and follow its README. This repository holds
no game data you can play; you need your own dump of the Japanese game.

**Found a bug?** [Report it](../../issues/new/choose): untranslated text, typos, overflow, crashes. Attaching a savestate
helps most.

## Translation status

| Part | Status |
|---|---|
| Story dialogue, Kagami cutscenes, endings, win quotes | Translated |
| Menus, options, pause menu, system messages | Translated |
| Title logo, menu words, battle HUD, VS screens, profiles, gallery | Translated (redrawn; battle calls and Power / Speed badges are SNK's own English art from the arcade version) |
| Command lists | Translated (move names romanized) |
| Fan comics and credits | Translated (redrawn) |
| Voiced lines | English subtitles (biography movies, battles, player select); the voices stay Japanese |
| Combo counter 連, hand lettering inside the colour fan illustrations | Left in Japanese |

Known issues: see [Issues](../../issues).

**Extra: the Neo Geo version.** The release zip also holds a patch for the arcade version (MAME set `lastblad`)
that replaces SNK's English text with this translation, cut to fit the arcade's boxes. Source: `neogeo/`.

## What's here

| Path | What it is |
|---|---|
| `script/` | Every text block: original Japanese and English. Translation fixes go here. |
| `glossary.md` | Binding names, terms and style rules. |
| `neogeo/` | The Neo Geo patch: its script (`script.tsv`), tool (`ngtext.py`) and MAME QA scripts. |
| `tools/` | Python build chain: extract, insert, lint, release. |
| `tests/` | pytest suite (ROM-dependent tests skip when the ROM is absent). |
| `docs/re/` | Reverse-engineering notes. |
| `docs/decisions.md`, `docs/status.md`, `docs/status.json` | Rulings with their reasons; current progress and open bugs; each phase's check and whether it passed. |
| `docs/fonts.md` | Fonts used and their licences. |
| `AGENTS.md` | Instructions for coding agents (`CLAUDE.md` points to it). |
| `.codex/agents/`, `.opencode/agents/` | Subagent types (translator, reviewer, visual QA, playtester, graphics) for Codex and opencode; Claude Code gets them from the plugin. |

## Build your own patched ROM

Needs Python 3.12+ and your own dump of the Japanese game.

```sh
git clone https://github.com/mtlgames/bakumatsu-roman-gekka-no-kenshi-en
cd bakumatsu-roman-gekka-no-kenshi-en
# copy your Redump-style .cue + two .bin files to rom/:
#   Bakumatsu Roman - Gekka no Kenshi (Japan) (Track 1).bin  (641811408 bytes, SHA-1 4593b5f86e0b85e6a57261d94384367bbe844066)
#   Bakumatsu Roman - Gekka no Kenshi (Japan) (Track 2).bin  (32104800 bytes, SHA-1 bd1fde88c2b79e3cf8821c969373460d51f3155a)
#   (the build refuses any other dump, see rom.sha1)
python -X utf8 tools/build.py                          # -> build/gekka_en.bin + .cue
python -X utf8 tools/check.py                          # tests + text lint
```

## Support

If you enjoy this translation, you can support my work on Ko-fi:

[![Support me on Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/minhnhattonthat)

## Licence

Tools and English translation: MIT. The original Japanese text in `script/` is SNK's and is included only so
the translation can be checked against it. Bakumatsu Roman: Gekka no Kenshi is (c) SNK; this project is not affiliated with them.
Do not share patched ROMs.

The translation was made with extensive AI assistance (Claude by Anthropic). Corrections are very welcome.

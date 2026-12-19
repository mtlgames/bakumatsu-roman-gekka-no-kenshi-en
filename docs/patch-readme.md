# Bakumatsu Roman: Gekka no Kenshi - English translation v{VERSION}

Unofficial English fan translation of **Bakumatsu Roman: Gekka no Kenshi** (*The Last Blade*; PlayStation, SNK, 1998).
Project page, source and bug reports: https://github.com/mtlgames/bakumatsu-roman-gekka-no-kenshi-en

## What is translated

- All story text: story-mode dialogue, Kagami's cutscenes, every ending, win quotes and system messages.
- Menus, option screens, the pause menu, the command lists, the character profiles and the gallery pages.
- Graphics with text: the title logo, menu words, the battle HUD, VS screens, the credits and the fan comics.
  The battle calls (Ready, Slash, Victory...) and the Power / Speed badges use SNK's official English art from
  the arcade version.
- Spoken lines are subtitled in English: the 14 character biography movies, the voice before the final boss,
  and the voices of battles and the player select. The voices themselves stay Japanese.
- Left in Japanese: the combo counter's 連 ("hits") and the hand-lettered names drawn inside the colour fan
  illustrations.

## Extra: the Neo Geo version

The `NeoGeo` folder holds a second patch, for the arcade version (MAME set `lastblad`). It replaces SNK's own
English text with this translation. See `NeoGeo/README.md`.

## Patching

The patch is an xdelta file for **Track 1** of the Redump dump. You need your own copy of the Japanese disc as
.cue + two .bin files.

1. Check that your Track 1 matches:
   `Bakumatsu Roman - Gekka no Kenshi (Japan) (Track 1).bin`
   {BASE}
2. Apply `Gekka_no_Kenshi_EN_v{VERSION}.xdelta` to that file with xdelta3 or an xdelta UI
   (Windows: Delta Patcher, xdeltaUI; any OS: https://www.romhacking.net/patch/):
   `xdelta3 -d -s "Bakumatsu Roman - Gekka no Kenshi (Japan) (Track 1).bin" Gekka_no_Kenshi_EN_v{VERSION}.xdelta "Track 1 patched.bin"`
3. The patched file should be:
   {PATCHED}
4. Replace your Track 1 .bin with the patched file, keeping its original file name, so your existing .cue
   still finds it. Track 2 (the audio track) is not changed.
5. Play the .cue in an emulator (DuckStation, PCSX-Redux, Beetle PSX, ...) or burn it to a CD-R for a real
   console.

## Notes

- Japanese button layout: circle confirms.
- Found a bug? Report it at https://github.com/mtlgames/bakumatsu-roman-gekka-no-kenshi-en/issues with a
  screenshot or a savestate.

## Credits

Translation, hacking and QA made with extensive AI assistance (Claude by Anthropic). Corrections are welcome.
Bakumatsu Roman: Gekka no Kenshi is (c) SNK. This project is not affiliated with SNK. Do not share patched images.

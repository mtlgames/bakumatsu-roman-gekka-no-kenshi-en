# The Last Blade (Neo Geo) - faithful English text, v{VERSION}

An extra from the Bakumatsu Roman: Gekka no Kenshi English translation (PlayStation). The arcade version's English
text was written by SNK in 1997 and often drifts from the Japanese. This patch puts our translation of the
Japanese in its place: the same English as the PlayStation patch, cut to fit the arcade's two-line boxes.
Project page, source and bug reports: https://github.com/mtlgames/bakumatsu-roman-gekka-no-kenshi-en

## What changes

- The English text the game shows: story dialogue, win quotes, endings, the story-battle exchanges and the
  How to Play screen. It is still in capitals, in SNK's own font.
- Nothing else. The Japanese, Spanish and Portuguese text, the graphics and the code are untouched. The opening
  narration is drawn as a picture, in Japanese, as it was in SNK's own English release.
- The game shows English with a non-Japanese BIOS (MAME's default). A Japanese BIOS shows the unchanged
  Japanese text.

## Patching

The patch is an xdelta file for one file inside the MAME set **lastblad** (The Last Blade / Bakumatsu Roman -
Gekka no Kenshi, NGM-2340). Other sets (lastbladh, lastsold) are not covered.

1. Unzip `lastblad.zip` and check that `234-p2.sp2` matches:
   {BASE}
2. Apply `lastblad_234-p2_en.xdelta` to it with xdelta3 or an xdelta UI
   (Windows: Delta Patcher, xdeltaUI; any OS: https://www.romhacking.net/patch/):
   `xdelta3 -d -s 234-p2.sp2 lastblad_234-p2_en.xdelta 234-p2.patched.sp2`
3. The patched file should be:
   {PATCHED}
4. Rename it back to `234-p2.sp2`, put it back in the set (zipped or as a `lastblad` folder) and run it.
   MAME says that 234-p2.sp2 has the wrong checksum: that is expected, and the game runs.

Tested in MAME 0.289. Other emulators may refuse a set whose checksums differ.

## Credits

Translation and QA made with extensive AI assistance (Claude by Anthropic). Corrections are welcome.
The Last Blade is (c) SNK. This project is not affiliated with SNK. Do not share patched ROMs.

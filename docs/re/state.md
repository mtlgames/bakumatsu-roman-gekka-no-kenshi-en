# Game state, overlays at run time, debug-tool facts

Addresses are PS1 RAM (0x80000000 = byte 0 of main RAM) on the original disc. Used by `tools/debug/warp.lua`.

## Globals

| Address | Size | What | State |
|---|---|---|---|
| 0x80071890 | struct | the game's global block: code keeps its address in `$s6` | verified (register log at the loader) |
| 0x80072618 / 0x8007261C | u32 | P1 / P2 fighter struct pointers (0 outside fights) | verified (dumps in a fight) |
| fighter +0x140 / +0x14D | u16 / u8 | HP (`tools/lua/roundpoke.lua`) / power gauge, the bar's length in px, 64 = full = Max (`tools/lua/gaugepoke.lua`) | verified (pokes: KO; gauge 64 -> Max badge and bar) |
| fighter + 0x140 | u16 | HP, 0x100 = full; writing 0 to P2 ends the round as a KO win for P1 | verified (`work/kotest.lua` runs; GameShark code `C3072618 0001 91000140 0100` agrees) |
| 0x80072B7A | u16 | round timer, BCD-looking (0x60 = 60) | verified (dumps 6600/7200/7800 read 60/56/49 on screen) |
| 0x80072632 (`$s6`+0xDA2) | u16 | story stage counter: 0 at the first fight, +1 per win (code at 0x8003CC0C) | verified (4 dumps 0,1,2,3) |
| 0x80072630 | u8 | story: current opponent id (guess: matches the B?? stage overlay loaded) | guess |
| 0x80075210, 0x80075238 | u8 | player-select: id under the P1 cursor (display copies: poking them changes nothing) | verified (cursor walk) |

Story with the stage counter set to 8 during the first fight: the first win is followed by the Kagami cutscene
(KGM), the rival VS screen (TEMP), the rival fight (B0D vs character 0x0D), the boss fight (B0E vs 0x1D) and the
character's ending (E??). Set to 9, the ending is skipped (results and "The End" only).

## Characters

Character id = overlay entry number of its fighter code (`000`..`00D`, `014`, `016`, `01B`, `01D` = ids 0x00-0x0D,
0x14, 0x16, 0x1B, 0x1D). Player-select grid (cursor starts top left on 0):

| | col 0 | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|---|
| top | 0 | 2 | 5 | 4 | 8 | 1 |
| bottom | 3 | 9 | 6 | 7 | 10 | 11 |

Names (from the select screen): 0 楓 Kaede, 2 雪 Yuki, 5 十三 Juzoh, 6 鷲塚 Washizuka; the rest still to name
(ending overlay E<id> belongs to character <id>, so the endings name them too).

## Endings

The story's ending task (EXE 0x8003CC48) reads `table1[[$s6]]` (byte table at 0x80068634: character id -> ending
index; 0x0F->0x0E, 0x14->0x0F, 0x16->0x10, 0x1B->0x11, 0x1D->0x0D) and calls 0x8002CD60, which loads
GKK entry `table2[index]` (byte table at 0x80067CBC: 0x49..0x5B = E00..E1B, without 0x58). E10 (0x58) is loaded
only by the sibling path at 0x8002CEB8 (chosen by `$s6`+0x63). Verified: an exec hook forcing index 8 played E08,
and so does patching every byte of table2 (`warp.lua` `endentry`, no debugger).

## Overlay loader

`0x8001E57C(entry)` loads GKK entry `entry` (`0x8001E3A8(entry)` asks whether it is resident). The archive index is
copied to RAM at 0x80088C70. Scenes are cooperative tasks created by `0x8004CCD0(fn, stack)`, so there is no single
"mode" byte; the warp tool goes by the resident overlay instead.

**Resident overlay**: each package starts with a u32 id (`docs/re/disc.md`); the byte at the group's load base is
that id. g00 0x800DAB18, g01 0x8016BD54, g02 0x800C10E8, g03 0x800BC178, g04 0x8009E0C8. Ids (low byte):

| Entries | Id |
|---|---|
| 000-01D fighters (g00) | 0x37-0x48 |
| MSD 49, PSEL 4A, TEMP 4B, B00R-B0ER 4C-5A, V*** 5B-79, LOAD 7A, CLST 7B, KGM 7C, MSB 7D, MSM 7E, MSR 7F | g00 |
| E00-E0D 80-8D, E0F 8E, E10 8F, E14 90, E16 91, E1B 92, RANK 95, VKGM 96, VMSB 97, VMSR 98, INIT 99, MOVI 9A | g00 |
| g01 copies (fighters, MSD AD, PSEL AE, TEMP AF, ...) | 0x9B-0xDF |
| B00-B0E 1A-28, SD00-SD0B 29-34, LOAD 36 | g02 |
| SQ00-SQ0D 0A-17, MCRD 18, END 19 | g03 |
| TINY 05, 00F 06, DEMO 07, PSEL 08 | g04 |

`tools/lua/ovlnames.lua` logs the name resident at each base whenever it changes (no debugger).
`tools/lua/ovlwatch.lua` (needs `--debugger`, ~7 fps) logs each index lookup with its caller.

## Story path (Kaede, stage counter 8, KO on; frames from a cold boot, approximate)

| Frame | Overlay | Screen |
|---|---|---|
| 3400 | PSEL (g00 + g04) | player select (ready for input ~480 frames after g04 PSEL loads) |
| 4790 | TEMP | VS screen: portraits, name banners, 対 |
| 5300-6100 | VSD, SD??, B??, V000/V0??, fighters | stage intro and the first fight (opponent is random per run, fixed per path) |
| 8100 | MSD (g01) | after the win: two lines on black, then the progress screen ("...が乱入してきた") |
| 8800 | KGM | Kagami cutscene with subtitles (same overlay for all 12 characters) |
| 11000 | TEMP | rival VS screen |
| 11900 / 13000 | B0D / B0E | rival fight (vs 0x0D), boss fight (vs 0x1D) |
| 16300 | VEND, VOPN, VSTF, then E00 | ending (an opening shared by all E overlays, then the character's part, then staff credits) |
| 28400 | V00F, VCNT, then TEMP | results (portrait, score) at +300, "The End" at +2000 |

Without the stage jump, the first win is followed by TEMP again: the win-quote screen (portrait and vertical text).
Losing a fight: VCNT then TEMP (continue screen); left alone it goes back to player select.
Every one of the 12 grid characters reaches its own ending E00-E0B this way (verified, `work/qa/sp_*`).

Loading screens: with Game Settings > 4コマモード on, a package named "TIMS" (id byte 0x6F, the same as VSD) loads
a fan 4-koma from GALOVLCD for ~45 frames before the fight's overlays; the comic stays on screen while they load.
Which comic is shown (61 in GAL_002-062) is not mapped yet: needed for phase 8 graphics QA.

Fight pause: Start once the round clock runs opens the pause menu (ボタン設定, コマンドリスト, タイトルに戻る);
0x8007DE79 reads 1 while paused (guess: part of a display list, but stable across the pause and command-list
scenes).

## Menu screens

0x80093728 (u8): the menu screen. 0 title menu, 1-4 player select for story / VS / sudden death / training, 5
options, 6 game settings, 7 button settings, 8 sound, 9 memory card, 10 save prompt, 11 load prompt; in the extras
menu (mode byte 0x80072B60 = 0x63): 6 extras, 7 キャラクター列伝, 8 its page / イラスト発表!, 9 illustration view.
Title menu items (cursor kept between visits): 0 story, 1 VS, 2 sudden death, 3 training, 4 options, 5 extras.
Options: ゲーム設定, ボタン設定, サウンド設定, メモリーカード, タイトルに戻る. Game settings: 難易度, 対戦時間,
ラウンド数, デモカット, マスクモード, 4コマモード, オプションに戻る. Extras shows only キャラクター列伝 and
イラスト発表! on a fresh card (アートギャラリー and 4コマ漫画鑑賞 are locked).
Setting every byte of the save block (RAM 0x800718E8..+0x7E) to 0xFF at the title menu unlocks アートギャラリー and
4コマ漫画鑑賞 (warp `extras_all`): the menu tests the u16 at 0x80071906 & 0x3FFF for non-zero (MOVI 0x800DBB08). It
has four entries whatever the save (draw loop 0x800DBB84 and cursor 0x800DB878, both `slti v0,v0,4`), so the label
sheet's デモ鑑賞 and タイトルに戻る (GAL_247 rows 4, 5) are never shown. With that, the menu byte reads 0x0B on the
extras menu, 0x08 / 0x09 in the art gallery menu / view; screen byte 0x80071BCD reads 10 extras, 12 the 4-koma
viewer page, 14 a panel zoomed (Circle).
Hidden characters (Musashi, Kagami, ...): L1+L2+R1+R2 at player select per SNK PERFECT DATABASE; not tried yet.

## Saves

`tools/debug/save_layout.md`: one block whose data is RAM 0x800718E8..+0x7F with an XOR byte; `tools/debug/save.py`
edits it. A game-written base card comes from `tools/routes/save_base.txt`.

## Debug tool

`tools/debug/warp.lua` (scene list: `tools/debug/scenes.tsv`, generated by `tools/debug/gen_scenes.py`), checked by
`python -X utf8 tools/debug_check.py`. Pokes only (no debugger): menu presses, the stage counter, P2 HP 0 once the
round clock runs (a KO during the boss intro hung ids 5 and 7), the ending table, and the string viewer (rewrites the
scene overlay's offset table so every slot shows string N).

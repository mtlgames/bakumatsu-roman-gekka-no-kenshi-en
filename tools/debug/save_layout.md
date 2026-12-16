# Memory-card save layout (`tools/debug/save.py`)

One block, product code `BISLPM-86118`, title 幕末浪漫　月華の剣士. Written from Options > メモリーカード > セーブ
(confirm with Left then Circle: the cursor starts on いいえ). On a cold boot the game loads it by itself (the
memory-card check), so `emu.py --sav CARD.mcd` boots with its settings.

Block data at block + 0x200 (card + 0x2200 for the first block):

| Offset | Size | What | State |
|---|---|---|---|
| 0x00-0x7E | 127 | copy of RAM 0x800718E8-0x80071966 (`$s6`+0x58..) | verified (matches a RAM dump byte for byte) |
| 0x0B | 1 | `$s6`+0x63: picks E0F or E10 in the sibling ending path (EXE 0x8002CEB8); 2 on a fresh card | guess: difficulty (レベル3 shown) |
| 0x16 | 1 | Game Settings > 4コマモード (0 off, 1 on): loading screens show the fan 4-koma | verified (diff of two game-written saves) |
| 0x7F | 1 | XOR of bytes 0x00-0x7E | verified (MCRD overlay code 0x800BE59C; `save.py set` reproduces the game's own 4-koma save exactly) |
| 0x80 | | "Psx Gekka Check Data" signature | verified |

Base card: `work/saves/base.mcd` (game-written, default settings; regenerate with the route in docs/re/state.md
§Saves). Edited cases: `work/saves/edit_*.mcd`, proven by
`scene_states.py regen ... --sav-cases "work/saves/edit_*.mcd" --sav-flag 800718FE=01` (the 4-koma byte in RAM).

To map more fields: save twice from the game with one option changed, `cmp -l` the two cards, then add the field to
`FIELDS` in `save.py` and to this table.

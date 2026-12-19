# Voices and the subtitle engine

The spoken lines have no text on the disc. `script/voice.tsv` holds the transcript (by ear: faster-whisper plus
proofreading) and the English; `tools/subs.py` builds it into the game with the engine in `asm/subs.asm`.

- Change a line: edit `script/voice.tsv`, `python -X utf8 tools/subs.py check`, then `tools/build.py`.
- See the text without the game: `python -X utf8 tools/subs.py preview OUT.png [CLIP...]`.
- Watch it in the game: `tools/lua/subcheck.lua` (cues shown, foreign writes into the engine's RAM, stack depth) and
  `tools/lua/soundlog.lua` (sound ids and XA tracks by frame).
- Biography movies: from the `extras_retsuden` warp (savestate), the select is a 5-wide grid of 12 portraits; the
  cursor byte is 0x80075E20 (= movie number). Musashi (12) and Kagami (13) are not on the grid:
  `tools/lua/biocursor.lua --var BIO=12` sets the cursor before the confirm press.

## Where the voices are

| Source | What | Clock |
|---|---|---|
| `STR/*.STR` | 14 biography movies (Akari and Juzoh talk over each fighter) with speech; OPENING is music only | movie frame, 15 a second |
| `XA/*.XA` | tracks 31 (before the boss scene), 38 (prologue narration), 43 and 44 (entering and leaving the biographies) | vblanks while the track plays |
| `GKK` VAB banks | battle shouts and character select | one sample = one line |

**Sound requests** (verified: disassembly, and the runs named below). `0x8004F834(id)` -> `0x8004F8C4`: `0x80050098`
swaps some ids for the select, VS and puppet banks; `0x8006D54C` gives `{tone, bank}` per id (0x76A ids; bank 0xFF =
none); the final id is stored at `0x800936F0`. `0x8004F948` then looks for the bank in the four slots at `0x80098BE0`
(0 = common, 1 = stage, 2 and 3 = fighters or a menu's bank). **If the bank is not loaded nothing is played**, and the
game does ask for such sounds (a Musashi line before the boss in every route). Only a sound that passes reaches
`0x8004FC08` (or `0x8004FBC8`, the second queue) with a0 = tone << 8 | slot.

**Bank number -> file** is the table at `0x8006E420` (two bytes a bank, the archive entry; loader `0x8004F57C`), not the
file's name (verified: sample-size tables in RAM in a fight of each of the 12 characters):

| Bank | File | Who |
|---|---|---|
| 0, 1 | V000, V001 | Kaede, Moriya |
| **2, 3** | **V003, V002** | **Yuki, Okina** (crossed) |
| 4-9 | V004-V009 | Akari, Juzoh, Washizuka, Shikyoh, Amano, Lee |
| A-D | V00A-V00D | Zantetsu, Shigen, Musashi, Kagami |
| 10, 11 | V014, V016 | Aka-Tanuki, Kojiroh: no ids of their own, requested as bank 4 and 6 (`0x8004F998`, `0x80050438`) |
| 1B | VPSE | character select: tones 0-14 replace each fighter's own line (`0x80050098`) |
| 1F | VTMP | VS screen: the announcer calls the names (on screen already, no subtitle) |

VTMP samples 16-18 (one sounds like いざ参る) were never requested in a run; they have no subtitle.
Track 31 was seen in every story route; no caller of track 38 was found, its subtitle is untested in the game.

## Engine

Resident at `0x801FCF90`-`0x801FEC00`, between the largest g01 overlay and the stack. The EXE grows by 0x2000 bytes loaded at
`0x80072000` (BSS): `boot` copies the block up, then jumps to the game's entry point, which clears BSS.

| Hook | Was | Label |
|---|---|---|
| EXE `0x8001BEA8` | `0x8001C920` flip, once a main-loop frame | `tick`: picks the cue, draws |
| EXE `0x8004FB18` | `0x8004FC08` queue a sound | `on_sound`: key = number of the bank in the slot << 8, tone |
| EXE `0x8004FB04` | `0x8004FBC8` second queue | `on_later` |
| MOVI `0x800DD3C8` | `0x8005D2AC` StGetNext | `on_frame`: movie number and frame |

The sound hook sits behind the bank check on purpose. The first version hooked the request and looked the id up: it
showed lines nobody spoke, and gave Okina Yuki's lines, because it trusted the file names for bank numbers.

- Movie and XA 43/44 cues are appended to MOVI (a pointer per movie, then the lists); battle lines, XA 31 and 38 are in
  the resident block, with byte-pair codes. Record format: head of `asm/subs.asm`.
- Text is drawn into VRAM 576-639, 256-288 (4-bit, palette on row 288) and shown as sprites linked behind the last
  entry of the ordering table, so nothing covers it.
- The biography page paints its background once. The first movie frame copies the strip under the text to VRAM 384,296
  and puts it back every frame before the text (no box: D33), and once more when the movie ends or is skipped. The
  strip is one line under the name plate (BIO_BOTTOM), which the page draws over anything placed on it.
- Limits (checked by `subs.py check`): 2 lines, 254 px a line, 214 px in battle (between the style emblems), 22
  characters a second.

## Finding voices again

`tools/voice_xa.py` and `tools/voice_vab.py` export the audio, `tools/voice_whisper.py` transcribes it. Whisper answers
music and noise with ご視聴ありがとうございました: that is never a line.

**Cue starts (D37).** Do not take a start from Whisper: its segment starts run early, often at the previous
segment's end (0.3-0.6 s, up to 1.8 s), so the subtitle showed before the voice. Its word timings were no better:
on a crop around the cue they stuck to the crop's start. What worked (session 16, all 212 movie/XA starts): the
silero VAD that ships with faster-whisper (`faster_whisper.vad.get_vad_model`, 32 ms frames) on the clip's wav, then
the first frame over 0.5 after at least 80 ms under 0.5, from 0.3 s before the old start. It was right for nearly every
cue that was quiet at its start. Where speech or loud music ran across the start, it was wrong about half the time;
those cues were set by eye on spectrograms (-1..+3 s, 250-3500 Hz voice band, 0.1 s ticks). The music under Lee,
Kagami and xa43 hides the VAD; voiced onsets still show as harmonic stacks. Clip -> wav: movie `<NAME>_c01_000_s000007`,
xa31 `01_c02`, xa44 `01_c03`, xa38 `04_c03`, xa43 `05_c00` (in `work/voice/wav/`).
Rows marked "continues the line above" start at a split inside continuous speech: there is no pause to find, so
split where both halves read at the same speed. To see a timing change in the game, make `work/voice/ret.sstate`
fresh from the new build (warp `extras_retsuden`, `--frames 5000 --state-out work/voice/ret.sstate`): a state saved
on the biography select holds the old MOVI cue lists in RAM.

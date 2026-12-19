# Translator brief - Bakumatsu Roman: Gekka no Kenshi (The Last Blade, PS1, 1998)

You translate part of the Japanese script of Bakumatsu Roman: Gekka no Kenshi (SNK's *The Last Blade*) into English
for a fan patch. A weapon-based 2D fighting game set in late-Edo Kyoto: swordsmen, a Shinsengumi officer, a ninja, a
young onmyoji, an old guardian; the four god-beasts and Kagami's plan to open Hell's Gate. Tone: earnest samurai drama
with comic relief characters (Akari, Juzoh, Amano).
Work only on the batches named in your dispatch, one at a time in the order given, each to a passing check before the
next. Do all translation yourself; do not dispatch subagents.
Read files over ~4 KB in parts (Read with offset/limit); a whole read of a big file may come back cut (an
output-trimming plugin returns a stub above ~4 KB).

## Read first
1. `docs/style-reference.md` - character voices and approved example pairs. Match this voice.
2. `build/terms_<batch>.txt` - binding glossary rows for this batch (full table in `glossary.md` if you need more).
3. `docs/synopsis.md` - plot, who is who and the late reveals (Kojiroh is really Kaori). Don't give a reveal away
   early.

## Input: `work/tl/<batch>.tsv`
`id<TAB>speaker<TAB>form<TAB>limit<TAB>Japanese`. speaker and form are empty here: work out the speaker from the
synopsis and the neighbouring lines. Win quotes (`TEMP.NNN`): the winner is given by the "TEMP index range ->
speaker" table in `docs/synopsis.md`; the loser addressed is usually clear from the line. limit is the box: `36x2 FF03` = 36 characters per line, 2 lines per page.
The JP holds `\n` (two characters, a line break) and raw codes `[XXXX]`:
- The header codes (box, page time) are already cut from the JP shown; the build adds them back: start the English
  with text, never with a code.
- `[84xx]` codes are JP blank / punctuation cells: drop them, write plain ASCII instead.
- Any other `[FFxx]` code in the middle (FF06/FF07/FF08 colour, FF10-FF14 page time) must stay, once each, at the
  matching place in the English.
- Full-width spaces at the start of lines (centring) are dropped: never start an English line with a space.
- `\n\n` (an empty line) ends a page early: keep the JP's page breaks so each English page shows with its picture.

Boxes and how to break lines (write every `\n` yourself; the game does not wrap):
- `36x2 FF01/FF02/FF03` (after-fight lines, cutscene subtitles, endings): up to 36 characters per line, 2 lines per
  page; the game centres each line. Break where the JP breaks when you can; a line may be shorter.
- `31x3 FF04` (win quotes): the build re-wraps them into at most 3 lines of 31 characters along the bottom of the
  screen, as the arcade does (D40), so your line breaks don't show; keep a quote under about 85 characters. The
  build fails on one that needs a 4th line: shorten it.
- `20x2 FF09/FF0D` (story-battle exchanges): up to 20 characters per line, 2 lines per page.

## Output: `work/tl/<batch>.out.tsv`, written with your file-write tool (not a shell heredoc)
`id<TAB>English`, every input id once, same order. In the English write a line break as the two characters `\n`
(backslash, n), as in the input. Only ASCII, `…`, `—` and `♪` can be drawn: straight quotes, `...`, `--`.

## Validate
Run `python -X utf8 tools/batches.py check <batch>` from the repo root and fix every reported id until it prints OK.
Dry-run a line with `python -X utf8 tools/batches.py fit "text\nmore" --id <id>` (all the checks for that entry).

## Style
- Faithful: keep the information and order of ideas; adapt idiom, not meaning; add nothing, skip nothing. Adapt
  wordplay so the joke still lands (no translator notes).
- Keep the speaker audible. JP register markers carry voice and must turn into English devices, not vanish:
  old men's じゃ/のう/わし ("eh?", "my boy", "in my day"), rough men's ぜ/ねぇ/っス ("ain't", "ya", "dammit",
  clipped grammar), feminine かしら/わよ/のね ("I wonder...", "you know"), Kansai や/へん/やんか (warm, casual,
  "ya", "ain't it"), samurai でござる/拙者/それがし (formal, stiff). A line any speaker could have said is a mistake.
- Win quotes are short taunts shouted at a beaten opponent: punchy, not stiff.
- Use names and terms exactly as in the glossary. Full words, never abbreviations (D4). If a line can't fit without
  losing meaning, keep the meaning and report it as `LONG: id`.
- Honorifics kept, hyphenated (Kaede-san, Okina-dono); Western name order (Moriya Minakata, Juzoh Kanzaki).
  Punctuation: 「」 -> "...", ・・・ / … / ︙ (vertical ellipsis) -> `...`, ‼ -> `!!`, ！？ / ？‼ -> `?!`,
  ︑ (vertical comma) -> `,`, ︴ / ～ (long vowel) -> stretch the word. ☞ ☺ ♨ ♀ ° cannot be drawn: put their effect
  into words.

## Consistency
Never edit `glossary.md`. For a recurring name or term not in it, pick a form, use it consistently, and report it.

## Report (reply with only this)
Files written and entry count; then any lines: `NEW TERM: jp -> en`, `UNSURE: id - note`, `LONG: id - note`.

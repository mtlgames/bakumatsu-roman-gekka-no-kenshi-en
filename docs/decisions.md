# Decisions

The user's rulings on scope, style and trade-offs, newest last. Read before asking the user anything; if a later
decision replaces one, mark the old one "replaced by D<n>" instead of deleting it. Binding term spellings live in
`glossary.md`; this file holds the why.

| # | Date | Question | Options offered | Decision and reason |
|---|---|---|---|---|
| D1 | 2026-12-16 | Honorifics and name order | keep (-san), drop; JP or Western order | Keep honorifics; Western name order (given name first). Owner's standing answer for one-shot runs. |
| D2 | 2026-12-16 | Romanization source for names | official art, earlier patch, Hepburn | Official English names where they exist (SNK's *The Last Blade* localisation), else an earlier fan patch, else Hepburn without macrons. |
| D3 | 2026-12-16 | Credits | stay Japanese, translate | English. |
| D4 | 2026-12-16 | Abbreviations | engine work first (default), abbreviate | Engine work first (skill default); abbreviate only as a flagged last resort. |
| D5 | 2026-12-16 | Graphics text left in Japanese | none (default), list | Translate all of it (titles, menus, banners, cards); keep the original Japanese logo only if it has no official English version. |
| D6 | 2026-12-16 | Specs and plans | need approval, pre-approved | Pre-approved: keep going through checkpoints, report at the end. |
| D7 | 2026-12-16 | Existing saves, memory cards, savestates | user supplies, none | None provided; build the debug tool as usual. |
| D8 | 2026-12-16 | Review agent for independent reviews | this agent, codex, opencode | `claude` (set by the harness prompt; wins over any other setting here). |
| D9 | 2026-12-16 | Git identity | ask, preset | Already set by the owner's new-game script; do not change it. |
| D10 | 2026-12-17 | English font and boxes (pre-approved, D6) | 16-px cells (20 chars/line); digraph tiles; 8-px half-width cells; VWF | 8-px half-width cells: the engine already draws single 8x16 tiles (codes with bit 0x8000), so no code change and 40 chars/screen line; VWF would need a renderer rewrite for little gain. Text boxes FF01-FF03 widened 32 -> 36 cells (EXE immediates, D4 engine work first). |
| D11 | 2026-12-17 | Vertical win quotes (TEMP) | keep vertical; horizontal in the same panel | Horizontal: English cannot read vertically. The FF04 box handler now lays out 20 cells x 6 lines in the quote panel. |
| D12 | 2026-12-17 | Inline speaker tags (`楓[8401]奴か‼` in KGM / endings) (pre-approved, D6) | drop the name; "Name: line"; keep spacing only | "Kaede: It's him!!": the JP shows the name, English needs a separator to read it as a tag. |
| D13 | 2026-12-17 | Akari's mock-English gag (TEMP.147, .165, E14 まきしまむ) (pre-approved, D6) | plain English; tourist-style syllables | Tourist-style syllables ("Byoo-tee-ful!!"): the line is a joke about her English; the glossary's no-phonetic-spelling rule covers dialect, not this gag. |
| D14 | 2026-12-17 | Title logo (D5 follow-up) (pre-approved, D6) **- replaced by D16** | keep the Japanese logo; replace with *The Last Blade* logo | Keep the Japanese 幕末浪漫 月華の剣士 logo: it is the game's own title art and the English logo belongs to another release (Neo Geo / Western PS1). The title menu below it is translated. |
| D15 | 2026-12-17 | 力 / 技 style emblems (player select, style panel, battle HUD) (pre-approved, D6) | redraw as letters; keep the emblems | Keep: they are logo-like style marks (like the title logo, D14), already labelled POWER / SPEED on player select, and the style panel beside them is in English. Big player-select names are romanized short names (glossary), one line, condensed for 7+ letters; 潜在奥義 = Hidden Arts, 乱舞奥義 = Frenzy Arts. Owner to confirm (asked in status.md "Waiting on the user", with D16). |
| D16 | 2026-12-17 | Title logo, again (phase-6 review: D14 reversed the user's D5, which D6 pre-approval does not allow) | keep the Japanese logo; English lettering | English, as D5 says (an official English title exists): "THE LAST BLADE" lettering in the original's colours (cream fill, red outline, blue shadow) where 月華の剣士 was, and a "BAKUMATSU ROMAN" plate where the four 幕末浪漫 plates were. Our own lettering (Anton), not SNK's Western logo art, which is not on this disc. `tools/titlelogo.py`. |
| D17 | 2026-12-17 | Japanese left inside the fan-comic art (A2; phase-6 review) (pre-approved, D6) | translate everything; translate words, keep painted sound effects; keep all | Words are translated wherever they are (handwritten asides, notes, signs, boards, shouted words); pure sound effects painted into the art (ズバ, ゴゴゴ, バチッ..) stay as drawn, without glosses: they are linework inside 240-px panels, a gloss would cover the drawing, and the sound reads from the picture. D5 lists titles, menus, banners and cards; each kept effect is listed in `docs/re/graphics.md` "Comic leftovers". |

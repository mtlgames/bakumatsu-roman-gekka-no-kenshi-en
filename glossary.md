# Glossary - Bakumatsu Roman: Gekka no Kenshi (The Last Blade, PS1)

Binding for every translator and reviewer. Agents propose additions in reports; only the controller edits this file.

## Rulings (asked of the user once; options and reasons in docs/decisions.md)
- Honorifics: kept, hyphenated (Moriya-san, Kaede-dono, Okina-sama). Name order: Western (given name first).
- Romanisation source: SNK's official English names (The Last Blade) where they exist, else an earlier fan patch, else Hepburn without macrons.
- Credits: English.
- Register / flavour: period drama (bakumatsu, 1860s Kyoto), plain modern English, no thee/thou. Each character keeps a voice: see docs/style-reference.md. Sound effects and cries in the text: plain spelled-out words ("Gyaaah!!", "Hmph...").
- Abbreviations: full names and terms everywhere, prefer engine changes over shortening.

## Style rules
- Punctuation map: 「」 -> "...", 『』 -> '...', … / ・・・ / ︙ (vertical) -> ... (or the … glyph), ‼ -> !!, ！？ -> !?, ︑ / 、 -> comma, ～ / ︴ (long vowel, vertical) -> lengthen the word ("Aaah"), ♪ stays ♪.
- Only ASCII plus … — ♪ can be drawn (fonts/en8x16.txt). No ☞ ☺ ♨ ♀ °: render their effect in words ("Heh heh!").
- Kansai dialect (Akari, Juzoh in places): casual, warm English ("ya", "ain't"), never phonetic spellings. Tosa dialect (Amano): breezy, slangy.
- 兄さん / 姉さん between the siblings: "Brother" / "Sister" (capitalised as a form of address). お師さん / 師匠: "Master".

## Characters
| JP | EN | max | notes | Avoid |
|---|---|---|---|---|
| 楓 | Kaede | | hero; Gaisei's youngest pupil, heir to Seiryu; male | |
| 守矢 / 御名方守矢 | Moriya / Moriya Minakata | | Kaede's elder brother-pupil, accused of killing Gaisei | Moriya Minakata reversed |
| 雪 | Yuki | | Kaede's elder sister-pupil | |
| 慨世 | Gaisei | | the three siblings' master, killed before the story | |
| 翁 / 玄武の翁 | Okina / Genbu no Okina | | old man, Genbu guardian, speaks in old-man register (ワシ, じゃ) | |
| 示源 / 直衛示源 | Shigen / Shigen Naoe | | Kagami's puppet (木偶) who gains a self | |
| 鷲塚 / 鷲塚慶一郎 | Washizuka / Keiichiro Washizuka | | Shinsengumi officer | |
| 李烈火 / 烈火 | Lee Rekka / Lee | | Chinese kenpo master | |
| 斬鉄 | Zantetsu | | ninja | |
| 十三 / 神崎十三 | Juzoh / Juzoh Kanzaki | | big brawler | Juzo, Jyuzo |
| 天野 / 天野漂 | Amano / Hyo Amano | | gambler, drinker | |
| あかり / 一条あかり | Akari / Akari Ichijo | | young onmyoji girl, Kansai dialect | |
| 一条 | Ichijo | | Akari's family name | |
| 嘉神 / 嘉神慎之介 | Kagami / Shinnosuke Kagami | | boss, Suzaku guardian who opens Hell's Gate | |
| 紫鏡 | Shikyoh | | killer of Kojiroh | Shikyo |
| 小次郎 / 真田小次郎 | Kojiroh / Kojiroh Sanada | | Shinsengumi; "Kojiroh" is really Kaori, the twin sister in disguise (late reveal) | Kojiro |
| 香織 | Kaori | | Kojiroh's real name (Kaori Sanada) | |

## Places
| JP | EN | max | notes | Avoid |
|---|---|---|---|---|
| 地獄門 | Hell's Gate | | | Gate of Hell |
| 黄泉 | Netherworld | | "the Netherworld"; 黄泉の力 the power of the Netherworld; 黄泉の門 = Hell's Gate (keep "Netherworld" in it: "the Netherworld's Gate") | Yomi |
| 京 / 京都 | Kyoto | | | |
| 池田屋 | Ikedaya | | the inn of the Ikedaya incident | |

## Items / skills / terms
| JP | EN | max | notes | Avoid |
|---|---|---|---|---|
| 青龍 | Seiryu | | the Azure Dragon god | |
| 朱雀 | Suzaku | | the Vermilion Bird god | |
| 白虎 | Byakko | | the White Tiger god | |
| 玄武 | Genbu | | the Black Tortoise god | |
| 四神 | the Four Gods | | | |
| 新撰組 / 新選組 | Shinsengumi | | | |
| 剣聖 | Sword Saint | | | |

## Decisions from earlier batches
- (none yet)

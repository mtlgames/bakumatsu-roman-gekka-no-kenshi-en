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
- Kansai dialect (Akari, Juzoh in places): casual, warm English ("ya", "ain't"), never phonetic spellings. Amano: Edo-style rough gambler (ねぇ, ゼ): slangy, swaggering. Tosa dialect (Aka-Tanuki: きに, じゃき, ぜよ): folksy, boastful.
- Exception: Akari's mock-English gag (TEMP.147, TEMP.165, "まきしまむ" in E14) may use tourist-style syllables ("Byoo-tee-ful!!"): it is the joke.
- Speaker tags: where a JP line starts with a name and a [84xx] separator (`楓[8401]奴か‼` in KGM and the endings), write "Kaede: It's him!!" (name, colon, line).
- 兄さん / 姉さん between the siblings: "Brother" / "Sister" (capitalised as a form of address). お師さん / 師匠: "Master".
- Katakana used for emphasis on common words (ケンカ, ホンマ, ボウズ, ウワサ..) has no fixed English: translate by context like the kanji/kana spelling.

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
| 武蔵 | Musashi | | Musashi Akatsuki | |
| あか狸 | Aka-Tanuki | | a tanuki disguised as Akari, Tosa dialect | Red Tanuki |
| 晴明 | Seimei | | Abe no Seimei, Akari's famous ancestor | |
| 大僧正 | High Priest | | | Archbishop |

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
| 万年桜 | Eternal Cherry Tree | | | |
| 剣質選択 | Choose Style | | player-select header; 力 / 技 styles = Power / Speed (emblems kept, D15) | |
| 潜在奥義 | Hidden Arts | | Power style's super moves | |
| 乱舞奥義 | Frenzy Arts | | Speed style's combo supers | |
| 局中法度 | Shinsengumi Code | | | |
| 壬生狼 | Wolves of Mibu | | the Shinsengumi's nickname | |
| 修羅 | Shura | | "a fiend of Shura", "Shura's path" | |
| 陰陽道 | Onmyodo | | | |
| 活心一刀流 | Kasshin Itto-ryu | | a sword school (TEMP.064: whose is unchecked, see docs/polish.md) | |
| 木偶 / デク | dummy / Puppet | | Kagami's word for Shigen ("dummy"); 木偶の示源 as a speaker tag: "Puppet Shigen" | |
| 天誅 | judgment | | "Heaven's judgment" | |
| 陰陽師 | onmyoji | | | |
| 雪待 | Yukimachi | | E08.010, probably a teahouse or quarter (unconfirmed) | |
| 攘夷派 | anti-foreign faction | | | |
| 影武者 | body double | | | |
| 正義の炎 | flame of justice | | Lee | |
| 尽忠報国 | Loyalty to the end, service to the nation | | Shinsengumi motto | |

## Decisions from earlier batches
- b001: the Kagami defeat block (E00.013-017, copied in E01/E02 and later endings) ends "...that, too... is aesthetics, then." (polish pass: then = the musing か); every copy uses the same English (unified 2026-12-17, `tools/samejp.py` lists identical JP with differing English: "......Foolish humanity... / I was to wipe it out, history and all...", "Yet to fall to the likes of you.", "...To live on in defeat, bearing my shame... would be too foolish.", "The great pit of my ambition... // To rot away together with it..." (re-broken in phase 8 so no page ends mid-sentence; all 11 copies)).
- b001: 気の流れ -> "the energy" (no "ki").
- b006: Shikyoh's ☞☺♨ symbols -> giggles or words ("heh heh", "hee hee"); ° dropped.

## Gallery graphics (phase 6 redraws)
- 虎徹 Kotetsu (Shigen's adopted daughter); 暁武蔵 Musashi Akatsuki; 玄武の翁 Genbu no Okina; 大悟朗 Daigoro; ちび太 Chibita; 福助 Fukusuke.
- Era names romanized with the year in parentheses: 弘化3年 = Koka 3 (1846). Units kept with metric: 5 shaku 8 sun (176 cm), 16 kan (60 kg).
- Menus: 設定 = Setup; に戻る = Back to; 対戦 = VS; 弱斬り/強斬り = Weak/Strong (Slash where it fits); 弾き = Repel.
- Battle calls (G13): 真剣勝負 = Cross Swords!; 最終決戦 = Final Battle; 斬 = Slash!; 決 = Finish!; 一閃 = Flash!;
  時間切れ = Time Up; 引き分け = Draw; 相殺 = Clash!; 一本目..五本目 = Round 1..5; 完全勝利 = Perfect!; VS-screen 対 = VS.
- Fan comics: エングリッシュ = Engrish; 守矢んジャー = Moriyanger; お師さん = Master.
- 餓狼の剣士 = Fatal Fury Swordsman, 龍虎の剣士 = Art of Fighting Swordsman (comic parodies of the SNK titles); キャラクター列伝 = Character Biographies; 中間デモ = Mid Demo; 特典 = Bonus; 4コマ漫画鑑賞 = 4-Koma Comics; おみくじ = fortune slip.

## Move names (command lists G9, `gfx/cmdlist.tsv`)
- Romanized, not translated (D2: the official *Last Blade* move lists romanize them too): Hepburn, no macrons, long
  vowels dropped (東風 Tabakaze and 疾風 Hayate as the official lists read them, 嵐討 Ranto), particles kept as words (黄泉への罠 = Yomi e no Wana).
- Exception to the Places table: inside a move name 黄泉 = Yomi (the romanization of the name); in dialogue it stays
  "the Netherworld" (Avoid: Yomi).
- Shared prefix, then ": " (one cell budget: names are at most 9 cells): 一刀 / 逸刀 = Itto, 活心 = Kasshin,
  晨明 = Shinmei, 亀舞 = Kibu, 式神 = Shikigami, 真 = Shin, 刮目 = Katsumoku, 焦脚 = Shokyaku, 最終 = Saishu,
  迷児死哀 = Meiji Shiai, 劾鬼 = Gaiki, 天文 = Tenmon, 奥義 = Ogi, 秘奥義 = Hiogi (Akari's and Aka-Tanuki's lists
  drop the Gaiki / Tenmon prefixes: her overlay cannot grow, see cmdlist.tsv notes). Second-level suffixes the same way (逸刀・新月・裏 = Itto: Shingetsu: Ura).
- A prefix dropped for space is a D4 last resort: flag it in `docs/polish.md` "Command list".
- Open before release (polish.md "Command list"): check against the official English move lists (D2); unsure
  readings 亀笠 Kamegasa vs 亀舞 Kibu, 狂喜 / 凶飢 (same reading kyoki: glossed "Meiji Shiai: Joy" / "Meiji Shiai: Hunger" to tell them apart).

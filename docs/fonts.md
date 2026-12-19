# Fonts

Every font or glyph sheet the build reads ends up inside the released patch, so its licence must allow that. One row
per file; a font with no known licence doesn't go into a release.

| File | Source (URL, version) | Licence | Redistributable in a patch | Used for | Changes made |
|---|---|---|---|---|---|
| fonts/en8x16.txt | drawn for this project (2026-12-17) | MIT, same as repo | yes | every glyph-cell string: one 8x16 tile per letter (`tools/enfont.py`, `tools/insert.py`) | outline added by `enfont.py` |
| fonts/LiberationSans-{Regular,Bold}.ttf, LiberationSerif-{Regular,Bold}.ttf | github.com/liberationfonts/liberation-fonts 2.1.5 | SIL OFL 1.1 (`fonts/licenses/Liberation-OFL.txt`) | yes | gallery lettering (credits, profiles, captions) via `typeset.py` | none |
| fonts/ComicNeue-{Regular,Bold}.ttf | github.com/google/fonts ofl/comicneue (2.51) | SIL OFL 1.1 (`fonts/licenses/ComicNeue-OFL.txt`) | yes | 4-koma speech balloons (A2) | none |
| fonts/hudname.txt | the game's own HUD name lettering (PS1 sheet GKK_096 0x4C = SNK arcade fix ROM 234-s1), cut into letters; G H I N P R T b c p - drawn for this project | the game's art (as every redrawn TIM); the drawn letters MIT | yes (rebuilt from the player's disc art; the file is 7-row ASCII masks) | player-select names and VS name plates (D38, `tools/hudfont.py`) | shadow computed, letters cut from words |
| fonts/Anton-Regular.ttf | github.com/google/fonts ofl/anton | SIL OFL 1.1 (`fonts/licenses/Anton-OFL.txt`) | yes | heavy display lettering (sound effects, title strips) | none |

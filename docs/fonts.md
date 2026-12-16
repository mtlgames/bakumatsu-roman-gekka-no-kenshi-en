# Fonts

Every font or glyph sheet the build reads ends up inside the released patch, so its licence must allow that. One row
per file; a font with no known licence doesn't go into a release.

| File | Source (URL, version) | Licence | Redistributable in a patch | Used for | Changes made |
|---|---|---|---|---|---|
| fonts/en8x16.txt | drawn for this project (2026-12-17) | MIT, same as repo | yes | every glyph-cell string: one 8x16 tile per letter (`tools/enfont.py`, `tools/insert.py`) | outline added by `enfont.py` |

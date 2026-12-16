# Skill gotchas

One line each: the reference file it belongs in, then the fact.

- emulator-qa.md (PCSX-Redux): `L.on_exec`/`L.on_read` with `--debugger` ran at ~7 fps (a 3000-frame hook run took 5.5 min and timed out at 8500): build PS1 warps from RAM pokes and find code paths with short hook runs from a savestate.
- emulator-qa.md (warp.lua.template): a scene must not count as reached while its last `wait` step is still running; the first warp.lua stopped 600 frames early and its proof shots were fades (blank final frame).
- emulator-qa.md (scene_states.py): every scene run re-reads warp.lua, so editing it during a regen failed one scene with a Lua syntax error; regen again after edits.
- emulator-qa.md (Debug tool): with no single mode byte (cooperative task scheduler), the byte at each overlay group's load base (the package id) made a good scene flag; scenes that load the same overlay twice need an occurrence count in the warp.
- emulator-qa.md (String viewer): for per-overlay string tables, a viewer can rewrite the resident overlay's offset table in RAM so every slot points at string N (no hook needed); limit it to the scene's own overlay, since rewriting other tables on the path derailed the story.
- platform-ps1.md (mkpsxiso): with a multi-track dump, `mkpsxiso -o` writes one image holding every track; split it at Track 2's INDEX 00 to get files that hash like the dump's per-track .bin. Rebuilt files can stay out of the dumped tree via per-file `source=` (resolved from the XML's folder), leaving the tree pristine.
- emulator-qa.md (PCSX-Redux Lua): `L.shot(name)` without `.png` leaves the raw framebuffer dump under that name (only `*.png` names are converted afterwards); always give the extension.
- pipeline.md (Extract): text stored as indices into per-scene glyph bitmaps has no character table to decode with; hash each 16x16 bitmap (they are shared across sheets: 22,555 uses were 672 bitmaps), label the hashes by eye from rendered pages, then a read-only reviewer pass over the decoded text caught ~20 look-alike misreads (太/大, 抜/技, small vs large kana: check glyph height). Windows OCR had no Japanese pack; MS Gothic template matching was ~60% right.
- pipeline.md (Recon): a 2-layer 4bpp glyph sheet interleaved the layers per 16-px row (32 glyphs per row: 16 in bits 0-1, then 16 in bits 2-3), not one whole layer after the other; the wrong order still decoded the first 16 glyphs, so a 'verified on the first string' check passed. Verify on a later string too.

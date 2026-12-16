# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 1. Research and recon (phase 0 setup passed 2026-12-16). Last build: none yet.
- **Done:** Step 0: repo wired (`tools/hooks/pre-commit`, `core.hooksPath`, `tools/skill.py`, `tools/check.py`, `tests/test_rom.py`), `rom.sha1` for the Redump-style cue + 2 bins, PCSX-Redux nightly 1065 + SCPH-5500 BIOS, mkpsxiso 2.30, armips 0.11.0, xdelta3 3.1.0 fetched into `tools/`. `emu.py --selfcheck --frames 2400` passes on the original (Start skips the intro movie); smoke route `tools/routes/boot.txt` ends on the title screen. Guard hook loaded (sed canary blocked). Owner's once-per-project answers recorded as D1-D9 in `docs/decisions.md`. Phase 0 check is `tools/doctor_check.py` (doctor + guard + smoke without `$(...)`, so the harness can run it without a POSIX shell).
- **Next:** Phase 1 recon: `dumpsxiso` the disc, find the text files (Shift-JIS?), pointer tables, font, compression, free space; graphics-text survey (`docs/re/graphics.md`). Look for an earlier fan patch / official The Last Blade names (Kaede, Moriya, Yuki, Okina, Shigen, Zantetsu, Lee Rekka, Juzoh, Shikyoh, Amano, Akari, Keiichiro, Hyo, Washizuka...).
- **Open bugs:** none.
- **Waiting on the user:** (not blocking) the PCSX-Redux GUI keyboard check was not done by hand in this unattended run; headless input works (selfcheck). Redump hash not cross-checked online.

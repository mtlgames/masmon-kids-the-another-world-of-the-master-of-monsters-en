# Skill gotchas

- SKILL.md (Step 0.3): `emu.py --selfcheck` at its defaults (Start, frame 900) can't pass here: the screen is still black and Start does not skip the intro movie. `--mash-key circle --frames 1450` passes.
- SKILL.md (Step 0.3): "keyboard input works in the GUI" can't be confirmed by an unattended agent; `--selfcheck` proves pad input only.
- emulator-qa.md (§Hooks, PCSX-Redux): assigning `PCSX.getRegisters().pc` inside `L.on_exec` did not redirect execution on PCSX-Redux `qa-3`; waiting for the EXE's end sentinel in `L.on_frame`, patching RAM instructions directly, and calling `PCSX.invalidateCache()` redirects `main()` cleanly without `--debugger`.
- emulator-qa.md (§Hooks, PCSX-Redux): Lua `io.open()` resolves relative paths against PCSX-Redux's own folder, not the repo root; pass absolute paths (or `ROOT .. rel`) via `--var`.
- pipeline.md (§Extract): 57 COMD lines contain 02 inside control arguments. A byte search for the terminator truncates them. Skip argument bytes in both the extractor and the RAM viewer.
- pipeline.md (§Extract): CHR can have another text pool after commands and pointers. A kana scan also misses the fixed level template at EXE +0xEC590. Check all pointers and full-width Latin and digit runs.
- platform-ps1.md (§Text): PRE +0x1864 was a one-glyph shop counter copied by lwl/lwr. Search for isolated aligned SJIS pairs followed by the game terminator and NUL.
- platform-ps1.md (§EXE): a load in a jump delay slot feeding the target instruction passed armips -erroronwarning and drew one repeated glyph in PCSX. Test pixel patterns, not just boot success.
- pipeline.md (§Marker): battle names used a second renderer with no reference to the main font. Corrupt tiles where IDs should appear exposed the independent 4bpp kana path.
- emulator-qa.md (§Hooks): this game's narration leaves ink in transparent pixels between test pages. Boot each field plate independently and account for duplicated texels at screen-quad seams in pixel tests.
- translation.md (§Review): `qa_gate.py check` answers only for the rows in its manifest. Compare the manifest with the generated chapter list, or a dropped row passes.
- graphics.md (§Survey): "the Japanese is gone" also passes for a label nobody translated. Fail on an empty English cell unless a list gives the reason.
- translation.md (§Story pass): labels that say when a branch is shown need the interpreter's own jump commands. Intersecting conditions called common lines the last alternative; a bit set over every party combination tells them apart.
- emulator-qa.md (§Text coverage): `textcover.py` matches only hex tokens (`^TEXT ([0-9A-Fa-f]+)`), so string-viewer logs that print alphanumeric IDs (`comd_000004`) are silently ignored unless mapped to unique 32-bit hex tags in `build/strings.tsv`.
- graphics.md (§Edit and re-import): multi-sheet TIM sets (`MISTAI.BIN`) can shuffle palette row indices per sheet; gradient text must match target RGBs against each sheet's own palette rather than hardcoding palette indices from sheet 0.
- pipeline.md (§Release): `assets/release.py` invokes `tools/batches.py chapters` and requires exit 0; repos that intentionally omit non-story UI/table JSONs from story chapters need a `tables:` exclusion line in `docs/synopsis.md` so `chapters` still fails on unplaced story files while exiting 0 for release regeneration.

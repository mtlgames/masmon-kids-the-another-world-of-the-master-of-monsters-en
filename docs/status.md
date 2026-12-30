# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 3. Identity build is next; phase 2 (debug tool) is done. Last build: none yet.
- **Done:**
  - Phase 0 (setup): repo wired (`rom.sha1`, hooks, decisions D1-D9); tools in `tools/`; original disc boots and passes `--selfcheck`.
  - Phase 1 (research and recon): full RE documented in `docs/re/` (`disc-and-memory.md`, `text.md`, `graphics.md`, `game-state.md`, indexed in `docs/re/README.md`).
  - Phase 2 (debug tool):
    - Built `tools/debug/warp.lua` + `tools/debug/scenes.tsv` (36 cold-boot scenes covering title, sound, load, all 5 narrations, pre/post/TV-news/final story events, master & monster select, prep/spellbook/shop buy-orb/buy-book/sell, mission cards 00/20/31, battle maps/unit menu/info menu/unit status card/system menu/config/game over, stage results, inter-stage save, ending credits & illustration; plus `GOD`/`FAST` cheats and dynamic `event_N`/`card_N`/`battle_N`/`prep_N` overrides). Works without `--debugger` by patching `main()` in RAM once `SLPS_014.26` loads (`PCSX.invalidateCache()`).
    - Captured real game-written base memory card (`work/saves/base.mcd`, auto-captured by `tools/debug/check_phase2.py` when absent), documented save layout & all 5 checksums (`tools/debug/save_layout.md`), built `tools/debug/save.py` + unit tests (`tests/test_save.py`), and generated edited saves (`work/saves/test_stage05.mcd`, `work/saves/test_stage12.mcd`).
    - Built in-game string viewer (`tools/debug/string_viewer.lua` + `tools/debug/view_strings.py`) rendering arbitrary `SLPS_014.26`/`COMD.BIN`/TSV string IDs inside the real dialogue box (verified on `COMD[0]` strings `0..5` at 2× zoom, logging `TEXT <id>` for `textcover.py`).
    - Verified `python -X utf8 tools/debug/check_phase2.py` (`scene_states.py regen`) exit 0: **38/38 ok** (36 cold-boot states + proof shots in `work/states/`, 2 edited saves loading to stages 5 and 12 via `801E0888=03`).
- **Next:** phase 3 (identity build): unpack disc with `dumpsxiso`, repack with `mkpsxiso` (`tools/build.py` running `tools/check_rom.py` first), and prove byte-identical rebuild via an automated test in `tests/`.
- **Open bugs:** none.
- **Waiting on the user:** nothing. Non-blocking notes: (1) keyboard input in PCSX-Redux GUI unconfirmed (unattended run; pad input proven); (2) `MOV.STR` opening anime FMV has Masaaki Endoh's vocal song with no burned-in text — re-encoding it to add song subtitles would carry ~24 MB into the xdelta patch (above `patchaudit.py`'s 16 MB default), so decide in Phase 6/9 whether to add runtime subtitles, leave song unsubtitled, or approve carry limit; (3) `MAP.BIN` has 7 diegetic 3D modern-Japan map signs (including Prime Minister Reima's banner `MAP.BIN[037]`) — default to redrawing story-relevant banners and keeping/redrawing minor signs per Phase 6 review.

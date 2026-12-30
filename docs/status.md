# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 2. Debug tool is next; phase 1 (research and recon) is done. Last build: none yet.
- **Done:**
  - Phase 0 (setup): repo wired (`rom.sha1`, hooks, decisions D1-D9); tools in `tools/`; original disc boots and passes `--selfcheck`.
  - Phase 1 (research and recon): full RE documented in `docs/re/` (`disc-and-memory.md`, `text.md`, `graphics.md`, `game-state.md`, indexed in `docs/re/README.md`).
    - Confirmed no prior English patch or tools exist.
    - Mapped ISO9660 layout (18 files, uncompressed), dynamic `CdSearchFile` table (`0x801A7DFC`), all 12 `.BIN` 16-bit sector tables, PS-X EXE (`SLPS_014.26` @ `0x800E0000`, `$gp=0x801DF890`), and 3 MIPS overlays at `0x80020000` (`PRE.BIN[0]`, `SEL.BIN[46]`, `SEL.BIN[49]`).
    - Verified Shift-JIS text engine (`0x80149734`, 11×11 1bpp -> 4bpp RAM buffer -> `LoadImage`, 70 callers in EXE + 16 in `PRE.BIN[0]`) via disassembly and live PCSX-Redux breakpoint (`work/qa/recon_probe/log.txt`); mapped all control codes (`0x01..0x1F`) and all text ranges across `SLPS_014.26`, `COMD.BIN` (68 chunks @ `0x80012000`), `CHR.BIN` (34 chunks @ `0x80016000`), and `PRE.BIN[0]` (159 strings @ `0x80020000`) with 0 unmapped Shift-JIS runs.
    - Verified 63.7 KB contiguous free space in `SLPS_014.26` (`0x801BA20C..0x801CA0D7`, vacated JIS Level-1 kanji bitmap, single code ref at `0x80149B70`).
    - Completed full static TIM graphics-text survey across all `.BIN` archives + FMV/XA review (`docs/re/graphics.md`): title/menu/HUD atlases (`OTH.BIN[000,001]` + duplicate `SEL.BIN[088]`, `SEL.BIN[045,046,085,087,090]`, `PRE.BIN[080,081,085,087,088,089]`), 36 mission cards (`MISTAI.BIN`), 67 monster roster sheets (`SEL.BIN[048..081]` + `PRE.BIN[047..079]`), 3 credits sheets (`END21.BIN[001..003]`), TV news bulletin (`EVE.BIN[277]`), quake/tsunami alerts (`MAG.BIN[003]`), and modern-stage diegetic map signs (`MAP.BIN`).
- **Next:** phase 2: build `tools/debug/warp.lua`, `tools/debug/scenes.tsv`, save editor (`tools/debug/save.py`), and string viewer hooked at `0x80149734`; pass `scene_states.py regen` for every scene/menu/shop/battle/card/ending/credits screen. Start from `docs/re/game-state.md` (`0x801E0598` stage, `0x801E0888` mode, `0x801E08AC` event).
- **Open bugs:** none.
- **Waiting on the user:** nothing. Non-blocking notes: (1) keyboard input in PCSX-Redux GUI unconfirmed (unattended run; pad input proven); (2) `MOV.STR` opening anime FMV has Masaaki Endoh's vocal song with no burned-in text — re-encoding it to add song subtitles would carry ~24 MB into the xdelta patch (above `patchaudit.py`'s 16 MB default), so decide in Phase 6/9 whether to add runtime subtitles, leave song unsubtitled, or approve carry limit; (3) `MAP.BIN` has 7 diegetic 3D modern-Japan map signs (including Prime Minister Reima's banner `MAP.BIN[037]`) — default to redrawing story-relevant banners and keeping/redrawing minor signs per Phase 6 review.

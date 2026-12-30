# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 1. Research and recon is next; phase 0 (setup) is done. Last build: none yet.
- **Done:** repo wired (hooks, `rom.sha1`, instructions, decisions D1-D9); emulator, BIOS, armips, mkpsxiso and xdelta3 in `tools/`; original disc boots; `emu.py --selfcheck --mash-key circle --frames 1450` passed (pad input and Lua reach the game).
- **Next:** phase 1: earlier patches and docs, then `docs/re/` (encoding, pointers, text ranges, free space) and the graphics-text survey. `python -X utf8 tools/disc.py x work/disc` extracts the 18 files. Mashing Circle from a cold boot reaches the prologue text at about frame 1800 and the first scene at about frame 3300.
- **Open bugs:** none.
- **Waiting on the user:** nothing. Not confirmed: keyboard input in the emulator's own window (needs a person at the screen; pad input is proven).

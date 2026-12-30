# Skill gotchas

- SKILL.md (Step 0.3): `emu.py --selfcheck` at its defaults (Start, frame 900) can't pass here: the screen is still black and Start does not skip the intro movie. `--mash-key circle --frames 1450` passes.
- SKILL.md (Step 0.3): "keyboard input works in the GUI" can't be confirmed by an unattended agent; `--selfcheck` proves pad input only.
- emulator-qa.md (§Hooks, PCSX-Redux): assigning `PCSX.getRegisters().pc` inside `L.on_exec` did not redirect execution on PCSX-Redux `qa-3`; waiting for the EXE's end sentinel in `L.on_frame`, patching RAM instructions directly, and calling `PCSX.invalidateCache()` redirects `main()` cleanly without `--debugger`.
- emulator-qa.md (§Hooks, PCSX-Redux): Lua `io.open()` resolves relative paths against PCSX-Redux's own folder, not the repo root; pass absolute paths (or `ROOT .. rel`) via `--var`.

# Skill gotchas

- SKILL.md (Step 0.3): `emu.py --selfcheck` at its defaults (Start, frame 900) can't pass here: the screen is still black and Start does not skip the intro movie. `--mash-key circle --frames 1450` passes.
- SKILL.md (Step 0.3): "keyboard input works in the GUI" can't be confirmed by an unattended agent; `--selfcheck` proves pad input only.

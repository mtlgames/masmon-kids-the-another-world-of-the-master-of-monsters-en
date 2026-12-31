# MasMon Kids: The Another World of the Master of Monsters (PlayStation, SLPS-01426) English translation

Skill: translate-retro-game (Claude Code: plugin, enabled in .claude/settings.json; other agents: its SKILL.md); `python tools/skill.py` prints its folder. Read its SKILL.md before ROM, text or QA work. `"$(python tools/skill.py)"` works in bash and PowerShell; never paste a `plugins/cache/` path.

## Commands (run from repo root)
- Hooks:    `git config core.hooksPath tools/hooks` (once per clone)
- Setup:    `python -X utf8 tools/check_setup.py` (doctor + smoke on the original disc)
- Build:    `python -X utf8 tools/build.py --en` (English; `--marker` = ID probes, no flag = identity) -> build/masmon_kids_en.bin + .cue. Phase 7 gate: `tools/check_build.py`. `python -X utf8 tools/check_marker.py` rebuilds and tours. See `docs/re/marker.md`.
- Check:    `python -X utf8 tools/check.py` (tests + lint in parallel; the pre-commit hook runs this)
- Smoke:    `python -X utf8 tools/skill.py emu.py build/masmon_kids_en.cue --out work/qa/smoke --frames 1500 --smoke`
- Warp:     `python -X utf8 tools/debug/check_phase2.py [--rom "<cue>"] [--resume]` (wraps `scene_states.py regen tools/debug/scenes.tsv --warp tools/debug/warp.lua --out work/states` + `work/saves/test_*.mcd`); string viewer: `tools/debug/view_strings.py`; save editor: `tools/debug/save.py` (never ask the user to play to a scene)
- Release:  `python -X utf8 tools/release.py --version 1.0` (phase 9 writes it; local zip only, never publish without the user)
- Disc:     `python -X utf8 tools/disc.py list`, or `x work/disc` to extract every file
- Clean:    `python -X utf8 tools/skill.py clean.py` (published projects: lists rebuildable/downloadable files; `--yes` deletes)

## Paths
- Original disc: `rom/MasMon Kids - The Another World of the Master of Monsters (Japan).cue` + `.bin` (one MODE2/2352 track; gitignored; SHA-1s in `rom.sha1`, checked by `tools/check_rom.py`). Double-quote the name in shells.
- Tools (gitignored, this repo's own copies from the skill's `fetch_emu.py`; version and URL in each `SOURCE.txt`): `tools/pcsx/` PCSX-Redux QA fork qa-3 (https://github.com/mtlgames/pcsx-redux/releases/tag/qa-3), BIOS `tools/bios/scph5500.bin` (`psx-bios`), `tools/mkpsxiso/` v2.30, `tools/armips/` v0.11.0, `tools/xdelta3/` v3.1.0.
- Savestates: `work/states/`. Proof shots: `work/qa/shots/`; `docs/screenshots/` holds only the 4 project-page images.
- Text: `script/`. Tables: `tbl/`. Glossary: `glossary.md`. RE notes index: `docs/re/README.md`. Fonts and their licences: `docs/fonts.md`. Skill quirks met here: `docs/skill-gotchas.md`.

## Rulings
- Edit source files (.py .lua .asm .tbl .json) only with the file-edit tool; scripts here read and analyse, never `.replace()` and write back.
- Subagents: dispatch the agent types (translator, reviewer, visual-qa, playtester, graphics) shipped by the plugin as `translate-retro-game:TYPE` (Claude Code), `.codex/agents/` (Codex) or `.opencode/agents/` (opencode), never general-purpose. Independent reviews: the skill's `review_agent.py` with `codex`.
- The user's decisions, with the options and reasons: `docs/decisions.md`. Read it before asking the user anything; add each new ruling there the same session.
- Player bug reports: GitHub issues (`gh issue list --label bug`). Copy the attached save into `work/states/`, reproduce in the emulator, fix, commit with `Fixes #N`, and update `docs/status.md`.
- Input: Circle confirms and skips the intro movie; Start and Cross do not skip it. The screen is black until about frame 1200 of a cold boot.
- Keep waits short: run independent emulator jobs side by side (`emu.py` caps the slots machine-wide) with only the frames needed.

## Status
`docs/status.md`: done, next, open bugs. `docs/status.json`: each phase's check and whether it passed (rules inside); flip `passes` only after its check exits 0. Update both at the end of every session.

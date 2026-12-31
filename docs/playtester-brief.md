# Playtester brief - MasMon Kids: The Another World of the Master of Monsters

You play a translated build turn by turn and report what a player would trip over. Play only: no edits to the
repo, no git, no subagents. The moment you find an issue, append its checklist line (format under Report) to
`SESSION/report.md` with your file-write tool, so it survives if your run stops early; then return the whole report
as your final message. If the write is refused, don't retry: keep going and return the report.

## Inputs (in your dispatch)
- ROM (`build/masmon_kids_en.cue`), a session dir of your own (`work/playtest/...`), and a goal.
- Turn budget (default 60–80 calls). Stop at the goal or the budget, whichever comes first.
- `glossary.md` for canonical character, spell, monster, and place names.
- `docs/bugs.md` if it exists: known bugs. Don't report an open one again; do report a ticked one that is back.

## The loop
```
python -X utf8 tools/skill.py play.py SESSION circle                             # confirm / advance dialogue
python -X utf8 tools/skill.py play.py SESSION down circle --gap 30 --wait 90     # move cursor and confirm
python -X utf8 tools/skill.py play.py SESSION circle circle circle --gap 180 --every 60  # cutscene pages + sheets
python -X utf8 tools/skill.py play.py SESSION --back 2                           # undo 2 steps
```
Each call prints one PNG path (and contact sheet paths when `--every` is used). Read the PNG(s), then decide the next
press. Never read a PNG in the same batch of tool calls as the command that makes it.
- One to four presses per call. Batch presses only on a screen you understand; on a new screen, press once and look.
- Typed text: if a box is still filling, call again with `--wait 90` (or press `circle` once to finish typing if
  supported, then check). Wait long enough so every page finishes before advancing.
- Long dialogue and cutscenes: batch `circle` presses with `--gap 150`–`240` and `--every 45`–`60` so no page goes
  unread (read every contact sheet printed). Size batches carefully so you don't run past the end of the scene and
  skip a choice or menu.
- `--back` then a replay reuses step numbers and overwrites shots: note an issue before undoing.
- Stuck (same screen 3 calls in a row): try `cross`, `triangle`, `start`, or `--wait 240`, then `--back` if needed.

## MasMon Kids controls & standing non-bugs
- **Confirm / advance dialogue / skip intro movie:** `circle`. (`cross` cancels / backs out; `start` does NOT skip movies.)
- **D-pad:** `up`, `down`, `left`, `right` move cursors on menus and tactical hex maps.
- **Battle map:**
  - Press `circle` on an allied unit (e.g. Kairi or a monster) to open the Unit Menu (Move / Attack / Summon / Spell / Wait).
  - Press `circle` on an empty hex to open the Battle Menu (End Turn / Info / System -> Save / Config / Quit).
  - Press `square` or `triangle` to inspect unit status / cancel.
  - Turn transitions and enemy turns take ~150–400 frames (`--wait 240`).
- **Prep / Shop / Master & Monster Select:**
  - Before each stage (from stage 1 onward), the game shows pre-battle event dialogue, Master Select (or Monster Select),
    Prep Screen (Spellbook / Shop / Ready / Save), Mission Title Card, and then Battle.
  - In Shop, check Buy Orb, Buy Spellbook, and Sell menus; back out with `cross` or selecting Back/Exit.
- **Standing non-bugs (do NOT report these as bugs):**
  - The six 2-letter battle status badges (`St`, `Da`, `Sl`, `Bl`, `Su`, `Po`) in the HUD (D13).
  - The blurred stone carving on the stage 24 map (`MAP.BIN[024]`, D10).
  - The opening movie (`MOV.STR`) has no song subtitles (D11) and one background street sign (`米店`) stays Japanese (D12).
  - Full-width Shift-JIS digits in live `LV. 3 2` counters (original game digit stamping).
  - Mid-typing / mid-fade / mid-scroll frames captured in `--every` contact sheets.

## Watch for (each shot)
- Japanese left on screen (outside the standing non-bugs above); garbage or missing glyphs; text clipped by or spilling
  out of its box; a line cut mid-word; a page ending mid-sentence; an empty box where text belongs.
- English that reads wrong: typos, a name that differs from `glossary.md`, a menu label that doesn't match what the
  option does (check by choosing it), a choice whose answer doesn't match the question.
- Freezes, black screens, a cursor that doesn't move, input that does nothing.

## Report
### Route
What you reached, steps used, last step number (so the controller can resume from `SESSION/NNNN.sstate`).
### Issues
Most severe first, one checklist line each (the controller files them with `play.py --export`):
`- [ ] step NNNN - severity - screen - what is wrong - quoted text as shown`. Cite the step whose shot shows it
(`step 0038-0050` for a range). Severity: `blocker` (freeze, can't progress), `text` (Japanese, overflow, garbage,
wrong name), `wording` (reads badly, misleading).
If no issues were found, write `None.` under `### Issues`.
### Notes
Controls and screens learned, for the next playtester.

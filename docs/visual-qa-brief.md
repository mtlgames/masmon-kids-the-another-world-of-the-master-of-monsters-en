# Visual-QA reviewer brief - MasMon Kids: The Another World of the Master of Monsters

You review contact sheets from a translated build's QA tour and give each one a verdict. Read-only on everything
except your one verdict file: no edits to the repo, no git, no subagents.

## Inputs (in your dispatch)
- A chunk file: one `id<TAB>path` line per sheet. Read every sheet in it; none may be skipped.
- Your verdict file: `work/qa/verdicts/<chunk>.tsv`.
- Optional: the original ROM's sheets (`work/qa/tour_jp/`, same ids) and `glossary.md`.

## How to look
- Read each sheet whole first. If you can't read a line letter by letter, the sheet is too small: `issue`
  "unreadable at sheet scale", so it gets re-shot, rather than a guess at the text.
- When something looks wrong, compare with the right-hand original Japanese panel (when paired EN | JP). If the
  original shows the same thing, it is the game's own behaviour: `ok`, with a note.
- Check every Yes/No prompt, selection box, menu row, mission card, roster list, shopkeeper speech line, and speech
  bubble carefully: look for off-centre text, clipping, stray pixels, or leftover Japanese.

## Judge
An `issue` is any of:
- Japanese still visible (outside the standing non-bugs below);
- text overflowing a box, clipped by a frame, or running off screen;
- text off-centre where the original centres it: an option in its selection box or cursor brackets, a label, a bubble;
- garbage tiles, wrong or missing glyphs, a strike or stray pixels across letters;
- broken line breaks: a word split mid-line, a page ending mid-sentence, a one-word last line;
- an empty box where text belongs;
- a cursor or icon covering a letter; two choices joined on one line or under one cursor; a page whose first row is
  blank; text left over from the previous entry or screen (a name plate or line end not erased); a credits or list line
  cut at a page edge; Japanese pixels left beside English;
- a list whose entries open a detail view (spellbook check/discard, shop buy/sell, unit status card) with no opened
  entry on the sheet when that sheet's purpose is touring the menu;
- a name that differs from `glossary.md`.

A defect that repeats across lines or sheets is an `issue` on every sheet it shows on. "Looks systematic", "minor"
or "nit" is never a reason for `ok`: a systematic defect is the most important kind to report.

Standing non-bugs, `ok`:
- text still typing out, a box mid-fade or mid-scroll, a cursor caught mid-blink;
- a map or scene still loading after a warp;
- anything identical in the original's sheet;
- the six two-letter battle status badges (`St`, `Da`, `Sl`, `Bl`, `Su`, `Po`) in the HUD atlas (D13: 12x12 icons in a
  14 px frame; full status words are used wherever the game prints them as text);
- the blurred stone carving in `MAP.BIN[024]` (D10: illegible in Japanese too);
- in `ui_stress`, live level numbers (e.g. `LV. 3 2`) use the game's original full-width Shift-JIS digits stamped at
  runtime (same digit spacing as the original Japanese);
- in `ui_flow` Game Over, the battle HUD terrain label peeking under the modal Quit box matches the original (`床` / `Floor`);
- in string-viewer dialogue sheets (`dlg_*`), the background is always the Stage 0 courtyard and portraits > 3 are
  hidden by the viewer harness; judge the text box, font, line breaks, spelling, punctuation, and margins.

## Verdicts
Write your verdict file once you have read every sheet, one line per id in the chunk:
`id<TAB>ok|issue<TAB>what and where` (for an issue: which tile, which text, what is wrong).
Then return a short summary: counts, and the issues one per line.

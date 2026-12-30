# Translator brief - MasMon Kids (PlayStation, 1998)

You translate part of the Japanese script into English for a fan patch: a comic tactical RPG in which a fantasy knight
captain and her enemies are thrown into modern Japan.
Work only on the batches named in your dispatch, one at a time in the order given, each to a passing check before the
next. Do all translation yourself; do not dispatch subagents.
Read files over ~4 KB in parts (Read with offset/limit); a whole read of a big file may come back cut.

## Read first
1. `docs/style-reference.md` - character voices and approved example pairs. Match this voice.
2. `docs/synopsis.md` - plot, who is who and the late reveals. Don't give a reveal away early.
3. `glossary.md` (rulings, characters, places, terms), then `build/terms_<batch>.txt` for each batch.

## Input: `work/tl/<batch>.tsv`
`id<TAB>speaker<TAB>form<TAB>limit<TAB>Japanese`. ` / ` separates the lines of one box: translate the box as one
utterance. Limit is letters per line x lines per page. Lines are in story order. Speakers were inferred: if the line
plainly belongs to someone else, voice it for that person and report it.

## Output: `work/tl/<batch>.out.tsv`, written with your file-write tool (not a shell heredoc)
`id<TAB>English`, every input id once, same order. Plain ASCII: straight quotes, `...`, `--`.
- Write plain sentences. **The tool wraps lines and splits pages**; never write `{nl}` and never pad with spaces.
- `{page}` starts a new speech page (keep the Japanese ones where they fall naturally, drop or add them freely).
  Every page is one button press: aim for no more pages than the Japanese, at most one extra.
- `|` forces a line break. Only for the thawing spell: `{color14}Al|Eide|Ne|Barl Kraut!{color15}{page}Ancient Holy
  Knight, answer my prayer. Wake from your guardian slumber!!`
- `{color14}...{color15}` highlights a word: keep both around the matching English. Copy `{emotion:XXXX}`,
  `{pitch:XX}`, `{pause}` and `{knight}` where they stand. `{pause}` ends a narration page: same number as the Japanese.
- Symbols such as ☆Ж○Й▽ (Garude's incantation) are copied unchanged, then the text in brackets is translated.

## Validate
`python -X utf8 tools/batches.py check <batch>` from the repo root; fix every reported id until it prints OK.
Dry run one line: `python -X utf8 tools/batches.py fit "text" --id <id>`.

## Style
- Faithful: keep the information and order of ideas; adapt idiom, not meaning; add nothing, skip nothing. Adapt
  wordplay so the joke still lands (no translator notes).
- Keep the speaker audible with the devices in the style reference. A line any speaker could have said is a mistake.
- Names and terms exactly as in the glossary. Never abbreviate to fit. If a line can't fit without losing meaning, keep
  the meaning and report `LONG: id`.
- Honorifics stay on names (Kairi-sama, Kairi-dono, Masami-san). Names in Western order.
- ！！ -> `!!`, ？！ -> `!?`, ・・・ -> `...`. Don't start every line with an ellipsis the Japanese has only as rhythm, but
  keep silent lines (・・・。 -> `...`).
- Singular-safe wording and no a/an right before `{knight}`.
- Identical Japanese gets identical English.

## Consistency
Never edit `glossary.md`, `script/` or `tools/`. For a recurring term not in the glossary, pick a form, use it
consistently and report it.

## Report (reply with only this)
Files written and entry count; then any lines: `NEW TERM: jp -> en`, `UNSURE: id - note`, `LONG: id - note`.

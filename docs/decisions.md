# Decisions

The user's rulings on scope, style and trade-offs, newest last. Read before asking the user anything; if a later
decision replaces one, mark the old one "replaced by D<n>" instead of deleting it. Binding term spellings live in
`glossary.md`; this file holds the why.

D1-D9 come from the owner's standing answers for harness runs.

| # | Date | Question | Options offered | Decision and reason |
|---|---|---|---|---|
| D1 | 2026-12-30 | Honorifics and name order | keep (-san), drop; JP or Western order | Keep honorifics; Western order (given name first) |
| D2 | 2026-12-30 | Romanization source for names | official art, earlier patch, Hepburn | Official English where it exists, else an earlier fan patch, else Hepburn without macrons |
| D3 | 2026-12-30 | Credits | stay Japanese, translate | English |
| D4 | 2026-12-30 | Abbreviations | engine work first (default), abbreviate | Skill default: engine work first, abbreviate only as a flagged last resort |
| D5 | 2026-12-30 | Graphics text left in Japanese | none (default), list | Translate all (titles, menus, banners, cards). Keep the original Japanese logo only if it has no official English version |
| D6 | 2026-12-30 | Specs and plans | need approval, pre-approved | Pre-approved: go through every checkpoint without asking |
| D7 | 2026-12-30 | Existing saves, memory cards or savestates | - | None provided: build the debug tool |
| D8 | 2026-12-30 | Review agent | claude, codex, opencode, antigravity | `codex` |
| D9 | 2026-12-30 | Publishing | - | Never `gh release create`, never change the repo's visibility. The run ends at a built and verified release zip |
| D10 | 2026-12-31 | Signs painted on the 3D maps (agent default under D5) | redraw the story banner only, redraw all | Redraw all legible ones; the blurred carving in `MAP.BIN[024]` stays (`docs/re/graphics.md` §6) |
| D11 | 2026-12-31 | Opening movie song (agent default, the owner may overrule) | burn in subtitles (~24 MB more in the patch), runtime overlay, none | None: the lyrics are never on screen in Japanese either |
| D12 | 2026-12-31 | The 米店 (Rice Shop) sign in the opening movie (agent default under D5, the owner may overrule) | redraw the frames and re-encode `MOV.STR` (~24 MB more in the patch), keep | Keep: a street sign behind the action for one shot, nothing in the story refers to it, and re-encoding would soften the whole movie. It is the only Japanese on screen in the movie and the one exception to D5 besides D10's carving |
| D13 | 2026-12-31 | Abbreviations left in the graphics (flagged under D4) | widen, abbreviate | Only the six status badges in the HUD atlas: 12x12 icons in a 14px frame packed side by side, so two letters each: St (Stone), Da (Dazed), Sl (Asleep), Bl (Blind), Su (Stun), Po (Poison). The full word stands wherever the game writes the status out |
| D14 | 2027-01-01 | Releasing v1.0 after the battle-panel font fix | full re-tour and visual review, skip | Owner: skip the re-tour, publish as v1.0, then clean up. The QA verdicts cover the build before the fix (`38888f6f`); the fix itself was checked in the HUD, roster, attack forecast and summon card. Replaces D9's ban on `gh release create` for v1.0 only; the owner then approved making the repo public, the same day |

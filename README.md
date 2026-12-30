# MasMon Kids: The Another World of the Master of Monsters English translation

Unofficial English fan translation of **MasMon Kids: The Another World of the Master of Monsters** (PlayStation,
Toshiba EMI, 1998, SLPS-01426): the source text and tools that build the patch.

**Work in progress:** there is no patch to download yet.

**Found a bug?** [Report it](../../issues/new/choose): untranslated text, typos, overflow, crashes. Attaching a savestate
helps most.

## Translation status

| Part | Status |
|---|---|
| Dialogue and story | Not started |
| Menus, items, skills, system messages | Not started |
| Title screen, logos, graphics with text | Not started |
| Voiced movies | Not started |
| Credits | Not started |

## What's here

| Path | What it is |
|---|---|
| `script/` | Every text block: original Japanese and English. Translation fixes go here. |
| `glossary.md` | Binding names, terms and style rules. |
| `tools/` | Python build chain: extract, insert, lint, release. |
| `tests/` | unittest suite (disc-dependent tests skip when the disc is absent). |
| `docs/re/` | Reverse-engineering notes. |
| `docs/decisions.md`, `docs/status.md`, `docs/status.json` | Rulings with their reasons; current progress and open bugs; each phase's check and whether it passed. |
| `docs/fonts.md` | Fonts used and their licences. |
| `AGENTS.md` | Instructions for coding agents (`CLAUDE.md` points to it). |
| `.codex/agents/`, `.opencode/agents/` | Subagent types (translator, reviewer, visual QA, playtester, graphics) for Codex and opencode; Claude Code gets them from the plugin. |

## Build your own patched disc

Needs Python 3.12+ and your own dump of the Japanese game.

```sh
git clone https://github.com/mtlgames/masmon-kids-the-another-world-of-the-master-of-monsters-en
cd masmon-kids-the-another-world-of-the-master-of-monsters-en
# copy your dump to rom/, as
#   MasMon Kids - The Another World of the Master of Monsters (Japan).cue
#   MasMon Kids - The Another World of the Master of Monsters (Japan).bin
#   (.bin: 220008432 bytes, SHA-1 c5f59777f6e6389ec777324960733ec8f9581e20; any other dump is refused, see rom.sha1)
python -X utf8 tools/build.py                          # -> build/masmon_kids_en.bin + .cue (not written yet)
python -X utf8 tools/check.py                          # tests + text lint
```

## Support

If you enjoy this translation, you can support my work on Ko-fi:

[![Support me on Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/minhnhattonthat)

## Licence

Tools and English translation: MIT. The original Japanese text in `script/` is Toshiba EMI's and is included only so
the translation can be checked against it. MasMon Kids is (c) Toshiba EMI; this project is not affiliated with them.
Do not share patched discs.

The translation was made with extensive AI assistance (Claude by Anthropic). Corrections are very welcome.

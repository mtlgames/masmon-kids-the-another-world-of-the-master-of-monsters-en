# MasMon Kids: The Another World of the Master of Monsters — English Translation

Unofficial English fan translation of **MasMon Kids: The Another World of the Master of Monsters** (PlayStation,
Toshiba EMI / SystemSoft, 1998, `SLPS-01426`): complete source script, redrawn graphics tables, build tools, and
xdelta3 patch pipeline.

**Status:** v1.0 is out: get the patch from [Releases](https://github.com/mtlgames/masmon-kids-the-another-world-of-the-master-of-monsters-en/releases) (no pre-patched discs are distributed).

**Found a bug?** [Report it](../../issues/new/choose): untranslated text, typos, overflow, or crashes. Attaching a
memory card (`.mcd`) or savestate helps most.

## Screenshots

| Title | Story | Battle | Menus |
|---|---|---|---|
| ![Title](docs/screenshots/01-title.png) | ![Dialogue](docs/screenshots/02-dialogue.png) | ![Battle](docs/screenshots/03-battle.png) | ![Menus](docs/screenshots/04-menu.png) |

## Translation status

Verified against `build/masmon_kids_en.bin` via `tools/check_jp_left.py` (0 leftover Japanese runs across
`SLPS_014.26`, `PRE.BIN`, `COMD.BIN`, and `CHR.BIN`), `textcover.py`, `boxes.py`, independent visual QA, and
chapter-by-chapter emulator playtesting.

| Part | Status | Notes |
|---|---|---|
| Dialogue, narration, and battle quotes | **100% translated** | All 2,726 active script strings across `SLPS_014.26`, `COMD.BIN`, `CHR.BIN`, and `PRE.BIN` |
| Menus, spells, monsters, shop, and system messages | **100% translated** | Custom 6px shared Latin font + 4px compact battle-HUD font (`tools/asm/latin.asm`), full-width Shift-JIS BIOS memory-card title |
| Title screen, logos, mission cards, and map signs | **100% translated** | All 127 TIM sheets redrawn in English (`tools/gfx.py`), including all 36 mission cards, monster rosters, TV news/spell alerts, and legible 3D map signs |
| Opening movie (`MOV.STR`) | **Kept as original** | No Japanese credits or on-screen lyrics in the original; vocal song has no subtitles (D11) and one background street sign (`米店`) stays Japanese to avoid re-encoding the 24 MB FMV (D12) |
| Ending credits | **100% translated** | All role headings and staff names redrawn in English (`END21.BIN[001..003]`, D3) |

## Base disc requirements

Apply the patch only to a clean Redump-verified Japanese dump of **MasMon Kids - The Another World of the Master of
Monsters (Japan)** (`SLPS-01426`, single MODE2/2352 data track):

| File | Size (bytes) | CRC32 | MD5 | SHA-1 |
|---|---:|---|---|---|
| `MasMon Kids - The Another World of the Master of Monsters (Japan).bin` | `220,008,432` | `09131B8C` | `5c619f6a288f99a78da175a1edc48a8e` | `c5f59777f6e6389ec777324960733ec8f9581e20` |
| `MasMon Kids - The Another World of the Master of Monsters (Japan).cue` | `131` | `81AFEDC5` | `b793b8d1d7ca23ff46220bbeba31fd0a` | `897431ab995af3e425b2364abeb0c259ff185391` |

## How to patch

1. Use **Delta Patcher** (GUI) or **xdelta3** (`xdelta3 -d -s "MasMon Kids - The Another World of the Master of Monsters (Japan).bin" MasMon_Kids_EN_v1.0.xdelta masmon_kids_en.bin`).
2. Pair `masmon_kids_en.bin` with a matching `.cue` sheet:
   ```cue
   FILE "masmon_kids_en.bin" BINARY
     TRACK 01 MODE2/2352
       INDEX 01 00:00:00
   ```
3. **Cold boot:** Always start from a cold boot or a normal memory card save (`.mcd`). Do not load savestates created
   on the Japanese disc or an earlier patch version, as savestates retain old executable code and VRAM graphics.
4. **Tested emulator:** Verified on **PCSX-Redux** (with `SCPH-5500` Japanese BIOS). Circle confirms and skips the
   intro movies; Cross cancels.

## Known issues & translation notes

- **Battle status icons (D13):** The six 12×12 status icons in the HUD atlas use two-letter badges (`St` Stone, `Da`
  Dazed, `Sl` Asleep, `Bl` Blind, `Su` Stun, `Po` Poison) due to their fixed 14 px frames; full status names appear
  wherever text is printed.
- **Stage 24 stone carving (D10):** The blurred stone carving on `MAP.BIN[024]` is illegible in Japanese too and is
  left untouched.
- **Opening movie (D11, D12):** The opening FMV song (*Wild Wind*) has no subtitles (matching the Japanese release),
  and one brief background rice-shop sign (`米店`) in `MOV.STR` stays Japanese so the video is not re-encoded.
- **Ending credits romanization:** Staff names with no published English credit were romanized from their kanji and
  may differ from a person's preferred reading.
- **Chapter 7 route fix (`docs/terms-kept.tsv`):** In the original Japanese, a late-game branch where Yuko leaves
  without Crank still had Kairi say "cover Crank"; the English says "Cover Yuko" on that branch and keeps the shared
  line neutral.

## What's here

| Path | What it is |
|---|---|
| `script/` | Every text block: original Japanese and English. Translation fixes go here. |
| `gfx/` | Graphics-text tables (`labels.tsv`, `cards.tsv`, `rosters.tsv`, `survey.tsv`). |
| `glossary.md` | Binding names, terms and style rules. |
| `tools/` | Python build chain: extract, insert, graphics redraw, lint, QA tour, release. |
| `tests/` | `unittest` suite (disc-dependent tests skip when the disc is absent). |
| `docs/re/` | Reverse-engineering notes (`disc-and-memory.md`, `text.md`, `graphics.md`, `game-state.md`, `marker.md`). |
| `docs/decisions.md`, `docs/status.md`, `docs/status.json` | Rulings with reasons; progress; machine-readable phase gates. |
| `docs/fonts.md` | Fonts used and their licences. |
| `AGENTS.md` | Instructions for coding agents (`CLAUDE.md` points to it). |

## Build your own patched disc

Needs Python 3.12+ and your own dump of the Japanese game.

```sh
git clone https://github.com/mtlgames/masmon-kids-the-another-world-of-the-master-of-monsters-en
cd masmon-kids-the-another-world-of-the-master-of-monsters-en
# copy your dump to rom/, as:
#   MasMon Kids - The Another World of the Master of Monsters (Japan).cue
#   MasMon Kids - The Another World of the Master of Monsters (Japan).bin
python -X utf8 tools/build.py --en                     # -> build/masmon_kids_en.bin + .cue
python -X utf8 tools/check.py                          # tests + text lint + graphics check
python -X utf8 tools/release.py --version 1.0 --force  # full release gate + xdelta3 patch zip
```

## Credits & fonts

- Translation, reverse engineering, font patches, and tools: Minh-Nhat Ton-That (`mtlgames`).
- Fonts used for rendered graphics (see [docs/fonts.md](docs/fonts.md)): custom 6px/4px bitmap fonts (`tools/latin.py`,
  MIT), Liberation Sans 2.1.5 (SIL OFL 1.1), Lilita One 1.002 (SIL OFL 1.1), and Anton 2.116 (SIL OFL 1.1).

## Support

If you enjoy this translation, you can support my work on Ko-fi:

[![Support me on Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/minhnhattonthat)

## Licence

Tools and English translation: MIT. The original Japanese text in `script/` is Toshiba EMI / SystemSoft's and is
included only so the translation can be checked against it. MasMon Kids is (c) SystemSoft Co. / (c) 1998 Toshiba EMI;
this project is unofficial and not affiliated with them. Do not share pre-patched discs or ROMs.

This translation was made with extensive AI assistance (Claude by Anthropic and Gemini by Google). Corrections and bug
reports are very welcome.

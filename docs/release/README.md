# MasMon Kids: The Another World of the Master of Monsters — English Translation v{VERSION}

Unofficial English fan translation of **MasMon Kids: The Another World of the Master of Monsters** (PlayStation,
Toshiba EMI / SystemSoft, 1998, `SLPS-01426`). No pre-patched ROMs or disc images are included.

## Translation status

| Part | Status | Notes |
|---|---|---|
| Dialogue, narration, and battle quotes | 100% translated | All 2,726 active script strings across `SLPS_014.26`, `COMD.BIN`, `CHR.BIN`, and `PRE.BIN` |
| Menus, spells, monsters, shop, and system messages | 100% translated | Custom 6px shared Latin font + 4px compact battle-HUD font, English BIOS memory-card title |
| Title screen, logos, mission cards, and map signs | 100% translated | All 127 TIM sheets redrawn in English (36 mission cards, monster rosters, alerts, legible 3D signs) |
| Opening movie (`MOV.STR`) | Kept as original | No song subtitles (matches Japanese); one background street sign (`米店`) stays Japanese |
| Ending credits | 100% translated | All role headings and staff names in English |

## Disc verification

Base image (`MasMon Kids - The Another World of the Master of Monsters (Japan).bin`, Redump):
- {BASE}
- MD5: `5c619f6a288f99a78da175a1edc48a8e`

Patched image (`masmon_kids_en.bin`):
- {PATCHED}

## How to apply

1. Apply `MasMon_Kids_EN_v{VERSION}.xdelta` to your clean Japanese `.bin` using **Delta Patcher** or **xdelta3**:
   ```
   xdelta3 -d -s "MasMon Kids - The Another World of the Master of Monsters (Japan).bin" MasMon_Kids_EN_v{VERSION}.xdelta masmon_kids_en.bin
   ```
2. Create a matching `masmon_kids_en.cue` file beside `masmon_kids_en.bin`:
   ```
   FILE "masmon_kids_en.bin" BINARY
     TRACK 01 MODE2/2352
       INDEX 01 00:00:00
   ```
3. **Cold boot:** Start from a cold boot or a normal memory card save (`.mcd`). Savestates from the Japanese disc or
   an earlier patch version carry old executable code and VRAM graphics and should not be used.
4. **Emulator tested:** Tested end-to-end in **PCSX-Redux** with `SCPH-5500` BIOS. Circle confirms and skips intro
   movies; Cross cancels.

## Known issues & notes

- The six 12×12 battle status icons in the HUD use two-letter badges (`St`, `Da`, `Sl`, `Bl`, `Su`, `Po`) to fit their
  14 px frames; full status names are shown wherever text is printed.
- The blurred stone carving on Stage 24 (`MAP.BIN[024]`) is illegible in Japanese too and remains untouched.
- The opening movie song (*Wild Wind*) has no subtitles (matching the Japanese original), and one brief background
  rice-shop sign (`米店`) in `MOV.STR` stays Japanese to avoid re-encoding the FMV.
- Ending credits staff names without a published English spelling were romanized from kanji.

## Credits & legal

- Translation, reverse engineering, font patches, and tools: Minh-Nhat Ton-That (`mtlgames`).
- Source & bug reports: https://github.com/mtlgames/masmon-kids-the-another-world-of-the-master-of-monsters-en
- Fonts: custom 6px/4px bitmap fonts (MIT), Liberation Sans 2.1.5, Lilita One 1.002, Anton 2.116 (SIL OFL 1.1).
- Unofficial fan translation; MasMon Kids is (c) SystemSoft Co. / (c) 1998 Toshiba EMI. Do not distribute pre-patched
  discs. Made with extensive AI assistance (Claude by Anthropic and Gemini by Google).

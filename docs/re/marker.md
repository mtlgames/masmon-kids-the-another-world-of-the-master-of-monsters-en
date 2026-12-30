# Marker build and window sizes

Run `python -X utf8 tools/check_marker.py`. It rebuilds the disc with the English engine, checks the image contents, boots PCSX-Redux and regenerates the evidence under `work/qa/marker/`. Use `tools/build.py --marker` for just the build. The unflagged CLI still produces an identity disc.

## Translating to the measured limits

Use `windows.group(e)` and [boxes.tsv](../boxes.tsv) for the field and line budget. The final column is lines per page. The numeric limit is in English characters, including spaces. For the `px` row 28 letters consume 168px. The original `max` is a storage size in **bytes**, including commands. Keep it separate from line limits. No automatic word wrap. Page on `{page}` in dialogue and `{pause}` in narration. The latter uses a different window and pacing. Check timing with final text.

- Speech and straight frames both use a 168×60 texture with 16px pitch, including the two variants without portraits. The portrait area remains reserved. Four rows of 28, including a visible final stroke on the wait page, fit. The original COMD lines at 002890, 0151C0, 0278C0 and 027914 exceed this hard width by 1–2 Japanese glyphs. The marker shortens those rows and pads after the terminator. Reflow the English. The project checks the pixel width for this group to keep the overlong originals in the TSV. Count the longest knight expansion at every `{knight}`.
- Narration uses 256×140 with 18px pitch, eight rows. Use 40 characters per line. Keep the 16px horizontal margin across the texture. The first typewriter draw starts about frame 891 in the narration warp.
- In the prep unit list, PRE +1F64 copies 25 bytes of each tabbed summary. These are a 12-byte name, tab, 12-byte class. It appends the 13-byte EXE +EC590 template and overwrites bytes 8–11 of that template with two full-width digits. Preserve the half-space and newline. The other two summary columns have 6 and 4 bytes. Do not shift the separate header's first 12 bytes. Check the exceptional color control on Takeru.
- The shop copies 18 bytes of the 30-byte book body. Keep the color byte before that body. Leave space for the runtime charges at record offsets 25–28 and use the last two bytes for the counter. PRE +1864 is a separate copy of that counter. The equipment message concatenates a 12-byte knight and an 18-byte suffix. Use spaces for fixed padding.
- The card title is 19 full-width CP932 glyphs plus NUL. Use full-width English. The test checks the game-written card at block 1 +4. The BIOS has its own font. Its appearance in the console's card browser remains untested.
- Dynamic labels can have a smaller upload rectangle than the group's longest member. Until relocation and call-site review, respect the individual byte limit too. Widen the UI or relocate when necessary. For phase 6 export the actual translation via `windows.export(path, markers=False, lang="en")` after formatting the fixed fields.

## Engine

The original dialogue control dispatch, 11-row mask blitter, numeric Shift-JIS path, sound and VRAM upload remain in place. `tools/asm/latin.asm` intercepts lookup at 80149B48 and advance at 80149CAC. Printable ASCII 20–7E consumes one byte and advances 6px (three framebuffer bytes). Odd-length expansions join directly. The default knight in the marker has five letters including brackets. The font occupies 801C9100..801C9929, code starts at 801C9000.

Terrain names in the unit panel had their own path: four sites (80112478, 80112FDC, 801152EC, 80117490) called the shared 8px renderer and uploaded 8px per source byte into a 48x12 field, so English stopped at six letters. `latin.asm` points them at the compact renderer below and always uploads the whole field: 11 letters before the orb at pixel 45 (`TERRAIN` in `check_marker.py`; in game with "Bus Stop", "Guard Booth" and "Residence" in `work/qa/terrain/sheet.png`).

The separate battle-name renderer at 8014A780 copied 8px katakana tiles from RAM. Its six callers include 80112014 (HUD) and 8011E67C (roster). The latter showed tile noise on the first ASCII build. These callers use 4px per string byte excluding the terminator, or a 72px rectangle for eight special names. The new path draws 4px ASCII directly from the supplied name in both cases. It uses 801C8000..801C8BDF and code at 801C8C00. Reserve 801C8000..801CA0D7 from relocation. Keep the original non-kanji font for live numbers.

## Evidence and scope

The 2,730 two-character IDs in `ids.tsv` are unique within this extraction. Look them up there to recover the stable file-offset IDs. Very short strings omit brackets. Marker runs use all available original bytes without moving pools or controls, except for the documented padding. Five blanks and twelve numeric tables or digit entries remain data. `text.tsv` splits columns and includes shared names under each applicable width. The check reads every inserted record back from the rebuilt track.

The tour uses actual menu routes for the HUD, roster, spellbook, inspection, discard, shop, config and save screens. The original stage-zero event and narration exercise both typewriters. `run/viewer/` reopens the real dialogue box with full-width stress pages, a variable, a pickup, a battle quote and an EXE event. `tools/debug/boxes.lua` logs caller, width, height, offsets, advance, source and destination with `--debugger`.

For rare single-line fields and menu templates, `fields.tsv` indexes the rows in `run/fields/N/fieldsN.png`, eight per frame. `tools/debug/fields.lua` invokes the game's renderer with isolated field rectangles in the narration scene. The widths test conservative source-column budgets with the new font. These shots prove ink width in the renderer. They do not exercise the original surrounding cursor, clipping, translation timing or every caller. The final four rows test all 95 printable ASCII codes. The script runs only in PCSX memory.

The live shopkeeper speech, prep buttons, master and summon selection sheets, save confirmation, results artwork and battle commands use graphics even where similar script records exist. See [graphics.md](graphics.md). Recheck these in the graphics pass. The gate covers the extractor's records and the listed probes. It cannot detect every unvisited code-built string or certify final layout.

# Disc layout, executable map, archives, and free space

All addresses and offsets refer to the verified original dump in `rom.sha1` (`SLPS-01426`, NTSC-J).

## 1. Prior work (verified)
- Web search confirmed **no public English fan-translation patch, script dump, or community RE tools** exist for *MasMon Kids: The Another World of the Master of Monsters* (`SLPS-01426` / Major Wave reissue `SLPM-86520`).
- Developer: SystemSoft (with Yokohama Dynamite); publisher: Toshiba EMI (1998).

## 2. Disc ISO9660 layout (verified — `tools/disc.py list`)
Single MODE2/2352 track, 18 files total. All 12 `.BIN` archives are exact multiples of 2048 bytes (1 sector).

| File | LBA | Size (bytes) | Sectors | Role |
|---|---:|---:|---:|---|
| `SYSTEM.CNF` | 23 | 68 | 1 | `BOOT = cdrom:\SLPS_014.26;1`, `TCB=4`, `EVENT=10`, `STACK=801fff00` |
| `SLPS_014.26` | 24 | 1,052,672 | 514 | Main PS-X EXE (0x800 header + 0x100800 payload -> `0x800E0000..0x801E0800`) |
| `SEQ.BIN` | 538 | 4,126,720 | 2,015 | PS1 VAB (`pBAV`) soundbanks, VB waveforms, and SEQ (`pQES`) music |
| `EVE.BIN` | 2,553 | 13,199,360 | 6,445 | Event scenes: 295 TIMs (70 unique), VAB/VB audio, 3D TMD/animation data |
| `COMD.BIN` | 8,998 | 167,936 | 82 | **68 event script & dialogue chunks** (loaded to `0x80012000`) |
| `MAP.BIN` | 9,080 | 5,783,552 | 2,824 | Battle maps: 3D geometry, terrain data, 62 TIMs (51 unique) |
| `CHR.BIN` | 11,904 | 6,017,024 | 2,938 | Character/monster sprites (514 TIMs) + **34 battle-quote dialogue chunks** (loaded to `0x80016000`) |
| `OTH.BIN` | 14,842 | 368,640 | 180 | Shared UI raw template (sec 0..5), **7 UI/FX TIMs** (sec 6..100), SE VAB/VB (sec 101..179) |
| `SEL.BIN` | 15,022 | 1,947,648 | 951 | Title/select/monster-roster TIMs (92 TIMs) + **2 MIPS overlays** (sec 734..770 MDEC player, sec 771..773 title/select) |
| `MAG.BIN` | 15,973 | 2,324,480 | 1,135 | Magic spell VFX data + 7 VFX TIMs (includes emergency-alert overlay TIM) |
| `MONPAT.BIN` | 17,108 | 202,752 | 99 | Monster animation/pattern tables (loaded to `0x80014000`) |
| `PRE.BIN` | 17,207 | 1,998,848 | 976 | **Prep/Shop/Spellbook/Config MIPS overlay** (sec 0..41 -> `0x80020000`) + 91 UI/portrait/monster-roster TIMs |
| `MISTAI.BIN` | 18,183 | 1,253,376 | 612 | **36 Mission title & clear-condition card TIMs** (17 sectors each) |
| `END21.BIN` | 18,795 | 1,284,096 | 627 | Ending illustrations + **3 credits sheets** + studio logo + `END` screen (30 TIMs) |
| `END.XA` | 19,422 | 95,010,816 | 46,392 | Mode 2 Form 2 XA audio stream (file 1, ch 0/1) |
| `TO.STR` | 65,814 | 2,267,136 | 1,107 | Toshiba EMI intro FMV (~7.4 s, video + XA audio; English only) |
| `MOV.STR` | 66,921 | 24,848,384 | 12,133 | Opening anime FMV (~80.9 s, video + Masaaki Endoh vocal theme song) |
| `DMY/DMY.DAT` | 79,055 | 29,360,128 | 14,336 | Outer-edge dummy padding (verified: zero references in EXE or overlays) |

## 3. Dynamic CD file loading & archive sector tables (verified — disassembly)
- **ISO9660 lookup (`0x800E6D30`):** At boot, `SLPS_014.26` loops over all 15 entries at `0x801A7DFC` (file `0x0C85FC`, stride `0x30`: 24-byte path `\<NAME>;1` + 24-byte runtime `CdlFILE`) and resolves every file's LBA dynamically via `CdSearchFile` (`0x80190CF8`). Shifting file LBAs during disc rebuild is therefore natively supported as long as the ISO9660 directory is valid.
- **No compression (verified):** All loaders (`0x80104E58`, `0x80104ED0`, `0x800F1C10`, `0x800E9D7C`, `0x80180604`) read raw 2048-byte sectors via `CdRead` straight into RAM with no decompression pass. Every subfile inside every `.BIN` archive is sector-aligned and indexed by a signed 16-bit (`int16`) sector-offset table in `SLPS_014.26` (`-1` separates groups; sector count = `table[i+1] - table[i]`):

| Archive | File-table entry (`0x801A7DFC + i*0x30`) | Sector table RAM addr | EXE file offset | Entries | Total sectors |
|---|---:|---:|---:|---:|---:|
| `MAP.BIN` | `[0]` `0x801A7DFC` | `0x801A96EC` | `0x0C9EEC` | 224 | 2,824 |
| `EVE.BIN` | `[1]` `0x801A7E2C` | `0x801CAAAC` | `0x0EB2AC` | 500 | 6,445 |
| `CHR.BIN` | `[2]` `0x801A7E5C` | `0x801A9308` | `0x0C9B08` | 374 | 2,938 |
| `OTH.BIN` | `[3]` `0x801A7E8C` | `0x801A8D88` | `0x0C9588` | 10 (`0..101, -1`) | 180 (sec 101..179 = VAB/VB) |
| `COMD.BIN` | `[4]` `0x801A7EBC` | `0x801CAE98` | `0x0EB698` | 69 (68 chunks) | 82 |
| `SEQ.BIN` | `[5]` `0x801A7EEC` | `0x801CEBEC` | `0x0EF3EC` | 197 | 2,015 |
| `MAG.BIN` | `[6]` `0x801A7F1C` | `0x801B6AAC` | `0x0D72AC` | 185 | 1,135 |
| `MONPAT.BIN` | `[7]` `0x801A7F4C` | `0x800E0070` | `0x000870` | 35 | 99 |
| `SEL.BIN` | `[8]` `0x801A7F7C` | `0x801CA158` | `0x0EA958` | 63 | 951 |
| `PRE.BIN` | `[9]` `0x801A7FAC` | `0x801D72A0` | `0x0F7AA0` | 51 | 976 |
| `MISTAI.BIN` | `[10]` `0x801A7FDC` | `0x800E5900` | `0x006100` | 37 (36 cards × 17s) | 612 |
| `END21.BIN` | `[14]` `0x801A809C` | `0x801CEB10` | `0x0EF310` | 31 (30 TIMs) | 627 |

*(Indices `[11]` `END.XA`, `[12]` `TO.STR`, `[13]` `MOV.STR` are streamed directly by `CdlFILE`.)*

## 4. PS-X EXE & RAM memory map (verified — header + disassembly of `0x801806D0`)
- **Executable:** `SLPS_014.26`
  - Load address: `0x800E0000`, size: `0x100800` (`0x800E0000..0x801E0800`).
  - `armips` `.open` base (RAM address of file offset `0`): **`0x800DF800`**.
  - Entry point `PC0`: `0x801806D0`; global pointer **`$gp = 0x801DF890`** (`0x801E0000 - 0x770`, set at `0x80180750`).
  - Sections inside `SLPS_014.26`:
    - `0x800E0000..0x800E69E3` (file `0x000800..0x0071E3`): `.rdata` (jump tables, UI strings, unit summary cards, `CHR.BIN` pointer tables, `MONPAT.BIN`/`MISTAI.BIN` sector tables).
    - `0x800E69E4..0x801A7DF0` (file `0x0071E4..0x0C85F0`): `.text` (main MIPS R3000A code + Psy-Q SDK libs). The first function prologue follows the SDK's "bad hankaku code" message.
    - `0x801A7DF0..0x801E04E3` (file `0x0C85F0..0x100CE3`): `.data` (file tables, sector tables, 1bpp Japanese font bitmaps, monster/spell/event string tables, `COMD.BIN` pointer tables).
    - `0x801E04E8..0x801FB298`: `.bss` (zeroed at startup `0x801806D0..0x801806EC`).
- **Low RAM (`0x80010000..0x800DFFFF`, 832 KB) — verified via `0x800E005C..0x800E006F` and loaders:**
  - `0x80012000..0x80013FFF` (8 KB): `COMD.BIN` active event chunk buffer (`0x8016A178`, `0x80159D7C`).
  - `0x80014000..0x80015FFF` (8 KB): `MONPAT.BIN` buffer (`0x800E9B04`).
  - `0x80016000..0x80017FFF` (8 KB): `CHR.BIN` active battle-quote chunk buffer (`0x800F1C38`).
  - `0x80018000..0x8001FFFF` (32 KB): secondary data buffer (`0x800E0068`).
  - `0x80020000..0x80034FFF` (84 KB): **Code overlay arena** (`0x80180604`), holds one of three MIPS overlays:
    1. `PRE.BIN` slot `[0]` (sectors `0..41`, 86,016 B): **Prep / Shop / Spellbook / Config / Save overlay** (contains 159 Shift-JIS UI/spell-description strings; calls main EXE renderer `0x80149734` at 16 sites).
    2. `SEL.BIN` slot `[46]` (sectors `734..770`, 75,776 B): **FMV / MDEC movie player overlay** (no Japanese text).
    3. `SEL.BIN` slot `[49]` (sectors `771..773`, 6,144 B): **Title / select screen overlay** (no Japanese text).
  - `0x80035000..0x800DFFFF`: Dynamic VRAM/rendering staging buffers (e.g., 4bpp text render buffer at `0x8005E30C` during dialogue; during prologue `0x80020004` is reused as the 4bpp text buffer).

## 5. Free-space candidates (verified & candidates)
1. **Unused JIS Level-1 kanji 1bpp font bitmap (`0x801BA20C..0x801CA0D7`, file `0x0DAA0C..0x0EA8D7` — 65,228 bytes / 63.7 KB) — verified:**
   - Static code + data reference scan confirmed **only one reference** to `0x801BA20C` (`0x80149B70` inside the custom font renderer `0x80149734`; `0x801CA0D8` is a separate adjacent word referenced by `0x8014AB04`, so stop at `0x801CA0D7`!).
   - Once Phase 5 replaces the Shift-JIS kanji renderer with an English VWF ASCII font, this entire ~63.7 KB block inside `SLPS_014.26` is statically mapped, never overwritten by overlays or heap, and ideal for VWF code, proportional glyph bitmaps/widths, and relocated EXE English strings.
2. **Unused non-kanji font bitmap (`0x801B7504..0x801BA20B`, file `0x0D7D04..0x0DAA0B` — 11,528 bytes):**
   - Only referenced at `0x80149B68`. Keep a small slice if full-width Shift-JIS fallback is desired; the rest is free.
3. **`PRE.BIN[0]` overlay tail (`0x80034C84..0x80034FFF`, file `0x014C84..0x014FFF` — 892 bytes zero-filled):**
   - Candidate for short in-overlay relocated strings; additionally, `PRE.BIN[0]` can reference strings relocated into the main EXE's 63.7 KB free space (`0x801BA20C..0x801CA0D7`) directly since the main EXE is always resident!
4. **`COMD.BIN` & `CHR.BIN` chunk tails:**
   - Every `COMD.BIN` chunk (loaded into the 8 KB `0x80012000..0x80013FFF` arena) has hundreds to thousands of trailing zero bytes inside its sector allocation, and chunks currently max out at 4 sectors (8 KB; most are 1–2 sectors). Similarly, every `CHR.BIN` battle-quote chunk is 1 sector (2,048 B) loaded into the 8 KB `0x80016000..0x80017FFF` arena, with >1 KB of trailing zeros in each sector. Keeping pointer tables & bytecode at their original offsets while placing overflow English strings in the unused tail avoids updating the 621/136 EXE pointers into `0x80012xxx`/`0x80016xxx`.
5. **EXE zero runs (candidates only — do not use without write-watch proof):**
   - `0x801D73D4..0x801D77F8` (1,060 B), `0x801D7D45..0x801D8DB0` (4,203 B), `0x801E04E3..0x801E0800` (797 B, overlaps BSS start `0x801E04E8`). Prefer the verified 63.7 KB kanji font block first.

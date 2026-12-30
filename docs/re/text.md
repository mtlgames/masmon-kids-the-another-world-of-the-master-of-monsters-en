# Text engine, encoding, control codes, and text ranges

All findings below are **verified** by MIPS disassembly of `SLPS_014.26` (`0x80149734..0x8014A75C`, `0x80168D7C..0x8016924C`), live PCSX-Redux execution breakpoint on `0x80149734` (`work/qa/recon_probe/log.txt`), and masked `jp_left.py --sjis` coverage scans (0 unmapped runs in `SLPS_014.26` and `PRE.BIN[0]`).

## 1. Encoding and Font Engine (verified)
- **Encoding:** Standard big-endian 2-byte **Shift-JIS** (`cp932`) mixed with 1-byte control codes (`0x01..0x1F`).
  - Note: Psy-Q's `KanjiFnt` helper (`0x801A6800`, table at `0x801DF804`) and BIOS `Krom2RawAdd` (`0x801A7270`, B0:51) are linked into `SLPS_014.26` but **unused** (`0` callers of `Krom2RawAdd`).
- **Single shared renderer (`0x80149734`, file `0x069F34`):**
  - Called at **70 sites** in `SLPS_014.26` and **16 sites** in `PRE.BIN[0]` (`0x80020000` overlay). Confirmed live in PCSX-Redux for both prologue narration (`0x801CC4E0`) and event dialogue (`0x80012006`, `0x8001203A`).
  - **Parameters:** `$a0` = pointer to string; `$a1` = destination 4bpp software pixel buffer in RAM (e.g. `0x8005E30C` in dialogue, `0x80020004` in prologue).
  - **Text box descriptor (`0x801E09D8`):** holds VRAM `RECT` (`+0x00..+0x07`: `x, y, w_halfwords, h`), initial pixel offset (`+0x08` x, `+0x09` y), glyph advance in bytes (`+0x0A`, 4bpp -> 2 px/byte), line pitch (`+0x0B`), foreground palette index (`+0x0C`), background fill nibble (`+0x0D`), `LoadImage` upload flag (`+0x0E`), and typewriter-mode flag (`+0x0F`: `0` = draw whole string at once, `1` = draw 1 glyph per call and save state in `*(0xFD4($gp))`).
  - **Glyph lookup (`0x80149D60`, file `0x06A560`):**
    - Takes 16-bit big-endian Shift-JIS code in `$a0` (special case `0x8140` full-width space skips blitting and advances cursor by `0x25($s0)` bytes).
    - Uses 3 range tables (`(uint16 sjis_base, uint16 glyph_idx)`):
      - `0x801B7358` (19 entries): `0x8140..0x84BE` -> non-kanji bitmap at `0x801B7504` (524 glyphs × 22 B = 11,528 B).
      - `0x801B73A4` (19 entries): `0x8540..0x8796` (extended symbols).
      - `0x801B73F0` (34 entries): `0x889F..0x9872` -> JIS Level-1 kanji bitmap at `0x801BA20C` (2,965 glyphs × 22 B = 65,230 B + 2 B pad).
  - **Glyph format:** 1bpp **11×11 pixels**, 2 bytes per row (MSB first, low 5 bits of byte 1 unused) = **22 bytes per glyph**.
  - **Blitting (`0x80149BAC..0x80149CA8`):** Renders 1bpp pixels directly into the 4bpp RAM framebuffer using colour nibble `0x1E($s0)`/`0x1F($s0)`, then uploads the rectangle to VRAM via `LoadImage` (`0x801A3810`) + `DrawSync(0)` (`0x801A3564`).
  - **Engine spike implication (Phase 5):** Because every string in the game is software-rendered into a 4bpp RAM buffer by this single routine, hooking `0x80149734` to support 1-byte ASCII (`0x20..0x7E`) with a proportional 1bpp VWF font stored in the vacated kanji bitmap (`0x801BA20C..`) will cleanly cover dialogue, prologue, menus, spell descriptions, and battle quotes with no VRAM tile-slot restrictions.

## 2. Control codes (verified — jump table `0x800E31B4` + dialogue opener `0x80168DC0`)

| Byte | Args | Handler | Verified behavior |
|---|---:|---:|---|
| `0x01` | 0 | `0x80149848` | **Newline** (advances row pointer by `line_height * 2 * rect_w`, resets x to line start) |
| `0x02` | 0 | `0x80149880` | **End of string** (sets typewriter done flag `0x110($v1)=1`, flushes `LoadImage`, returns) |
| `0x03` | 0 | `0x8014989C` | **Half-width horizontal advance** (`+3` bytes = `+6 px` in 4bpp) |
| `0x04` | 0 | `0x801498B0` | **Tab / column advance** (`+10` bytes = `+20 px` in 4bpp; heavily used in unit summary cards) |
| `0x05..0x14` | 0 | `0x801498CC` | **Set foreground colour** = `byte - 5` (`0x05`=0 .. `0x13`=14 red highlight, `0x14`=15 white) |
| `0x15` | 0 | `0x80149904` | **Page break / wait for Circle** (sets state `0x10d=2`; press Circle -> state `3` scrolls/clears box) |
| `0x16` | 1 | `0x80149914` / `0x80168ED8` | **Set speaker portrait** (`arg` = portrait index in `*(0x801E08B0)` / `*(0x1020($gp))`; `0xFF` = no portrait when parsed at string start by `0x80168ED8`) |
| `0x17` | 0 | `0x8014994C` | **Disable fast-forward / skip** (`0x114($v1)=2`) |
| `0x18` | 0 | `0x8014995C` | **Re-enable fast-forward / skip** (`0x114($v1)=0`) |
| `0x19` | 0 | `0x80149968` | **Mute text blip SE** (`0x117($v1)=1`) |
| `0x1A` | 1 | `0x80149978` | **Set text blip voice pitch** (clears `0x117=0`, writes `arg` to `0x801E0374`) |
| `0x1B` | 2 | `0x801499B0` | **Set actor emotion/anim** (writes `arg2` to `*(0x801E0914) + arg1*0x58 + 0x43`) |
| `0x1C` | 0 | `0x80149A14` | **Timed pause** (30 frames = `0x1E`, state `0x10d=4`, skippable with Circle) |
| `0x1D` | 0 | `0x80168DD4` | **Alternate box style** (leading byte only, parsed by dialogue opener before `0x80149734`: selects bottom plain-rectangle frame UV `0x90..0xE2` at VRAM `y=0x198` instead of speech bubble with tail UV `0x00..0x52` at VRAM `y=0x108`) |
| `0x1E` | 0 | `0x80149A44` | **Insert Holy Knight name variable** (saves return ptr to `0x104($a0)`, jumps to `*(0x801CC8D0 + *(0x801E0658)*4)`, 9 entries: カイリ..デューン) |
| `0x1F` | 0 | `0x80149A84` | **Return from variable string** (restores ptr from `0x104($v0)`) |

- Verified byte scan across all 68 `COMD.BIN` string pools found only `{0x01, 0x02, 0x13, 0x14, 0x15, 0x16, 0x1A, 0x1B, 0x1D}` and zero unparsed ASCII/unknown bytes.

## 3. Complete text ranges and pointer formats (verified)

Text lives in **4 files only**: `SLPS_014.26`, `COMD.BIN`, `CHR.BIN`, and `PRE.BIN[0]`. Zero Shift-JIS text exists in any other file.

### A. `SLPS_014.26` (Main EXE, file offset = RAM − `0x800DF800`)
Masking these ranges plus the font tables/bitmaps leaves **0 Japanese runs** (`jp_left.py --sjis`).

| Group | RAM range | File range | Approx count | Pointer table / access |
|---|---|---|---:|---|
| `rdata_discard` | `0x800E0FA0..0x800E0FE1` | `0x0017A0..0x0017E1` | 2 | Direct `lui`/`addiu` refs in code (spellbook discard confirm) |
| `rdata_ui` | `0x800E15EC..0x800E17F3` | `0x001DEC..0x001FF3` | 22 | Direct `lui`/`addiu` refs in code (UI headers, save/load/delete/return prompts) |
| `rdata_digits` | `0x800E319C..0x800E31AF` | `0x00399C..0x0039AF` | 1 | Fullwidth digits `１２３４５６７８９` |
| `rdata_units` | `0x800E4DA4..0x800E563A` | `0x0055A4..0x005E3A` | 55 | 32-bit ptr table `0x801CBC88..0x801CBD8C` (66 ptrs); fixed-tabbed unit summary cards (`Name\x04Class\x04Align\x04Lv\x02`) |
| `data_results` | `0x801B4CFC..0x801B4ED1` | `0x0D54FC..0x0D56D1` | 30 | 32-bit ptr table `0x801B4EE0..0x801B4F70` (22 ptrs + code refs); stage results & enemy class names |
| `data_memcard` | `0x801B5144..0x801B540F` | `0x0D5944..0x0D5C0F` | 25 | 32-bit ptr table `0x801B5410..0x801B54B8` (24 ptrs); summon errors & Memory Card messages |
| `data_save_hdr` | `0x801B5514..0x801B553B` | `0x0D5D14..0x0D5D3B` | 1 | PS1 Memory Card BIOS title (`マスモンＫＩＤＳのセーブ・データです。` — keep Shift-JIS/full-width ASCII for PS1 BIOS compatibility!) |
| `data_treasure` | `0x801B7282..0x801B72CD` | `0x0D7A82..0x0D7ACD` | 3 | 32-bit ptr table `0x801B72D0..0x801B72D8` (3 ptrs); treasure chest pickups |
| `data_prologue` | `0x801CBEAC..0x801CC877` | `0x0EC6AC..0x0ED077` | 5 | 32-bit ptr table `0x801CC864..0x801CC874` (5 ptrs); prologue & intermission narration |
| `data_hero_vars` | `0x801CC878..0x801CC8CD` | `0x0ED078..0x0ED0CD` | 9 | 32-bit ptr table `0x801CC8D0..0x801CC8F0` (9 ptrs, `0x1F`-terminated); Holy Knight names for control code `0x1E` |
| `data_bosses` | `0x801CF62C..0x801CF73D` | `0x0EFE2C..0x0EFF3D` | 22 | 32-bit ptrs in struct table `0x801CF740..0x801CF840` (boss/master names) |
| `data_monsters` | `0x801D024C..0x801D090D` | `0x0F0A4C..0x0F110D` | ~124 | 32-bit ptrs in monster struct table starting `0x801D0C88` |
| `data_spells` | `0x801D3D28..0x801D4EEF` | `0x0F4528..0x0F56EF` | ~300 | 32-bit ptr tables `0x801D4EF0..0x801D5558`, `0x801D5588..0x801D5B28`, `0x801D5B58..0x801D60A8` (spell & spellbook names) |
| `data_events` | `0x801D60B8..0x801D7121` | `0x0F68B8..0x0F7921` | 106 | 32-bit ptr tables `0x801D6310..0x801D6338` (11 ptrs) & `0x801D7124..0x801D729C` (95 ptrs); in-game/tutorial/ending lines |
| `data_uistrs` | `0x801DFCB4..0x801E0145` | `0x1004B4..0x100945` | ~144 | 32-bit ptr tables `0x801B4D08..0x801B4D1C` & `0x801B4ED4..0x801B50D4` (113 ptrs + code refs); battle/status UI labels |
| `data_misc` | `0x801E037C..0x801E04E3` | `0x100B7C..0x100CE3` | ~45 | 32-bit ptrs in `0x801CF768..0x801CF830` & struct refs (character/book names) |

### B. `COMD.BIN` (68 event dialogue & script chunks)
- Indexed by `int16` sector table at `0x801CAE98` (69 entries, 82 sectors total).
- Loaded to fixed RAM base **`0x80012000`** (8 KB arena `0x80012000..0x80013FFF`).
- Per-chunk binary layout (verified on chunks `0..67`):
  1. `+0x0000`: `uint32` event chunk ID (`0x07..0x4A`).
  2. `+0x0004..pool_end`: 4-byte-aligned Shift-JIS strings (terminated by `0x02` + `0x00` padding to 4 bytes; ~1,203 lines total across all 68 chunks).
  3. `ptrtbl_off..bytecode_off`: Array of 32-bit RAM pointers (`0x80012xxx`) pointing to each string in the chunk.
  4. `bytecode_off..end`: Event script bytecode (4-byte commands, ending with `00 80 10 00` / `00 80 7C 00`) followed by zero padding to the sector boundary.
- `SLPS_014.26` holds 621 pointers into `0x80012xxx` (`0x801CC8F4..0x801CDC54`) pointing to each chunk's `ptrtbl_off` and `bytecode_off`. Leaving `ptrtbl_off` and `bytecode_off` untouched while relocating any overflowing English strings into the chunk's unused trailing zeros (up to 8 KB, expanding sectors in `COMD.BIN` + `0x801CAE98` if ever needed) preserves all 621 EXE pointers untouched.

### C. `CHR.BIN` (34 battle-quote dialogue chunks)
- Indexed by `int16` sector table at `0x801A9308` (374 entries, 2,938 sectors). Non-TIM 1-sector chunks with `uint32[0]` in `0x9F..0xBF` (34 chunks total, starting at slot `[221]` sec 1969, `0x3D8800`) hold character battle quotes.
- Loaded to fixed RAM base **`0x80016000`** (8 KB arena `0x80016000..0x80017FFF`).
- Identical layout to `COMD.BIN` with RAM base `0x80016000` (`+0x0000` chunk ID, `+0x0004..` strings, then `0x80016xxx` string pointer table, then small metadata/bytecode).
- `SLPS_014.26` holds 136 pointers into `0x80016xxx` (`0x800E3AD0..0x800E3BDC` and `0x800E44D4..0x800E45E0`). Same in-place-table + tail-relocation strategy applies.

### D. `PRE.BIN` slot `[0]` (Prep/Shop/Spellbook/Config overlay)
- Sectors `0..41` (`0x00000..0x14FFF`, 86,016 B), loaded to **`0x80020000`** (`0x80020000..0x80034FFF`).
- Two text pools (159 strings total; masked `jp_left.py --sjis` confirms 0 remaining runs):
  1. `0x8002001C..0x80021020` (file `+0x0001C..+0x01020`): Spell/book descriptions, pointed to by 217 32-bit pointers at `0x80032DF0..0x80033150`.
  2. `0x80031000..0x80034C83` (file `+0x11000..+0x14C83`): Prep/shop/equip/discard UI prompts & Holy Knight name list, pointed to by 140 32-bit pointers at `0x800219F0..0x80021A74`, `0x80032A2C..0x80032B48`, `0x80032BF0..0x80032C74` (plus direct `lui`/`addiu` refs).
- Relocation option: `PRE.BIN[0]` has 892 B free at `0x80034C84..0x80034FFF` AND can also point directly into the always-resident main EXE kanji-font free space (`0x801BA20C..0x801CA0D7`)!

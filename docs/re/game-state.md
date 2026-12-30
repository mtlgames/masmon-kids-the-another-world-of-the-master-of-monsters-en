# Game state & main loop map (for Phase 2 Debug Tool)

All addresses below are **verified** by MIPS disassembly of `SLPS_014.26` (`0x800E6D00..0x800E7400`, `0x8014A14C`, `0x80168D7C`).

## Main loop (`0x800E6DC8..0x800E7550`)
- Boot runs `0x800E6D30` (`CdSearchFile` on all 15 files) -> plays `TO.STR` (`0x800200CC(0)`) & `MOV.STR` (`0x800200CC(1)`) via `SEL.BIN[46]` overlay -> enters Title Screen (`0x80159844`).
- **Title screen return mode:** `int16[0x801E0888]`
  - `1` = New Game (resets stage `0x801E0598 = 0`, money `0x801E05BC`, enters `0x800E6EF0`)
  - `2` = Continue / Load (`0x80159180`), which sets `0x801E0888` to `3` (enter stage `0x801E0598`) or `4` (resume battle at `0x800E7370`)
  - `0` = Sound mode / return to attract movie (`0x8016B0C8` if `int16[0x801E088A] != 0`)
- **Stage progression loop (`0x800E6EF0..0x800E7410`):**
  1. `0x801E0598` (`uint8`): **Current stage / mission index** (`0x00..0x21`, 34 stages).
  2. `0x801E08AC` (`uint8`): **Event script index** (`stage * 2` = pre-battle event, passed to `0x80169BCC`; loads `COMD.BIN` chunk indexed by `uint8[0x101C($gp)]` where `$gp = 0x801DF890`).
  3. `0x801556C8(0)` / `0x801556C8(1)`: Master / monster selection screen (`SEL.BIN`).
  4. `0x80180604(0)` + `0x80022C68()`: Loads `PRE.BIN[0]` overlay and runs **Prep / Shop / Spellbook / Save / Config screen**.
  5. `0x80177DAC()`: Displays **Mission Title Card** (`MISTAI.BIN`).
  6. `0x800EA044(stage)` + `0x800E8F68()`: Loads map/units and runs **Battle loop**.
     - Battle result returned in `uint32[0xC70($gp)]` (`0x801E0500`): `1` = victory, `2` = defeat / game over, `3`/`4` = load / quit.

## Key RAM addresses (verified)
| Address | Type | Role |
|---|---|---|
| `0x801E0574` | `uint16` | Pad button press mask (`0x0020` = Circle) |
| `0x801E0598` | `uint8` | Current mission/stage ID (`0..33`) |
| `0x801E05BC` | `uint32` | Player gold / money |
| `0x801E0658` | `uint8` | Active Holy Knight index (`0..8`) for text variable code `0x1E` |
| `0x801E0864` | `ptr` | Dialogue window state struct (mirrors `*(0xFD4($gp))` = `*(0x801E0864)`) |
| `0x801E0888` | `int16` | Title menu selection result (`1`=New Game, `2`=Load, `3`=Start Stage, `4`=Resume Battle) |
| `0x801E08AC` | `uint8` | Current event ID (`stage * 2` / `stage * 2 + 1`; same as `0x101C($gp)` where `$gp = 0x801DF890`) |
| `0x801E09D8` | `struct` | Active text box descriptor (VRAM RECT, x/y, advance, pitch, colour, typewriter flag) |
| `0x801E0500` | `uint32` | `0xC70($gp)` battle loop exit code (`1`=win, `2`=lose) |

## Text renderer hook point (verified — `work/qa/recon_probe/log.txt`)
- `0x80149734` (`$a0` = string ptr, `$a1` = 4bpp dst buf): fires on every text draw (EXE, `COMD.BIN`, `CHR.BIN`, `PRE.BIN[0]`). Ideal hook point for the Phase 2 string viewer and `drawlog.lua` / `textcover.py`.

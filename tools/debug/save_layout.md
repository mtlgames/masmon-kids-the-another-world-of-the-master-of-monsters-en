# Save File Layout (`BISLPS-01426MM-KIDS`)

Verified by MIPS disassembly of `SLPS_014.26`:
- `0x801245FC`: PS1 Memory Card icon header builder (`0x180` bytes)
- `0x801248E0` / `0x80124AC8`: Memory Card write + whole-payload checksum (`0x3600` bytes)
- `0x80124CFC`: Memory Card read + all 5 checksum verifications (whole payload, 3 stage slots, 1 interrupt slot)
- `0x80127CF8` / `0x80127A80`: Stage save slot pack / unpack (`0x47C` bytes per slot)

## Memory Card Container (`.mcd`, 131,072 bytes)
- Standard 16-block PS1 memory card (`16 × 8,192` bytes).
- MasMon Kids saves as a single **2-block (16,384-byte)** file named `BISLPS-01426MM-KIDS`.
- Directory frames live in Block 0, frames 1..15 (`0x0080 + i*0x80`), each with byte `0x7F = XOR(bytes 0x00..0x7E)`.

## File Layout (`0x4000` bytes across 2 linked blocks)
| File offset | Size | Description |
|---:|---:|---|
| `0x0000` | `0x0180` | PS1 MC header (`"SC"`, `0x12`, `0x02`, Shift-JIS title `マスモンＫＩＤＳのセーブ・データです。`, 16-color CLUT, 2 icon frames) |
| `0x0180` | `0x3600` | Game save payload (`0x0180..0x377F`) |
| `0x3780` | `0x0880` | Trailing zero padding to 2-block boundary |

## Game Save Payload (`0x3600` bytes, offsets relative to payload start `0x0180`)
| Payload offset | Size | Type | Description |
|---:|---:|---|---|
| `0x0008` | `4` | `uint32` | **Whole-payload checksum**: unsigned 32-bit sum of all `0x3600` bytes with `0x0008..0x000B` zeroed |
| `0x0010` | `4` | `uint32` | Last saved slot index (`1..3`) |
| `0x0100` | `0x047C` | struct | **Stage Save Slot 0** (File 1) |
| `0x057C` | `0x047C` | struct | **Stage Save Slot 1** (File 2) |
| `0x09F8` | `0x047C` | struct | **Stage Save Slot 2** (File 3) |
| `0x0E74` | `0x2718` | struct | **Mid-battle Interrupt Save Slot** (checksum at `+0x24` = payload `0x0E98`) |

## Stage Save Slot (`0x47C` bytes, offsets relative to slot start)
| Slot offset | Size | RAM address | Description |
|---:|---:|---:|---|
| `0x000` | `4` | — | Occupied marker (`slot_index + 1`, i.e., `1`, `2`, `3`; `0` = empty) |
| `0x024` | `4` | — | **Slot checksum**: unsigned 32-bit sum of all `0x47C` bytes with `0x024..0x027` zeroed |
| `0x028` | `4` | `0x801E053C` | Mode / misc flags (`uint8` widened to `uint32`) |
| `0x02C` | `1` | `0x801E0598` | **Current mission / stage ID** (`0..33`) |
| `0x02E` | `10` | `0x801EAFB0` | Master selection / party roster header |
| `0x038` | `4` | `0x801E05BC` | **Player gold / money** (`uint32`) |
| `0x03C` | `12` | `0x801EAEB8` | **6 elemental orb quantities** (`6 × uint16`; new game defaults: `16, 16, 18, 19, 32, 15`) |
| `0x048` | `0x318` | `0x801EB5C8` | **33 character/monster records** (`33 × 0x18` bytes each) |
| `0x360` | `0x080` | `0x801CBDA0` | **64 spellbook inventory slots** (`64 × 2` bytes: `(spellbook_id, uses)`; `0xFF, 0x00` = empty) |
| `0x3E0` | `0x020` | `0x801F1848` | **16 story / clear / ending flags** (`16 × uint16`) |
| `0x400` | `0x07C` | `0x801EB9E8` | Unlocked roster & misc stage progression state |

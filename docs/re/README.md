# Reverse-engineering notes

One file per subsystem (disc/memory, text engine, graphics, game state). Every finding is marked with how far it is
proven, so a later session doesn't build on a guess:

- **verified** - and how: a decoded known string, a corrupt-and-boot test, a breakpoint hit on the drawing path, a
  passing roundtrip test, or MIPS disassembly.
- **guess** - and why it seems likely. Promote to verified before code depends on it.

Addresses are for the dump in `rom.sha1` (`SLPS-01426`) unless a note says otherwise.

| File | Covers | State |
|---|---|---|
| [disc-and-memory.md](disc-and-memory.md) | Prior work, ISO9660 layout, CD loader, all 12 `.BIN` sector tables, PS-X EXE + 3 MIPS overlays, RAM map, free space (63.7 KB kanji font block) | verified |
| [text.md](text.md) | Shift-JIS encoding, custom 11×11 1bpp->4bpp renderer (`0x80149734`), all control codes (`0x01..0x1F`), all text ranges & pointer tables (`SLPS_014.26`, `COMD.BIN`, `CHR.BIN`, `PRE.BIN[0]`) | verified |
| [marker.md](marker.md) | English renderer hooks, battle-name font, window measurements, fixed copies and scope of emulator evidence | verified for listed probes |
| [graphics.md](graphics.md) | Complete static TIM graphics-text survey (`OTH`, `SEL`, `PRE`, `MISTAI`, `END21`, `EVE`, `MAG`, `MAP`), duplicate TIMs, FMV & XA audio notes | verified |
| [game-state.md](game-state.md) | Main loop dispatcher (`0x800E6E10`), stage/event/mode RAM addresses, text hook point for Phase 2 debug tool | verified |

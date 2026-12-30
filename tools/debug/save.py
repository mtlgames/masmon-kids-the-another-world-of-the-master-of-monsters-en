"""PS1 Memory Card (.mcd) save editor for MasMon Kids (SLPS-01426).

Always starts from a real game-written .mcd base (never zeros). Locates the 2-block
BISLPS-01426MM-KIDS file inside the memory card, edits stage, gold, orbs, spellbooks,
and flags in the chosen stage-save slot (0..2), and recomputes every game checksum
(slot checksums, interrupt-slot checksum, whole-payload checksum) plus PS1 MC directory
frame XORs.

Usage:
  python -X utf8 tools/debug/save.py inspect BASE.mcd
  python -X utf8 tools/debug/save.py edit BASE.mcd OUT.mcd --slot 0 --stage 12 --gold 999999 \
      --orbs 99,99,99,99,99,99 --fill-books
"""
import argparse
import struct
import sys
from pathlib import Path

SAVE_NAME = b"BISLPS-01426MM-KIDS"
MCD_SIZE = 131072
BLOCK_SIZE = 8192
HEADER_SIZE = 0x180
PAYLOAD_SIZE = 0x3600
SLOT_BASE = 0x100
SLOT_STRIDE = 0x47C
SLOT_COUNT = 3
INTR_BASE = 0xE74
INTR_SIZE = 0x2718


def u32_sum(buf: bytes, skip_off: int) -> int:
    """Unsigned 32-bit byte sum of buf with 4 bytes at skip_off treated as zero."""
    total = sum(buf) - sum(buf[skip_off:skip_off + 4])
    return total & 0xFFFFFFFF


def fix_dir_xor(mcd: bytearray) -> None:
    """Recompute byte 0x7F XOR checksum for Block 0 frames 0..15."""
    for frame in range(16):
        off = frame * 128
        x = 0
        for b in mcd[off:off + 127]:
            x ^= b
        mcd[off + 127] = x


def find_save_blocks(mcd: bytes) -> list[int]:
    """Return the ordered list of 1-based data block indices for BISLPS-01426MM-KIDS."""
    if len(mcd) != MCD_SIZE or mcd[:2] != b"MC":
        raise ValueError(f"Not a valid 128 KB PS1 memory card (len={len(mcd)}, magic={mcd[:2]!r})")
    for i in range(15):
        off = (i + 1) * 128
        state = struct.unpack_from("<I", mcd, off)[0]
        name = mcd[off + 0x0A:off + 0x1E].split(b"\x00", 1)[0]
        if state == 0x51 and name == SAVE_NAME:
            blocks = [i + 1]
            cur = i
            while True:
                nxt = struct.unpack_from("<H", mcd, (cur + 1) * 128 + 8)[0]
                if nxt == 0xFFFF:
                    break
                if nxt >= 15 or (nxt + 1) in blocks:
                    raise ValueError(f"Corrupt block chain at block {cur + 1} -> {nxt}")
                blocks.append(nxt + 1)
                cur = nxt
            return blocks
    raise ValueError(f"Save {SAVE_NAME.decode()} not found in memory card")


def read_payload(mcd: bytes) -> tuple[list[int], bytearray]:
    blocks = find_save_blocks(mcd)
    raw = b"".join(mcd[b * BLOCK_SIZE:(b + 1) * BLOCK_SIZE] for b in blocks)
    if len(raw) < HEADER_SIZE + PAYLOAD_SIZE:
        raise ValueError(f"Save file too short ({len(raw)} bytes)")
    return blocks, bytearray(raw[HEADER_SIZE:HEADER_SIZE + PAYLOAD_SIZE])


def write_payload(mcd: bytearray, blocks: list[int], payload: bytes) -> None:
    if len(payload) != PAYLOAD_SIZE:
        raise ValueError(f"Payload must be {PAYLOAD_SIZE} bytes, got {len(payload)}")
    raw = bytearray().join(mcd[b * BLOCK_SIZE:(b + 1) * BLOCK_SIZE] for b in blocks)
    raw[HEADER_SIZE:HEADER_SIZE + PAYLOAD_SIZE] = payload
    for idx, b in enumerate(blocks):
        mcd[b * BLOCK_SIZE:(b + 1) * BLOCK_SIZE] = raw[idx * BLOCK_SIZE:(idx + 1) * BLOCK_SIZE]
    fix_dir_xor(mcd)


def verify_checksums(payload: bytes) -> list[str]:
    """Return list of checksum mismatch descriptions (empty = all valid)."""
    errs = []
    for s in range(SLOT_COUNT):
        base = SLOT_BASE + s * SLOT_STRIDE
        slot = payload[base:base + SLOT_STRIDE]
        stored = struct.unpack_from("<I", slot, 0x24)[0]
        calc = u32_sum(slot, 0x24)
        if stored != calc:
            errs.append(f"slot {s}: stored=0x{stored:08X} calc=0x{calc:08X}")
    intr = payload[INTR_BASE:INTR_BASE + INTR_SIZE]
    istored = struct.unpack_from("<I", intr, 0x24)[0]
    icalc = u32_sum(intr, 0x24)
    if istored != icalc:
        errs.append(f"interrupt: stored=0x{istored:08X} calc=0x{icalc:08X}")
    wstored = struct.unpack_from("<I", payload, 0x08)[0]
    wcalc = u32_sum(payload, 0x08)
    if wstored != wcalc:
        errs.append(f"whole: stored=0x{wstored:08X} calc=0x{wcalc:08X}")
    return errs


def fix_checksums(payload: bytearray) -> None:
    """Recompute all 3 stage-slot checksums, the interrupt-slot checksum, and whole-payload checksum."""
    for s in range(SLOT_COUNT):
        base = SLOT_BASE + s * SLOT_STRIDE
        cs = u32_sum(payload[base:base + SLOT_STRIDE], 0x24)
        struct.pack_into("<I", payload, base + 0x24, cs)
    ics = u32_sum(payload[INTR_BASE:INTR_BASE + INTR_SIZE], 0x24)
    struct.pack_into("<I", payload, INTR_BASE + 0x24, ics)
    wcs = u32_sum(payload, 0x08)
    struct.pack_into("<I", payload, 0x08, wcs)


def inspect_payload(payload: bytes) -> dict:
    last_slot = struct.unpack_from("<I", payload, 0x10)[0]
    slots = []
    for s in range(SLOT_COUNT):
        base = SLOT_BASE + s * SLOT_STRIDE
        occ = struct.unpack_from("<I", payload, base)[0]
        stage = payload[base + 0x2C]
        gold = struct.unpack_from("<I", payload, base + 0x38)[0]
        orbs = list(struct.unpack_from("<6H", payload, base + 0x3C))
        books = [(payload[base + 0x360 + i * 2], payload[base + 0x360 + i * 2 + 1])
                 for i in range(64) if payload[base + 0x360 + i * 2] != 0xFF]
        flags = list(struct.unpack_from("<16H", payload, base + 0x3E0))
        slots.append({"slot": s, "occupied": occ, "stage": stage, "gold": gold,
                      "orbs": orbs, "book_count": len(books), "flags": flags})
    return {"last_slot": last_slot, "slots": slots, "errors": verify_checksums(payload)}


def edit_slot(payload: bytearray, slot: int, *, stage: int | None = None, gold: int | None = None,
              orbs: list[int] | None = None, books: list[tuple[int, int]] | None = None,
              copy_from: int | None = None, set_flags: dict[int, int] | None = None) -> None:
    if not (0 <= slot < SLOT_COUNT):
        raise ValueError(f"slot must be 0..2, got {slot}")
    base = SLOT_BASE + slot * SLOT_STRIDE
    if copy_from is not None:
        src = SLOT_BASE + copy_from * SLOT_STRIDE
        payload[base:base + SLOT_STRIDE] = payload[src:src + SLOT_STRIDE]
    struct.pack_into("<I", payload, base, slot + 1)
    struct.pack_into("<I", payload, 0x10, slot + 1)
    if stage is not None:
        if not (0 <= stage <= 33):
            raise ValueError(f"stage must be 0..33, got {stage}")
        payload[base + 0x2C] = stage
    if gold is not None:
        struct.pack_into("<I", payload, base + 0x38, gold)
    if orbs is not None:
        if len(orbs) != 6:
            raise ValueError(f"orbs must have 6 values, got {len(orbs)}")
        struct.pack_into("<6H", payload, base + 0x3C, *orbs)
    if books is not None:
        for i in range(64):
            if i < len(books):
                bid, uses = books[i]
                payload[base + 0x360 + i * 2] = bid & 0xFF
                payload[base + 0x360 + i * 2 + 1] = uses & 0xFF
            else:
                payload[base + 0x360 + i * 2] = 0xFF
                payload[base + 0x360 + i * 2 + 1] = 0
    if set_flags:
        for idx, val in set_flags.items():
            if not (0 <= idx < 16):
                raise ValueError(f"flag index must be 0..15, got {idx}")
            struct.pack_into("<H", payload, base + 0x3E0 + idx * 2, val & 0xFFFF)
    fix_checksums(payload)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_in = sub.add_parser("inspect", help="Show slots and verify checksums")
    p_in.add_argument("mcd")

    p_ed = sub.add_parser("edit", help="Edit a stage-save slot and write a new .mcd")
    p_ed.add_argument("src", help="Game-written base .mcd")
    p_ed.add_argument("dst", help="Output .mcd")
    p_ed.add_argument("--slot", type=int, default=0, help="Target slot 0..2 (default 0)")
    p_ed.add_argument("--copy-from", type=int, help="Copy another slot (0..2) into --slot before editing")
    p_ed.add_argument("--stage", type=int, help="Mission/stage ID (0..33)")
    p_ed.add_argument("--gold", type=int, help="Player gold (uint32)")
    p_ed.add_argument("--orbs", help="6 comma-separated orb counts, e.g. 99,99,99,99,99,99")
    p_ed.add_argument("--books", help="Comma-separated id:uses pairs, e.g. 0:9,1:9,2:9")
    p_ed.add_argument("--fill-books", action="store_true", help="Fill all 64 spellbook slots with ids 0..63 (9 uses)")
    p_ed.add_argument("--flag", action="append", default=[], help="Set story flag INDEX=VAL (0..15)")

    a = ap.parse_args(argv)
    mcd = bytearray(Path(a.src if a.cmd == "edit" else a.mcd).read_bytes())
    blocks, payload = read_payload(mcd)

    if a.cmd == "inspect":
        info = inspect_payload(payload)
        print(f"Blocks: {blocks}  Last slot: {info['last_slot']}  Checksum errors: {len(info['errors'])}")
        for e in info["errors"]:
            print("  ERROR:", e)
        for s in info["slots"]:
            print(f"  Slot {s['slot']}: occ={s['occupied']} stage={s['stage']} gold={s['gold']} "
                  f"orbs={s['orbs']} books={s['book_count']}")
        return 1 if info["errors"] else 0

    orbs = [int(x) for x in a.orbs.split(",")] if a.orbs else None
    books = None
    if a.fill_books:
        books = [(i, 9) for i in range(64)]
    elif a.books:
        books = [tuple(int(v, 0) for v in p.split(":")) for p in a.books.split(",")]
    flags = {int(k, 0): int(v, 0) for k, v in (f.split("=") for f in a.flag)}
    edit_slot(payload, a.slot, stage=a.stage, gold=a.gold, orbs=orbs, books=books,
              copy_from=a.copy_from, set_flags=flags)
    write_payload(mcd, blocks, payload)
    Path(a.dst).parent.mkdir(parents=True, exist_ok=True)
    Path(a.dst).write_bytes(mcd)
    errs = verify_checksums(payload)
    if errs:
        print("CHECKSUM ERROR:", errs, file=sys.stderr)
        return 1
    print(f"Wrote {a.dst} (slot {a.slot}, checksums OK)")
    return 0


if __name__ == "__main__":
    sys.exit(main())

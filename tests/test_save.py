import struct
import unittest
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools" / "debug"))
import save  # noqa: E402


def make_synthetic_mcd() -> bytearray:
    """Build a minimal synthetic 128 KB PS1 MC containing a valid empty BISLPS-01426MM-KIDS file."""
    mcd = bytearray(save.MCD_SIZE)
    mcd[0:2] = b"MC"
    # Directory frame 1 (block 1): first block of 2-block save
    f1 = 1 * 128
    struct.pack_into("<IIH", mcd, f1, 0x51, 2 * save.BLOCK_SIZE, 1)  # next = dir index 1 (block 2)
    mcd[f1 + 0x0A:f1 + 0x0A + len(save.SAVE_NAME)] = save.SAVE_NAME
    # Directory frame 2 (block 2): final linked block
    f2 = 2 * 128
    struct.pack_into("<IIH", mcd, f2, 0x53, 0, 0xFFFF)
    # Free remaining directory frames
    for i in range(2, 15):
        struct.pack_into("<I", mcd, (i + 1) * 128, 0xA0)
    save.fix_dir_xor(mcd)
    # Header magic in block 1
    mcd[save.BLOCK_SIZE:save.BLOCK_SIZE + 4] = b"SC\x12\x02"
    payload = bytearray(save.PAYLOAD_SIZE)
    save.fix_checksums(payload)
    save.write_payload(mcd, [1, 2], payload)
    return mcd


class TestSaveEditor(unittest.TestCase):
    def test_checksum_roundtrip_and_edit(self):
        mcd = make_synthetic_mcd()
        blocks, payload = save.read_payload(mcd)
        self.assertEqual(blocks, [1, 2])
        self.assertEqual(save.verify_checksums(payload), [])

        save.edit_slot(payload, 0, stage=12, gold=999999, orbs=[99, 88, 77, 66, 55, 44],
                       books=[(1, 9), (2, 5)], set_flags={2: 1})
        self.assertEqual(save.verify_checksums(payload), [])
        info = save.inspect_payload(payload)
        self.assertEqual(info["last_slot"], 1)
        s0 = info["slots"][0]
        self.assertEqual(s0["occupied"], 1)
        self.assertEqual(s0["stage"], 12)
        self.assertEqual(s0["gold"], 999999)
        self.assertEqual(s0["orbs"], [99, 88, 77, 66, 55, 44])
        self.assertEqual(s0["book_count"], 2)
        self.assertEqual(s0["flags"][2], 1)

        save.write_payload(mcd, blocks, payload)
        # Verify MC directory XORs
        for f in range(16):
            x = 0
            for b in mcd[f * 128:f * 128 + 127]:
                x ^= b
            self.assertEqual(mcd[f * 128 + 127], x)

        # Corrupt one byte and ensure verify_checksums catches it
        bad = bytearray(payload)
        bad[save.SLOT_BASE + 0x2C] ^= 1
        errs = save.verify_checksums(bad)
        self.assertEqual(len(errs), 2)  # slot 0 + whole payload


if __name__ == "__main__":
    unittest.main()

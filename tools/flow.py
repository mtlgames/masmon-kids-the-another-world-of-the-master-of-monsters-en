"""When each event line is shown, read from the COMD.BIN bytecode after a chunk's string table.

    python -X utf8 tools/flow.py              every line shown only in some playthroughs, with its condition
    python -X utf8 tools/flow.py comd_062     one chunk

The strings are stored in story order; the code is one script per actor on stage, so it says who may speak, not when.
A command is a little-endian word: opcode in byte 0, a character in byte 1, a number in the high half.
  42, 0A  show line N (42: that character speaks)
  3E      if the character isn't in the party (dead, or not joined), go to the next label N. Character 0 is no one:
          it asks which of the mission's two bosses was beaten, true for the one its card names first
  3F      go to the next label N         40  label N (numbers are reused)
  43      go to route N, an address in the table that ends the chunk (chunk 62 only)
"""
import struct
import sys
from functools import lru_cache

import disc

SECTORS, SECTOR = 0xEB698, 2048  # EXE file offset of COMD.BIN's int16 sector table
BASE = 0x80012000
END = 0x00108000
WHO = {0: "the boss the card names first was beaten", 2: "Agnera", 3: "Crank", 4: "Yuko", 5: "Barsa", 6: "Egsine",
       7: "Mira", 8: "Maureen", 9: "Bolt", 10: "Anna", 11: "Barl", 12: "Belle", 13: "Reamer"}


@lru_cache(None)
def files():
    folder = disc.ROOT / "work/disc"
    return (folder / "SLPS_014.26").read_bytes(), (folder / "COMD.BIN").read_bytes()


def words(chunk, table):
    """[(RAM address, command)] after the string table, and the route addresses. table: file offsets of its pointers."""
    exe, comd = files()
    start, end = (n * SECTOR for n in struct.unpack_from("<2h", exe, SECTORS + 2 * chunk))
    code = [(BASE + p - start, struct.unpack_from("<I", comd, p)[0]) for p in range(max(table) + 4, end, 4)]
    while code and not code[-1][1]:
        code.pop()
    routes = []
    while code and BASE <= code[-1][1] < BASE + 0x2000:
        routes.insert(0, code.pop()[1])
    return code, routes


def common(sets):
    """Conditions that hold on every way here, in the first one's order."""
    return [c for c in sets[0] if all(c in s for s in sets)] if sets else []


def conditions(chunk, entries):
    """{entry id: [(character number, present)]}, the conditions common to every place that shows the line."""
    table = [p for e in entries for p in e["ptr"]]
    if not table:
        return {}
    ids = {(p - min(table)) // 4: e["id"] for e in entries for p in e["ptr"]}
    code, routes = words(chunk, table)
    shown, labels, route = {}, {}, {n: [] for n in range(len(routes))}
    now = []  # None: nothing falls through to here
    for address, word in code:
        op, who, number = word & 255, word >> 8 & 255, word >> 16
        if address in routes:
            now = common(route[routes.index(address)] + ([now] if now is not None else []))
            labels = {}
        if word == END:
            now, labels = [], {}
        elif op in (0x42, 0x0A) and number in ids and (op == 0x0A or who < 32):
            shown.setdefault(ids[number], []).append(now or [])
        elif op == 0x3E and who in WHO:
            here = now or []
            labels.setdefault(number, []).append([c for c in here if c[0] != who] + [(who, False)])
            now = [c for c in here if c[0] != who] + [(who, True)]
        elif op == 0x3F:
            labels.setdefault(number, []).append(now or [])
            now = None
        elif op == 0x43 and number < len(routes):
            route[number].append(now or [])
            now = None
        elif op == 0x40:
            now = common(labels.pop(number, []) + ([now] if now is not None else []))
    return {i: common(sets) for i, sets in shown.items()}


def describe(conds):
    """'if Reamer is here and Bolt isn't', or '' for a line everyone sees."""
    said = [WHO[0] if yes else "the other boss was beaten" for who, yes in conds if who == 0]
    here = [WHO[w] for w, yes in conds if yes and w]
    gone = [WHO[w] for w, yes in conds if not yes and w]
    if here:
        said.append(f"{' and '.join(here)} {'is' if len(here) == 1 else 'are'} here")
    if len(gone) > 2:
        said.append("none of the speakers before are" if here else f"{', '.join(gone)} are all gone")
    elif gone:
        said.append(f"{' and '.join(gone)} {'is' if len(gone) == 1 else 'are'} gone")
    return "if " + ", ".join(said) if said else ""


def labelled(chunk, entries):
    """Entries in story order with a condition string before each line whose condition differs from the last one's."""
    conds, out, last = conditions(chunk, entries), [], ""
    for e in entries:
        text = describe(conds.get(e["id"], []))
        if text != last:
            out.append(text or "in all other cases")
            last = text
        out.append(e)
    return out


def main(names):
    import batches
    for path, _, entries in batches.docs():
        if path.stem.startswith("comd_") and (not names or path.stem in names):
            rows = labelled(int(path.stem[5:]), entries)
            if names or any(isinstance(r, str) for r in rows):
                print(f"## {path.stem}")
                for r in rows:
                    print(f"-- {r}" if isinstance(r, str) else f"{r['id']} {r['speaker']}: {r['en']}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main(sys.argv[1:])

"""When each event line is shown, read from the COMD.BIN bytecode after a chunk's string table.

    python -X utf8 tools/flow.py              every line shown only in some playthroughs, with its condition
    python -X utf8 tools/flow.py comd_062     one chunk

The strings are stored in story order; the code is one script per actor on stage, so it says who may speak, not when.
A command is a little-endian word: opcode in byte 0, a character in byte 1, a number in the high half.
  42, 0A  show line N (42: that character speaks)         25  the same for a {plain} line
  3E      if the character isn't in the party (dead, or not joined), go to the next label N. Character 0 is no one:
          it asks which of the mission's two bosses was beaten, true for the one its card names first
  3F      go to the next label N         40  label N (numbers are reused)
  43      go to route N, an address in the table that ends the chunk (chunk 62 only)
  44, 45  go to the next label for who is in the party (JUMPS)
  0F      tell the scene's own code to go on. Right before a label it ends that branch; elsewhere the script continues.
The interpreter is at 80175A58, its jump table at 800E5694 (first entry: command 03).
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


# A way here is (characters in the order the script asked about them, cases). cases is a bit set over every combination
# of answers to the WHO questions, so a line every playthrough reaches (EVERY) can be told from the last branch of a chain.
EVERY = (1 << (1 << len(WHO))) - 1
GONE = {who: EVERY // ((1 << (1 << n)) + 1) for n, who in enumerate(WHO)}  # the combinations that answer no
HERE = {who: EVERY ^ cases for who, cases in GONE.items()}
START = (), EVERY


def any_of(names):
    cases = 0
    for who in names:
        cases |= HERE[who]
    return cases


def farewell():
    """Cases of each label the 44 command goes to (code at 80176D98): who sees Crank off."""
    knights = (3, 9, 11, 13)
    alone = {label: HERE[who] & ~any_of(k for k in knights if k != who) for label, who in ((2, 13), (3, 11), (4, 9))}
    rest = EVERY & ~(alone[2] | alone[3] | alone[4])
    several = rest & any_of(knights) & any_of(who for who in WHO if who not in (0, 3))
    return {0: rest & ~several, 1: several, **alone}


JUMPS = {0x44: farewell(), 0x45: {0: EVERY & ~any_of(range(5, 14)), 1: any_of(range(5, 14))}}


def joined(ways):
    """The ways here as one; None if nothing gets here."""
    cases = 0
    for _, c in ways:
        cases |= c
    return (tuple(dict.fromkeys(who for order, _ in ways for who in order)), cases) if cases else None


def asked(way, who, cases):
    """The part of a way with this answer about a character; None if no case is left."""
    order, before = way
    return joined([((*(w for w in order if w != who), who), before & cases)])


def conditions(chunk, entries):
    """{entry id: way} over every place that shows the line."""
    table = [p for e in entries for p in e["ptr"]]
    if not table:
        return {}
    ids = {(p - min(table)) // 4: e["id"] for e in entries for p in e["ptr"]}
    code, routes = words(chunk, table)
    shown, labels, route = {}, {}, {n: [] for n in range(len(routes))}
    now = START  # None: nothing falls through to here
    for n, (address, word) in enumerate(code):
        op, who, number = word & 255, word >> 8 & 255, word >> 16
        after, then = code[n + 1] if n + 1 < len(code) else (0, 0)
        if address in routes:
            now, labels = joined(route[routes.index(address)] + [now] * (now is not None)), {}
        if word == END and then & 255 == 0x40 and then >> 16 in labels:  # a branch of the same script
            now = None
        elif word == END:
            now, labels = START, {}
        elif op == 0x40:
            now = joined(labels.pop(number, []) + [now] * (now is not None))
        elif now is None:
            continue
        elif op in (0x42, 0x0A, 0x25) and number in ids and (op != 0x42 or who < 32):
            shown.setdefault(ids[number], []).append(now)
        elif op == 0x3E and who in WHO:
            if gone := asked(now, who, GONE[who]):
                labels.setdefault(number, []).append(gone)
            now = asked(now, who, HERE[who])
        elif op == 0x3F:
            labels.setdefault(number, []).append(now)
            now = None
        elif op == 0x43 and number < len(routes):
            if routes[number] <= address:
                raise ValueError(f"chunk {chunk}: {address:x} goes back to route {number}")
            route[number].append(now)
            now = None
        elif op in JUMPS:
            for label, cases in JUMPS[op].items():
                if now[1] & cases:
                    labels.setdefault(label, []).append((now[0], now[1] & cases))
            now = None
        elif word == 0x0F and (then & 255 == 0x40 or after in routes):
            now = None
    return {i: joined(ways) for i, ways in shown.items()}


def describe(way):
    """'if Reamer is here, Bolt is gone', or 'in all other cases' for a branch no short condition fits."""
    order, cases = way
    conds, exact = [], EVERY
    for who in dict.fromkeys((*order, *WHO)):  # what is so in every case
        for answer, yes in ((HERE[who], True), (GONE[who], False)):
            if not cases & ~answer:
                conds.append((who, yes))
                exact &= answer
    known = {who for who, _ in conds}
    # the characters whose answer still makes a difference
    open_ = [who for n, who in enumerate(WHO)
             if who not in known and (cases & GONE[who]) << (1 << n) != cases & HERE[who]]
    extra, names = "", [WHO[w] for w in open_]
    two = 0
    for w in open_:
        two |= HERE[w] & any_of(v for v in open_ if v != w)
    if cases == exact & any_of(open_) and 0 not in open_:
        extra = f"{' or '.join(names)} is here" if len(names) < 4 else f"at least one of {', '.join(names)} is here"
    elif cases == exact & two and 0 not in open_:
        extra = f"at least two of {', '.join(names)} are here"
    elif cases != exact and not conds:
        return "in all other cases"
    elif cases != exact:
        extra = "in some of these cases"
    said = [WHO[0] if yes else "the other boss was beaten" for who, yes in conds if who == 0]
    here = [WHO[w] for w, yes in conds if yes and w]
    gone = [WHO[w] for w, yes in conds if not yes and w]
    if here:
        said.append(f"{' and '.join(here)} {'is' if len(here) == 1 else 'are'} here")
    if len(gone) > 2:
        said.append("none of the speakers before are" if here and len(gone) > 3 else f"{', '.join(gone)} are all gone")
    elif gone:
        said.append(f"{' and '.join(gone)} {'is' if len(gone) == 1 else 'are'} gone")
    return "if " + ", ".join([*said, extra] if extra else said)


# Scenes only some playthroughs get: what stands for "all routes" there.
# Garude, exposed in Agnera's body, is fought and freed in 66 and 67; chunk 65 plays the endings without Agnera itself.
SCENES = {66: "if Agnera is here", 67: "if Agnera is here"}


def labelled(chunk, entries, last="all routes"):
    """Entries in story order with a condition string before each line whose condition differs from the last one's. last:
    the label still in force from the scene before, which must not reach into this one."""
    ways, out, every = conditions(chunk, entries), [], SCENES.get(chunk, "all routes")
    for e in entries:
        way = ways.get(e["id"])
        text = "unused: no command shows this line" if not way else every if way[1] == EVERY else describe(way)
        if text != last:
            out.append(text)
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

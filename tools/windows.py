"""Map extracted records to physical windows; export the strings as drawn."""
import re
from pathlib import Path

import marker
from disc import ROOT

BOXES = ROOT / "docs/boxes.tsv"
SPEECH = {"dialogue", "battle_quote", "data_events", "data_treasure"}


def group(e):
    b, p = e["box"], e["offset"]
    if b in SPEECH:
        return ("plain" if "{plain}" in e["jp"] else "speech") + (
            "_empty" if "{portrait:FF}" in e["jp"] else "_portrait")
    if b in ("data_bosses", "data_monsters", "data_misc"):
        if b == "data_misc" and p >= 0x100CB4:
            return "spell" if p < 0x100CC4 else "book"
        return "unit_name"
    if b == "data_spells":
        return "spell" if p < 0xF4AB0 else "book"
    if b == "data_memcard":
        return "summon" if p < 0xD59FC else "card_message"
    if b == "data_results":
        return "result" if p < 0xD55A0 else "class"
    if b == "data_uistrs":
        if 0x100610 <= p < 0x1008D0:
            return "terrain"
        if 0x100520 <= p < 0x1005B0:
            return "class"
        if 0x1005B0 <= p < 0x100608:
            return "condition"
        if 0x1004E0 <= p < 0x100510 or 0x100900 <= p < 0x100930:
            return "movement"
        if p in (0x100930, 0x100938):
            return "toggle"
        return "hud"
    if b == "rdata_ui":
        if p < 0x1E30:
            return "list_heading"
        if p == 0x1E54:
            return "choice"
        if 0x1F30 <= p <= 0x1F68:
            return "config"
        return "card_prompt"
    if b == "pre_shop":
        return "shop_label" if p < 0x11B44 or p == 0x11D08 else "shop_line"
    if b == "pre_menu":
        return "prep_menu" if p == 0x14BBC else "prep_actions"
    if b == "pre_discard" and p == 0x12DD4:
        return "equipment"
    return b


def visible(text, knight):
    text = re.sub(r"\{(?:nl|pause|page)\}", lambda _: r"\n", text)
    return marker.COMMAND.sub("", text.replace("{knight}", knight))


def marker_text(e, tag):
    raw = marker.probe(e, tag)
    if e["box"] == "data_save_hdr":
        return raw[:-1].decode("cp932")
    if e["box"] == "data_level":
        return raw[1:7].decode()
    # Consume arguments before reading glyphs (portrait 02 is not an end).
    text = ""
    i = 0
    while i < len(raw):
        b = raw[i]
        i += 1
        if b in (2, 0x1F):
            break
        if b in (0x16, 0x1A, 0x1B):
            i += 2 if b == 0x1B else 1
        elif b in (1, 0x15, 0x1C):
            text += "{nl}"
        elif b == 4:
            text += "{tab}"
        elif b == 0x1E:
            text += "{knight}"
        elif b >= 32:
            if b >= 127:
                raise ValueError(e["id"])
            text += chr(b)
    return text


def rows(markers=True, lang="en"):
    entries = list(marker.records())
    def target(e, tag):
        return marker_text(e, tag) if markers else e[lang]
    longest = max((target(e, t).split("{return}")[0] for _, e, t in entries
                   if e["box"] == "data_hero_vars"), key=len)
    for _, e, tag in entries:
        b, key = group(e), e["id"]
        jp, en = visible(e["jp"], "エグシーヌ"), visible(target(e, tag), longest)
        if b == "rdata_units":
            fields = ("roster_name", "roster_class", "alignment", "roster_number")
            for field, src, dst in zip(fields, e["jp"].split("{tab}"),
                                       target(e, tag).split("{tab}"), strict=True):
                yield key + "#" + field, field, visible(src, ""), visible(dst, "")
        elif b == "pre_books":
            name = jp[:-1].rstrip("　")
            yield key, "shop_book", name, en[:18].rstrip()
            yield key + "#2", "prep_book", name, en[:-2].rstrip()
            yield key + "#3", "pre_counter", jp[-1:], en[-2:]
        elif b == "data_level":
            yield key, b, jp[:3], en[:6]
        else:
            yield key, b, jp, en
            if b == "unit_name":
                yield key + "#list", "unit_list", jp, en


def limits():
    return {g: (int(size), int(lines), shot) for g, wrap, size, shot, note, lines in
            (line.split("\t") for line in BOXES.read_text(encoding="utf-8").splitlines()[1:])}


def export(path, markers=True, lang="en"):
    sizes = limits()
    seen = set()
    with Path(path).open("w", encoding="utf-8", newline="\n") as out:
        out.write("id\tgroup\tjp\ten\n")
        for key, g, jp, en in rows(markers, lang):
            size, lines, _ = sizes[g]
            if g in ("speech_portrait", "speech_empty", "plain_portrait", "plain_empty"):
                # See docs/re/marker.md for the four overlong Japanese lines.
                if max(map(len, en.split(r"\n"))) * 6 > 168:
                    raise ValueError(f"{key} exceeds 168px")
            if g not in ("speech_portrait", "speech_empty", "plain_portrait", "plain_empty",
                         "data_prologue") and en.count(r"\n") >= lines:
                raise ValueError(f"{key} exceeds {lines} lines")
            seen.add(g)
            out.write("\t".join((key, g, jp, en)) + "\n")
    if sizes.keys() != seen:
        raise ValueError(f"unused windows {sizes.keys()-seen}")


def stress_fields(path):
    """Show additional single-line fields with their own native upload rectangles."""
    sizes = limits()
    tests = []
    records = list(rows())
    for g, (size, _, shot) in sizes.items():
        if "/fields" not in shot:
            continue
        examples = [(key, line) for key, group, _, en in records if group == g
                    for line in en.split(r"\n")]
        key, line = max(examples, key=lambda pair: len(pair[1]))
        if g == "data_save_hdr":
            raw = line.encode("cp932")
            width = 19 * 12
        else:
            raw = line.encode().ljust(size, b"|")
            width = (size*6 + 3) & ~3
        tests.append((width, key, raw, g))
    with path.open("w", encoding="utf-8", newline="\n") as f:
        for n, (width, key, raw, g) in enumerate(sorted(tests)):
            if not sizes[g][2].endswith(f"fields{1+n//8}.png"):
                raise ValueError(f"{g}: expected fields{1+n//8}.png")
            f.write(f"{key}\t{width}\t{raw.hex()}02\t{g}\n")
        # Exercise every printable code and clear the four unused rows on page 3.
        for i, start in enumerate(range(32, 127, 24)):
            raw = bytes(range(start, min(start + 24, 127)))
            f.write(f"alphabet{i}\t240\t{raw.hex()}02\talphabet\n")

"""Turn plain English into the stored form: codes restored, lines and pages broken for the measured window.

Translators and reviewers write sentences. `layout()` puts back the leading codes (portrait, frame, pitch) and the
terminator, wraps each paragraph to its window and pages it. In author text `|` forces a line break and `{page}`
(speech) or `{pause}` (narration) starts a new page. Stored text goes through unchanged apart from fresh wrapping.
"""
import re

import windows

CODE = re.compile(r"\{[^}]*\}")
LEAD = re.compile(r"(?:\{(?:portrait|plain|mute|pitch|lock|unlock)[^}]*\})*")
TAIL = re.compile(r"\{(?:end|return|nul)\}$")
KNIGHT = 7  # Maureen
SPEECH = {"speech_portrait", "speech_empty", "plain_portrait", "plain_empty"}
WRAPPED = SPEECH | {"data_prologue", "pre_descriptions"}
# Fixed-column records: their blanks are placed by hand and checked by width, not compared with the Japanese.
PLACED = {"terrain", "condition", "rdata_units", "data_level", "pre_books", "pre_knights", "pre_equipped",
          "rdata_discard", "pre_discard", "choice"}
SIZES = windows.limits()
# Symbols the game's own font keeps drawing (Garude's incantation, the save title in the BIOS font).
SYMBOLS = set("☆Ж○Й▽б■ф◇Θ▲Π∞Ω〇ξ◆ω◎Ц□Ю●Д★Я△δ０（）％")
# The heading already names the unit counted: "Days to Clear 12", "Monsters Defeated 12".
BLANKED = {"exe_100510", "exe_100514"}


def encodable(char):
    return " " <= char <= "~" or char in SYMBOLS or "！" <= char <= "～" or char == "　"


def cells(text):
    """Width in 6px cells: ASCII 1, a full-width glyph 2, control codes 0."""
    text = CODE.sub("", text.replace("{knight}", "x" * KNIGHT).replace("{half}", " "))
    return sum(1 if c < "\x7f" else 2 for c in text)


def box(e):
    """(group, cells per line, lines per page) from docs/boxes.tsv."""
    g = windows.group(e)
    if g == "rdata_units":
        return g, 0, 1
    if g == "pre_books":
        return g, 31, 1
    if g == "data_level":
        return g, 13, 1
    return g, *SIZES[g][:2]


def limit(e):
    g, size, _ = box(e)
    if g == "pre_books":
        return 18
    if not e["ptr"] and g not in WRAPPED and e["box"] in (
            "data_uistrs", "rdata_ui", "rdata_discard", "data_results", "data_memcard", "pre_shop", "pre_menu"):
        # Referenced from code, so it stays in its aligned slot until phase 7 moves it.
        slot = (e["max"] + 4) // 4 * 4 - 1
        return size if "{nl}" in e["jp"] else min(size, slot)
    return size


def source(e):
    """The Japanese a translator reads: one utterance, no housekeeping codes."""
    jp = TAIL.sub("", LEAD.sub("", e["jp"], count=1))
    return re.sub(r"\{nl\}", " / ", jp)


def greedy(words, size):
    rows = [""]
    for w in words:
        joined = f"{rows[-1]} {w}" if rows[-1] else w
        if rows[-1] and cells(joined) > size:
            rows.append(w)
        else:
            rows[-1] = joined
    return rows


def wrap(text, size):
    """Balanced lines: the narrowest wrap that needs no more lines than the full width."""
    words = text.split()
    rows = greedy(words, size)
    if len(rows) > 1:
        for narrow in range(size // 2, size):
            tight = greedy(words, narrow)
            if len(tight) == len(rows) and max(map(cells, tight)) <= narrow:
                return tight
    return rows


def pages(text, size, count):
    """Split an over-full page at sentence ends, else at the line limit."""
    paragraphs = [p.strip() for p in text.split("|")]
    full = [row for p in paragraphs for row in wrap(p, size)]
    if len(full) <= count or len(paragraphs) > 1:
        return [full[i:i + count] for i in range(0, len(full), count)]
    sentences = re.split(r"(?<=[.!?~])((?:\{color15\})?)\s+(?=\S)", text)
    parts = [a + b for a, b in zip(sentences[::2], [*sentences[1::2], ""])]
    out, cur = [], ""
    for part in parts:
        joined = f"{cur} {part}" if cur else part
        if cur and len(greedy(joined.split(), size)) > count:
            out.append(cur)
            cur = part
        else:
            cur = joined
    out.append(cur)
    result = []
    for page in out:
        rows = wrap(page, size)
        result += [rows[i:i + count] for i in range(0, len(rows), count)]
    return result


def layout(e, en):
    """Author or stored English -> stored English."""
    if not en.strip() and e["id"] not in BLANKED:
        return en
    lead = LEAD.match(e["jp"])[0]
    tail = m[0] if (m := TAIL.search(e["jp"])) else ""
    body = LEAD.sub("", en, count=1)
    if tail and body.endswith(tail):
        body = body[:-len(tail)]
    g, size, count = box(e)
    if g not in WRAPPED:
        return lead + body + tail
    brk = "{pause}" if g == "data_prologue" else "{page}"
    top = "{nl}" if e["jp"][len(lead):].startswith("{nl}") else ""
    body = re.sub(r"\s*\{nl\}\s*", " ", body).strip()
    out = []
    for page in body.split(brk):
        page = page.strip()
        out += pages(page, size, count - bool(top)) if page else [[""]]
    return lead + top + brk.join("{nl}".join(rows) for rows in out) + tail


def problems(e, en):
    """Width, line-count and slot errors in stored English."""
    g, size, count = box(e)
    body = TAIL.sub("", LEAD.sub("", en, count=1))
    if g == "rdata_units":
        fields = body.split("{tab}")
        want = (12, 12, 6, 4)
        if [cells(f) for f in fields] != list(want):
            return [f"unit card columns must be {want}, got {[cells(f) for f in fields]}"]
        return []
    if g == "pre_books":
        text = CODE.sub("", body)
        if len(text) != 30 or text[18:28].strip():
            return ["book record must be 18 name cells, 10 blanks, 2 counter cells"]
        return []
    if e["box"] in ("pre_knights", "pre_equipped"):
        return [] if len(body) == e["max"] else [f"fixed record needs exactly {e['max']} bytes"]
    if g == "data_save_hdr":
        return [] if len(body) * 2 + 1 == e["max"] else [f"BIOS title needs {e['max'] // 2} full-width glyphs"]
    if g == "data_level":
        return []
    bad = []
    top = limit(e)
    for n, page in enumerate(re.split(r"\{(?:page|pause)\}", body), 1):
        rows = page.split("{nl}")
        if len(rows) > count:
            bad.append(f"page {n} has {len(rows)} lines, the window holds {count}")
        if wide := [r for r in rows if cells(r) > top]:
            bad.append(f"over the {top} limit: {wide[0]!r} is {cells(wide[0])}")
    if e["box"] == "battle_quote" and "{page}" in body:
        bad.append("battle quote must stay on one page")
    return bad

"""Translation batches (docs/translator-brief.md): split untranslated text, check translator output, merge it back.

    python -X utf8 tools/batches.py split [--size 3500]   work/tl/bNNN.tsv and build/terms_bNNN.txt for untranslated JP
    python -X utf8 tools/batches.py check [bNNN ...] [--overflow-out FILE]   a batch's output; with no batch, phase 6
                                                          as a whole: lint, every story verdict current, every review
                                                          finding closed, every text reviewed, gfx.py check; FILE:
                                                          only the lines over their box, for a fit agent to shorten
                                                          and `fix` to apply
    python -X utf8 tools/batches.py merge bNNN ... [--overwrite]   check, then write the English into script/
    python -X utf8 tools/batches.py fix FILE [--dry] [--since PAIRS]   review fixes, id<TAB>English rows from any
                                                          batches: check, then overwrite (--dry: check only); --since:
                                                          skip and list rows whose English changed after that pairs file
                                                          (default: the work/review/ one FILE is named after, as
                                                          fix_b012.tsv for b012.txt; `--since none` turns it off)
    python -X utf8 tools/batches.py lint                  the text alone: each line's English passes every rule, and
                                                          every JP line has some or a script/keep_jp.txt "id reason"
    python -X utf8 tools/batches.py pairs bNNN ... --out FILE [--lang2 FIELD]   reviewer pairs file, +-2 context lines;
                                                          --lang2 also lists each entry's FIELD (the existing translation)
    python -X utf8 tools/batches.py pairs --rest --out FILE   the same for each different text whose English of today
                                                          is in no work/review/ NAME.txt that has its NAME.report.md,
                                                          and in no story chapter with a current verdict (qa_gate.py)
    python -X utf8 tools/batches.py chapters [--synopsis docs/synopsis.md] [--out work/qa/story/chapters]
                                                          one story-pass file per chapter, in story order
    python -X utf8 tools/batches.py fit "text" [--box GROUP | --id ID]   width per line against that box's limit;
                                                          --id: that entry's limit and every check, as check runs them
    python -X utf8 tools/batches.py terms                 names and term families in 2+ batches missing from glossary.md

Copied from the skill's assets/batches.py. Fit the ADAPTER section to this game's text format; the rest is shared.
--selftest exercises the shipped ADAPTER's format ([n], [var], max): refit its fixture or drop it once you fit yours.
Batch TSV: id, speaker, form, limit, JP. Output: work/tl/bNNN.out.tsv, id<TAB>English, every id once, same order
(or bNNN.out.json, one {"id": "English"} object in the same order).
"""
import csv
import hashlib
import json
import re
import sys
from collections import Counter
from functools import lru_cache
from pathlib import Path

import layout

ROOT = Path(__file__).resolve().parents[1]
TL = ROOT / "work/tl"
SCRIPT = ROOT / "script"
GLOSSARY = ROOT / "glossary.md"
MAX_ENTRIES = 150
STUB = 6  # a multi-line entry's last line shorter than this is an orphaned word
JAPANESE = re.compile(r"[぀-ヿ一-鿿]")
BLANK = " 　"

# ---- ADAPTER: this game's text format ----
TOKEN = re.compile(r"\{[^}\n]*\}")  # control codes and placeholders; must survive translation
# tools/layout.py breaks lines and pages. {color4} is a stray byte in Takeru's roster card.
FREE = {"{nl}", "{page}", "{color4}"}
VARIABLE = r"\{knight\}"
PRINTF = re.compile(r"%[-+0#]*\d*(?:\.\d+)?[dsxu]")  # none in this game
HONORIFICS = {"様": "-sama", "殿": "-dono", "さん": "-san"}
NEWLINE = "{nl}"
PADS = set()  # codes that draw a blank cell (e.g. "[F4]"): placed freely, and count as blanks in the leading-blank check
WIDTH_UNIT = "chars"  # "bytes" when a limit is a byte budget (one-byte English in an SJIS/UTF-8 slot)
LISTS = set()  # box groups whose line breaks separate records (place lists, "NAME LVn" rows): EN keeps JP's line count
# script/*.csv and *.tsv: this game's header name for each field; a file without the id and jp columns
# (a name map, a lookup table) is not script and is skipped.
COLUMNS = {"id": "id", "jp": "jp", "en": "en", "max": "max", "speaker": "speaker", "box": "box", "dup": "dup"}
ENTRIES = "entries"  # script/*.json: a list of entries, or an object holding it under this key ("strings"); an object
# without the key (a width table) is skipped

_KEY = {}  # id(entry) -> (entry, its key): id, or file:id when the id repeats across script files; holding the
# entry keeps its id from being reused by another dict


@lru_cache
def speakers():
    """{(chunk, portrait slot): name} from docs/speakers.txt."""
    out = {}
    for line in (ROOT / "docs/speakers.txt").read_text(encoding="utf-8").splitlines():
        if line and line[0] != "#":
            chunk, *names = line.split()
            out.update(((chunk, slot), who) for who, slots in (n.rsplit(":", 1) for n in names) for slot in slots.split(","))
    return out


def docs():
    """(path, doc, entries) per script file (JSON list / {"entries": [...]}, or CSV/TSV with COLUMNS);
    entries hold id, jp, en, and optionally speaker, box, max, dup."""
    loaded = []
    for path in sorted(p for ext in ("json", "csv", "tsv") for p in SCRIPT.rglob(f"*.{ext}")):
        if path.suffix == ".json":
            doc = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(doc, dict) and ENTRIES not in doc:  # a config beside the script (yggdra's windows.json)
                continue
            entries = doc[ENTRIES] if isinstance(doc, dict) else doc
        else:
            with open(path, encoding="utf-8-sig", newline="") as f:
                reader = csv.DictReader(f, **dialect(path))
                doc = {"fields": reader.fieldnames or [], "rows": list(reader)}
            if COLUMNS["id"] not in doc["fields"] or COLUMNS["jp"] not in doc["fields"]:
                continue
            entries = []
            for row in doc["rows"]:
                e = {k: row[c] for k, c in COLUMNS.items() if c in row and row[c] is not None}
                e.setdefault("en", "")
                if "max" in e:
                    e["max"] = int(e["max"]) if e["max"].strip().isdigit() else 0
                e["_row"] = row  # merge writes the English back here
                entries.append(e)
        if path.stem.startswith("comd_"):
            for e in entries:  # by the line's own code: a merge writes the name over the extracted portrait_XX
                if slot := re.search(r"\{portrait:(..)\}", e["jp"]):
                    e["speaker"] = speakers().get((path.stem[5:], slot[1]), e["speaker"])
        loaded.append((path, doc, entries))
    files = Counter(i for _, i in {(p.stem, e["id"]) for p, _, es in loaded for e in es})  # files each id is in
    for path, doc, entries in loaded:
        for e in entries:
            _KEY[id(e)] = (e, f"{path.stem}:{e['id']}" if files[e["id"]] > 1 else e["id"])
    yield from loaded


def dialect(path):
    """TSV is plain tabs: csv's default quoting ate a quote opening a field (guardian: `"I'm starving!" she laughed`
    lost both quotes) and doubled the rest on write. CSV keeps standard quoting."""
    return dict(delimiter="\t", quoting=csv.QUOTE_NONE, quotechar=None) if path.suffix == ".tsv" else dict(delimiter=",")


def write_doc(path, doc):
    if path.suffix == ".json":
        path.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
        return
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, doc["fields"], lineterminator="\n", **dialect(path))
        w.writeheader()
        w.writerows(doc["rows"])


def needs_english(entry):
    """Only JP holding Japanese is "untranslated": codes and blanks ("[color][var][end]", 40 rows in tybo) or text
    already in English ("THE END") would be re-queued forever and fail lint. Add this game's non-text kinds here."""
    return bool(JAPANESE.search(TOKEN.sub("", entry.get("jp") or ""))) and not entry.get("en")


def group_of(entry):
    """Entries with the same value stay in one batch: fragments of one sentence, split around a drawn number."""
    return entry.get("dup") or entry["id"]


def entry_key(entry):
    """id; id@addr when the extractor records one; file:id when the id repeats across script files."""
    if "addr" in entry:
        return f"{entry['id']}@{entry['addr']}"
    known = _KEY.get(id(entry))
    return known[1] if known and known[0] is entry else entry["id"]


def limit_label(entry):
    g, _, count = layout.box(entry)
    return f"{layout.limit(entry)}x{count}" if g in layout.WRAPPED else str(layout.limit(entry))


def lines(en):
    """The English as the box shows it, one string per line."""
    return TOKEN.sub("", re.sub(r"\{(?:nl|page|pause)\}", "\n", en)).split("\n")


def width(line, entry):
    """Half-cells of 6px (4px for battle names)."""
    return layout.cells(line)


def width_problems(entry, en):
    """Per-window columns, rows per page and in-place slots: tools/layout.py."""
    return layout.problems(entry, en) if entry else []


def story(synopsis):
    """[(chapter, [entries in story order])]: each `## heading` of the synopsis with a `scripts: GLOB ..` line (globs
    under script/, in story order). `lines: FILE FIRST-LAST label` lines instead place part of a file, ids by offset.
    A string among the entries is a label: such a part's, or when a line is shown (tools/flow.py)."""
    import flow
    out, heading, script = [], None, {p.name: es for p, _, es in docs()}
    for line in synopsis.read_text(encoding="utf-8").splitlines():
        if line.startswith("## "):
            heading = line[3:].strip()  # "Who is who" has no scripts line: no empty chapter to review
        elif heading and line.startswith(("scripts:", "lines:")):
            kind, _, rest = line.partition(":")
            if not out or out[-1][0] != heading:
                out.append((heading, []))
            rows = out[-1][1]
            if kind == "lines":
                name, span, label = rest.split(None, 2)
                first, _, last = span.partition("-")
                rows.append(label)
                rows.extend(e for e in script[name] if first <= e["id"] <= (last or first))
                continue
            for g in rest.split():
                for path in sorted(SCRIPT.glob(g)):
                    es = script[path.name]
                    if path.stem.startswith("comd_"):
                        last = next((r for r in reversed(rows) if isinstance(r, str)), "all routes")
                        es = flow.labelled(int(path.stem[5:]), es, last)
                    rows.extend(es)
    return out


def encodable(char):
    """ASCII and the game font's symbols and full-width Latin (tools/layout.py)."""
    return layout.encodable(char)


_index = None


def formatted(rows):
    """Wrap author English for its window before any check or write."""
    global _index
    _index = _index or index()
    return [(i, layout.layout(_index[i], en) if i in _index else en) for i, en in rows]
# ---- end of ADAPTER ----


def kind(char):
    if "぀" <= char <= "ゟ":
        return "hiragana"
    if "゠" <= char <= "ヿ":
        return "katakana"
    if "一" <= char <= "鿿" or char == "々":
        return "kanji"
    return "other"


def has_term(jp, term):
    """term occurs as a whole kana or kanji run: ミン isn't in タイミング, くも isn't in ぼくも."""
    jp = jp.replace(" / ", "")
    if term not in jp:  # past 512 terms re's cache overflows and every call compiles: lint took minutes
        return False
    for m in re.finditer(re.escape(term), jp):
        a, b = m.start(), m.end()
        if (a == 0 or kind(jp[a - 1]) != kind(term[0])) and (b == len(jp) or kind(jp[b]) != kind(term[-1])):
            return True
    return False


def glossary():
    """[(JP forms, EN forms, avoid forms)] from glossary.md's | JP | EN | max | notes | Avoid | tables. The
    "## Phrasing (from play)" table (| Avoid | Prefer | why | from |, humanqa.py rule) gives ([], [prefer], avoid):
    no JP form, so its Avoid applies to every line."""
    rows = []
    if not GLOSSARY.exists():
        return rows
    phrasing = False
    for line in GLOSSARY.read_text(encoding="utf-8").splitlines():
        if line.startswith("## "):
            phrasing = line.strip() == "## Phrasing (from play)"
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if phrasing:
            if line.startswith("|") and cells[0] not in ("Avoid", "") and not set(cells[0]) <= set("-: "):
                rows.append(([], [cells[1]] if len(cells) > 1 and cells[1] else [],
                             [x.strip() for x in cells[0].split("/") if x.strip()]))
            continue
        if line.startswith("|") and len(cells) >= 2 and cells[0] not in ("JP", "") and not set(cells[0]) <= set("-: "):
            # commas too: "Bran, Plann" read as one form never matched, so the Avoid check passed silently
            avoid = [x.strip() for x in re.split(r"[/,]", cells[4]) if x.strip()] if len(cells) > 4 else []
            rows.append(([x.strip() for x in cells[0].split("/")], [x.strip() for x in cells[1].split("/")], avoid))
    return rows


def problems(entry, en, terms):
    """Every rule, on one line of English."""
    jp = entry["jp"]
    if not TOKEN.sub("", en).strip():
        if entry["id"] in layout.BLANKED:
            return []
        return ["empty English"] if TOKEN.sub("", jp).strip(BLANK) else []  # blank padding stays blank
    out = []
    plain = TOKEN.sub("", en)
    if JAPANESE.search(plain):
        out.append("Japanese left in the English")
    if bad := sorted({c for c in plain if not encodable(c) and c != "\n" and not JAPANESE.match(c)}):
        out.append(f"unencodable characters {bad}")
    padded = [TOKEN.sub(lambda m: " " if m[0] in PADS else m[0], t) for t in (jp, en)]
    # PADS count only as leading: a centring pad code; trailing pads of a fixed-width field are the build's job
    placed = layout.box(entry)[0] in layout.PLACED
    for side, cut, (j, e) in (("leading", str.lstrip, padded), ("trailing", str.rstrip, (jp, en))):
        if not placed and cut(j, BLANK) != j and cut(e, BLANK) == e:  # a pad the layout needs was lost; an added one centres
            out.append(f"{side} blank differs from the JP")
    if re.search(r"\\u[0-9a-fA-F]{4}", en) or "\t" in en:
        out.append("escape sequence or tab in the English")
    # beet: descs padded with spaces to a measured wrap of 36 split words in a box that wraps at 38
    if not placed and re.search(r" {3,}", plain.strip(BLANK)) and not re.search(f"[{BLANK}]{{2,}}", jp):
        out.append("run of spaces inside the English (padding to force a wrap? use the line-break code)")
    want = Counter(t.lower() for t in TOKEN.findall(jp) if not free(t))  # [color 0f] == [color 0F]
    have = Counter(t.lower() for t in TOKEN.findall(en) if not free(t))
    if want != have:
        out.append(f"control codes differ: JP {dict(want)} EN {dict(have)}")
    # only where the JP has conversions: elsewhere an English "100%" is plain text (guardian, printed by shot)
    if (fmt := [c[-1] for c in PRINTF.findall(jp)]) and fmt != [c[-1] for c in PRINTF.findall(en)]:
        out.append(f"printf conversions differ: JP {fmt} EN {[c[-1] for c in PRINTF.findall(en)]}")
    if re.search(VARIABLE + r"(st|nd|rd|th)\b", en):
        out.append('ordinal suffix after a variable (write "No. [var]")')
    jp_plain = TOKEN.sub("", jp)
    en_terms = " ".join(TOKEN.sub(lambda m: " " if free(m[0]) else m[0], en).replace(NEWLINE, " ").split()).lower()
    for jps, ens, avoid in terms:
        hit = any(has_term(jp_plain, j) for j in jps)
        if (hit and not any(" ".join(e.split()).lower() in en_terms for e in ens)
                and not any((entry.get("id"), j) in terms_kept(ROOT) for j in jps)):
            out.append(f"glossary: {jps[0]} -> {ens[0]}")
        # only where the JP names the term: "Gang" the English word is no misspelt Gangr (gloria-union-en)
        if not jps:  # a Phrasing rule from play: any case, phrases that start or end in punctuation too
            out += [f"phrasing Avoid: {a}" + (f" (prefer {ens[0]})" if ens else "") for a in avoid
                    if re.search(rf"(?<!\w){re.escape(a)}(?!\w)", en, re.I)]
            continue
        out += [f"glossary Avoid: {a}" for a in avoid if (hit or not any(jps)) and re.search(rf"\b{re.escape(a)}\b", en)]
    # only right after a glossary name: お疲れさん, みなさん, 許さん are no honorifics (52 false hits on guardian);
    # a glossary row for name + honorific (a title: 海賊王様 | Pirate King) rules that pair itself
    names = [j for jps, _, _ in terms for j in jps]
    for jp_form, en_form in HONORIFICS.items():
        if any(n + jp_form in jp_plain and n + jp_form not in names for n in names) and en_form.lower() not in en.lower():
            out.append(f"honorific {jp_form} needs {en_form}")
    if entry.get("box") in LISTS and len(lines(en)) != len(lines(jp)):  # a reflow joined records: blank rows in game
        out.append(f"list has {len(lines(en))} lines, JP {len(lines(jp))}")
        return out + width_problems(entry, en)
    return out + width_problems(entry, en) + stub(en, jp)


@lru_cache(None)
def terms_kept(root):
    """{(id, Japanese term)} whose glossary English a line leaves out on purpose (docs/terms-kept.tsv, with the reason)."""
    path = root / "docs/terms-kept.tsv"
    return {tuple(r[:2]) for r in read_tsv(path) if len(r) > 2 and r[2].strip()} if path.exists() else set()


def free(token):
    return token == NEWLINE or token in FREE or token in PADS or any(f.endswith(":") and token.startswith(f) for f in FREE)


def stub(en, jp=""):
    """An orphaned last word of a wrapped paragraph ("vũ / trụ."). Not one: a line holding a variable (it draws a
    name or number), punctuation only ("...."), a line after a finished sentence, one not starting lowercase (a cry
    "Huh?", a name, a line under a speaker label), or a fixed layout whose JP last line is as short ("Attack / up")."""
    shown = [line.strip() for line in lines(re.sub(VARIABLE, "\0", en)) if line.strip()]
    if len(shown) < 2 or len(shown[-1]) >= STUB:
        return []
    jp_shown = [line.strip(BLANK) for line in lines(jp) if line.strip(BLANK)]
    if len(jp_shown) > 1 and len(jp_shown[-1]) <= STUB:
        return []
    last, prev = shown[-1], shown[-2]
    if "\0" in last or not re.search(r"\w", last) or prev[-1] in ".!?…‼:" or not last[0].islower():
        return []
    return [f"stub last line {last!r}"]


def index():
    result = {}
    for _, _, entries in docs():
        for e in entries:
            key = entry_key(e)
            if key in result:
                raise ValueError(f"duplicate batch key {key!r}: repeated within one file: supply a unique addr or adapt entry_key")
            result[key] = e
    return result


def read_tsv(path):
    return [line.split("\t") for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def existing():
    return sorted(TL.glob("b[0-9][0-9][0-9].tsv"))


def split(size):
    """Numbers on from the last batch and leaves out ids already batched, so a repeat run can't duplicate work."""
    index()  # reject ambiguous ids before writing any batches
    TL.mkdir(parents=True, exist_ok=True)
    (ROOT / "build").mkdir(exist_ok=True)
    taken = {r[0] for p in existing() for r in read_tsv(p)}
    n = max((int(p.stem[1:]) for p in existing()), default=0)
    groups = {}
    for _, _, entries in docs():
        for e in entries:
            if needs_english(e) and entry_key(e) not in taken:
                groups.setdefault(group_of(e), []).append(e)
    batches, cur, chars = [], [], 0
    for group in groups.values():
        c = sum(len(TOKEN.sub("", e["jp"])) for e in group)
        if cur and (chars + c > size or len(cur) + len(group) > MAX_ENTRIES):
            batches.append(cur)
            cur, chars = [], 0
        cur += group
        chars += c
    if cur:
        batches.append(cur)
    terms = glossary()
    for batch in batches:
        n += 1
        name = f"b{n:03d}"
        path = TL / f"{name}.tsv"
        if path.exists():
            sys.exit(f"{path} already exists")
        rows = [f"{entry_key(e)}\t{e.get('speaker', '')}\t{e.get('box', '')}\t{limit_label(e)}\t{layout.source(e)}" for e in batch]
        path.write_text("\n".join(rows) + "\n", encoding="utf-8", newline="\n")
        jps = " ".join(TOKEN.sub("", e["jp"]) for e in batch)
        used = [(j, ens[0]) for jpl, ens, _ in terms for j in jpl if has_term(jps, j)]
        # the user's phrasing rulings (glossary Phrasing table): every batch, checked by check
        never = [f"never write\t{a}" + (f"  (write: {ens[0]})" if ens else "") for jpl, ens, av in terms if not jpl
                 for a in av]
        (ROOT / f"build/terms_{name}.txt").write_text("".join(f"{j}\t{e}\n" for j, e in used)
                                                      + "".join(f"{x}\n" for x in never)
                                                      or "(no glossary terms in this batch)\n", encoding="utf-8", newline="\n")
    print(f"{len(batches)} new batches in {TL}, {len(taken)} ids already batched")


def read_out(batch):
    """[(id, English)] from bNNN.out.tsv, else bNNN.out.json ({"id": "English"}); [] when neither exists."""
    tsv, js = TL / f"{batch}.out.tsv", TL / f"{batch}.out.json"
    if tsv.exists():
        return formatted((r[0], "\t".join(r[1:])) for r in read_tsv(tsv))
    if not js.exists():
        return []
    rows = list(json.loads(js.read_text(encoding="utf-8")).items())
    if bad := [k for k, v in rows if not isinstance(v, str)]:
        sys.exit(f"{js}: values must be strings: {bad[:8]}")
    return formatted(rows)


def check_batch(batch, entries, terms):
    want = [r[0] for r in read_tsv(TL / f"{batch}.tsv")]
    rows = read_out(batch)
    bad = []
    if [r[0] for r in rows] != want:
        got = [r[0] for r in rows]
        dup = sorted(i for i, c in Counter(got).items() if c > 1)
        bad.append(f"ids differ: missing {sorted(set(want) - set(got))[:8]} extra {sorted(set(got) - set(want))[:8]} "
                   f"duplicate {dup[:8]} (order must match too)")
    for eid, en in rows:
        if eid in entries:
            bad += [f"{eid}: {p}: {en!r}" for p in problems(entries[eid], en, terms)]
    return bad, dict(rows)


def merge(new, overwrite):
    """Refuses to replace different English unless told to, before anything is written."""
    if not overwrite:
        for _, _, entries in docs():
            for e in entries:
                if entry_key(e) in new and e.get("en") and e["en"] != new[entry_key(e)]:
                    sys.exit(f"{e['id']} would lose {e['en']!r}: pass --overwrite if that is meant")
    changed = 0
    for path, doc, entries in docs():
        touched = False
        for e in entries:
            if entry_key(e) in new and e.get("en") != new[entry_key(e)]:
                if "_row" in e:
                    e["_row"][COLUMNS["en"]] = new[entry_key(e)]
                else:
                    e["en"] = new[entry_key(e)]
                    if "status" in e:  # a format without the field doesn't get one per merged entry
                        e["status"] = "done"
                touched = True
                changed += 1
        if touched:
            write_doc(path, doc)
    print(f"merged: {changed} entries changed")


def check_all(entries, terms, whole):
    """All shipped English, and no JP without English unless script/keep_jp.txt lists it; whole (check, not lint) also
    wants the review evidence and the graphics."""
    bad = [f"{i}: {p}: {e['en']!r}" for i, e in entries.items() if e.get("en") for p in problems(e, e["en"], terms)]
    path = SCRIPT / "keep_jp.txt"
    rows = [line.split(None, 1) for line in path.read_text(encoding="utf-8").splitlines()] if path.exists() else []
    keep = {r[0] for r in rows if r and not r[0].startswith("#")}
    bad += [f"keep_jp.txt: {r[0]}: no reason" for r in rows if len(r) == 1 and not r[0].startswith("#")]
    bad += [f"{i}: no English (if meant, add `{i} <reason>` to script/keep_jp.txt)" for i, e in entries.items()
            if needs_english(e) and i not in keep and e["id"] not in keep]
    if whole:
        bad += evidence(entries)
    print(f"{len(entries)} entries, {len(bad)} problems")
    print("\n".join(bad[:200]))
    return 1 if bad else 0


def overflow(path, rows, entries):
    """id, limit, problem, JP, English for each line over its box: the fit agent's whole input, nothing that fits."""
    out = [f"{i}\t{limit_label(entries[i])}\t{'; '.join(w)}\t{entries[i]['jp']}\t{en}" for i, en in rows
           if i in entries and en and (w := width_problems(entries[i], en))]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(r + "\n" for r in out), encoding="utf-8", newline="\n")
    print(f"{len(out)} lines over their box to {path}")


def digest(en):
    return hashlib.sha1(en.encode("utf-8")).hexdigest()[:10]


def stale(rows, since):
    """Rows whose English changed after the pairs file `since` was written (script first, else the batch output it
    showed), and the fresh rest; a row the pairs file didn't cover counts as fresh."""
    seen = dict(r[:2] for r in read_tsv(ROOT / f"{since}.hashes"))
    now = {k: v for p in existing() for k, v in read_out(p.stem)}
    now.update((k, e["en"]) for k, e in index().items() if e.get("en"))
    old = [r for r in rows if r[0] in seen and now.get(r[0], "") != r[1] and digest(now.get(r[0], "")) != seen[r[0]]]
    return old, [r for r in rows if r not in old]


def reviewed(name):
    """The pairs file a fix file's name points to (fix_b012.tsv -> work/review/b012.txt), or None: story, polish and
    term fixes come from no pairs file and are never held back."""
    stems = [p.name[:-len(".txt.hashes")] for p in (ROOT / "work/review").glob("*.txt.hashes")]
    hits = [s for s in stems if re.search(rf"(?<![A-Za-z0-9]){re.escape(s)}(?![A-Za-z0-9-])", Path(name).stem)]
    return f"work/review/{max(hits, key=len)}.txt" if hits else None


def flat(en):
    return "".join(en.split())


def story_rows(names):
    """Chapters the manifest leaves out, and rows for no chapter: the verdicts only answer for the rows it has."""
    folder = ROOT / "work/qa/story"
    path = folder / "manifest.tsv"
    listed = {r[0]: ROOT / r[1] for r in read_tsv(path)} if path.exists() else {}
    want = {Path(n).stem: folder / "chapters" / n for n in names}
    return ([f"story: {i}: not in work/qa/story/manifest.tsv (qa_gate.py init, then review it)"
             for i in want if listed.get(i) != want[i]]
            + [f"story: {i}: in the manifest, but docs/synopsis.md has no such chapter" for i in listed.keys() - want.keys()])


def story_gate():
    """({id: chapter file} with a current passing verdict, problems) of work/qa/story."""
    story = ROOT / "work/qa/story"
    if not (story / "manifest.tsv").exists():
        return {}, ["story: no work/qa/story/manifest.tsv (batches.py chapters, qa_gate.py init, then the reviews)"]
    from skill import SKILL  # tools/skill.py
    sys.path.insert(0, f"{SKILL}/scripts")
    import qa_gate
    m, missing, bad, moved, _ = qa_gate.problems(str(story / "manifest.tsv"), str(story / "verdicts"))
    out = [f"story: {i}: no current verdict" for i in missing] + [f"story: {i}: verdict {v[0]}" for i, v in bad]
    out += [f"story: {i}: changed since qa_gate.py init" for i in moved]
    return {i: ROOT / m[i][0] for i in m.keys() - {*missing, *moved, *(i for i, _ in bad)}}, out


def story_read():
    """{(id, its flat() English)} in the story chapters with a current verdict: the file is the one `qa_gate.py init`
    hashed and the verdict isn't older than that text. Reads the layout chapter_files() makes; change both together."""
    read = set()
    for path in story_gate()[0].values():
        for block in re.split(r"(?m)^(?:>> |##|==|-- )", path.read_text(encoding="utf-8")):  # or a branch label
            read.add((block.split(" | ", 1)[0], flat(block.partition("\n   ")[2])))
    return read


def reports():
    """(report path, {id: digest of the English it read}) per finished review in work/review/. A pairs file nobody
    reported on proves nothing."""
    for hashes in sorted((ROOT / "work/review").glob("*.txt.hashes")):
        report = hashes.with_name(hashes.name.removesuffix(".txt.hashes") + ".report.md")
        if report.exists() and re.search(r"(?m)^#+ Assessment", report.read_text(encoding="utf-8")):
            yield report, dict(r[:2] for r in read_tsv(hashes))


def findings(report, sections=("Critical", "Important")):
    """Ids under these headings of a report."""
    section = ""
    for line in report.read_text(encoding="utf-8").splitlines():
        if m := re.match(r"#+ (\w+)", line):
            section = m[1]
        elif section in sections and (m := re.match(r"\s*((?:[-*]\s|\d+\.\s|[*`]).*?)(?: [-–—] |: |$)", line)):
            yield from re.findall(r"\b(?:comd|exe|pre|chr)_[0-9A-F]+\b", m[1])


def unseen():
    """Ids of the translated entries whose English of today no finished review in work/review/ and no current story
    chapter has shown, one per different text."""
    seen = {row for _, rows in reports() for row in rows.items()}
    story_ = story_read()
    done = {k: (e["jp"], e["en"]) for k, e in index().items() if e.get("jp") and e.get("en")}
    read = {line for k, line in done.items() if (k, digest(line[1])) in seen or (k, flat(line[1])) in story_}
    return {line: k for k, line in done.items() if line not in read}


def evidence(entries):
    """What still stands between the script and "reviewed": chapters that read differently today, story verdicts,
    findings whose English never changed (docs/review-kept.tsv: report, id, reason for the ones declined), Minor notes
    docs/polish.md doesn't answer, entries no review has read, and the graphics tables."""
    import gfx
    files = chapter_files(ROOT / "docs/synopsis.md")[0]
    out = story_gate()[1] + story_rows(files)
    folder = ROOT / "work/qa/story/chapters"
    for name, text in files.items():
        if not (folder / name).exists() or (folder / name).read_text(encoding="utf-8") != text:
            out.append(f"story: {name}: not what the script says today (batches.py chapters, qa_gate.py init, review it)")
    path = ROOT / "docs/review-kept.tsv"
    kept = {tuple(r[:2]) for r in read_tsv(path) if len(r) > 2 and r[2].strip()} if path.exists() else set()
    polish = ROOT / "docs/polish.md"
    answered = set(re.findall(r"\b[a-z]+_[0-9A-F]+\b", polish.read_text(encoding="utf-8"))) if polish.exists() else set()
    for report, read in reports():
        name = report.name.removesuffix(".report.md")
        out += [f"review {name}: {i}: finding open, the English is the one it flagged" for i in dict.fromkeys(findings(report))
                if (name, i) not in kept and i in entries and digest(entries[i].get("en") or "") == read.get(i)]
        out += [f"review {name}: {i}: Minor note without an answer in docs/polish.md"
                for i in dict.fromkeys(findings(report, ("Minor",))) if i not in answered]
    if left := unseen():
        out.append(f"{len(left)} texts no review has read as they are today (batches.py pairs --rest): "
                   f"{sorted(left.values())[:12]}")
    return out + [f"gfx: {p}" for p in gfx.check()]


def pairs(names, out, lang2=None, ids=()):
    """Reviewer pairs file: `>> id | JP` / EN for each batch entry, neighbours within 2 lines as context.
    EN is the batch output until the script holds something newer: after a merge and fixes the output is old text."""
    want, new = set(ids), {}
    for b in names:
        want |= {r[0] for r in read_tsv(TL / f"{b}.tsv")}
        made = max((f.stat().st_mtime for f in TL.glob(f"{b}.out.*")), default=0)
        new.update((k, (v, made)) for k, v in read_out(b))
    text, english = [], {}
    for path, _, entries in docs():
        keys, edited = [entry_key(e) for e in entries], path.stat().st_mtime
        for k, e in zip(keys, entries):
            v, made = new.get(k, ("", 0))
            english[k] = v if v and (made >= edited or not e.get("en")) else e.get("en") or ""
        show = sorted({j for n, k in enumerate(keys) if k in want for j in range(max(0, n - 2), min(len(keys), n + 3))})
        if show:
            text.append(f"## {path.relative_to(SCRIPT).as_posix()}")
        for j, n in enumerate(show):
            if j and n != show[j - 1] + 1:
                text.append("   ...")
            e, k = entries[n], keys[n]
            text.append(f"{'>>' if k in want else '  '} {k} | {e['jp']}")
            text.append(f"   {english[k]}")
            if lang2:
                text.append(f"   [{lang2}] {e.get(lang2, '')}")
    text.append(f"## END - {len(want)} entries")  # reviewers stop after one Read pass; this tells them they did
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(text) + "\n", encoding="utf-8", newline="\n")
    # the English each reviewed line had, so `fix --since` won't put a fix over a line edited after the review
    shown = {k: english.get(k, "") for k in want}
    (out.parent / f"{out.name}.hashes").write_text("".join(f"{k}\t{digest(v)}\n" for k, v in sorted(shown.items())),
                                                   encoding="utf-8", newline="\n")
    print(f"{len(want)} entries to {out}")
    return 0


def chapter_files(synopsis):
    """({file name: text}, ids placed): `>> id | speaker | JP` / EN in story order (story() maps them)."""
    files, placed = {}, set()
    for n, (name, entries) in enumerate(story(synopsis), 1):
        slug = re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_") or "chapter"
        rows = [f"-- {e}\n" if isinstance(e, str) else
                f">> {entry_key(e)} | {e.get('speaker', '')} | {e['jp']}\n   {e.get('en', '')}\n"
                for e in entries if isinstance(e, str) or e.get("jp")]
        files[f"{n:02d}_{slug}.txt"] = "".join(rows) + f"## END - {sum(r[0] == '>' for r in rows)} entries\n"
        placed |= {entry_key(e) for e in entries if not isinstance(e, str)}
    return files, placed


def chapters(synopsis, out):
    """One file per chapter for the story pass."""
    out.mkdir(parents=True, exist_ok=True)
    written, placed = chapter_files(synopsis)
    for name, text in written.items():
        (out / name).write_text(text, encoding="utf-8", newline="\n")
    script = {p.name: es for p, _, es in docs()}
    excluded = {entry_key(e) for line in synopsis.read_text(encoding="utf-8").splitlines()
                if line.startswith("tables:") for g in line.partition(":")[2].split()
                for path in sorted(SCRIPT.glob(g)) for e in script[path.name]}
    lost = [k for k, e in index().items() if e.get("jp") and k not in placed and k not in excluded]
    stray = sorted(p.name for p in out.glob("*.txt") if p.name not in written)
    print(f"{len(written)} chapters in {out}")
    if stray:
        print(f"warning: old chapter files not written this run: {stray[:8]}")
    if lost:
        print(f"{len(lost)} entries in no chapter (add `scripts:` globs to {synopsis}): {lost[:8]}")
    return 1 if lost or not written else 0


def fit(text, box=None, key=None):
    """Dry run for translators: width per line against the limit of an entry in that box; with key, that entry's
    own limit and every check problems() runs (codes, glossary, stub against its JP), as check would see it."""
    entry = index().get(key) if key else next((e for e in index().values() if e.get("box") == (box or "dialogue")), None)
    if entry is None:
        sys.exit(f"no entry {key!r}" if key else f"no entry has box {box!r}")
    text = layout.layout(entry, text)
    for line in lines(text):
        print(f"{width(line, entry):5}  {line}")
    bad = problems(entry, text, glossary()) if key else width_problems(entry, text) + stub(text)
    print(f"limit {limit_label(entry)}: " + ("; ".join(bad) or "OK"))
    return 1 if bad else 0


def terms():
    """Katakana runs, 『』/「」 names and 弱/中/強, 小/中/大 families in 2+ batches that glossary.md lacks."""
    known = {j for jps, _, _ in glossary() for j in jps}
    seen, tiers = {}, {}
    for p in existing():
        jp = "\n".join(r[-1] for r in read_tsv(p))
        found = {t.strip("・") for t in re.findall(r"[ァ-ヺ][ァ-ヺー・]{2,}", jp)}
        found |= {a or b for a, b in re.findall(r"『([^』\n]{1,12})』|「([^」。、！？…\n]{1,12})」", jp)}
        for t in found - known:
            seen.setdefault(t, set()).add(p.stem)
        for stem, tier in re.findall(r"([ァ-ヺー]{2,}|[一-鿿]{2,})([弱中強小大])", jp):
            tiers.setdefault(stem, {}).setdefault(tier, set()).add(p.stem)
    for stem, by in tiers.items():
        for family in ("弱中強", "小中大"):
            got = [t for t in family if t in by]
            if len(got) > 1 and not any(stem in j for j in known):
                seen[f"{stem}{'/'.join(got)}"] = set().union(*(by[t] for t in got))
    rows = sorted(((len(b), t, sorted(b)) for t, b in seen.items() if len(b) > 1), key=lambda r: (-r[0], r[1]))
    for n, t, b in rows:
        print(f"{t}\t{n} batches\t{' '.join(b[:6])}")
    print(f"{len(rows)} terms in 2+ batches missing from {GLOSSARY.name}")
    return 0


def opt(args, flag, default=None):
    """The value after flag; both leave args."""
    if flag not in args:
        return default
    i = args.index(flag)
    value = args[i + 1]
    del args[i:i + 2]
    return value


def main(argv):
    if "-h" in argv or "--help" in argv:  # also `batches.py split --help`: never run a subcommand by accident
        print(__doc__)
        return 0
    if not argv:
        sys.exit(__doc__)
    cmd, args = argv[0], list(argv[1:])
    if cmd == "split":
        return split(int(args[args.index("--size") + 1]) if "--size" in args else 3500)
    if cmd == "terms":
        return terms()
    if cmd == "fit":
        box, key = opt(args, "--box"), opt(args, "--id")
        return fit(" ".join(args), box, key)
    if cmd == "chapters":
        return chapters(ROOT / opt(args, "--synopsis", "docs/synopsis.md"), ROOT / opt(args, "--out", "work/qa/story/chapters"))
    if cmd == "pairs":
        out, lang2 = opt(args, "--out"), opt(args, "--lang2")
        if not out or not args:
            sys.exit(__doc__)
        if args == ["--rest"]:
            left = unseen()
            print(f"{len(left)} different texts in no finished review and no story chapter with a current verdict")
            return pairs([], ROOT / out, lang2, set(left.values()))
        return pairs(args, ROOT / out, lang2)
    if cmd == "fix":  # a reviewer's corrections across batches: merge takes only whole batches
        dry, since = "--dry" in args, opt(args, "--since")
        names = [a for a in args if a != "--dry"]
        if len(names) != 1:
            sys.exit(__doc__)
        rows = formatted((r[0], "\t".join(r[1:])) for r in read_tsv(ROOT / names[0]))
        since = since or reviewed(names[0])
        if since and since != "none":
            old, rows = stale(rows, since)
            if old:
                print(f"{len(old)} rows skipped, English changed since {since} was reviewed (review them again; "
                      "--since none writes them anyway):")
                print("\n".join(f"  {i}" for i, _ in old))
        entries, terms_ = index(), glossary()
        bad = [f"{i}: {p}: {en!r}" for i, en in rows
               for p in (problems(entries[i], en, terms_) if i in entries else ["unknown id"])]
        print(f"{names[0]}: " + ("OK" if not bad else f"{len(bad)} problems"))
        for line in bad:
            print("  " + line)
        if not bad and not dry:
            merge(dict(rows), True)
        return 1 if bad else 0
    overwrite = "--overwrite" in args
    over = opt(args, "--overflow-out")
    names = [a for a in args if a != "--overwrite"]
    entries, terms_ = index(), glossary()
    if over:
        overflow(ROOT / over, [r for b in names for r in read_out(b)] if names else
                 [(i, e.get("en", "")) for i, e in entries.items()], entries)
    if cmd == "lint" or cmd == "check" and not names:
        return check_all(entries, terms_, cmd == "check")
    if cmd not in ("check", "merge") or not names:
        sys.exit(__doc__)
    failed = 0
    for batch in names:
        bad, rows = check_batch(batch, entries, terms_)
        failed += bool(bad)
        print(f"{batch}: " + ("OK" if not bad else f"{len(bad)} problems"))
        for line in bad:
            print("  " + line)
        if cmd == "merge" and not bad:
            merge(rows, overwrite)
    return 1 if failed else 0


def _selftest():
    import tempfile
    global ROOT, TL, SCRIPT, GLOSSARY
    with tempfile.TemporaryDirectory() as d:
        ROOT = Path(d)
        TL, SCRIPT, GLOSSARY = ROOT / "work/tl", ROOT / "script", ROOT / "glossary.md"
        SCRIPT.mkdir()
        GLOSSARY.write_text("| JP | EN | max | notes | Avoid |\n|---|---|---|---|---|\n| ミン | Min | | | Mynn, Minn |\n", encoding="utf-8")
        script = [{"id": "a", "jp": "ミンが来た[n]", "en": "", "max": 20}, {"id": "b", "jp": "タイミング", "en": ""},
                  {"id": "c", "jp": "", "en": ""}, {"id": "d", "jp": "[var]番", "en": "", "max": 8}]
        (SCRIPT / "s.json").write_text(json.dumps(script), encoding="utf-8")
        assert main(["split"]) is None
        assert [r[0] for r in read_tsv(TL / "b001.tsv")] == ["a", "b", "d"]  # c has no JP
        assert "ミン\tMin" in (ROOT / "build/terms_b001.txt").read_text(encoding="utf-8")
        split(3500)
        assert len(existing()) == 1  # a repeat run makes no duplicate batch
        out = TL / "b001.out.tsv"
        out.write_text("a\tHe came\nb\tTiming\n", encoding="utf-8")
        assert main(["check", "b001"]) == 1  # d missing, a lacks the glossary term
        out.write_text("a\tMin came\nb\tTiming\nd\t[var]th\n", encoding="utf-8")
        assert main(["merge", "b001"]) == 1  # ordinal after a variable: nothing written
        assert index()["a"]["en"] == ""
        out.write_text("a\tMinn and Min came\nb\tTiming\nd\tNo. [var]\n", encoding="utf-8")
        assert main(["check", "b001"]) == 1  # the Avoid spelling
        out.write_text("a\tMin came\nb\tThe timing\nd\tNo. [var]\n", encoding="utf-8")
        assert main(["merge", "b001"]) == 0 and index()["b"]["en"] == "The timing" and "status" not in index()["b"]
        assert main(["check"]) == 0
        assert main(["check", "--overflow-out", "work/over.tsv"]) == 0 and not (ROOT / "work/over.tsv").read_text()
        out.write_text("a\tMin came\nb\tThe timing\nd\tNumber [var] of many\n", encoding="utf-8")
        assert main(["check", "b001", "--overflow-out", "work/over.tsv"]) == 1
        assert (ROOT / "work/over.tsv").read_text(encoding="utf-8").startswith("d\t8\tover the 8 limit\t")
        out.write_text("a\tMin came\nb\tThe timing\nd\tNo. [var]\n", encoding="utf-8")
        out.write_text("a\tMin arrived\nb\tThe timing\nd\tNo. [var]\n", encoding="utf-8")
        try:
            main(["merge", "b001"])
            raise AssertionError("merge replaced English")
        except SystemExit:
            pass
        assert main(["merge", "b001", "--overwrite"]) == 0 and index()["a"]["en"] == "Min arrived"
        assert main(["pairs", "b001", "--out", "work/review/b001.txt"]) == 0
        menu = [{"id": i, "jp": j, "en": e} for i, j, e in (("m1", "もどる", "Back"), ("m2", "もどる", "Back"), ("m3", "タイミング", "The timing"))]
        (SCRIPT / "menu.json").write_text(json.dumps(menu), encoding="utf-8")  # written by hand, in no batch
        for _ in range(2):  # a repeat run gives the same file
            assert main(["pairs", "--rest", "--out", "work/review/rest.txt"]) == 0
            assert re.findall(r">> (\w+)", (ROOT / "work/review/rest.txt").read_text(encoding="utf-8")) == ["m2"]
        (SCRIPT / "menu.json").unlink()
        (ROOT / "edit.tsv").write_text("b\tThe right timing\n", encoding="utf-8")
        assert main(["fix", "edit.tsv"]) == 0  # someone edits b after the review
        (ROOT / "review.tsv").write_text("a\tMin came back\nb\tTiming!\n", encoding="utf-8")
        assert main(["fix", "review.tsv", "--since", "work/review/b001.txt"]) == 0
        assert index()["a"]["en"] == "Min came back" and index()["b"]["en"] == "The right timing"  # b skipped
        assert reviewed("work/tl/fix_b001.tsv") == "work/review/b001.txt"
        assert not any(map(reviewed, ("story/ch1.fix.tsv", "fix_b0012.tsv", "fix_b001-004.tsv")))
        (ROOT / "fix_b001.tsv").write_text("a\tMin came back\nb\tTiming!\n", encoding="utf-8")
        assert not stale([("a", "Min came back")], "work/review/b001.txt")[0]  # already applied: nothing to review
        assert main(["fix", "fix_b001.tsv"]) == 0 and index()["b"]["en"] == "The right timing"  # by name, no --since
        assert main(["fix", "fix_b001.tsv", "--since", "none"]) == 0 and index()["b"]["en"] == "Timing!"
        # a phrasing ruling from play (humanqa.py rule): any line, any case, never read as a name row
        GLOSSARY.write_text(GLOSSARY.read_text(encoding="utf-8") + "\n## Phrasing (from play)\n\n"
                            "| Avoid | Prefer | why | from |\n|---|---|---|---|\n"
                            "| thou art / ye | you are | plain modern speech | human QA 003 |\n", encoding="utf-8")
        t = glossary()
        assert ([], ["you are"], ["thou art", "ye"]) in t and not any("Avoid" in j for j, _, _ in t)
        assert problems({"jp": "タイミング"}, "Thou art late", t) == ["phrasing Avoid: thou art (prefer you are)"]
        assert problems({"jp": "タイミング"}, "Yes, you are late", t) == []  # 'ye' only as a word
    print("selftest ok")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if sys.argv[1:] == ["--selftest"]:
        _selftest()
    else:
        sys.exit(main(sys.argv[1:]))

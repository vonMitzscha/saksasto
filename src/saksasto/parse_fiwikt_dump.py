"""Own parser for the official fi.wiktionary dump (cross-check and fallback for DBnary).

Extracts from the ==Suomi== section of each page:
- part of speech, head template ({{fi-subs|9|B}} -> Kotus type 9, gradation B),
  inflection template name ({{fi-subs-kala|...}}) as cross-check for Kotus;
- definitions with register labels ({{yhteys|...}} parameters and leading (''...''));
- German translations in ====Käännökset==== ({{kohta|N|gloss| ... |loppu}} boxes),
  recognising both '*saksa: ...' and '*{{de}}: ...' lines, {{käännös|de|...}} templates
  and plain [[links]] with gender templates.
"""

from __future__ import annotations

import bz2
import json
import re
import sqlite3
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterator

import mwparserfromhell as mw
from lxml import etree

from .db import clear_path
from .fi_register import GENDER_TEMPLATES, map_labels, split_labels

WIKT_URL = "https://fi.wiktionary.org/wiki/"

POS_HEADINGS = {
    "substantiivi": "noun", "erisnimi": "name", "verbi": "verb", "adjektiivi": "adj",
    "adverbi": "adv", "pronomini": "pron", "numeraali": "num", "konjunktio": "conj",
    "interjektio": "intj", "prepositio": "prep", "postpositio": "postp",
    "partikkeli": "particle", "lyhenne": "abbrev", "suffiksi": "suffix",
    "prefiksi": "prefix", "fraasi": "phrase", "idiomi": "phrase", "lyhennesana": "abbrev",
}
HEAD_TEMPLATE = re.compile(r"^fi-(subs|verbi|adj|pron|num|adv|erisnimi)$")
GERMAN_NAMES = {"saksa"}
HEADING = re.compile(r"^(=+)\s*(.*?)\s*\1\s*$")
KOHTA_START = re.compile(r"^\{\{\s*kohta\s*\|([^|]*)\|([^|]*)\|?\s*$")
KOHTA_END = re.compile(r"^\|\s*loppu\s*\}\}\s*$")
LANG_LINE = re.compile(r"^\*+\s*(?:\{\{\s*([a-z-]+)\s*\}\}|([^:{}\[\]]+?))\s*:\s*(.*)$")
LEADING_ITALIC_PAREN = re.compile(r"^\s*\(\s*''([^']{1,80})''\s*\)\s*")


@dataclass
class DumpSense:
    no: int
    definition: str
    labels: list[str]
    examples: list[str] = field(default_factory=list)


@dataclass
class DumpEntry:
    title: str
    pos: str
    pos_fi: str
    n: int
    kotus_type: int | None = None
    gradation: str | None = None
    infl_template: str | None = None
    senses: list[DumpSense] = field(default_factory=list)
    translations: list[dict] = field(default_factory=list)


def _plain(wikicode: str) -> str:
    return re.sub(r"\s+", " ", mw.parse(wikicode).strip_code(normalize=True, collapse=True)).strip()


def parse_definition(line: str) -> tuple[list[str], str]:
    """'# {{yhteys|k=fi|slangia}} [[äiti]]' -> (['slangia'], 'äiti')."""
    body = line.lstrip("#").strip()
    labels: list[str] = []
    code = mw.parse(body)
    for t in code.filter_templates(recursive=False):
        name = str(t.name).strip().lower()
        if name in ("yhteys", "context", "konteksti"):
            for p in t.params:
                if not p.showkey:
                    labels.extend(split_labels(_plain(str(p.value))))
            code.remove(t)
    text = str(code).strip()
    m = LEADING_ITALIC_PAREN.match(text)
    if m:
        labels.extend(split_labels(m.group(1)))
        text = text[m.end():]
    return labels, _plain(text)


PAREN = re.compile(r"\([^()]*\)")


def parse_translation_line(rest: str) -> list[tuple[str, str | None]]:
    """Terms + genders from the part after 'saksa:'. Terms are separated by ',' or ';' only, so
    '[[Reklame]] [[machen]]' is ONE expression. Parenthesised qualifiers such as
    (''[[ajoneuvo]]lla'') are Finnish usage notes and are removed first."""
    prev = None
    while prev != rest:
        prev, rest = rest, PAREN.sub(" ", rest)
    code = mw.parse(rest)
    buf: list[str] = []
    for node in code.nodes:
        if isinstance(node, mw.nodes.Template):
            name = str(node.name).strip().lower()
            if name in ("käännös", "t", "t+", "kään"):
                if node.has(1) and str(node.get(1).value).strip() == "de" and node.has(2):
                    g = str(node.get("suku").value).strip() if node.has("suku") else None
                    buf.append(_plain(str(node.get(2).value)) + (f"\x00{g}\x00" if g else ""))
            elif name in GENDER_TEMPLATES:
                buf.append(f"\x00{name}\x00")
        elif isinstance(node, mw.nodes.Wikilink):
            if ":" not in str(node.title):
                buf.append(str(node.text if node.text else node.title).strip())
        elif isinstance(node, mw.nodes.Text):
            buf.append(str(node))
        # other nodes (tags, comments, formatting) are dropped
    text = "".join(buf).replace("\n", " ")
    # italic / bold qualifiers such as ''ark.'' are Finnish usage notes, not part of the term
    text = re.sub(r"'{2,3}[^']*?'{2,3}", " ", text)
    out: list[tuple[str, str | None]] = []
    for seg in re.split(r"[,;]", text):
        genders = re.findall(r"\x00([a-z]+)\x00", seg)
        term = re.sub(r"\x00[a-z]+\x00", " ", seg)
        term = re.sub(r"''+", "", term)
        term = re.sub(r"\s+", " ", term).strip(" .:–-")
        if not term or not re.search(r"[A-Za-zÄÖÜäöüß]", term):
            continue
        m = re.match(r"^(.*\S)\s+(m|f|n|mf|pl)$", term)   # bare gender letter: "Einöde f"
        if m and not genders:
            term, genders = m.group(1), [m.group(2)]
        g = genders[0] if genders else None
        out.append((term, GENDER_TEMPLATES.get(g, g) if g else None))
    return out


def _is_german(code: str | None, name: str | None) -> bool:
    return (code or "").strip() == "de" or (name or "").strip().lower() in GERMAN_NAMES


def parse_page(title: str, text: str) -> list[DumpEntry]:
    """Parse the ==Suomi== section of one page."""
    entries: list[DumpEntry] = []
    in_fi = False
    cur: DumpEntry | None = None
    section = ""
    kohta: tuple[str, str] | None = None
    pos_count: Counter = Counter()
    for raw in text.splitlines():
        line = raw.rstrip()
        h = HEADING.match(line)
        if h:
            level, name = len(h.group(1)), h.group(2).strip()
            if level == 2:
                in_fi = name.lower() == "suomi"
                cur, section, kohta = None, "", None
                continue
            if not in_fi:
                continue
            key = name.lower()
            if key in POS_HEADINGS:
                pos_count[key] += 1
                cur = DumpEntry(title, POS_HEADINGS[key], name, pos_count[key])
                entries.append(cur)
                section = "pos"
            else:
                section = key
            kohta = None
            continue
        if not in_fi or cur is None:
            continue
        if section == "pos":
            if line.startswith("{{fi-") and cur.kotus_type is None:
                t = mw.parse(line).filter_templates()
                if t and HEAD_TEMPLATE.match(str(t[0].name).strip()):
                    if t[0].has(1):
                        v = str(t[0].get(1).value).strip()
                        cur.kotus_type = int(v) if v.isdigit() else None
                    if t[0].has(2):
                        g = str(t[0].get(2).value).strip()
                        cur.gradation = g if re.fullmatch(r"[A-M]", g) else None
            elif line.startswith("#:") and cur.senses:
                ex = _plain(line[2:])
                if ex:
                    cur.senses[-1].examples.append(ex)
            elif line.startswith("#") and not line.startswith(("#:", "#*")):
                labels, definition = parse_definition(line)
                cur.senses.append(DumpSense(len(cur.senses) + 1, definition, labels))
        elif section == "taivutus" and line.startswith("{{fi-") and cur.infl_template is None:
            t = mw.parse(line).filter_templates()
            if t:
                cur.infl_template = str(t[0].name).strip()
        elif section == "käännökset":
            m = KOHTA_START.match(line)
            if m:
                kohta = (m.group(1).strip(), _plain(m.group(2)))
                continue
            if KOHTA_END.match(line):
                kohta = None
                continue
            m = LANG_LINE.match(line)
            if m and _is_german(m.group(1), m.group(2)):
                for term, gender in parse_translation_line(m.group(3)):
                    cur.translations.append(
                        {"sense_no": kohta[0] if kohta else None,
                         "gloss": kohta[1] if kohta else None,
                         "term": term, "gender": gender}
                    )
    return entries


def iter_pages(dump: Path) -> Iterator[tuple[str, str]]:
    """Stream (title, wikitext) of main-namespace pages from a .xml.bz2 dump."""
    with bz2.open(dump, "rb") as fh:
        ns_uri = None
        for _ev, elem in etree.iterparse(fh, events=("end",), tag="{*}page"):
            if ns_uri is None:
                ns_uri = elem.tag[: elem.tag.index("}") + 1]
            if elem.findtext(f"{ns_uri}ns") == "0":
                text = elem.findtext(f"{ns_uri}revision/{ns_uri}text") or ""
                if "==Suomi==" in text or "== Suomi ==" in text:
                    yield elem.findtext(f"{ns_uri}title"), text
            elem.clear()
            while elem.getprevious() is not None:
                del elem.getparent()[0]


def write_entries(
    con: sqlite3.Connection, entries: list[DumpEntry], source_version: str,
    source_id: str = "fiwikt_dump", unmapped: Counter | None = None,
) -> Counter:
    stats: Counter = Counter()
    for e in entries:
        key = f"dump:{e.title}#{e.pos}#{e.n}"
        ref = WIKT_URL + e.title.replace(" ", "_")
        con.execute(
            "INSERT OR REPLACE INTO fiwikt_entry(entry_key, path, word, pos, pos_fi, page_title,"
            " kotus_type, gradation, infl_template, source_id, source_version, source_ref)"
            " VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
            (key, "dump", e.title, e.pos, e.pos_fi, e.title, e.kotus_type, e.gradation,
             e.infl_template, source_id, source_version, ref),
        )
        stats["entries"] += 1
        for s in e.senses:
            tags, unk = map_labels(s.labels)
            if unmapped is not None:
                unmapped.update(unk)
            con.execute(
                "INSERT OR REPLACE INTO fiwikt_sense(sense_key, entry_key, path, sense_no,"
                " definition_fi, labels_json, tags_json, examples_json, source_id,"
                " source_version, source_ref) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                (f"{key}#s{s.no}", key, "dump", str(s.no), s.definition,
                 json.dumps(s.labels, ensure_ascii=False), json.dumps(tags),
                 json.dumps(s.examples, ensure_ascii=False), source_id, source_version, ref),
            )
            stats["senses"] += 1
            stats["senses_with_tags"] += bool(tags)
        for t in e.translations:
            con.execute(
                "INSERT INTO fiwikt_translation(entry_key, path, word, pos, sense_key, sense_no,"
                " gloss_fi, de_term, de_gender, source_id, source_version, source_ref)"
                " VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                (key, "dump", e.title, e.pos, None, t["sense_no"], t["gloss"], t["term"],
                 t["gender"], source_id, source_version, ref + "#Käännökset"),
            )
            stats["translations_de"] += 1
        stats["with_kotus_type"] += e.kotus_type is not None
    return stats


def parse_dump(con: sqlite3.Connection, dump: Path, source_version: str,
               limit: int | None = None) -> tuple[dict, Counter]:
    clear_path(con, ["fiwikt_translation", "fiwikt_sense", "fiwikt_entry"], "dump")
    stats: Counter = Counter()
    unmapped: Counter = Counter()
    for i, (title, text) in enumerate(iter_pages(dump)):
        if limit is not None and i >= limit:
            break
        stats["pages"] += 1
        try:
            entries = parse_page(title, text)
        except Exception:  # noqa: BLE001 – count, never lose silently
            stats["pages_failed"] += 1
            continue
        stats.update(write_entries(con, entries, source_version, unmapped=unmapped))
        if stats["pages"] % 5000 == 0:
            con.commit()
    con.commit()
    return dict(stats), unmapped

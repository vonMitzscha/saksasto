"""fi.wiktionary via DBnary: load Turtle into a local Oxigraph store, query with SPARQL
(queries/*.rq) and write staging rows with provenance."""

from __future__ import annotations

import bz2
import json
import shutil
import sqlite3
from collections import Counter, defaultdict
from pathlib import Path
from typing import Iterable

import pyoxigraph as ox

from .db import clear_path
from .fi_register import (
    clean_dbnary_text,
    extract_leading_labels,
    gender_from_usage,
    map_labels,
)
from .paths import PROJECT_ROOT, WORK_DIR

QUERY_DIR = PROJECT_ROOT / "queries"
STORE_DIR = WORK_DIR / "fiwikt_oxigraph"
LEXINFO = "http://www.lexinfo.net/ontology/2.0/lexinfo#"
PAGE_BASE = "http://kaiko.getalp.org/dbnary/fin/"
WIKT_URL = "https://fi.wiktionary.org/wiki/"

# lexinfo POS -> Wiktextract POS names
POS_MAP = {
    "noun": "noun", "properNoun": "name", "verb": "verb", "adjective": "adj",
    "adverb": "adv", "pronoun": "pron", "numeral": "num", "cardinalNumeral": "num",
    "conjunction": "conj", "interjection": "intj", "preposition": "prep",
    "postposition": "postp", "particle": "particle", "abbreviation": "abbrev",
    "suffix": "suffix", "prefix": "prefix", "phraseologicalUnit": "phrase",
}


def load_query(name: str) -> str:
    return (QUERY_DIR / f"{name}.rq").read_text(encoding="utf-8")


def _open(path: Path):
    return bz2.open(path, "rb") if path.suffix == ".bz2" else path.open("rb")


def build_store(ttl_files: Iterable[Path], store_dir: Path | None = STORE_DIR) -> ox.Store:
    """(Re)build the Oxigraph store from Turtle files. store_dir=None -> in-memory."""
    if store_dir is None:
        store = ox.Store()
    else:
        if store_dir.exists():
            shutil.rmtree(store_dir)
        store_dir.mkdir(parents=True)
        store = ox.Store(str(store_dir))
    for f in ttl_files:
        with _open(f) as fh:
            store.bulk_load(input=fh, format=ox.RdfFormat.TURTLE)
    store.optimize() if store_dir is not None else None
    return store


def _v(term) -> str | None:
    return None if term is None else term.value


def _select(store: ox.Store, name: str):
    return store.query(load_query(name))


def _pos(uri: str | None) -> str | None:
    if not uri:
        return None
    local = uri.removeprefix(LEXINFO)
    return POS_MAP.get(local, local)


def _page_title(page_uri: str | None, word: str) -> str:
    if page_uri and page_uri.startswith(PAGE_BASE):
        return page_uri[len(PAGE_BASE):].replace("_", " ")
    return word


def extract(store: ox.Store, con: sqlite3.Connection, source_version: str) -> dict[str, int]:
    """Run the SPARQL queries and write fiwikt_* rows (path='dbnary')."""
    clear_path(con, ["fiwikt_translation", "fiwikt_sense", "fiwikt_entry"], "dbnary")
    stats: Counter = Counter()
    unmapped: Counter = Counter()
    entries: dict[str, tuple[str, str | None, str]] = {}

    for row in _select(store, "fiwikt_entries"):
        uri = _v(row["entry"])
        word = _v(row["word"])
        if uri in entries:
            continue
        title = _page_title(_v(row["page"]), word)
        pos = _pos(_v(row["pos"]))
        entries[uri] = (word, pos, title)
        con.execute(
            "INSERT INTO fiwikt_entry(entry_key, path, word, pos, pos_fi, page_title,"
            " source_id, source_version, source_ref) VALUES (?,?,?,?,?,?,?,?,?)",
            (uri, "dbnary", word, pos, _v(row["dbnaryPos"]), title,
             "fiwikt", source_version, WIKT_URL + title.replace(" ", "_")),
        )
        stats["entries"] += 1

    examples: dict[str, list[str]] = defaultdict(list)
    for row in _select(store, "fiwikt_examples"):
        examples[_v(row["sense"])].append(clean_dbnary_text(_v(row["example"])))

    seen_senses: set[str] = set()
    for row in _select(store, "fiwikt_senses"):
        sense = _v(row["sense"])
        entry = _v(row["entry"])
        if sense in seen_senses or entry not in entries:
            continue
        seen_senses.add(sense)
        definition = clean_dbnary_text(_v(row["definition"]) or "")
        labels, rest = extract_leading_labels(definition)
        tags, unk = map_labels(labels)
        unmapped.update(unk)
        con.execute(
            "INSERT INTO fiwikt_sense(sense_key, entry_key, path, sense_no, definition_fi,"
            " labels_json, tags_json, examples_json, source_id, source_version, source_ref)"
            " VALUES (?,?,?,?,?,?,?,?,?,?,?)",
            (sense, entry, "dbnary", _v(row["senseNumber"]), rest if tags else definition,
             json.dumps(labels, ensure_ascii=False), json.dumps(tags),
             json.dumps(examples.get(sense, []), ensure_ascii=False),
             "fiwikt", source_version, sense),
        )
        stats["senses"] += 1
        stats["senses_with_tags"] += bool(tags)

    # One translation may come with several sense links; keep the first sense per tr URI,
    # but keep distinct (tr, sense) rows if DBnary linked it to several senses.
    seen_tr: set[tuple[str, str | None]] = set()
    for row in _select(store, "fiwikt_translations_de"):
        tr, entry, sense = _v(row["tr"]), _v(row["entry"]), _v(row["sense"])
        if (tr, sense) in seen_tr or entry not in entries:
            continue
        seen_tr.add((tr, sense))
        word, pos, _title = entries[entry]
        sense_no = None
        if sense:
            sense_no = sense.split("__ws_", 1)[-1].split("_", 1)[0] if "__ws_" in sense else None
        con.execute(
            "INSERT INTO fiwikt_translation(entry_key, path, word, pos, sense_key, sense_no,"
            " gloss_fi, de_term, de_gender, source_id, source_version, source_ref)"
            " VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
            (entry, "dbnary", word, pos, sense, sense_no or _v(row["glossSenseNumber"]),
             _v(row["gloss"]), _v(row["term"]).strip(), gender_from_usage(_v(row["usage"])),
             "fiwikt", source_version, tr),
        )
        stats["translations_de"] += 1
        stats["translations_de_sense_linked"] += bool(sense)
    con.commit()
    stats["unmapped_labels"] = sum(unmapped.values())
    extract.last_unmapped = unmapped  # type: ignore[attr-defined]
    return dict(stats)

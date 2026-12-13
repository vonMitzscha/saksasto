"""Wikidata lexemes (JSON dump, CC0): Finnish lexemes with forms, senses and sense-level
translations (P5972) to German lexemes, in both directions."""

from __future__ import annotations

import bz2
import gzip
import json
import sqlite3
from collections import Counter
from pathlib import Path
from typing import Iterator

import orjson

from .db import connect  # noqa: F401  (re-exported for callers)

FINNISH = "Q1412"
GERMAN = "Q188"
P_TRANSLATION = "P5972"
P_GENDER = "P5185"
WD_URL = "https://www.wikidata.org/wiki/Lexeme:"

POS = {
    "Q1084": "noun", "Q147276": "name", "Q24905": "verb", "Q34698": "adj",
    "Q380057": "adv", "Q36224": "pron", "Q63116": "num", "Q36484": "conj",
    "Q83034": "intj", "Q4833830": "prep", "Q161873": "postp", "Q184943": "particle",
}
GENDER = {"Q499327": "m", "Q1775415": "f", "Q1775461": "n"}
# Grammatical features -> Wiktextract-style tags. Every QID here was verified against
# Wikidata labels (wbgetentities/wbsearchentities, 2026-12-13). Unknown QIDs are kept raw
# in features_json["qids"] and counted, never guessed.
FEATURES = {
    "Q110786": "singular", "Q146786": "plural",
    "Q131105": "nominative", "Q146233": "genitive", "Q146078": "accusative",
    "Q857325": "partitive", "Q282031": "inessive", "Q394253": "elative",
    "Q474668": "illative", "Q281954": "adessive", "Q156986": "ablative",
    "Q655020": "allative", "Q148465": "essive", "Q950170": "translative",
    "Q1665275": "instructive", "Q319822": "abessive", "Q838581": "comitative",
    "Q21714344": "first-person", "Q51929049": "second-person", "Q51929074": "third-person",
    "Q192613": "present", "Q442485": "past", "Q682111": "indicative",
    "Q625581": "conditional", "Q22716": "imperative", "Q2296856": "potential",
    "Q1317831": "active", "Q1194697": "passive", "Q179230": "infinitive",
    "Q814722": "participle", "Q1478451": "negative",
}


def _claims_ids(claims: dict, prop: str) -> list[str]:
    out = []
    for c in claims.get(prop, []):
        dv = c.get("mainsnak", {}).get("datavalue", {}).get("value")
        if isinstance(dv, dict) and "id" in dv:
            out.append(dv["id"])
    return out


def iter_lexemes(path: Path) -> Iterator[dict]:
    """Stream lexeme objects from the JSON array dump (one entity per line)."""
    opener = bz2.open if path.suffix == ".bz2" else gzip.open if path.suffix == ".gz" else open
    with opener(path, "rb") as fh:
        for line in fh:
            line = line.strip().rstrip(b",")
            if len(line) < 3 or line in (b"[", b"]"):
                continue
            # cheap prefilter: only Finnish or German lexemes are needed
            if FINNISH.encode() not in line and GERMAN.encode() not in line:
                continue
            obj = orjson.loads(line)
            if obj.get("language") in (FINNISH, GERMAN):
                yield obj


def _lemma(obj: dict, lang: str) -> str | None:
    lemmas = obj.get("lemmas", {})
    v = lemmas.get(lang) or next(iter(lemmas.values()), None)
    return v["value"] if v else None


def parse_lexemes(con: sqlite3.Connection, lexemes: Iterator[dict], source_version: str) -> dict:
    for t in ("wikidata_translation", "wikidata_sense", "wikidata_form", "wikidata_lexeme"):
        con.execute(f"DELETE FROM {t}")
    stats: Counter = Counter()
    de_senses: dict[str, tuple[str, str, str | None]] = {}  # sense -> (lexeme, lemma, gender)
    fi_senses: dict[str, tuple[str, str, str | None]] = {}  # sense -> (lexeme, lemma, pos)
    links: set[tuple[str, str]] = set()  # (fi_sense, de_sense)
    pending: list[tuple[str, str]] = []  # (src_sense, target_sense) before language is known
    sid, sv = "wikidata", source_version

    for obj in lexemes:
        lid = obj["id"]
        if obj["language"] == GERMAN:
            lemma = _lemma(obj, "de")
            gender = next((GENDER[g] for g in _claims_ids(obj.get("claims", {}), P_GENDER) if g in GENDER), None)
            for s in obj.get("senses", []):
                de_senses[s["id"]] = (lid, lemma, gender)
                for target in _claims_ids(s.get("claims", {}), P_TRANSLATION):
                    pending.append((s["id"], target))
            continue
        lemma = _lemma(obj, "fi")
        if not lemma:
            stats["fi_without_lemma"] += 1
            continue
        pos = POS.get(obj.get("lexicalCategory"))
        con.execute(
            "INSERT INTO wikidata_lexeme VALUES (?,?,?,?,?,?,?)",
            (lid, lemma, obj.get("lexicalCategory"), pos, sid, sv, WD_URL + lid),
        )
        stats["fi_lexemes"] += 1
        for f in obj.get("forms", []):
            rep = f.get("representations", {}).get("fi", {}).get("value")
            if not rep:
                continue
            feats = f.get("grammaticalFeatures", [])
            con.execute(
                "INSERT INTO wikidata_form VALUES (?,?,?,?,?,?,?)",
                (f["id"], lid, rep,
                 json.dumps({"qids": feats, "tags": [FEATURES[q] for q in feats if q in FEATURES]}),
                 sid, sv, WD_URL + f["id"].replace("-", "#")),
            )
            stats["fi_forms"] += 1
            stats["fi_form_features_unmapped"] += sum(q not in FEATURES for q in feats)
        for s in obj.get("senses", []):
            g = s.get("glosses", {})
            con.execute(
                "INSERT INTO wikidata_sense VALUES (?,?,?,?,?,?,?,?)",
                (s["id"], lid, g.get("fi", {}).get("value"), g.get("en", {}).get("value"),
                 g.get("de", {}).get("value"), sid, sv, WD_URL + s["id"].replace("-", "#")),
            )
            fi_senses[s["id"]] = (lid, lemma, pos)
            stats["fi_senses"] += 1
            for target in _claims_ids(s.get("claims", {}), P_TRANSLATION):
                pending.append((s["id"], target))

    for src, tgt in pending:
        if src in fi_senses and tgt in de_senses:
            links.add((src, tgt))
        elif src in de_senses and tgt in fi_senses:
            links.add((tgt, src))
    for fi_s, de_s in sorted(links):
        lid, lemma, pos = fi_senses[fi_s]
        de_lid, de_lemma, gender = de_senses[de_s]
        con.execute(
            "INSERT INTO wikidata_translation(lexeme_id, sense_id, lemma, pos, de_sense_id,"
            " de_lexeme_id, de_term, de_gender, source_id, source_version, source_ref)"
            " VALUES (?,?,?,?,?,?,?,?,?,?,?)",
            (lid, fi_s, lemma, pos, de_s, de_lid, de_lemma, gender, sid, sv,
             f"{WD_URL}{fi_s.replace('-', '#')} -> {WD_URL}{de_s.replace('-', '#')}"),
        )
        stats["translations_de"] += 1
    con.commit()
    return dict(stats)

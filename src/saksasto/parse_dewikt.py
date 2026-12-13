"""de.wiktionary via kaikki.org (Wiktextract, German edition): Finnish<->German pairs.

Two directions: German entries whose translation table lists Finnish words, and Finnish
entries whose 'translations' list German equivalents.
"""

from __future__ import annotations

import sqlite3
from collections import Counter
from typing import Iterator

WIKT_URL = "https://de.wiktionary.org/wiki/"
GENDER = {"masculine": "m", "feminine": "f", "neuter": "n"}


def _gender(tags: list[str] | None) -> str | None:
    gs = [GENDER[t] for t in (tags or []) if t in GENDER]
    return "/".join(dict.fromkeys(gs)) or None


def parse_entries(con: sqlite3.Connection, entries: Iterator[dict], source_version: str) -> dict:
    con.execute("DELETE FROM dewikt_pair")
    stats: Counter = Counter()
    seen: set[tuple] = set()
    for e in entries:
        lc, word, pos = e.get("lang_code"), e.get("word"), e.get("pos")
        if not word:
            continue
        ref = WIKT_URL + word.replace(" ", "_")
        if lc == "de":
            gender = _gender(next((s.get("tags") for s in e.get("senses", []) if s.get("tags")), None))
            for t in e.get("translations") or []:
                if t.get("lang_code") != "fi" or not t.get("word"):
                    continue
                key = (t["word"], word, pos, "de_entry", t.get("sense_index"))
                if key in seen:
                    stats["duplicates"] += 1
                    continue
                seen.add(key)
                con.execute(
                    "INSERT INTO dewikt_pair(fi, de, de_gender, pos, direction, sense_index, sense_de,"
                    " source_id, source_version, source_ref) VALUES (?,?,?,?,?,?,?,?,?,?)",
                    (t["word"].strip(), word, gender, pos, "de_entry", t.get("sense_index"),
                     t.get("sense"), "dewikt", source_version, ref))
                stats["pairs_from_de_entries"] += 1
        elif lc == "fi":
            stats["fi_entries"] += 1
            for t in e.get("translations") or []:
                if t.get("lang_code") != "de" or not t.get("word"):
                    continue
                key = (word, t["word"], pos, "fi_entry", t.get("sense_index"))
                if key in seen:
                    stats["duplicates"] += 1
                    continue
                seen.add(key)
                con.execute(
                    "INSERT INTO dewikt_pair(fi, de, de_gender, pos, direction, sense_index, sense_de,"
                    " source_id, source_version, source_ref) VALUES (?,?,?,?,?,?,?,?,?,?)",
                    (word, t["word"].strip(), _gender(t.get("tags")), pos, "fi_entry",
                     t.get("sense_index"), t.get("sense"), "dewikt", source_version, ref))
                stats["pairs_from_fi_entries"] += 1
    con.commit()
    return dict(stats)

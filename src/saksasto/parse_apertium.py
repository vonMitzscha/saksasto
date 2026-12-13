"""Apertium bilingual dictionary apertium-fin-deu.fin-deu.dix: <l> = Finnish, <r> = German."""

from __future__ import annotations

import sqlite3
from collections import Counter
from pathlib import Path

from lxml import etree

POS = {
    "n": "noun", "np": "name", "vblex": "verb", "vbser": "verb", "vbhaver": "verb",
    "vbmod": "verb", "vaux": "verb", "adj": "adj", "adv": "adv", "preadv": "adv",
    "prn": "pron", "num": "num", "cnjcoo": "conj", "cnjsub": "conj", "cnjadv": "conj",
    "ij": "intj", "pr": "prep", "post": "postp", "abbr": "abbrev",
}
GENDER = {"m": "m", "f": "f", "nt": "n", "mf": "m/f", "ut": "m/f"}


def _side(el) -> tuple[str, list[str]]:
    """Text of <l>/<r> with <b/> as space, plus its symbol tags."""
    parts = [el.text or ""]
    tags = []
    for child in el:
        if child.tag == "b":
            parts.append(" ")
        elif child.tag == "s":
            tags.append(child.get("n"))
        elif child.tag == "g":
            parts.append("".join(child.itertext()))
        parts.append(child.tail or "")
    return "".join(parts).strip(), tags


def parse_dix(con: sqlite3.Connection, path: Path, source_version: str) -> dict:
    con.execute("DELETE FROM apertium_pair")
    stats: Counter = Counter()
    tree = etree.parse(str(path))
    for e in tree.iter("e"):
        p = e.find("p")
        i = e.find("i")
        if p is not None:
            l, r = p.find("l"), p.find("r")
            if l is None or r is None:
                stats["skipped_malformed"] += 1
                continue
            fi, fi_tags = _side(l)
            de, de_tags = _side(r)
        elif i is not None:
            fi, fi_tags = _side(i)
            de, de_tags = fi, fi_tags
        else:
            stats["skipped_paradigm_ref"] += 1
            continue
        if not fi or not de:
            stats["skipped_empty"] += 1
            continue
        restriction = e.get("r")
        direction = {"LR": "LR", "RL": "RL"}.get(restriction, "both")
        pos = next((POS[t] for t in fi_tags if t in POS), None) or next(
            (POS[t] for t in de_tags if t in POS), None)
        gender = next((GENDER[t] for t in de_tags if t in GENDER), None)
        con.execute(
            "INSERT INTO apertium_pair(fi, de, pos, de_gender, direction, fi_tags, de_tags,"
            " source_id, source_version, source_ref) VALUES (?,?,?,?,?,?,?,?,?,?)",
            (fi, de, pos, gender, direction, " ".join(fi_tags), " ".join(de_tags),
             "apertium", source_version, f"{path.name}:{e.sourceline}"),
        )
        stats["pairs"] += 1
        stats[f"direction_{direction}"] += 1
        stats["without_pos"] += pos is None
    con.commit()
    return dict(stats)

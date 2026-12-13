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


def _side(el) -> tuple[str, list[str], str]:
    """Text of <l>/<r> with <b/> as space, its symbol tags, and the <g> part (multiword queue,
    e.g. the particle of a German separable verb: brechen<g><b/>an</g>)."""
    parts = [el.text or ""]
    tags: list[str] = []
    queue = ""
    for child in el:
        if child.tag == "b":
            parts.append(" ")
        elif child.tag == "s":
            tags.append(child.get("n"))
        elif child.tag == "g":
            queue = " ".join(" ".join(child.itertext()).split())
        parts.append(child.tail or "")
    return "".join(parts).strip(), tags, queue


VERB_TAGS = {"vblex", "vbser", "vbhaver", "vbmod", "vaux"}
# Entries whose Finnish side carries case / form tags translate an inflected form, e.g.
# mikä<prn><ine> (= missä) -> wo. They are not lemma-level pairs and are skipped.
FORM_TAGS = {"nom", "gen", "par", "ine", "ela", "ill", "ade", "abl", "all", "ess", "tra", "ins",
             "abe", "com", "acc", "sp", "pl", "sg", "px", "pxsg1", "pxsg2", "pxsg3", "pxpl1", "pxpl2", "pxpl3"}


def german_term(base: str, tags: list[str], queue: str) -> str:
    """Normalise a German Apertium lemma for display:
    separable verbs 'brechen' + 'an' -> 'anbrechen'; nouns capitalised ('affäre' -> 'Affäre')."""
    term = base
    if queue:
        if set(tags) & VERB_TAGS and " " not in queue:
            term = queue + base
        else:
            term = f"{base} {queue}"
    if "n" in tags and term[:1].islower():
        term = term[:1].upper() + term[1:]
    return term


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
            fi, fi_tags, fi_q = _side(l)
            if fi_q:
                fi = f"{fi} {fi_q}"
            de, de_tags, de_q = _side(r)
            de = german_term(de, de_tags, de_q)
        elif i is not None:
            fi, fi_tags, _q = _side(i)
            de, de_tags = fi, fi_tags
        else:
            stats["skipped_paradigm_ref"] += 1
            continue
        if not fi or not de:
            stats["skipped_empty"] += 1
            continue
        if set(fi_tags) & FORM_TAGS:
            stats["skipped_inflected_form_entries"] += 1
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

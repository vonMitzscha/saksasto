"""Kotus Nykysuomen sanalista (TXT, tab-separated: Hakusana, Homonymia, Sanaluokka, Taivutustiedot).

Inflection field examples: '9*B' (type 9, gradation B), '99' (uninflected), '' (compound part /
not given), '50, 51' (alternatives), '(1)' / '9*(C)' (optional type / optional gradation).
"""

from __future__ import annotations

import json
import re
import sqlite3
from collections import Counter
from pathlib import Path

ALT = re.compile(r"^(\()?(\d+)(\))?(?:\*(\()?([A-M])(\))?)?$")


def parse_inflection(raw: str) -> list[dict]:
    out = []
    for part in [p.strip() for p in raw.split(",") if p.strip()]:
        m = ALT.match(part)
        if not m:
            out.append({"unparsed": part})
            continue
        out.append({
            "type": int(m.group(2)),
            "type_optional": bool(m.group(1) and m.group(3)),
            "gradation": m.group(5),
            "gradation_optional": bool(m.group(4) and m.group(6)),
        })
    return out


def parse_kotus(con: sqlite3.Connection, path: Path, source_version: str) -> dict:
    con.execute("DELETE FROM kotus_word")
    stats: Counter = Counter()
    with path.open(encoding="utf-8") as fh:
        header = fh.readline().rstrip("\n").split("\t")
        if header[:4] != ["Hakusana", "Homonymia", "Sanaluokka", "Taivutustiedot"]:
            raise ValueError(f"unexpected Kotus header: {header}")
        for lineno, line in enumerate(fh, start=2):
            cols = line.rstrip("\n").split("\t")
            if len(cols) != 4 or not cols[0]:
                stats["skipped_malformed"] += 1
                continue
            word, hom, pos, infl = cols
            alts = parse_inflection(infl)
            first = next((a for a in alts if "type" in a), None)
            stats["unparsed_alternatives"] += sum("unparsed" in a for a in alts)
            con.execute(
                "INSERT INTO kotus_word(word, homonym, pos_fi, kotus_type, gradation, type_optional,"
                " gradation_optional, alternatives_json, raw, source_id, source_version, source_ref)"
                " VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                (word, int(hom) if hom.isdigit() else None, pos or None,
                 first["type"] if first else None, first["gradation"] if first else None,
                 int(first["type_optional"]) if first else None,
                 int(first["gradation_optional"]) if first else None,
                 json.dumps(alts) if len(alts) > 1 else None, infl or None,
                 "kotus", source_version, f"{path.name}:{lineno}"),
            )
            stats["words"] += 1
            stats["with_type"] += first is not None
            stats["uninflected_99"] += bool(first and first["type"] == 99)
    con.commit()
    return dict(stats)

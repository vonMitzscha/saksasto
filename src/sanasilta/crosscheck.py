"""Cross-check DBnary vs. own dump parser for fi.wiktionary German translations."""

from __future__ import annotations

import random
import sqlite3
import unicodedata
from datetime import date, datetime
from pathlib import Path

from .paths import REPORTS_DIR


def norm(term: str) -> str:
    t = unicodedata.normalize("NFC", term).strip()
    for art in ("der ", "die ", "das ", "sich "):
        if t.lower().startswith(art):
            t = t[len(art):]
    return t.strip(" .;,")


def pairs_by_word(con: sqlite3.Connection, path: str) -> dict[str, set[str]]:
    out: dict[str, set[str]] = {}
    for word, term in con.execute(
        "SELECT word, de_term FROM fiwikt_translation WHERE path = ?", (path,)
    ):
        out.setdefault(word, set()).add(norm(term))
    return out


def crosscheck(con: sqlite3.Connection, n: int = 500, seed: int = 20261213,
               dbnary_dump_version: str | None = None, today: date | None = None) -> dict:
    db = pairs_by_word(con, "dbnary")
    dp = pairs_by_word(con, "dump")
    words = sorted(set(db) | set(dp))
    rng = random.Random(seed)
    sample = rng.sample(words, min(n, len(words)))
    agree = only_db = only_dump = 0
    examples_db, examples_dump = [], []
    for w in sample:
        a, b = db.get(w, set()), dp.get(w, set())
        agree += len(a & b)
        only_db += len(a - b)
        only_dump += len(b - a)
        if a - b and len(examples_db) < 15:
            examples_db.append((w, sorted(a - b)))
        if b - a and len(examples_dump) < 15:
            examples_dump.append((w, sorted(b - a)))
    all_db = {(w, t) for w, ts in db.items() for t in ts}
    all_dp = {(w, t) for w, ts in dp.items() for t in ts}
    loss = len(all_dp - all_db) / len(all_dp) if all_dp else 0.0
    age_days = None
    if dbnary_dump_version:
        d = datetime.strptime(dbnary_dump_version, "%Y%m%d").date()
        age_days = ((today or date.today()) - d).days
    main = "dbnary"
    reasons = []
    if loss > 0.10:
        main = "dump"
        reasons.append(f"DBnary verliert {loss:.1%} > 10 % der Dump-Paare")
    if age_days is not None and age_days > 183:
        main = "dump"
        reasons.append(f"DBnary-Grundlage ist {age_days} Tage alt (> 6 Monate)")
    return {
        "sample_size": len(sample), "agree": agree, "only_dbnary": only_db,
        "only_dump": only_dump, "examples_only_dbnary": examples_db,
        "examples_only_dump": examples_dump,
        "total_pairs_dbnary": len(all_db), "total_pairs_dump": len(all_dp),
        "total_words_dbnary": len(db), "total_words_dump": len(dp),
        "pairs_both": len(all_db & all_dp), "loss_dbnary_vs_dump": loss,
        "dbnary_age_days": age_days, "main_path": main,
        "reasons": reasons or ["DBnary findet ≥ 90 % der Dump-Paare und ist aktuell"],
    }


def write_report(res: dict, path: Path | None = None) -> Path:
    path = path or REPORTS_DIR / f"fiwikt_crosscheck_{date.today().isoformat()}.md"
    s = res
    tot = s["agree"] + s["only_dbnary"] + s["only_dump"]
    pct = (lambda x: f"{x / tot:.1%}") if tot else (lambda x: "–")
    lines = [
        f"# Gegenprobe fi.wiktionary: DBnary vs. eigener Dump-Parser ({date.today().isoformat()})",
        "",
        "Erzeugt von `sanasilta crosscheck-fiwikt`. Deutsche Übersetzungen, normalisiert (NFC, Artikel entfernt).",
        "",
        f"## Stichprobe: {s['sample_size']} zufällige Wörter (Seed 20261213)",
        "",
        "| | Paare | Anteil |",
        "|---|---:|---:|",
        f"| in beiden | {s['agree']} | {pct(s['agree'])} |",
        f"| nur DBnary | {s['only_dbnary']} | {pct(s['only_dbnary'])} |",
        f"| nur Dump-Parser | {s['only_dump']} | {pct(s['only_dump'])} |",
        "",
        "## Gesamtdaten",
        "",
        "| | DBnary | Dump-Parser |",
        "|---|---:|---:|",
        f"| Wörter mit dt. Übersetzung | {s['total_words_dbnary']} | {s['total_words_dump']} |",
        f"| Paare (Wort, dt. Term) | {s['total_pairs_dbnary']} | {s['total_pairs_dump']} |",
        f"| davon in beiden | {s['pairs_both']} | {s['pairs_both']} |",
        "",
        f"Verlust DBnary gegenüber Dump: **{s['loss_dbnary_vs_dump']:.1%}** (Schwelle 10 %). "
        f"Alter der DBnary-Grundlage: **{s['dbnary_age_days']} Tage** (Schwelle 183).",
        "",
        f"## Entscheidung: Hauptweg = **{s['main_path']}**",
        "",
        *[f"- {r}" for r in s["reasons"]],
        "",
        "## Beispiele nur DBnary",
        "",
        *[f"- {w}: {', '.join(t)}" for w, t in s["examples_only_dbnary"]],
        "",
        "## Beispiele nur Dump-Parser",
        "",
        *[f"- {w}: {', '.join(t)}" for w, t in s["examples_only_dump"]],
        "",
    ]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines), encoding="utf-8")
    return path

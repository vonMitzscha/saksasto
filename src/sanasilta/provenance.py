"""Provenance report: contribution of each source, and what excluding a source would cost."""

from __future__ import annotations

import json
import sqlite3
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path
from typing import Any

from .config import enabled_sources
from .licensing import resolve_edition
from .paths import REPORTS_DIR
from .translations import confidence

NEW_SOURCES = ("fiwikt", "fiwikt_dump", "wikidata")


def compute(con: sqlite3.Connection, cfg: dict[str, Any]) -> dict:
    thr = cfg["translations"]["display_threshold"]
    sids = enabled_sources(cfg)
    total_lemmas = con.execute("SELECT count(*) FROM lemma").fetchone()[0]
    shown_by_lemma: dict[int, int] = Counter()
    lemma_srcs: dict[int, set[str]] = defaultdict(set)
    pairs_with: Counter = Counter()
    shown_with: Counter = Counter()
    only_from: Counter = Counter()
    survive: dict[str, Counter] = {s: Counter() for s in sids}
    survive_new = Counter()
    origins: Counter = Counter()
    n_pairs = n_shown = 0
    for lid, evj, conf, origin in con.execute(
            "SELECT lemma_id, evidence_json, confidence, origin FROM translation_de"):
        ev = json.loads(evj)
        srcs = {e["source_id"] for e in ev if e["source_id"] != "override"}
        n_pairs += 1
        for s in srcs:
            pairs_with[s] += 1
        if conf < thr:
            continue
        n_shown += 1
        origins[origin] += 1
        shown_by_lemma[lid] += 1
        for s in srcs:
            shown_with[s] += 1
            lemma_srcs[lid].add(s)
        if len(srcs) == 1:
            only_from[next(iter(srcs))] += 1
        for s in sids:
            if s in srcs and confidence(cfg, ev, excluded=[s]) >= thr:
                survive[s][lid] += 1
            elif s not in srcs:
                survive[s][lid] += 1
        if confidence(cfg, ev, excluded=NEW_SOURCES) >= thr:
            survive_new[lid] += 1
    lemmas_with = len(shown_by_lemma)
    lose_last = {s: sum(1 for lid in shown_by_lemma if survive[s][lid] == 0) for s in sids}
    first_by_new = sum(1 for lid in shown_by_lemma if survive_new[lid] == 0)
    kotus = con.execute("SELECT count(DISTINCT lemma_id) FROM lemma_kotus").fetchone()[0]
    enwikt_class = con.execute("SELECT count(*) FROM lemma WHERE kotus_type IS NOT NULL").fetchone()[0]
    editions = {
        "gpl": resolve_edition(cfg, sids),
        "ccbysa": resolve_edition(cfg, enabled_sources(cfg, ["apertium"])),
    }
    return {
        "total_lemmas": total_lemmas, "lemmas_with_shown": lemmas_with, "pairs": n_pairs,
        "pairs_shown": n_shown, "pairs_with": pairs_with, "shown_with": shown_with,
        "only_from": only_from, "lose_last": lose_last, "first_by_new": first_by_new,
        "origins": origins, "lemma_srcs": {s: sum(1 for v in lemma_srcs.values() if s in v) for s in sids},
        "kotus_lemmas": kotus, "enwikt_class_lemmas": enwikt_class, "editions": editions,
        "sources": sids,
    }


def _pct(a: int, b: int) -> str:
    return f"{a / b:.1%}" if b else "–"


def write_provenance_report(con: sqlite3.Connection, cfg: dict[str, Any],
                            merge_stats: dict | None = None, path: Path | None = None) -> Path:
    r = compute(con, cfg)
    today = date.today().isoformat()
    path = path or REPORTS_DIR / f"provenance_{today}.md"
    L = [f"# Herkunftsbericht {today}", "",
         "Erzeugt von `sanasilta merge`. Alle Zahlen aus `data/work/sanasilta.sqlite`.",
         f"Anzeigeschwelle Konfidenz: {cfg['translations']['display_threshold']}.", "",
         "## Überblick", "",
         f"- Lemmata (enwikt): **{r['total_lemmas']}**",
         f"- Lemmata mit ≥ 1 angezeigter deutscher Übersetzung: **{r['lemmas_with_shown']}** "
         f"({_pct(r['lemmas_with_shown'], r['total_lemmas'])})",
         f"- Übersetzungspaare gesamt: {r['pairs']}, davon angezeigt: {r['pairs_shown']}", "",
         "## Beitrag je Quelle", "",
         "| Quelle | Paare mit Beleg | angezeigte Paare mit Beleg | Lemmata (angezeigt) | angezeigt **nur** aus dieser Quelle | Lemmata verlieren letzte Übersetzung ohne diese Quelle |",
         "|---|---:|---:|---:|---:|---:|"]
    for s in r["sources"]:
        L.append(f"| `{s}` | {r['pairs_with'][s]} | {r['shown_with'][s]} | {r['lemma_srcs'].get(s, 0)} | "
                 f"{r['only_from'][s]} | {r['lose_last'][s]} |")
    L += ["", "## Herkunftsart der angezeigten Paare (bestes `origin`)", "", "| origin | Paare |", "|---|---:|"]
    L += [f"| `{o}` | {n} |" for o, n in r["origins"].most_common()]
    L += ["", "## Neue Quellen (fi.wiktionary, Wikidata)", "",
          f"- Lemmata, die **erst** durch fiwikt/fiwikt_dump/wikidata eine angezeigte deutsche Übersetzung "
          f"bekommen: **{r['first_by_new']}**",
          f"- Angezeigte Paare mit fiwikt-Beleg: {r['shown_with']['fiwikt'] + r['shown_with']['fiwikt_dump']} "
          f"(Quellfamilie, nicht doppelt gezählt in der Konfidenz); mit wikidata-Beleg: {r['shown_with']['wikidata']}",
          "", "## Beugungstyp", "",
          f"- Lemmata mit Kotus-Typ (Kotus-Liste): {r['kotus_lemmas']} ({_pct(r['kotus_lemmas'], r['total_lemmas'])})",
          f"- Lemmata mit Klasse aus enwikt: {r['enwikt_class_lemmas']} ({_pct(r['enwikt_class_lemmas'], r['total_lemmas'])})",
          "", "## Ausgaben", ""]
    for name, ed in r["editions"].items():
        L.append(f"- **{name}** – Lizenz {ed.license}; Quellen: {', '.join(ed.sources)}"
                 + (f"; automatisch ausgeschlossen: {', '.join(ed.auto_excluded)}" if ed.auto_excluded else ""))
    cc = r["editions"]["ccbysa"]
    L.append(f"- Der CC-BY-SA-Ausgabe fehlen gegenüber GPL: Apertium-Paare "
             f"(angezeigt nur aus Apertium: {r['only_from']['apertium']}; Lemmata ohne letzte Übersetzung: "
             f"{r['lose_last']['apertium']})"
             + ("; Kotus-Beugungstypen für " + str(r['kotus_lemmas']) + " Lemmata" if "kotus" in cc.auto_excluded else ""))
    if merge_stats:
        L += ["", "## Zusammenführung (Zähler, keine stillen Verluste)", "", "| Zähler | Wert |", "|---|---:|"]
        L += [f"| {k} | {v} |" for k, v in sorted(merge_stats.items())]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(L) + "\n", encoding="utf-8")
    return path

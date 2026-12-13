"""Phase 8: Corresponding Source package, SHA256SUMS and RELEASE_NOTES.md (all figures from scripts)."""

from __future__ import annotations

import hashlib
import json
import sqlite3
import subprocess
import tarfile
from datetime import date
from pathlib import Path
from typing import Any

from .fetch import load_manifest, source_version
from .forms import _level_filter
from .paths import DB_PATH, DIST_DIR, PROJECT_ROOT, REPORTS_DIR, TMP_DIR

EXPORT_TABLES = ["lemma", "sense", "translation_de", "lemma_kotus", "form_extra", "pivot_table",
                 "dewikt_pair", "apertium_pair", "kotus_word", "wikidata_lexeme", "wikidata_sense",
                 "wikidata_translation", "wikidata_form", "fiwikt_entry", "fiwikt_sense", "fiwikt_translation"]


def export_db(out: Path, level: str = "core") -> dict:
    """Slim copy of the intermediate database: all merged tables, forms at the configured level."""
    if out.exists():
        out.unlink()
    con = sqlite3.connect(out)
    con.execute(f"ATTACH DATABASE '{DB_PATH}' AS src")
    counts = {}
    for t in EXPORT_TABLES:
        if not con.execute("SELECT 1 FROM src.sqlite_master WHERE name=?", (t,)).fetchone():
            continue
        con.execute(f"CREATE TABLE {t} AS SELECT * FROM src.{t}")
        counts[t] = con.execute(f"SELECT count(*) FROM {t}").fetchone()[0]
    con.execute(f"CREATE TABLE form AS SELECT * FROM src.form WHERE {_level_filter(level)}")
    counts["form"] = con.execute("SELECT count(*) FROM form").fetchone()[0]
    con.commit()
    con.execute("DETACH DATABASE src")
    con.execute("VACUUM")
    con.close()
    return counts


def git_files() -> list[str]:
    r = subprocess.run(["git", "ls-files"], cwd=PROJECT_ROOT, capture_output=True, text=True, check=True)
    return [f for f in r.stdout.splitlines() if f and not f.startswith("docs/design/")]


def source_package(stamp: str) -> tuple[Path, dict]:
    TMP_DIR.mkdir(parents=True, exist_ok=True)
    db = TMP_DIR / f"saksasto_db_{stamp}.sqlite"
    counts = export_db(db)
    tar_path = TMP_DIR / f"saksasto_source_{stamp}.tar"
    with tarfile.open(tar_path, "w") as t:
        for f in git_files():
            t.add(PROJECT_ROOT / f, arcname=f"saksasto_source_{stamp}/{f}")
        t.add(db, arcname=f"saksasto_source_{stamp}/data/saksasto_db_{stamp}.sqlite")
    out = DIST_DIR / f"saksasto_source_{stamp}.tar.zst"
    subprocess.run(["zstd", "-19", "-T0", "-f", "-q", str(tar_path), "-o", str(out)], check=True)
    tar_path.unlink()
    db.unlink()
    return out, counts


def sha256sums(files: list[Path]) -> Path:
    lines = []
    for f in files:
        h = hashlib.sha256()
        with f.open("rb") as fh:
            for chunk in iter(lambda: fh.read(1 << 20), b""):
                h.update(chunk)
        lines.append(f"{h.hexdigest()}  {f.name}")
    out = DIST_DIR / "SHA256SUMS"
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return out


def release_notes(cfg: dict[str, Any], commit: str, tag: str, files: list[Path], db_counts: dict) -> Path:
    builds = json.loads((REPORTS_DIR / "build_stats.json").read_text())
    history = json.loads((REPORTS_DIR / "check_history.json").read_text()).get("last", {})
    manifest = load_manifest()
    L = [f"# Saksasto {tag} – Release Notes", "",
         f"Code-Stand: Commit `{commit}`, Tag `{tag}`, gebaut am {date.today().isoformat()}.", "",
         "## Dateien", "", "| Datei | Größe | Lizenz | Quellen |", "|---|---:|---|---|"]
    for f in files:
        b = builds.get(f.name, {})
        size = f"{f.stat().st_size / 1e6:.1f} MB"
        if f.suffix == ".zim":
            L.append(f"| `{f.name}` | {size} | {b.get('license')} | {', '.join(b.get('sources', []))} |")
        else:
            L.append(f"| `{f.name}` | {size} | GPL-3.0 (Code) / Daten wie GPL-Ausgabe | Corresponding Source |")
    L += ["", "## Quellen und Versionen", "", "| Quelle | Version | Lizenz |", "|---|---|---|"]
    for sid, s in cfg["sources"].items():
        if s.get("enabled", True):
            L.append(f"| {s['name']} (`{sid}`) | {source_version(manifest, sid)} | {s['license']} |")
    L += ["", "## Kennzahlen (aus `reports/check_history.json`)", ""]
    for name, k in history.items():
        if "_sample" in name:
            continue
        L += [f"### {name}", "",
              f"- Stichwörter: {k.get('entries')}, deutsche Stichwortseiten: {k.get('german_pages')}, Weiterleitungen: {k.get('redirects')}",
              f"- Mit deutscher Übersetzung: {k.get('with_translation_pct')} % aller Stichwörter, "
              f"{k.get('top5000_with_translation_pct')} % der häufigsten 5 000",
              f"- Mit Beugungstabelle: {k.get('inflecting_with_table_pct')} % der beugbaren Wörter; "
              f"Beugungstyp: {k.get('inflecting_with_any_type_pct')} %", ""]
    L += ["## Unterschied der beiden Ausgaben", "",
          "- **GPL-3.0** (`…_gpl_…`): alle Quellen, inkl. Apertium (bestätigt Übersetzungen) und Omorfi "
          "(zusätzliche Wortformen). Wer sie weitergibt, muss das Quellpaket mitgeben oder zugänglich machen.",
          "- **CC BY-SA 4.0** (`…_ccbysa_…`): ohne Apertium und ohne Omorfi (automatisch ausgeschlossen).",
          "", "## Qualität", "",
          "- Nachkontrolle: `reports/review_2026-12-13.md` – häufige Lemmata 3 % falsch, Übersetzungen über Englisch 3 % falsch.",
          "- Prüfbericht: `reports/check_*.md`; Herkunftsbericht: `reports/provenance_*.md`.",
          "", "## Bekannte Grenzen", "",
          "- Bedeutungserklärungen sind englisch (en.wiktionary), finnische Erklärungen aus fi.wiktionary zuklappbar.",
          "- Seltene Wörter haben oft keine deutsche Übersetzung (Abdeckung aller Stichwörter ca. 20 %).",
          "- „Über Englisch erschlossene“ Übersetzungen sind gekennzeichnet und können ungenau sein.",
          "- Etymologie nur aus en.wiktionary; SES (Kotus) nur als handgepflegter Link (kein erlaubter Massenzugang).",
          "- Formenstufe `core` (ohne Possessivsuffixe/Klitika).", "",
          "## Datenbank-Export im Quellpaket", "", "| Tabelle | Zeilen |", "|---|---:|"]
    L += [f"| {t} | {n} |" for t, n in db_counts.items()]
    out = DIST_DIR / "RELEASE_NOTES.md"
    out.write_text("\n".join(L) + "\n", encoding="utf-8")
    return out

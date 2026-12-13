"""SQLite access and schema. Every table carries source_id, source_version, source_ref."""

from __future__ import annotations

import sqlite3
from pathlib import Path

from .paths import DB_PATH

PROVENANCE = "source_id TEXT NOT NULL, source_version TEXT NOT NULL, source_ref TEXT NOT NULL"

# Staging tables for fi.wiktionary (DBnary + own dump parser) and Wikidata lexemes.
# Core tables (lemma, sense, form, translation_de, source) are added in phase 2/3.
SCHEMA = f"""
CREATE TABLE IF NOT EXISTS fiwikt_entry (
  entry_key TEXT PRIMARY KEY,        -- DBnary URI or 'dump:<title>#<pos>#<n>'
  path TEXT NOT NULL,                -- 'dbnary' | 'dump'
  word TEXT NOT NULL, pos TEXT, pos_fi TEXT, page_title TEXT,
  kotus_type INTEGER, gradation TEXT, infl_template TEXT,
  {PROVENANCE}
);
CREATE INDEX IF NOT EXISTS ix_fiwikt_entry_word ON fiwikt_entry(word);
CREATE TABLE IF NOT EXISTS fiwikt_sense (
  sense_key TEXT PRIMARY KEY,
  entry_key TEXT NOT NULL REFERENCES fiwikt_entry(entry_key),
  path TEXT NOT NULL, sense_no TEXT, definition_fi TEXT,
  labels_json TEXT, tags_json TEXT, examples_json TEXT,
  {PROVENANCE}
);
CREATE INDEX IF NOT EXISTS ix_fiwikt_sense_entry ON fiwikt_sense(entry_key);
CREATE TABLE IF NOT EXISTS fiwikt_translation (
  id INTEGER PRIMARY KEY,
  entry_key TEXT NOT NULL, path TEXT NOT NULL,
  word TEXT NOT NULL, pos TEXT,
  sense_key TEXT, sense_no TEXT, gloss_fi TEXT,
  de_term TEXT NOT NULL, de_gender TEXT,
  {PROVENANCE}
);
CREATE INDEX IF NOT EXISTS ix_fiwikt_tr_word ON fiwikt_translation(word);
CREATE TABLE IF NOT EXISTS wikidata_lexeme (
  lexeme_id TEXT PRIMARY KEY, lemma TEXT NOT NULL, pos_qid TEXT, pos TEXT,
  {PROVENANCE}
);
CREATE INDEX IF NOT EXISTS ix_wd_lexeme_lemma ON wikidata_lexeme(lemma);
CREATE TABLE IF NOT EXISTS wikidata_form (
  form_id TEXT PRIMARY KEY, lexeme_id TEXT NOT NULL, form TEXT NOT NULL, features_json TEXT,
  {PROVENANCE}
);
CREATE INDEX IF NOT EXISTS ix_wd_form_form ON wikidata_form(form);
CREATE TABLE IF NOT EXISTS wikidata_sense (
  sense_id TEXT PRIMARY KEY, lexeme_id TEXT NOT NULL, gloss_fi TEXT, gloss_en TEXT, gloss_de TEXT,
  {PROVENANCE}
);
CREATE TABLE IF NOT EXISTS wikidata_translation (
  id INTEGER PRIMARY KEY,
  lexeme_id TEXT NOT NULL, sense_id TEXT NOT NULL, lemma TEXT NOT NULL, pos TEXT,
  de_sense_id TEXT NOT NULL, de_lexeme_id TEXT NOT NULL, de_term TEXT, de_gender TEXT,
  {PROVENANCE}
);
CREATE INDEX IF NOT EXISTS ix_wd_tr_lemma ON wikidata_translation(lemma);
CREATE TABLE IF NOT EXISTS kotus_word (
  id INTEGER PRIMARY KEY,
  word TEXT NOT NULL, homonym INTEGER, pos_fi TEXT,
  kotus_type INTEGER, gradation TEXT, type_optional INTEGER, gradation_optional INTEGER,
  alternatives_json TEXT, raw TEXT,
  {PROVENANCE}
);
CREATE INDEX IF NOT EXISTS ix_kotus_word ON kotus_word(word);
"""


def connect(path: Path | str = DB_PATH) -> sqlite3.Connection:
    path = Path(path) if str(path) != ":memory:" else path
    if isinstance(path, Path):
        path.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(path)
    con.execute("PRAGMA journal_mode=WAL")
    con.execute("PRAGMA synchronous=NORMAL")
    con.executescript(SCHEMA)
    return con


def clear_path(con: sqlite3.Connection, tables: list[str], path: str) -> None:
    for t in tables:
        con.execute(f"DELETE FROM {t} WHERE path = ?", (path,))

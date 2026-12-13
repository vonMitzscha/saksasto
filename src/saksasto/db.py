"""SQLite access and schema. Every table carries source_id, source_version, source_ref."""

from __future__ import annotations

import sqlite3
from pathlib import Path

from .paths import DB_PATH

PROVENANCE = "source_id TEXT NOT NULL, source_version TEXT NOT NULL, source_ref TEXT NOT NULL"

# Core tables (filled from enwikt by parse_kaikki; other sources merge in during phase 3).
CORE = f"""
CREATE TABLE IF NOT EXISTS lemma (
  id INTEGER PRIMARY KEY, word TEXT NOT NULL, pos TEXT NOT NULL,
  kotus_type INTEGER, gradation TEXT, kotus_model TEXT, etymology TEXT, source_url TEXT,
  {PROVENANCE}
);
CREATE INDEX IF NOT EXISTS ix_lemma_word ON lemma(word);
CREATE TABLE IF NOT EXISTS sense (
  id INTEGER PRIMARY KEY, lemma_id INTEGER NOT NULL REFERENCES lemma(id),
  gloss_en TEXT, tags_json TEXT, raw_tags_json TEXT, examples_json TEXT, "order" INTEGER,
  {PROVENANCE}
);
CREATE INDEX IF NOT EXISTS ix_sense_lemma ON sense(lemma_id);
CREATE TABLE IF NOT EXISTS form (
  form TEXT NOT NULL, lemma_id INTEGER NOT NULL REFERENCES lemma(id), tags_json TEXT,
  {PROVENANCE}
);
CREATE INDEX IF NOT EXISTS ix_form_form ON form(form);
CREATE INDEX IF NOT EXISTS ix_form_lemma ON form(lemma_id);
"""

# Phase 3: pivot tables and merged German translations.
MERGE = f"""
CREATE TABLE IF NOT EXISTS pivot_table (
  id INTEGER PRIMARY KEY, en_word TEXT NOT NULL, en_pos TEXT, table_sense TEXT,
  n_en_senses INTEGER, fi_json TEXT NOT NULL, de_json TEXT NOT NULL,
  {PROVENANCE}
);
CREATE TABLE IF NOT EXISTS translation_de (
  id INTEGER PRIMARY KEY, lemma_id INTEGER NOT NULL REFERENCES lemma(id), sense_id INTEGER,
  de_term TEXT NOT NULL, de_gender TEXT, origin TEXT NOT NULL, confidence REAL NOT NULL,
  evidence_json TEXT NOT NULL,
  source_id TEXT NOT NULL, source_version TEXT NOT NULL, source_ref TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS ix_tr_lemma ON translation_de(lemma_id);
CREATE TABLE IF NOT EXISTS lemma_kotus (
  lemma_id INTEGER NOT NULL REFERENCES lemma(id), kotus_type INTEGER, gradation TEXT,
  {PROVENANCE}
);
CREATE INDEX IF NOT EXISTS ix_lemma_kotus ON lemma_kotus(lemma_id);
CREATE TABLE IF NOT EXISTS source (
  source_id TEXT PRIMARY KEY, name TEXT, license TEXT, rights_holder TEXT, url TEXT,
  version TEXT, sha256 TEXT, fetched_at TEXT
);
"""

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
CREATE TABLE IF NOT EXISTS dewikt_pair (
  id INTEGER PRIMARY KEY, fi TEXT NOT NULL, de TEXT NOT NULL, de_gender TEXT, pos TEXT,
  direction TEXT NOT NULL,           -- 'de_entry' (German page lists Finnish) | 'fi_entry'
  sense_index TEXT, sense_de TEXT,   -- German sense description of the translation table row
  {PROVENANCE}
);
CREATE INDEX IF NOT EXISTS ix_dewikt_fi ON dewikt_pair(fi);
CREATE TABLE IF NOT EXISTS apertium_pair (
  id INTEGER PRIMARY KEY, fi TEXT NOT NULL, de TEXT NOT NULL, pos TEXT, de_gender TEXT,
  direction TEXT NOT NULL,           -- 'both' | 'LR' (fi->de only) | 'RL' (de->fi only)
  fi_tags TEXT, de_tags TEXT,
  {PROVENANCE}
);
CREATE INDEX IF NOT EXISTS ix_apertium_fi ON apertium_pair(fi);
CREATE TABLE IF NOT EXISTS ses_entry (
  etym_id TEXT PRIMARY KEY, headword TEXT NOT NULL, homonym INTEGER, definition_fi TEXT,
  article_url TEXT, last_updated TEXT,
  {PROVENANCE}
);
CREATE INDEX IF NOT EXISTS ix_ses_entry_headword ON ses_entry(headword);
CREATE TABLE IF NOT EXISTS ses_section (
  id INTEGER PRIMARY KEY, etym_id TEXT NOT NULL, part TEXT NOT NULL, part_title TEXT,
  headword TEXT, attestation_json TEXT, levikki TEXT, gloss_de TEXT, gloss_other_json TEXT,
  derivations_json TEXT, cognates_json TEXT, loans_json TEXT, comments_json TEXT, notes_json TEXT,
  references_json TEXT, lahdeviite TEXT, html_clean TEXT,
  {PROVENANCE}
);
CREATE INDEX IF NOT EXISTS ix_ses_section_etym ON ses_section(etym_id);
CREATE TABLE IF NOT EXISTS ses_abbreviation (
  abbr TEXT NOT NULL, kind TEXT NOT NULL, title TEXT NOT NULL, count INTEGER NOT NULL,
  PRIMARY KEY (abbr, kind, title)
);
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
    con = sqlite3.connect(path, timeout=600)
    con.execute("PRAGMA journal_mode=WAL")
    con.execute("PRAGMA synchronous=NORMAL")
    con.executescript(CORE)
    con.executescript(SCHEMA)
    con.executescript(MERGE)
    return con


def clear_path(con: sqlite3.Connection, tables: list[str], path: str) -> None:
    for t in tables:
        con.execute(f"DELETE FROM {t} WHERE path = ?", (path,))

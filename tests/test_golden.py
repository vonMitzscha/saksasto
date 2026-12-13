"""Golden reference cases (tests/golden.yaml) against the real database.
Skipped until parse + merge + forms have run."""

import json
import sqlite3
from pathlib import Path

import pytest
import yaml

from saksasto.config import load_config
from saksasto.paths import DB_PATH
from saksasto.translations import norm

G = yaml.safe_load((Path(__file__).parent / "golden.yaml").read_text(encoding="utf-8"))
THR = load_config()["translations"]["display_threshold"]


@pytest.fixture(scope="module")
def con():
    if not DB_PATH.exists():
        pytest.skip("no database yet")
    c = sqlite3.connect(DB_PATH)
    if not c.execute("SELECT count(*) FROM translation_de").fetchone()[0]:
        pytest.skip("merge has not run")
    yield c
    c.close()


@pytest.mark.parametrize("case", G["translations"], ids=lambda c: f"{c['word']}->{c['de']}")
def test_translation_shown(con, case):
    terms = {norm(t).casefold() for (t,) in con.execute(
        "SELECT t.de_term FROM translation_de t JOIN lemma l ON l.id=t.lemma_id WHERE l.word=? AND t.confidence>=?",
        (case["word"], THR))}
    assert norm(case["de"]).casefold() in terms, sorted(terms)


@pytest.mark.parametrize("case", G["forms"], ids=lambda c: f"{c['form']}->{c['lemma']}")
def test_form_leads_to_lemma(con, case):
    q = ("SELECT 1 FROM form f JOIN lemma l ON l.id=f.lemma_id WHERE f.form=? AND l.word=? "
         "AND f.tags_json NOT LIKE '%possessive%' LIMIT 1")
    hit = con.execute(q, (case["form"], case["lemma"])).fetchone() or con.execute(
        q.replace("FROM form f", "FROM form_extra f"), (case["form"], case["lemma"])).fetchone()
    assert hit


@pytest.mark.parametrize("case", G["ambiguous"], ids=lambda c: c["form"])
def test_ambiguous(con, case):
    w = case["form"]
    homographs = con.execute("SELECT count(DISTINCT pos) FROM lemma WHERE word=?", (w,)).fetchone()[0]
    other = con.execute(
        "SELECT count(DISTINCT l.word) FROM form f JOIN lemma l ON l.id=f.lemma_id WHERE f.form=? AND l.word<>? "
        "AND f.tags_json NOT LIKE '%possessive%'", (w, w)).fetchone()[0]
    assert homographs > 1 or other > 0


@pytest.mark.parametrize("case", G["register"], ids=lambda c: f"{c['word']}:{c['tag']}")
def test_register(con, case):
    tags = set()
    for (tj,) in con.execute("SELECT s.tags_json FROM sense s JOIN lemma l ON l.id=s.lemma_id WHERE l.word=?", (case["word"],)):
        tags |= set(json.loads(tj))
    for (tj,) in con.execute("SELECT s.tags_json FROM fiwikt_sense s JOIN fiwikt_entry e USING(entry_key) WHERE e.word=?", (case["word"],)):
        tags |= set(json.loads(tj))
    assert case["tag"] in tags, sorted(tags)

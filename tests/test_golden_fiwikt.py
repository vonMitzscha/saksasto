"""Golden checks against the real staging data (skipped until `sanasilta parse` has run)."""

import json
from pathlib import Path

import pytest
import yaml

from sanasilta.paths import DB_PATH

GOLDEN = yaml.safe_load((Path(__file__).parent / "golden.yaml").read_text(encoding="utf-8"))


def _con(path_kind):
    import sqlite3

    if not DB_PATH.exists():
        pytest.skip("no database yet")
    con = sqlite3.connect(DB_PATH)
    n = con.execute("SELECT count(*) FROM fiwikt_translation WHERE path=?", (path_kind,)).fetchone()[0]
    if not n:
        pytest.skip(f"no fiwikt rows for path {path_kind}")
    return con


@pytest.mark.parametrize("case", GOLDEN["fiwikt"], ids=lambda c: f"{c['word']}->{c['de']}")
def test_fiwikt_translation(case):
    con = _con("dbnary")
    terms = {r[0] for r in con.execute(
        "SELECT de_term FROM fiwikt_translation WHERE word=?", (case["word"],))}
    assert case["de"] in terms


@pytest.mark.parametrize("case", GOLDEN["fiwikt_register"], ids=lambda c: c["word"])
def test_fiwikt_register(case):
    con = _con("dump")
    tags = set()
    for (tj,) in con.execute(
        "SELECT s.tags_json FROM fiwikt_sense s JOIN fiwikt_entry e USING(entry_key)"
        " WHERE e.word=? AND e.path='dump'", (case["word"],)):
        tags |= set(json.loads(tj))
    assert case["tag"] in tags


@pytest.mark.parametrize("case", GOLDEN["fiwikt_kotus"], ids=lambda c: c["word"])
def test_fiwikt_kotus(case):
    con = _con("dump")
    rows = con.execute(
        "SELECT kotus_type, gradation FROM fiwikt_entry WHERE word=? AND path='dump'",
        (case["word"],)).fetchall()
    assert (case["kotus_type"], case.get("gradation")) in rows

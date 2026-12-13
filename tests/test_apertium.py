from pathlib import Path

from saksasto.db import connect
from saksasto.parse_apertium import parse_dix

FIX = Path(__file__).parent / "fixtures" / "apertium_mini.dix"


def test_parse_dix():
    con = connect(":memory:")
    stats = parse_dix(con, FIX, "abc123")
    assert stats["pairs"] == 5 and stats["skipped_inflected_form_entries"] == 1
    rows = {r[0]: r[1:] for r in con.execute(
        "SELECT fi, de, pos, de_gender, direction, source_ref FROM apertium_pair")}
    assert rows["talo"][:4] == ("Haus", "noun", "n", "both")
    assert rows["talo"][4] == "apertium_mini.dix:5"
    assert rows["mennä"][3] == "LR"
    assert rows["uida"][0] == "Rad fahren"
    assert rows["OK"][:2] == ("OK", "intj")


def test_german_term_normalisation():
    from saksasto.parse_apertium import german_term
    assert german_term("brechen", ["vblex"], "an") == "anbrechen"
    assert german_term("affäre", ["n", "f"], "") == "Affäre"
    assert german_term("Rad", ["n"], "fahren") == "Rad fahren"

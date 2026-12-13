from pathlib import Path

from sanasilta.db import connect
from sanasilta.parse_apertium import parse_dix

FIX = Path(__file__).parent / "fixtures" / "apertium_mini.dix"


def test_parse_dix():
    con = connect(":memory:")
    stats = parse_dix(con, FIX, "abc123")
    assert stats["pairs"] == 5
    rows = {r[0]: r[1:] for r in con.execute(
        "SELECT fi, de, pos, de_gender, direction, source_ref FROM apertium_pair")}
    assert rows["talo"][:4] == ("Haus", "noun", "n", "both")
    assert rows["talo"][4] == "apertium_mini.dix:5"
    assert rows["mennä"][3] == "LR"
    assert rows["uida"][0] == "Rad fahren"
    assert rows["OK"][:2] == ("OK", "intj")

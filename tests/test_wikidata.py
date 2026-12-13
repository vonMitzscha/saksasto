import json
from pathlib import Path

from sanasilta.db import connect
from sanasilta.parse_wikidata import iter_lexemes, parse_lexemes

FIX = Path(__file__).parent / "fixtures" / "wikidata_lexemes_mini.json"


def test_wikidata_both_directions_and_forms():
    con = connect(":memory:")
    stats = parse_lexemes(con, iter_lexemes(FIX), "20261209")
    assert stats["fi_lexemes"] == 2
    rows = con.execute(
        "SELECT lemma, pos, de_term, de_gender, source_id, source_version FROM wikidata_translation ORDER BY lemma"
    ).fetchall()
    assert rows == [
        ("mennä", "verb", "gehen", None, "wikidata", "20261209"),   # German -> Finnish link
        ("talo", "noun", "Haus", "n", "wikidata", "20261209"),      # Finnish -> German link
    ]
    form, feats = con.execute("SELECT form, features_json FROM wikidata_form").fetchone()
    assert form == "talossa"
    assert json.loads(feats)["tags"] == ["singular", "inessive"]

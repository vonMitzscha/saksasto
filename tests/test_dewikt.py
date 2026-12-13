from sanasilta.db import connect
from sanasilta.parse_dewikt import parse_entries

HAUS = {"word": "Haus", "lang_code": "de", "pos": "noun", "senses": [{"tags": ["neuter"]}],
        "translations": [{"word": "talo", "lang_code": "fi", "sense_index": "1", "sense": "Gebäude"},
                         {"word": "maison", "lang_code": "fr"}]}
TALO = {"word": "talo", "lang_code": "fi", "pos": "noun",
        "translations": [{"word": "Haus", "lang_code": "de", "sense_index": "1", "tags": ["neuter"]}]}


def test_both_directions():
    con = connect(":memory:")
    stats = parse_entries(con, iter([HAUS, TALO]), "20261201")
    assert stats == {"pairs_from_de_entries": 1, "fi_entries": 1, "pairs_from_fi_entries": 1}
    rows = sorted(con.execute("SELECT fi, de, de_gender, direction, source_ref FROM dewikt_pair"))
    assert rows == [("talo", "Haus", "n", "de_entry", "https://de.wiktionary.org/wiki/Haus"),
                    ("talo", "Haus", "n", "fi_entry", "https://de.wiktionary.org/wiki/talo")]

from sanasilta.db import connect
from sanasilta.parse_kotus import parse_inflection, parse_kotus


def test_parse_inflection():
    assert parse_inflection("9*B") == [{"type": 9, "type_optional": False, "gradation": "B", "gradation_optional": False}]
    assert parse_inflection("") == []
    assert [a["type"] for a in parse_inflection("50, 51")] == [50, 51]
    assert parse_inflection("(1)")[0]["type_optional"] is True
    a = parse_inflection("9*(C)")[0]
    assert (a["gradation"], a["gradation_optional"]) == ("C", True)


def test_parse_kotus_file(tmp_path):
    f = tmp_path / "k.txt"
    f.write_text("Hakusana\tHomonymia\tSanaluokka\tTaivutustiedot\n"
                 "kauppa\t\tsubstantiivi\t9*B\nkuusi\t1\tsubstantiivi\t24\n"
                 "kuusi\t2\tnumeraali\t27\nammatti-\t\t\t\n", encoding="utf-8")
    con = connect(":memory:")
    stats = parse_kotus(con, f, "2024")
    assert stats["words"] == 4 and stats["with_type"] == 3
    assert con.execute("SELECT kotus_type, gradation, source_ref FROM kotus_word WHERE word='kauppa'").fetchone() == (9, "B", "k.txt:2")
    assert con.execute("SELECT count(*) FROM kotus_word WHERE word='kuusi'").fetchone()[0] == 2

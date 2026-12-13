from pathlib import Path

import pytest

from sanasilta.db import connect
from sanasilta.fi_register import clean_dbnary_text, extract_leading_labels, gender_from_usage
from sanasilta.parse_fiwikt import build_store, extract

FIXTURE = Path(__file__).parent / "fixtures" / "dbnary_fi_mini.ttl"


@pytest.fixture
def con():
    store = build_store([FIXTURE], store_dir=None)
    c = connect(":memory:")
    extract(store, c, "test")
    yield c
    c.close()


def test_entries_only_finnish(con):
    words = sorted(r[0] for r in con.execute("SELECT word FROM fiwikt_entry"))
    assert words == ["mennä", "talo"]


def test_translations_german_only_with_provenance(con):
    rows = con.execute(
        "SELECT word, de_term, de_gender, sense_no, gloss_fi, source_id, source_version, source_ref"
        " FROM fiwikt_translation ORDER BY word"
    ).fetchall()
    assert [(r[0], r[1]) for r in rows] == [("mennä", "gehen"), ("talo", "Haus")]
    talo = rows[1]
    assert talo[2] == "n"
    assert talo[3] == "1"          # disambiguated via enhancement triple
    assert talo[4] == "asuinrakennus"
    assert talo[5:7] == ("fiwikt", "test")
    assert talo[7].endswith("__tr_deu_1_talo__Substantiivi__1")
    assert all(r[5] and r[6] and r[7] for r in rows)


def test_senses_register_and_examples(con):
    rows = dict(
        (r[0], r[1:])
        for r in con.execute(
            "SELECT sense_no, definition_fi, tags_json, examples_json FROM fiwikt_sense s"
            " JOIN fiwikt_entry e USING(entry_key) WHERE e.word='talo'"
        )
    )
    assert rows["1"][0] == "rakennus, asuintalo"
    assert "Talo on punainen." in rows["1"][2]
    assert rows["2"][0] == "työpaikka"
    assert rows["2"][1] == '["colloquial"]'


def test_helpers():
    assert clean_dbnary_text("#{a|b}# c") == "b c"
    assert extract_leading_labels("(slangia, halventava) x") == (["slangia", "halventava"], "x")
    assert gender_from_usage("{{f}}") == "f"
    assert gender_from_usage("suku=n") == "n"
    assert gender_from_usage(None) is None

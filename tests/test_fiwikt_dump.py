import json
from pathlib import Path

from saksasto.db import connect
from saksasto.parse_fiwikt_dump import parse_page, write_entries

FIX = Path(__file__).parent / "fixtures"


def page(name):
    return (FIX / f"fiwikt_page_{name}.wiki").read_text(encoding="utf-8")


def test_talo_translations_by_sense_and_finnish_only():
    (e,) = parse_page("talo", page("talo"))
    assert (e.pos, e.kotus_type, e.gradation, e.infl_template) == ("noun", 1, None, "fi-subs-valo")
    terms = [(t["sense_no"], t["term"], t["gender"]) for t in e.translations]
    assert terms == [("1", "Haus", "n"), ("2", "Firma", "f"), ("2", "Betrieb", "m")]
    assert e.translations[0]["gloss"] == "asuinrakennus"


def test_talo_senses_and_labels():
    (e,) = parse_page("talo", page("talo"))
    assert e.senses[0].labels == ["arkkitehtuuri"]
    assert e.senses[0].definition == "asumista varten tehty asuinrakennus"
    assert e.senses[0].examples == ["Talo on punainen."]
    assert e.senses[1].labels == ["arkikieltä"]
    assert e.senses[1].definition == "työpaikka tai yritys"


def test_de_template_language_line_and_slang():
    (e,) = parse_page("mutsi", page("mutsi"))
    assert [(t["term"], t["gender"]) for t in e.translations] == [("Mama", "f")]
    assert e.senses[0].labels == ["slangia"]


def test_gradation_from_head_template():
    (e,) = parse_page("kauppa", page("kauppa"))
    assert (e.kotus_type, e.gradation, e.infl_template) == (9, "B", "fi-subs-kala")


def test_write_entries_provenance():
    con = connect(":memory:")
    write_entries(con, parse_page("mutsi", page("mutsi")), "20261201")
    row = con.execute(
        "SELECT de_term, source_id, source_version, source_ref FROM fiwikt_translation"
    ).fetchone()
    assert row == ("Mama", "fiwikt_dump", "20261201", "https://fi.wiktionary.org/wiki/mutsi#Käännökset")
    tags = con.execute("SELECT tags_json FROM fiwikt_sense").fetchone()[0]
    assert json.loads(tags) == ["slang"]


def test_parenthesised_qualifier_is_not_a_term():
    from saksasto.parse_fiwikt_dump import parse_translation_line

    assert parse_translation_line("[[fahren]] (''[[ajoneuvo]]lla''), [[gehen]]") == [("fahren", None), ("gehen", None)]


def test_multiword_expression_is_one_term():
    from saksasto.parse_fiwikt_dump import parse_translation_line

    assert parse_translation_line("[[Reklame]] [[machen]], [[werben]]") == [("Reklame machen", None), ("werben", None)]
    assert parse_translation_line("[[Mutter]] {{f}}; ''ark.'' [[Mutti]] {{f}}") == [("Mutter", "f"), ("Mutti", "f")]


def test_bare_gender_letter():
    from saksasto.parse_fiwikt_dump import parse_translation_line
    assert parse_translation_line("[[Einöde]] f, [[Wüste]] f") == [("Einöde", "f"), ("Wüste", "f")]


def test_template_followed_by_link_is_one_expression():
    from saksasto.parse_fiwikt_dump import parse_translation_line
    assert parse_translation_line("{{käännös|de|werben}}, {{käännös|de|Reklame}} [[machen]]") == [("werben", None), ("Reklame machen", None)]

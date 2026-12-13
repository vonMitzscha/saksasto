from saksasto.db import connect
from saksasto.parse_kaikki import parse_entries

TALO = {"word": "talo", "pos": "noun", "lang_code": "fi", "etymology_text": "From Proto-Finnic *taloi.",
        "forms": [{"form": "1/valo", "tags": ["class"]}, {"form": "no gradation", "tags": ["class"]},
                  {"form": "talossa", "tags": ["inessive", "singular"]},
                  {"form": "talossa", "tags": ["inessive", "singular"]}],
        "senses": [{"glosses": ["house"]}, {"glosses": ["firm"], "tags": ["colloquial", "weirdtag"]}]}
TALOSSA = {"word": "talossa", "pos": "noun", "lang_code": "fi",
           "senses": [{"glosses": ["inessive singular of talo"], "tags": ["form-of"], "form_of": [{"word": "talo"}]}]}
KAUPPA = {"word": "kauppa", "pos": "noun", "lang_code": "fi",
          "forms": [{"form": "9/kala", "tags": ["class"]}, {"form": "pp-p gradation", "tags": ["class"]}],
          "senses": [{"glosses": ["shop"]}]}
SV = {"word": "hus", "pos": "noun", "lang_code": "sv", "senses": [{"glosses": ["house"]}]}


def test_parse_entries():
    con = connect(":memory:")
    stats, unmapped = parse_entries(con, iter([TALO, TALOSSA, KAUPPA, SV]), "v1", "enwikt:x")
    assert stats["lemmas"] == 2 and stats["skipped_form_of_entries"] == 1 and stats["skipped_other_lang"] == 1
    assert con.execute("SELECT kotus_type, gradation FROM lemma WHERE word='talo'").fetchone() == (1, None)
    assert con.execute("SELECT kotus_type, gradation, kotus_model FROM lemma WHERE word='kauppa'").fetchone() == (9, "pp-p", "kala")
    assert con.execute("SELECT count(*) FROM form WHERE form='talossa'").fetchone()[0] == 1
    assert unmapped["weirdtag"] == 1 and "colloquial" not in unmapped
    assert con.execute("SELECT source_ref FROM lemma WHERE word='talo'").fetchone()[0] == "enwikt:x:1"

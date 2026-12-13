from pathlib import Path

from sanasilta.db import connect
from sanasilta.parse_ses import parse_article, write_article

FIX = Path(__file__).parent / "fixtures" / "ses_ostaa.html"


def art():
    return parse_article(FIX.read_text(encoding="utf-8"))


def test_entry_fields():
    a = art()
    assert a["headword"] == "ostaa"
    assert a["etym_id"] == "ETYM_d24de3ddf9b4b58a89545ce702ce88d2"
    assert a["definition_fi"] == "hankkia jotakin suorittamalla siitä maksu"
    assert a["last_updated"] == "19.2.2026"
    assert a["article_url"].startswith("https://kaino.kotus.fi/ses/?p=article&etym_id=ETYM_")


def test_ssa_section():
    (s,) = [s for s in art()["sections"] if s["part"] == "SSA"]
    assert s["gloss_de"] == "kaufen"
    assert s["levikki"] == "yl."
    assert s["attestation"][0] == {"abbr": "Agr", "title": "Mikael Agricola (n. 1510–1557)"}
    assert s["derivations"] == ["osto", "ostos", "ostella"]
    assert s["lahdeviite"] == "SSA 1992–2000"
    ink = s["cognates"][0]
    assert ink["languages"][0] == {"abbr": "ink", "title": "inkeroinen"}
    assert ink["words"][2] == {"word": "ossos", "gloss": "ostos"}
    assert any(r["creator"] == "UEW" and r["date"] == "1988" for r in s["references"])
    assert "id=" not in s["html_clean"] and "href" not in s["html_clean"]


def test_abbreviations_and_db():
    a = art()
    assert a["abbreviations"][("ka", "kieli", "karjala(n kieli)")] >= 1
    con = connect(":memory:")
    write_article(con, a, "19.2.2026", "fixture")
    assert con.execute("SELECT gloss_de, source_id FROM ses_section WHERE part='SSA'").fetchone() == ("kaufen", "ses")
    assert con.execute("SELECT title FROM ses_abbreviation WHERE abbr='ve' AND kind='kieli'").fetchone()[0] == "vepsä"

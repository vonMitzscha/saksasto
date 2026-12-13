from datetime import date

from sanasilta.crosscheck import crosscheck, norm
from sanasilta.db import connect


def _ins(con, path, word, term):
    con.execute(
        "INSERT INTO fiwikt_translation(entry_key, path, word, de_term, source_id, source_version, source_ref)"
        " VALUES ('k', ?, ?, ?, 'fiwikt', 'v', 'r')", (path, word, term))


def test_norm():
    assert norm("das Haus") == "Haus"
    assert norm("sich freuen") == "freuen"


def test_crosscheck_decision():
    con = connect(":memory:")
    for w, t in [("talo", "Haus"), ("kissa", "Katze"), ("koira", "Hund")]:
        _ins(con, "dbnary", w, t)
        _ins(con, "dump", w, t)
    _ins(con, "dump", "talo", "Gebäude")
    res = crosscheck(con, n=10, dbnary_dump_version="20261201", today=date(2026, 12, 13))
    assert res["agree"] == 3 and res["only_dump"] == 1
    assert res["loss_dbnary_vs_dump"] == 0.25
    assert res["main_path"] == "dump"          # 25 % > 10 %
    old = crosscheck(con, n=10, dbnary_dump_version="20250101", today=date(2026, 12, 13))
    assert any("Monate" in r for r in old["reasons"])

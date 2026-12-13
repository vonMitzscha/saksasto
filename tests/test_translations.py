import copy
import json

import pytest

from saksasto.config import load_config
from saksasto.db import connect
from saksasto.translations import best_origin, confidence, merge, norm

CFG = load_config()


def ev(sid, **kw):
    return {"source_id": sid, **kw}


def test_norm():
    assert norm("das Haus") == "Haus" and norm("sich freuen") == "freuen"


def test_single_direct_above_threshold_single_pivot_below():
    thr = CFG["translations"]["display_threshold"]
    assert confidence(CFG, [ev("dewikt")]) >= thr
    assert confidence(CFG, [ev("enwikt", factor=0.5)]) < thr


def test_same_family_counts_once():
    one = confidence(CFG, [ev("fiwikt")])
    assert confidence(CFG, [ev("fiwikt"), ev("fiwikt_dump")]) == one


def test_dewikt_and_fiwikt_strengthen_each_other():
    assert confidence(CFG, [ev("fiwikt"), ev("dewikt")]) > confidence(CFG, [ev("fiwikt")])


def test_apertium_confirms_but_not_fully_independent():
    full = 1 - (1 - 0.7) * (1 - 0.6)
    c = confidence(CFG, [ev("dewikt"), ev("apertium")])
    assert confidence(CFG, [ev("dewikt")]) < c < full


def test_exclusion_recomputes_and_apertium_only_disappears():
    e = [ev("apertium")]
    assert confidence(CFG, e) > 0 and confidence(CFG, e, excluded=["apertium"]) == 0
    assert best_origin(e, excluded=["apertium"]) is None
    both = [ev("apertium"), ev("dewikt")]
    assert confidence(CFG, both, excluded=["apertium"]) == confidence(CFG, [ev("dewikt")])


def test_pos_mismatch_and_override():
    assert confidence(CFG, [ev("dewikt", pos_match=False)]) < confidence(CFG, [ev("dewikt")])
    assert confidence(CFG, [ev("dewikt"), {"source_id": "override", "action": "remove"}]) == 0


@pytest.fixture
def con(tmp_path):
    c = connect(":memory:")
    P = ("'enwikt','v','r'")
    c.execute(f"INSERT INTO lemma(id, word, pos, source_id, source_version, source_ref) VALUES (1,'talo','noun',{P})")
    c.execute(f"INSERT INTO lemma(id, word, pos, source_id, source_version, source_ref) VALUES (2,'kuusi','noun',{P})")
    c.execute(f"INSERT INTO lemma(id, word, pos, source_id, source_version, source_ref) VALUES (3,'kuusi','num',{P})")
    c.execute(f"INSERT INTO sense(id, lemma_id, gloss_en, \"order\", source_id, source_version, source_ref) VALUES (10,1,'house (building)',0,{P})")
    c.execute(f"INSERT INTO sense(id, lemma_id, gloss_en, \"order\", source_id, source_version, source_ref) VALUES (11,1,'firm, company',1,{P})")
    c.execute("INSERT INTO dewikt_pair(fi,de,de_gender,pos,direction,source_id,source_version,source_ref) VALUES ('talo','Haus','n','noun','de_entry','dewikt','d','https://de.wiktionary.org/wiki/Haus')")
    c.execute("INSERT INTO apertium_pair(fi,de,de_gender,pos,direction,source_id,source_version,source_ref) VALUES ('kuusi','Tanne','f','noun','both','apertium','a','x.dix:5')")
    c.execute("INSERT INTO apertium_pair(fi,de,pos,direction,source_id,source_version,source_ref) VALUES ('kuusi','sechs','num','both','apertium','a','x.dix:6')")
    c.execute("INSERT INTO apertium_pair(fi,de,pos,direction,source_id,source_version,source_ref) VALUES ('talo','haus','noun','both','apertium','a','x.dix:7')")
    c.execute("INSERT INTO fiwikt_translation(entry_key,path,word,pos,de_term,source_id,source_version,source_ref) VALUES ('e','dbnary','talo','noun','Haus Gebäude','fiwikt','f','t1')")
    c.execute("INSERT INTO fiwikt_translation(entry_key,path,word,pos,de_term,source_id,source_version,source_ref) VALUES ('e','dump','talo','noun','Haus','fiwikt_dump','f','t2')")
    c.execute("INSERT INTO fiwikt_translation(entry_key,path,word,pos,de_term,source_id,source_version,source_ref) VALUES ('e','dump','talo','noun','Gebäude','fiwikt_dump','f','t3')")
    c.execute("INSERT INTO pivot_table(en_word,en_pos,table_sense,n_en_senses,fi_json,de_json,source_id,source_version,source_ref) VALUES ('house','noun','human abode',1,?,?,'enwikt','e','en:1')",
              (json.dumps([{"word": "talo", "tags": []}]), json.dumps([{"word": "Haus", "tags": ["neuter"]}])))
    yield c


def test_merge(con, tmp_path):
    ov = tmp_path / "o.yaml"
    ov.write_text("remove:\n  - {fi: kuusi, de: Tanne, reason: test}\ndowngrade: []\n")
    enabled = {"enwikt", "dewikt", "fiwikt", "fiwikt_dump", "apertium", "wikidata"}
    stats = merge(con, CFG, ov, enabled)
    assert stats["dbnary_glued_terms_dropped"] == 1
    rows = {(r[0], r[1]): r[2:] for r in con.execute(
        "SELECT lemma_id, de_term, origin, confidence, sense_id, evidence_json, de_gender FROM translation_de")}
    origin, conf, sense_id, evj, gender = rows[(1, "Haus")]
    assert origin == "dewikt_direct" and gender == "n" and sense_id == 10
    srcs = {e["source_id"] for e in json.loads(evj)}
    assert srcs == {"dewikt", "fiwikt_dump", "enwikt", "apertium"}   # 'haus' merged into 'Haus'
    assert (1, "haus") not in rows
    assert rows[(2, "Tanne")][1] == 0.0                 # removed by override, kept for traceability
    assert (3, "sechs") in rows                         # numeral lemma by part of speech
    assert all(r[0] for r in con.execute("SELECT source_id FROM translation_de"))


def test_provenance_report(con, tmp_path):
    from saksasto.provenance import write_provenance_report

    merge(con, CFG, tmp_path / "none.yaml", {"enwikt", "dewikt", "fiwikt", "fiwikt_dump", "apertium"})
    p = write_provenance_report(con, CFG, {"x": 1}, path=tmp_path / "prov.md")
    text = p.read_text()
    assert "| `apertium` |" in text and "erst" in text


def test_glued_dbnary_term_with_finnish_qualifier_dropped(con, tmp_path):
    con.execute("INSERT INTO fiwikt_translation(entry_key,path,word,pos,de_term,source_id,source_version,source_ref) VALUES ('e','dbnary','talo','noun','Haus ajoneuvo','fiwikt','f','t9')")
    con.execute("INSERT INTO fiwikt_translation(entry_key,path,word,pos,de_term,source_id,source_version,source_ref) VALUES ('e','dbnary','talo','noun','Rad fahren','fiwikt','f','t10')")
    con.execute("INSERT INTO fiwikt_translation(entry_key,path,word,pos,de_term,source_id,source_version,source_ref) VALUES ('e','dump','talo','noun','Rad fahren','fiwikt_dump','f','t11')")
    stats = merge(con, CFG, tmp_path / "none.yaml", {"dewikt", "fiwikt", "fiwikt_dump"})
    terms = {r[0] for r in con.execute("SELECT de_term FROM translation_de")}
    assert "Haus ajoneuvo" not in terms and "Haus Gebäude" not in terms
    assert "Rad fahren" in terms
    assert stats["dbnary_glued_terms_dropped"] == 2


def test_qualifier_is_split_off(con, tmp_path):
    con.execute("INSERT INTO dewikt_pair(fi,de,pos,direction,source_id,source_version,source_ref) VALUES ('talo','(großes) Gebäude','noun','de_entry','dewikt','d','r')")
    merge(con, CFG, tmp_path / "none.yaml", {"dewikt"})
    row = con.execute("SELECT de_term, evidence_json FROM translation_de WHERE de_term='Gebäude'").fetchone()
    assert row and "(großes) Gebäude" in row[1]


def test_dbnary_fragment_of_multiword_dropped(con, tmp_path):
    for path, sid, term in [("dbnary", "fiwikt", "Reklame"), ("dbnary", "fiwikt", "machen"),
                            ("dump", "fiwikt_dump", "Reklame machen")]:
        con.execute("INSERT INTO fiwikt_translation(entry_key,path,word,pos,de_term,source_id,source_version,source_ref)"
                    " VALUES ('e',?,'talo','noun',?,?,'v','r')", (path, term, sid))
    stats = merge(con, CFG, tmp_path / "none.yaml", {"fiwikt", "fiwikt_dump"})
    terms = {r[0] for r in con.execute("SELECT de_term FROM translation_de")}
    assert "Reklame machen" in terms and "Reklame" not in terms and "machen" not in terms
    assert stats["dbnary_fragment_dropped"] == 2

"""Offline tests for newest-version discovery, config rewriting and regression limits."""

import json

from saksasto.checks import edition_key, regression_errors
from saksasto.fetch import prune_manifest
from saksasto.latest import (
    APERTIUM_API, DBNARY_DIR, FIWIKT_DUMPS, WIKIDATA_ENTITIES,
    apply_changes, articles_dump_done, dump_dirs, find_changes, latest_dbnary,
)

CFG_TEXT = """sources:
  fiwikt:
    version: "dbnary-2026-12-01 (fiwiktionary dump 20261201)"
    wiktionary_dump_version: "20261201"
    files:
      - url: https://kaiko.getalp.org/static/ontolex/fi/fi_dbnary_ontolex_2026-12-01.ttl.bz2
        path: data/raw/fiwikt/fi_dbnary_ontolex_2026-12-01.ttl.bz2
  fiwikt_dump:
    version: "20261201"
    files:
      - url: https://dumps.wikimedia.org/fiwiktionary/20261201/fiwiktionary-20261201-pages-articles.xml.bz2
        sha1: aaa
  wikidata:
    version: "20261209"
    files:
      - url: https://dumps.wikimedia.org/wikidatawiki/entities/20261209/wikidata-20261209-lexemes.json.bz2
  apertium:
    git_commit: 1111111111111111111111111111111111111111
    files:
      - url: https://raw.githubusercontent.com/apertium/apertium-fin-deu/1111111111111111111111111111111111111111/COPYING

# untouched
licenses:
  note: "20261201 must stay"
"""


def _cfg():
    import yaml
    return yaml.safe_load(CFG_TEXT)


def _listing(*names):
    return "".join(f'<a href="{n}">{n}</a>' for n in names)


FAKE = {
    DBNARY_DIR: _listing(*(f"fi_dbnary_{k}_2027-03-01.ttl.bz2" for k in ("ontolex", "enhancement", "statistics")),
                         "fi_dbnary_ontolex_2027-04-01.ttl.bz2",  # incomplete release: ignored
                         "fi_dbnary_ontolex_2026-12-01.ttl.bz2"),
    FIWIKT_DUMPS: _listing("20261201/", "20270301/", "20270320/", "latest/"),
    FIWIKT_DUMPS + "20270320/dumpstatus.json": json.dumps({"jobs": {"articlesdump": {"status": "in-progress"}}}),
    FIWIKT_DUMPS + "20270301/dumpstatus.json": json.dumps({"jobs": {"articlesdump": {"status": "done", "files": {
        "fiwiktionary-20270301-pages-articles.xml.bz2": {"sha1": "bbb"}}}}}),
    WIKIDATA_ENTITIES: _listing("20261209/", "20270310/", "20270312/"),
    WIKIDATA_ENTITIES + "20270312/": _listing("wikidata-20270312-all.json.bz2"),
    WIKIDATA_ENTITIES + "20270310/": _listing("wikidata-20270310-lexemes.json.bz2"),
    APERTIUM_API: json.dumps({"sha": "2" * 40}),
}


def test_resolvers():
    assert latest_dbnary(FAKE[DBNARY_DIR]) == "2027-03-01"
    assert dump_dirs(FAKE[FIWIKT_DUMPS])[0] == "20270320"
    assert articles_dump_done(FAKE[FIWIKT_DUMPS + "20270320/dumpstatus.json"]) is None


def test_find_and_apply_changes():
    changes, notes = find_changes(_cfg(), get=FAKE.__getitem__)
    by = {c.source_id: c for c in changes}
    assert by["fiwikt"].new == "2027-03-01"
    assert by["fiwikt_dump"].new == "20270301"          # newest *finished* dump
    assert by["wikidata"].new == "20270310"             # newest dir that has the lexeme dump
    assert by["apertium"].new == "2" * 12
    text = apply_changes(CFG_TEXT, changes)
    assert "fi_dbnary_ontolex_2027-03-01.ttl.bz2" in text and "fiwiktionary dump 20270301" in text
    assert 'wiktionary_dump_version: "20270301"' in text
    assert "fiwiktionary/20270301/fiwiktionary-20270301" in text and "sha1: bbb" in text
    assert "wikidata-20270310-lexemes" in text and "2" * 40 in text
    assert '"20261201 must stay"' in text                # other blocks untouched


def test_no_changes_when_current():
    fake = dict(FAKE)
    fake[DBNARY_DIR] = _listing(*(f"fi_dbnary_{k}_2026-12-01.ttl.bz2" for k in ("ontolex", "enhancement", "statistics")))
    fake[FIWIKT_DUMPS] = _listing("20261201/")
    fake[WIKIDATA_ENTITIES] = _listing("20261209/")
    fake[APERTIUM_API] = json.dumps({"sha": "1" * 40})
    assert find_changes(_cfg(), get=fake.__getitem__)[0] == []


def test_prune_manifest():
    m = {"files": {"wikidata:old.bz2": {"source_id": "wikidata"}, "wikidata:new.bz2": {"source_id": "wikidata"},
                   "kotus:x.txt": {"source_id": "kotus"}}}
    assert prune_manifest(m, "wikidata", {"wikidata:new.bz2"}) == ["wikidata:old.bz2"]
    assert set(m["files"]) == {"wikidata:new.bz2", "kotus:x.txt"}


def test_regression_limits():
    limits = {"max_pct_drop_pp": 1.0, "pct_keys": ["top5000_with_translation_pct"],
              "max_rel_change": {"entries": 0.10}}
    prev = {"top5000_with_translation_pct": 98.2, "entries": 177920}
    assert regression_errors({"top5000_with_translation_pct": 97.5, "entries": 180000}, prev, limits) == []
    errs = regression_errors({"top5000_with_translation_pct": 96.0, "entries": 150000}, prev, limits)
    assert len(errs) == 2
    assert regression_errors({"entries": 1}, {}, limits) == []   # first run: nothing to compare
    assert edition_key("saksasto_fi-de_gpl_2027-03.zim") == "saksasto_fi-de_gpl.zim"

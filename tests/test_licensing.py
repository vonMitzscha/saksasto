import pytest

from sanasilta.config import enabled_sources, load_config
from sanasilta.licensing import (
    LicenseConflict,
    attribution_texts,
    license_file_tag,
    output_license,
)


@pytest.fixture
def cfg():
    return load_config()


def test_default_build_is_gpl(cfg):
    sids = enabled_sources(cfg)
    assert "apertium" in sids
    assert output_license(cfg, sids) == "GPL-3.0"
    assert license_file_tag(cfg, "GPL-3.0") == "gpl"


def test_without_apertium_is_ccbysa(cfg):
    sids = enabled_sources(cfg, ["apertium"])
    assert "apertium" not in sids
    assert output_license(cfg, sids) == "CC-BY-SA-4.0"
    assert license_file_tag(cfg, "CC-BY-SA-4.0") == "ccbysa"


def test_apertium_relicense_switches_output(cfg):
    import copy

    c = copy.deepcopy(cfg)
    c["sources"]["apertium"]["license"] = "CC-BY-SA-4.0"
    assert output_license(c, enabled_sources(c)) == "CC-BY-SA-4.0"


def test_unknown_license_conflicts(cfg):
    import copy

    c = copy.deepcopy(cfg)
    c["sources"]["kotus"]["license"] = "CC-BY-NC-4.0"
    with pytest.raises(LicenseConflict):
        output_license(c, enabled_sources(c))


def test_unknown_source_rejected(cfg):
    with pytest.raises(ValueError):
        enabled_sources(cfg, ["dictcc"])


def test_new_sources_do_not_change_licenses(cfg):
    sids = enabled_sources(cfg)
    for sid in ("fiwikt", "fiwikt_dump", "wikidata"):
        assert sid in sids
    assert cfg["sources"]["wikidata"]["license"] == "CC0-1.0"
    assert output_license(cfg, sids) == "GPL-3.0"
    assert output_license(cfg, enabled_sources(cfg, ["apertium"])) == "CC-BY-SA-4.0"


@pytest.mark.parametrize("sid", ["fiwikt", "fiwikt_dump", "wikidata"])
def test_new_sources_excludable(cfg, sid):
    assert sid not in enabled_sources(cfg, [sid])


def test_wikidata_can_be_disabled(cfg):
    import copy

    c = copy.deepcopy(cfg)
    c["sources"]["wikidata"]["enabled"] = False
    assert "wikidata" not in enabled_sources(c)


def test_attribution_both_editions(cfg):
    gpl = attribution_texts(cfg, enabled_sources(cfg), {})
    assert gpl["license"] == "GPL-3.0"
    assert "Corresponding Source" in gpl["outbound"]
    assert any("Pirinen" in s for s in gpl["sources"])
    cc = attribution_texts(cfg, enabled_sources(cfg, ["apertium"]), {})
    assert cc["license"] == "CC-BY-SA-4.0"
    assert not any("Pirinen" in s for s in cc["sources"])

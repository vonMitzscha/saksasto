import pytest

from saksasto.config import enabled_sources, load_config
from saksasto.licensing import (
    LicenseConflict,
    resolve_edition,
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
    assert resolve_edition(cfg, sids).license == "CC-BY-SA-4.0"
    assert license_file_tag(cfg, "CC-BY-SA-4.0") == "ccbysa"


def test_apertium_relicense_switches_output(cfg):
    import copy

    c = copy.deepcopy(cfg)
    c["sources"]["apertium"]["license"] = "CC-BY-SA-4.0"
    ed = resolve_edition(c, enabled_sources(c))
    assert ed.license == "CC-BY-SA-4.0" and ed.auto_excluded == ["omorfi"]


def test_unknown_license_conflicts(cfg):
    import copy

    c = copy.deepcopy(cfg)
    c["sources"]["dewikt"]["license"] = "CC-BY-NC-4.0"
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
    assert resolve_edition(cfg, enabled_sources(cfg, ["apertium"])).license == "CC-BY-SA-4.0"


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


def test_kotus_lgpl_only_in_gpl_edition(cfg):
    import copy

    cfg = copy.deepcopy(cfg)
    cfg["sources"]["kotus"]["license"] = "LGPL"   # interim rule, kept switchable
    gpl = resolve_edition(cfg, enabled_sources(cfg))
    assert gpl.license == "GPL-3.0" and "kotus" in gpl.sources and gpl.auto_excluded == []
    cc = resolve_edition(cfg, enabled_sources(cfg, ["apertium"]))
    assert cc.license == "CC-BY-SA-4.0"
    assert "kotus" not in cc.sources and set(cc.auto_excluded) == {"kotus", "omorfi"}


def test_kotus_cc_by_would_return_to_both(cfg):
    import copy

    c = copy.deepcopy(cfg)
    c["sources"]["kotus"]["license"] = "CC-BY-4.0"
    assert "kotus" in resolve_edition(c, enabled_sources(c, ["apertium"])).sources


def test_unlicensed_source_is_rejected(cfg):
    import copy

    c = copy.deepcopy(cfg)
    c["sources"]["ses"]["license"] = "UNLICENSED"
    with pytest.raises(LicenseConflict):
        output_license(c, ["ses"])


def test_kotus_cc_by_in_both_editions(cfg):
    assert cfg["sources"]["kotus"]["license"] == "CC-BY-4.0"
    assert "kotus" in resolve_edition(cfg, enabled_sources(cfg, ["apertium"])).sources


def test_ses_licensed_but_disabled(cfg):
    for sid in ("ses", "ses_ssa_de"):
        assert cfg["sources"][sid]["license"] == "CC-BY-4.0"
        assert sid not in enabled_sources(cfg)


def test_attribution_cc_edition_drops_kotus(cfg):
    import copy

    cfg = copy.deepcopy(cfg)
    cfg["sources"]["kotus"]["license"] = "LGPL"
    cc = attribution_texts(cfg, enabled_sources(cfg, ["apertium"]), {})
    assert set(cc["auto_excluded"]) == {"kotus", "omorfi"}
    assert not any("Kotus" in s for s in cc["sources"])


def test_omorfi_gpl_only_in_gpl_edition(cfg):
    assert "omorfi" in resolve_edition(cfg, enabled_sources(cfg)).sources
    cc = resolve_edition(cfg, enabled_sources(cfg, ["apertium"]))
    assert "omorfi" in cc.auto_excluded and cc.license == "CC-BY-SA-4.0"

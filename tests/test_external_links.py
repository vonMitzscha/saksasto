import copy

from sanasilta.config import load_config
from sanasilta.external_links import kielitoimisto_link


def test_kielitoimisto_link_default_on_and_encoded():
    cfg = load_config()
    label, url = kielitoimisto_link(cfg, "käydä kauppaa")
    assert label == "Kielitoimiston sanakirja (online)"
    assert url == "https://www.kielitoimistonsanakirja.fi/#/k%C3%A4yd%C3%A4%20kauppaa"


def test_kielitoimisto_link_can_be_disabled():
    cfg = copy.deepcopy(load_config())
    cfg["external_links"]["kielitoimisto"]["enabled"] = False
    assert kielitoimisto_link(cfg, "talo") is None

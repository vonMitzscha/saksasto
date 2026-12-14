"""Product page: texts from site/content.yaml, placeholders, inline markup, full render."""

import yaml

from saksasto.config import load_config
from saksasto.onepage import CONTENT, build_site, fill, inline, round_count, round_mb


def test_fill_placeholders():
    vals = {"words": "rund 178 000", "size_gpl": ""}
    assert fill({"a": ["für {words} Wörter"]}, vals) == {"a": ["für rund 178 000 Wörter"]}
    assert fill("Laden · {size_gpl}", vals) == "Laden"              # empty size: no dangling dot
    assert fill("{unknown} bleibt", vals) == "{unknown} bleibt"      # typo stays visible


def test_inline_escapes_and_links():
    out = str(inline("a <b> & [kiwix.org](https://kiwix.org/)\nzwei"))
    assert "&lt;b&gt;" in out and "&amp;" in out
    assert '<a href="https://kiwix.org/">kiwix.org</a>' in out and "<br>" in out


def test_rounding():
    assert round_count(177921) == "rund 178\u202f000"   # narrow no-break space
    assert round_count(4283955) == "über 4,2 Millionen"
    assert round_mb(316.99) == "ca. 320 MB" and round_mb(None) == ""


def test_content_file_complete():
    c = yaml.safe_load(CONTENT.read_text(encoding="utf-8"))
    for key in ("meta", "hero", "tour", "features", "download", "steps", "sources", "footer"):
        assert key in c, key
    for step in c["tour"]:
        assert {"screen", "alt", "eyebrow", "title", "text"} <= set(step)


def test_build_site_uses_content(tmp_path):
    index = build_site(load_config(), tmp_path / "site")
    page = index.read_text(encoding="utf-8")
    c = yaml.safe_load(CONTENT.read_text(encoding="utf-8"))
    assert c["hero"]["button_download"] in page
    assert all(s["title"] in page for s in c["tour"])
    assert "{" not in page.split("<body", 1)[1].split("<script", 1)[0]   # no unfilled placeholder
    assert "releases/latest/download/saksasto_fi-de_gpl.zim" in page
    for f in ("style.css", "tour.js", "icon.png", "fonts/HovdenStitch-Regular.woff2"):
        assert (tmp_path / "site" / f).exists(), f

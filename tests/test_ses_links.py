import pytest

from sanasilta.paths import PROJECT_ROOT
from sanasilta.ses_links import load_ses_links


def test_shipped_file_is_empty():
    assert load_ses_links(PROJECT_ROOT / "data" / "ses_links.yaml") == {}


def test_rejects_foreign_urls(tmp_path):
    f = tmp_path / "l.yaml"
    f.write_text("ostaa: https://example.com/x\n")
    with pytest.raises(ValueError):
        load_ses_links(f)

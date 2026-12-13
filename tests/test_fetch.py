from sanasilta.fetch import manifest_key, source_version


def test_manifest_key():
    assert manifest_key("kotus", "data/raw/kotus/x.txt") == "kotus:x.txt"


def test_source_version_joins_files():
    m = {"files": {
        "enwikt:a": {"source_id": "enwikt", "version": "v1", "sha256": "0" * 64},
        "enwikt:b": {"source_id": "enwikt", "version": "v2", "sha256": "1" * 64},
        "kotus:c": {"source_id": "kotus", "version": None, "sha256": "abcdef1234567890" + "0" * 48},
    }}
    assert source_version(m, "enwikt") == "v1+v2"
    assert source_version(m, "kotus") == "abcdef123456"
    assert source_version(m, "dewikt") == "unknown"

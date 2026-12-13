"""Outbound links on entry pages (links only; nothing is fetched)."""

from __future__ import annotations

from typing import Any
from urllib.parse import quote


def kielitoimisto_link(cfg: dict[str, Any], lemma: str) -> tuple[str, str] | None:
    c = cfg.get("external_links", {}).get("kielitoimisto", {})
    if not c.get("enabled", False):
        return None
    return c["label"], c["url_template"].format(lemma=quote(lemma, safe=""))

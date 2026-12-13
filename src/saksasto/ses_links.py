"""Hand-maintained SES links (data/ses_links.yaml): lemma -> URL. Only kaino.kotus.fi/ses URLs."""

from __future__ import annotations

from pathlib import Path

import yaml

ALLOWED_PREFIX = "https://kaino.kotus.fi/ses/"


def load_ses_links(path: Path) -> dict[str, str]:
    if not path.exists():
        return {}
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    bad = {k: v for k, v in data.items() if not str(v).startswith(ALLOWED_PREFIX)}
    if bad:
        raise ValueError(f"ses_links: URLs must start with {ALLOWED_PREFIX}: {bad}")
    return {str(k): str(v) for k, v in data.items()}

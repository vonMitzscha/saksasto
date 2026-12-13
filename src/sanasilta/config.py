"""Configuration loading."""

from functools import lru_cache
from typing import Any

import yaml

from .paths import CONFIG_PATH


@lru_cache(maxsize=1)
def load_config() -> dict[str, Any]:
    with CONFIG_PATH.open(encoding="utf-8") as f:
        return yaml.safe_load(f)


def enabled_sources(cfg: dict[str, Any], exclude: list[str] | None = None) -> list[str]:
    """Source IDs that are enabled in config and not excluded on the command line."""
    exclude = set(exclude or [])
    unknown = exclude - set(cfg["sources"])
    if unknown:
        raise ValueError(f"unknown source id(s): {', '.join(sorted(unknown))}")
    return [
        sid
        for sid, s in cfg["sources"].items()
        if s.get("enabled", True) and sid not in exclude
    ]

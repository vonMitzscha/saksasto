"""Derive the output license from the set of included sources (never set by hand)."""

from dataclasses import dataclass, field
from typing import Any


class LicenseConflict(Exception):
    """Raised when the included sources admit no common outbound license."""


@dataclass
class Edition:
    license: str
    sources: list[str]
    auto_excluded: list[str] = field(default_factory=list)


def _outbound(cfg: dict[str, Any], sid: str) -> set[str]:
    lic = cfg["sources"][sid]["license"]
    try:
        return set(cfg["licenses"]["compatible_outbound"][lic])
    except KeyError as e:
        raise LicenseConflict(f"source {sid}: no compatibility rule for license {lic}") from e


def output_license(cfg: dict[str, Any], source_ids: list[str]) -> str:
    allowed: set[str] | None = None
    for sid in source_ids:
        out = _outbound(cfg, sid)
        allowed = out if allowed is None else allowed & out
    if not allowed:
        raise LicenseConflict(f"no common outbound license for sources {source_ids}")
    for lic in cfg["licenses"]["preference"]:
        if lic in allowed:
            return lic
    raise LicenseConflict(f"none of {sorted(allowed)} is listed in licenses.preference")


def resolve_edition(cfg: dict[str, Any], source_ids: list[str]) -> Edition:
    """License is decided by the sources that are not auto-excludable; auto-excludable sources
    (e.g. kotus under LGPL) are then kept only if they are compatible with that license."""
    core = [s for s in source_ids if not cfg["sources"][s].get("auto_exclude_if_incompatible")]
    flexible = [s for s in source_ids if s not in core]
    lic = output_license(cfg, core) if core else output_license(cfg, source_ids)
    kept = [s for s in flexible if lic in _outbound(cfg, s)]
    dropped = [s for s in flexible if s not in kept]
    included = [s for s in source_ids if s in core or s in kept]
    return Edition(lic, included, dropped)


def license_file_tag(cfg: dict[str, Any], license_id: str) -> str:
    return cfg["licenses"]["info"][license_id]["file_tag"]


def attribution_texts(
    cfg: dict[str, Any], source_ids: list[str], versions: dict[str, str]
) -> dict[str, Any]:
    """Assemble the attribution block for the license page (after auto-exclusion)."""
    att = cfg["attribution"]
    ed = resolve_edition(cfg, source_ids)
    location = cfg["project"].get("source_package_url") or att["source_location_default"]
    if cfg["project"].get("source_package_url"):
        location = f"erhältlich unter {location}"
    return {
        "license": ed.license,
        "auto_excluded": ed.auto_excluded,
        "common": att["common"].strip(),
        "sources": [
            att["per_source"][sid].format(version=versions.get(sid, "unbekannt"))
            for sid in ed.sources
            if sid in att["per_source"]
        ],
        "outbound": att["outbound"][ed.license].format(source_location=location),
    }

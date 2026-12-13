"""Derive the output license from the set of included sources (never set by hand)."""

from typing import Any


class LicenseConflict(Exception):
    """Raised when the included sources admit no common outbound license."""


def output_license(cfg: dict[str, Any], source_ids: list[str]) -> str:
    rules = cfg["licenses"]
    allowed: set[str] | None = None
    for sid in source_ids:
        lic = cfg["sources"][sid]["license"]
        try:
            outbound = set(rules["compatible_outbound"][lic])
        except KeyError as e:
            raise LicenseConflict(f"source {sid}: no compatibility rule for license {lic}") from e
        allowed = outbound if allowed is None else allowed & outbound
    if not allowed:
        raise LicenseConflict(f"no common outbound license for sources {source_ids}")
    for lic in rules["preference"]:
        if lic in allowed:
            return lic
    raise LicenseConflict(f"none of {sorted(allowed)} is listed in licenses.preference")


def license_file_tag(cfg: dict[str, Any], license_id: str) -> str:
    return cfg["licenses"]["info"][license_id]["file_tag"]


def attribution_texts(
    cfg: dict[str, Any], source_ids: list[str], versions: dict[str, str]
) -> dict[str, Any]:
    """Assemble the attribution block for the license page."""
    att = cfg["attribution"]
    lic = output_license(cfg, source_ids)
    location = cfg["project"].get("source_package_url") or att["source_location_default"]
    if cfg["project"].get("source_package_url"):
        location = f"erhältlich unter {location}"
    return {
        "license": lic,
        "common": att["common"].strip(),
        "sources": [
            att["per_source"][sid].format(version=versions.get(sid, "unbekannt"))
            for sid in source_ids
            if sid in att["per_source"]
        ],
        "outbound": att["outbound"][lic].format(source_location=location),
    }

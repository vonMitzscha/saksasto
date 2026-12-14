"""Download sources into data/raw/ (resumable) and record them in MANIFEST.json."""

from __future__ import annotations

import hashlib
import json
import urllib.error
import urllib.request
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from rich.progress import (
    BarColumn,
    DownloadColumn,
    Progress,
    TextColumn,
    TimeRemainingColumn,
    TransferSpeedColumn,
)

from .paths import MANIFEST_PATH, PROJECT_ROOT, resolve

USER_AGENT = "saksasto-build/0.1 (offline dictionary builder; python-urllib)"
CHUNK = 1 << 20


@dataclass
class FetchResult:
    key: str
    status: str  # downloaded | cached | missing_manual | error
    detail: str = ""


def manifest_key(source_id: str, path: str) -> str:
    return f"{source_id}:{Path(path).name}"


def load_manifest() -> dict[str, Any]:
    if MANIFEST_PATH.exists():
        return json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    return {"files": {}}


def save_manifest(manifest: dict[str, Any], updated_key: str | None = None) -> None:
    """Write the manifest. With updated_key, re-read the file first and merge only that
    entry, so concurrent fetch runs for different sources do not drop each other's entries."""
    MANIFEST_PATH.parent.mkdir(parents=True, exist_ok=True)
    if updated_key is not None:
        on_disk = load_manifest()
        on_disk["files"][updated_key] = manifest["files"][updated_key]
        manifest = on_disk
    manifest["files"] = dict(sorted(manifest["files"].items()))
    tmp = MANIFEST_PATH.with_suffix(".json.tmp")
    tmp.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    tmp.replace(MANIFEST_PATH)


def file_hash(path: Path, algo: str = "sha256") -> str:
    h = hashlib.new(algo)
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(CHUNK), b""):
            h.update(chunk)
    return h.hexdigest()


def _head(url: str) -> dict[str, str]:
    req = urllib.request.Request(url, method="HEAD", headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=60) as r:
        return {k.lower(): v for k, v in r.headers.items()}


def _download(url: str, dest: Path, progress: Progress) -> dict[str, str]:
    """Download url to dest, resuming from dest.part if present."""
    part = dest.with_name(dest.name + ".part")
    dest.parent.mkdir(parents=True, exist_ok=True)
    headers = _head(url)
    total = int(headers.get("content-length", 0)) or None
    start = part.stat().st_size if part.exists() else 0
    if total is not None and start > total:
        part.unlink()
        start = 0
    req_headers = {"User-Agent": USER_AGENT}
    if start:
        req_headers["Range"] = f"bytes={start}-"
    task = progress.add_task(dest.name, total=total, completed=start)
    req = urllib.request.Request(url, headers=req_headers)
    with urllib.request.urlopen(req, timeout=120) as r:
        mode = "ab" if start and r.status == 206 else "wb"
        if mode == "wb":
            progress.update(task, completed=0)
        with part.open(mode) as f:
            for chunk in iter(lambda: r.read(CHUNK), b""):
                f.write(chunk)
                progress.advance(task, len(chunk))
    if total is not None and part.stat().st_size != total:
        raise IOError(f"size mismatch: got {part.stat().st_size}, expected {total}")
    part.replace(dest)
    return headers


LICENSE_FILES = {"COPYING", "LICENSE", "LICENSE.txt", "AUTHORS"}


def _unversioned(src: dict[str, Any], spec: dict[str, Any]) -> bool:
    """URL always points to the newest data (kaikki.org): no version, commit or checksum pinned."""
    return not (spec.get("manual") or spec.get("sha1") or spec.get("sha256")
                or src.get("version") or src.get("git_commit"))


def prune_manifest(manifest: dict[str, Any], sid: str, keep_keys: set[str]) -> list[str]:
    """Drop manifest entries of a source whose files are no longer configured (older versions)."""
    stale = [k for k, f in manifest["files"].items() if f["source_id"] == sid and k not in keep_keys]
    for k in stale:
        del manifest["files"][k]
    return stale


def fetch_all(cfg: dict[str, Any], source_ids: list[str], force: bool = False,
              refresh: bool = False) -> list[FetchResult]:
    """refresh=True: re-download unversioned files whose Last-Modified/size changed upstream."""
    manifest = load_manifest()
    results: list[FetchResult] = []
    progress = Progress(
        TextColumn("{task.description}"),
        BarColumn(),
        DownloadColumn(),
        TransferSpeedColumn(),
        TimeRemainingColumn(),
    )
    with progress:
        for sid in source_ids:
            src = cfg["sources"][sid]
            keys = {manifest_key(sid, s["path"]) for s in src.get("files", [])}
            stale = prune_manifest(manifest, sid, keys)
            if stale:
                MANIFEST_PATH.parent.mkdir(parents=True, exist_ok=True)
                save_manifest(manifest)
                results.append(FetchResult(f"{sid}:*", "pruned", ", ".join(stale)))
            for spec in src.get("files", []):
                key = manifest_key(sid, spec["path"])
                dest = resolve(spec["path"])
                entry = manifest["files"].get(key)
                try:
                    redo = force
                    if refresh and entry and dest.exists() and _unversioned(src, spec):
                        h = _head(spec["url"])
                        if (h.get("last-modified") != entry.get("last_modified")
                                or int(h.get("content-length", entry["size"])) != entry["size"]):
                            dest.unlink()
                            redo = True
                    if dest.exists() and entry and not redo:
                        if dest.stat().st_size == entry["size"] and file_hash(dest) == entry["sha256"]:
                            results.append(FetchResult(key, "cached"))
                            continue
                    headers: dict[str, str] = {}
                    if not dest.exists() or redo:
                        if spec.get("manual"):
                            results.append(
                                FetchResult(key, "missing_manual", f"place file at {spec['path']} (download: {spec['url']})")
                            )
                            continue
                        headers = _download(spec["url"], dest, progress)
                        status = "downloaded"
                    else:
                        status = "cached"  # present (e.g. placed manually) but not yet in manifest
                    sha256 = file_hash(dest)
                    if spec.get("sha1") and file_hash(dest, "sha1") != spec["sha1"]:
                        raise IOError("sha1 mismatch against published checksum")
                    if spec.get("sha256") and sha256 != spec["sha256"]:
                        raise IOError("sha256 mismatch against expected checksum")
                    manifest["files"][key] = {
                        "source_id": sid,
                        "url": spec["url"],
                        "path": str(dest.relative_to(PROJECT_ROOT)),
                        "size": dest.stat().st_size,
                        "sha256": sha256,
                        "fetched_at": (entry or {}).get("fetched_at")
                        if status == "cached" and entry
                        else datetime.now(timezone.utc).isoformat(timespec="seconds"),
                        "last_modified": headers.get("last-modified", (entry or {}).get("last_modified")),
                        "version": spec.get("version")
                        or src.get("version")
                        or src.get("git_commit")
                        or headers.get("last-modified", (entry or {}).get("last_modified")),
                        "license": src["license"],
                        "rights_holder": src["rights_holder"],
                        "manual": bool(spec.get("manual")),
                    }
                    save_manifest(manifest, updated_key=key)
                    if (entry and dest.name in LICENSE_FILES and entry["sha256"] != sha256):
                        # H1: upstream licence/rights holders changed -> stop for a human check
                        results.append(FetchResult(key, "license_changed",
                                                   "licence/authors file changed upstream – review docs/LICENSES.md"))
                        continue
                    results.append(FetchResult(key, status))
                except (urllib.error.URLError, IOError, OSError) as e:
                    results.append(FetchResult(key, "error", str(e)))
    return results


def fetch_license_texts(cfg: dict[str, Any]) -> list[FetchResult]:
    """Licence texts are not data sources; they are fetched like files and listed under 'licenses'."""
    manifest = load_manifest()
    out = []
    with Progress(TextColumn("{task.description}"), BarColumn(), DownloadColumn()) as progress:
        for lic, spec in cfg.get("license_texts", {}).items():
            if "url" not in spec:
                continue
            dest = resolve(spec["path"])
            key = f"licenses:{dest.name}"
            if not dest.exists():
                _download(spec["url"], dest, progress)
                out.append(FetchResult(key, "downloaded"))
            else:
                out.append(FetchResult(key, "cached"))
            manifest["files"][key] = {"source_id": "licenses", "url": spec["url"],
                                      "path": str(dest.relative_to(PROJECT_ROOT)), "size": dest.stat().st_size,
                                      "sha256": file_hash(dest), "fetched_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                                      "last_modified": None, "version": lic, "license": "CC0-1.0 (licence text)",
                                      "rights_holder": "Creative Commons", "manual": False}
            save_manifest(manifest, updated_key=key)
    return out


def source_version(manifest: dict[str, Any], source_id: str) -> str:
    """Manifest-derived version string for a source (used as source_version in the DB)."""
    vs = sorted(
        {f["version"] or f["sha256"][:12] for f in manifest["files"].values() if f["source_id"] == source_id}
    )
    return "+".join(vs) if vs else "unknown"

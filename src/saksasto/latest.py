"""Find the newest published version of each dated source and rewrite config.yaml in place.

Only the version tokens inside a source's block are replaced (dates, commit hashes, checksums),
so comments and layout of config.yaml stay intact. The result is a list of changes that the
update workflow shows in the approval issue.
"""

from __future__ import annotations

import json
import re
import urllib.request
from dataclasses import dataclass
from typing import Callable

from .fetch import USER_AGENT
from .paths import CONFIG_PATH

DBNARY_DIR = "https://kaiko.getalp.org/static/ontolex/fi/"
FIWIKT_DUMPS = "https://dumps.wikimedia.org/fiwiktionary/"
WIKIDATA_ENTITIES = "https://dumps.wikimedia.org/wikidatawiki/entities/"
APERTIUM_API = "https://api.github.com/repos/apertium/apertium-fin-deu/commits/HEAD"


@dataclass
class Change:
    source_id: str
    old: str
    new: str
    replacements: dict[str, str]  # old token -> new token (within the source block)


def _get(url: str) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read().decode("utf-8")


def _hrefs(listing: str) -> list[str]:
    return re.findall(r'href="([^"]+)"', listing)


# --- resolvers: pure functions over fetched text, so they can be tested offline -------------

def latest_dbnary(listing: str) -> str | None:
    """Newest date for which all three DBnary files (ontolex, enhancement, statistics) exist."""
    dates: dict[str, set[str]] = {}
    for h in _hrefs(listing):
        m = re.fullmatch(r"fi_dbnary_(ontolex|enhancement|statistics)_(\d{4}-\d{2}-\d{2})\.ttl\.bz2", h)
        if m:
            dates.setdefault(m.group(2), set()).add(m.group(1))
    full = [d for d, kinds in dates.items() if len(kinds) == 3]
    return max(full) if full else None


def dump_dirs(listing: str) -> list[str]:
    """Dated dump directories (YYYYMMDD/), newest first."""
    return sorted({h.rstrip("/") for h in _hrefs(listing) if re.fullmatch(r"\d{8}/", h)}, reverse=True)


def articles_dump_done(status_json: str) -> tuple[str, str] | None:
    """(file name, sha1) of the finished pages-articles dump, else None."""
    job = json.loads(status_json).get("jobs", {}).get("articlesdump", {})
    if job.get("status") != "done":
        return None
    for name, f in job.get("files", {}).items():
        if name.endswith("-pages-articles.xml.bz2"):
            return name, f["sha1"]
    return None


def has_lexemes(listing: str, d: str) -> bool:
    return f"wikidata-{d}-lexemes.json.bz2" in _hrefs(listing)


# --- per-source update -------------------------------------------------------------------

def _src_block(text: str, sid: str) -> tuple[int, int]:
    m = re.search(rf"^  {re.escape(sid)}:\n", text, re.M)
    if not m:
        raise KeyError(sid)
    nxt = re.search(r"^(  [A-Za-z0-9_]+:\n|\S)", text[m.end():], re.M)
    return m.start(), m.end() + (nxt.start() if nxt else len(text) - m.end())


def apply_changes(text: str, changes: list[Change]) -> str:
    for c in changes:
        a, b = _src_block(text, c.source_id)
        block = text[a:b]
        for old, new in c.replacements.items():
            block = block.replace(old, new)
        text = text[:a] + block + text[b:]
    return text


def find_changes(cfg: dict, get: Callable[[str], str] = _get) -> tuple[list[Change], list[str]]:
    """Compare config with the newest upstream versions. Returns (changes, notes)."""
    changes: list[Change] = []
    notes: list[str] = []
    src = cfg["sources"]

    # fi.wiktionary via DBnary (dates YYYY-MM-DD; based on the fiwiktionary dump of the same day)
    if src.get("fiwikt", {}).get("files"):
        cur = re.search(r"_(\d{4}-\d{2}-\d{2})\.ttl", src["fiwikt"]["files"][0]["url"]).group(1)
        new = latest_dbnary(get(DBNARY_DIR))
        if new and new > cur:
            changes.append(Change("fiwikt", cur, new, {cur: new, cur.replace("-", ""): new.replace("-", "")}))
        elif not new:
            notes.append("fiwikt: no complete DBnary release found")

    # fi.wiktionary Wikimedia dump (only finished dumps; published sha1 is checked on download)
    if src.get("fiwikt_dump", {}).get("files"):
        spec = src["fiwikt_dump"]["files"][0]
        cur = str(src["fiwikt_dump"]["version"])
        for d in dump_dirs(get(FIWIKT_DUMPS)):
            if d <= cur:
                break
            try:
                done = articles_dump_done(get(f"{FIWIKT_DUMPS}{d}/dumpstatus.json"))
            except Exception:  # noqa: BLE001 – a half-published dump has no status yet
                done = None
            if done:
                changes.append(Change("fiwikt_dump", cur, d, {cur: d, spec["sha1"]: done[1]}))
                break

    # Wikidata lexemes (weekly dumps; take the newest directory that has the JSON lexeme dump)
    if src.get("wikidata", {}).get("files") and src["wikidata"].get("enabled", True):
        cur = str(src["wikidata"]["version"])
        for d in dump_dirs(get(WIKIDATA_ENTITIES)):
            if d <= cur:
                break
            if has_lexemes(get(f"{WIKIDATA_ENTITIES}{d}/"), d):
                changes.append(Change("wikidata", cur, d, {cur: d}))
                break

    # Apertium: newest commit on the default branch (licence files are re-checked after fetch)
    if src.get("apertium", {}).get("git_commit"):
        cur = str(src["apertium"]["git_commit"])
        new = json.loads(get(APERTIUM_API))["sha"]
        if new != cur:
            changes.append(Change("apertium", cur[:12], new[:12], {cur: new}))

    # kaikki.org (enwikt, dewikt) has unversioned URLs: refreshed by `fetch --refresh`.
    # Omorfi stays pinned (release model, changes rarely); Kotus is a manual file in the repo.
    return changes, notes


def update_config(changes: list[Change]) -> None:
    text = CONFIG_PATH.read_text(encoding="utf-8")
    CONFIG_PATH.write_text(apply_changes(text, changes), encoding="utf-8")

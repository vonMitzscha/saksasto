"""Write the ZIM file with python-libzim: entries, choice pages, redirects, metadata, indexes."""

from __future__ import annotations

import struct
import subprocess
import time
import zlib
from datetime import date
from pathlib import Path
from typing import Any

from libzim.writer import Creator, Hint, Item, StringProvider

from .paths import PROJECT_ROOT
from .site import Site, style_css


class PageItem(Item):
    def __init__(self, path: str, title: str, content: str | bytes, mimetype: str = "text/html",
                 front: bool = True):
        super().__init__()
        self._p, self._t, self._c, self._m, self._f = path, title, content, mimetype, front

    def get_path(self): return self._p
    def get_title(self): return self._t
    def get_mimetype(self): return self._m
    def get_contentprovider(self):
        return StringProvider(self._c if isinstance(self._c, str) else self._c.decode("utf-8"))
    def get_hints(self): return {Hint.FRONT_ARTICLE: self._f, Hint.COMPRESS: True}


def icon_png(size: int = 48) -> bytes:
    """Simple generated icon (no external asset): two blue bars forming a bridge on white."""
    def px(x, y):
        bridge = (size * 0.2 < x < size * 0.8) and abs(y - (size * 0.62 - 0.012 * (x - size / 2) ** 2)) < size * 0.07
        pillar = (abs(x - size * 0.3) < size * 0.05 or abs(x - size * 0.7) < size * 0.05) and size * 0.55 < y < size * 0.82
        return (0, 53, 128) if bridge or pillar else (255, 255, 255)
    raw = b"".join(b"\x00" + b"".join(bytes(px(x, y)) for x in range(size)) for y in range(size))
    def chunk(t, d): return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", size, size, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


def git_commit() -> str:
    try:
        return subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=PROJECT_ROOT,
                              capture_output=True, text=True, check=True).stdout.strip()
    except Exception:  # noqa: BLE001
        return "unbekannt"


def build(site: Site, cfg: dict[str, Any], out: Path) -> dict:
    t0 = time.time()
    lic = site.edition.license
    commit = git_commit()
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.exists():
        out.unlink()
    stats = {"entries": 0, "choices": 0, "redirects": 0}
    with Creator(str(out)).config_indexing(True, "fin") as c:
        c.set_mainpath("index")
        p = cfg["project"]
        tag = cfg["licenses"]["info"][lic]["file_tag"]
        for k, v in {
            "Name": f"saksasto_fi-de_{tag}", "Title": "Saksasto Suomi–Deutsch",
            "Description": f"Finnisch-Deutsch-Lernwörterbuch ({lic}, Commit {commit})",
            "LongDescription": ("Finnisch-deutsches Lernwörterbuch aus freien Quellen (Wiktionary, Kotus, "
                                + ("Apertium, " if "apertium" in site.enabled else "")
                                + "Wikidata): Übersetzungen, Bedeutungen, Beugung, Herkunft. "
                                f"Quellen: {', '.join(sorted(site.enabled))}. Code-Stand {commit}."),
            "Language": p["language"], "Creator": p["creator"], "Publisher": p["publisher"],
            "Date": date.today().isoformat(), "License": lic, "Source": "https://kaikki.org/ ; https://kaiko.getalp.org/ ; https://github.com/apertium/apertium-fin-deu",
            "Tags": "_category:dictionary;_pictures:no;_videos:no;_details:yes;wiktionary;finnish;german",
        }.items():
            c.add_metadata(k, v)
        icons = PROJECT_ROOT / "static" / "icons"
        if (icons / "icon_48.png").exists():
            # Saksasto icon: white 's' on a systemBlue squircle (scripts/icon_s.py)
            c.add_illustration((icons / "icon_48.png").read_bytes(), 48)
            if (icons / "icon_96.png").exists():
                c.add_illustration((icons / "icon_96.png").read_bytes(), 48, 48, 2.0)
        else:
            c.add_illustration(icon_png(48), 48)
        c.add_item(PageItem("-/style.css", "style", style_css(site.design), "text/css", False))
        c.add_item(PageItem("-/app.js", "app", (PROJECT_ROOT / "static/app.js").read_text(encoding="utf-8"),
                            "application/javascript", False))
        c.add_item(PageItem("index", "Saksasto", site.index()))
        for path, title, html_ in site.license_pages(commit):
            c.add_item(PageItem(path, title, html_))
        for path, title, html_, _src in site.entries():
            c.add_item(PageItem(path, title, html_))
            stats["entries"] += 1
        stats["german_pages"] = 0
        for path, title, html_ in site.german_pages():
            c.add_item(PageItem(path, title, html_))
            stats["german_pages"] += 1
        for path, title, html_ in site.choices():
            c.add_item(PageItem(path, title, html_))
            stats["choices"] += 1
        for path, title, target in site.redirects():
            c.add_redirection(path, title, target, {Hint.FRONT_ARTICLE: False})
            stats["redirects"] += 1
    stats["seconds"] = round(time.time() - t0, 1)
    stats["size_bytes"] = out.stat().st_size
    stats["license"] = lic
    stats["commit"] = commit
    stats["sources"] = sorted(site.enabled)
    stats["auto_excluded"] = site.edition.auto_excluded
    return stats

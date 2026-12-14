"""Product page (GitHub Pages): one static page per release, generated from the release assets
and the check figures. Same look as the ZIM start page (base.css + design A)."""

from __future__ import annotations

import json
import re
import shutil
import subprocess
from pathlib import Path
from typing import Any

from .paths import PROJECT_ROOT, REPORTS_DIR, STATIC_DIR
from .render import make_env
from .site import HOME_SOURCES, fmt_int, style_css

SITE_SRC = PROJECT_ROOT / "site"


def release_info(repo: str, tag: str) -> dict[str, Any]:
    """Tag, date and assets of a published GitHub release (via the gh CLI)."""
    out = subprocess.run(["gh", "release", "view", tag, "--repo", repo, "--json",
                          "tagName,publishedAt,createdAt,assets,url,isDraft"],
                         capture_output=True, text=True, check=True).stdout
    return json.loads(out)


def _mb(n: int) -> str:
    return f"{n / 1e6:,.0f} MB".replace(",", " ")


def page_context(cfg: dict[str, Any], rel: dict[str, Any], history: dict[str, Any]) -> dict[str, Any]:
    repo = cfg["project"]["repo"]
    tag = rel["tagName"]
    base = f"https://github.com/{repo}/releases/download/{tag}/"
    assets = {a["name"]: a for a in rel["assets"]}

    def asset(pattern: str) -> dict[str, Any] | None:
        name = next((n for n in assets if re.fullmatch(pattern, n)), None)
        return {"name": name, "url": base + name, "size": _mb(assets[name]["size"])} if name else None

    gpl = asset(r"saksasto_fi-de_gpl_\d{4}-\d{2}\.zim")
    cc = asset(r"saksasto_fi-de_ccbysa_\d{4}-\d{2}\.zim")
    src = asset(r"saksasto_source_\d{4}-\d{2}\.tar\.zst")
    sums = asset(r"SHA256SUMS")
    stats = history.get("by_edition", {}).get("saksasto_fi-de_gpl.zim", {})
    date = (rel.get("publishedAt") or rel.get("createdAt") or "")[:10]
    y, m, d = (date.split("-") + ["", "", ""])[:3]
    return {
        "tag": tag, "date": f"{int(d)}. {int(m)}. {y}" if d else "", "release_url": rel["url"],
        "releases_url": f"https://github.com/{repo}/releases", "repo_url": f"https://github.com/{repo}",
        "gpl": gpl, "cc": cc, "src": src, "sums": sums,
        "stats": {"words": fmt_int(stats.get("headwords", 0)), "forms": fmt_int(stats.get("redirects", 0)),
                  "top5000": str(stats.get("top5000_with_translation_pct", "")).replace(".", ",")},
        "sources": [{"name": n, "url": u, "role": r, "license": lic} for _ids, n, u, r, lic in HOME_SOURCES],
        "author": cfg["project"].get("author"), "author_url": cfg["project"].get("author_url"),
    }


def build_site(cfg: dict[str, Any], rel: dict[str, Any], out: Path) -> Path:
    history_f = REPORTS_DIR / "check_history.json"
    history = json.loads(history_f.read_text()) if history_f.exists() else {}
    ctx = page_context(cfg, rel, history)
    if out.exists():
        shutil.rmtree(out)
    (out / "img").mkdir(parents=True)
    for f in (SITE_SRC / "img").glob("*.png"):
        shutil.copy2(f, out / "img" / f.name)
    shutil.copy2(STATIC_DIR / "icons" / "icon_96.png", out / "icon.png")
    css = style_css("a") + "\n" + (SITE_SRC / "site.css").read_text(encoding="utf-8")
    (out / "style.css").write_text(css, encoding="utf-8")
    html = make_env("a").get_template("onepage.html").render(**ctx)
    (out / "index.html").write_text(html, encoding="utf-8")
    (out / ".nojekyll").write_text("", encoding="utf-8")
    return out / "index.html"

"""Product page: one static page, same look as the ZIM start page (base.css + design A).

Generic by design, so it can be hosted anywhere (GitHub Pages or a subdirectory of one's own
server) without a rebuild per release:
- download links point to https://github.com/<repo>/releases/latest/download/<stable name>
  (each release carries its files additionally under names without date, see release.py);
- all paths are relative; fonts and script are self-hosted, no requests to third parties;
- figures are rounded so they stay true across releases.
"""

from __future__ import annotations

import html
import json
import re
import shutil
from pathlib import Path
from typing import Any

import yaml
from markupsafe import Markup

from .paths import PROJECT_ROOT, REPORTS_DIR, STATIC_DIR
from .render import make_env
from .site import HOME_SOURCES, style_css

SITE_SRC = PROJECT_ROOT / "site"
CONTENT = SITE_SRC / "content.yaml"   # all page texts (editable without touching HTML)
STABLE = {"gpl": "saksasto_fi-de_gpl.zim", "cc": "saksasto_fi-de_ccbysa.zim",
          "src": "saksasto_source.tar.zst"}


def round_count(n: int) -> str:
    """177921 -> 'rund 178 000'; 4283955 -> 'über 4,2 Millionen'."""
    if n >= 1_000_000:
        return "über " + f"{int(n / 100_000) / 10:.1f}".replace(".", ",") + " Millionen"
    if n >= 10_000:
        return "rund " + f"{round(n, -3):,}".replace(",", " ")
    return f"{n:,}".replace(",", " ")


def round_mb(mb: float | None) -> str:
    return f"ca. {int(round(mb, -1))} MB" if mb else ""


def fill(node: Any, values: dict[str, str]) -> Any:
    """Insert {placeholders} into every string of the content tree; unknown ones stay visible.
    A trailing ' · ' left by an empty value (e.g. no size known) is dropped."""
    if isinstance(node, dict):
        return {k: fill(v, values) for k, v in node.items()}
    if isinstance(node, list):
        return [fill(v, values) for v in node]
    if isinstance(node, str):
        out = re.sub(r"\{(\w+)\}", lambda m: values.get(m.group(1), m.group(0)), node)
        return re.sub(r"\s*·\s*$", "", out)
    return node


def inline(text: str) -> Markup:
    """Escape text, then allow [label](url) links and line breaks – the only markup in content.yaml."""
    t = html.escape(text or "")
    t = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", r'<a href="\2">\1</a>', t)
    return Markup(t.replace("\n", "<br>"))


def load_content(values: dict[str, str]) -> dict[str, Any]:
    return fill(yaml.safe_load(CONTENT.read_text(encoding="utf-8")), values)


def page_context(cfg: dict[str, Any], history: dict[str, Any]) -> dict[str, Any]:
    repo = cfg["project"]["repo"]
    latest = f"https://github.com/{repo}/releases/latest"
    ed = history.get("by_edition", {})
    gpl, cc = ed.get("saksasto_fi-de_gpl.zim", {}), ed.get("saksasto_fi-de_ccbysa.zim", {})
    size = {"gpl": round_mb(gpl.get("size_mb")), "cc": round_mb(cc.get("size_mb"))}
    stats = {"words": round_count(gpl.get("headwords", 0)), "forms": round_count(gpl.get("redirects", 0))}
    content = load_content({**stats, "size_gpl": size["gpl"], "size_cc": size["cc"]})
    return {
        "c": content,
        # absolute address of the page: social platforms need an absolute og:image URL
        "site_url": (cfg["project"].get("site_url") or "").rstrip("/") + "/" if cfg["project"].get("site_url") else "",
        "repo_url": f"https://github.com/{repo}", "releases_url": f"https://github.com/{repo}/releases",
        "latest_url": latest,
        "dl": {k: f"{latest}/download/{name}" for k, name in STABLE.items()},
        "names": STABLE,
        "sources": [{"name": n, "url": u, "role": r, "license": lic} for _ids, n, u, r, lic in HOME_SOURCES],
        "author": cfg["project"].get("author"), "author_url": cfg["project"].get("author_url"),
    }


def build_site(cfg: dict[str, Any], out: Path) -> Path:
    history_f = REPORTS_DIR / "check_history.json"
    history = json.loads(history_f.read_text()) if history_f.exists() else {}
    if out.exists():
        shutil.rmtree(out)
    (out / "img").mkdir(parents=True)
    for f in (SITE_SRC / "img").glob("*.png"):
        shutil.copy2(f, out / "img" / f.name)
    shutil.copy2(STATIC_DIR / "icons" / "icon_96.png", out / "icon.png")
    shutil.copytree(SITE_SRC / "fonts", out / "fonts")          # display face (SIL OFL), self-hosted
    shutil.copy2(SITE_SRC / "tour.js", out / "tour.js")
    css = style_css("a") + "\n" + (SITE_SRC / "site.css").read_text(encoding="utf-8")
    (out / "style.css").write_text(css, encoding="utf-8")
    env = make_env("a")
    env.filters["inline"] = inline
    page = env.get_template("onepage.html").render(**page_context(cfg, history))
    (out / "index.html").write_text(page, encoding="utf-8")
    (out / ".nojekyll").write_text("", encoding="utf-8")
    return out / "index.html"

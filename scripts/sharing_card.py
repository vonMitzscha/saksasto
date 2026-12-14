"""Sharing card (Open Graph / X) for the product page: icon, name, subtitle, phone with screenshot.

Writes site/img/share.svg (self-contained source: icon, title outlines, embedded screenshot) and
site/img/share.png (1200x630, what social platforms actually load – they do not accept SVG).
The name is set in Hovden Stitch (SIL OFL) and converted to outlines; the subtitle comes from
site/content.yaml (hero.tagline) and uses the system UI font.
Usage: PLAYWRIGHT_BROWSERS_PATH=.cache/ms-playwright uv run --with fonttools --with brotli \
         python scripts/sharing_card.py"""
import base64
import html
import re
from pathlib import Path

import yaml
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
W, H = 1200, 630
BG, FG, FG2, ACCENT = "#f2f2f7", "#000000", "#6c6c70", "#007aff"
UI_FONT = "-apple-system,BlinkMacSystemFont,'SF Pro Display','Segoe UI',Roboto,'Helvetica Neue',Arial,sans-serif"
SCREEN = ROOT / "site" / "img" / "talo_light.png"

content = yaml.safe_load((ROOT / "site" / "content.yaml").read_text(encoding="utf-8"))
title = content["hero"]["title"].upper()
tagline = [t.strip() for t in content["hero"]["tagline"].split("\n") if t.strip()]
fine = "Kostenlos · offline · für Kiwix"


def stitched(text: str, x: float, baseline: float, cap: float) -> str:
    """Text in Hovden Stitch as outlines; cap = height of capitals in px."""
    font = TTFont(ROOT / "site" / "fonts" / "HovdenStitch-Regular.woff2")
    gs, cmap = font.getGlyphSet(), font.getBestCmap()
    s = cap / font["OS/2"].sCapHeight if getattr(font["OS/2"], "sCapHeight", 0) else cap / 700
    out, pen_x = [], 0.0
    for ch in text:
        g = gs[cmap[ord(ch)]]
        pen = SVGPathPen(gs)
        g.draw(pen)
        out.append(f'<path transform="translate({x + pen_x * s:.1f} {baseline}) scale({s:.4f} {-s:.4f})" d="{pen.getCommands()}"/>')
        pen_x += g.width
    return f'<g fill="{FG}">{"".join(out)}</g>'


def icon(x: float, y: float, size: float) -> str:
    svg = (ROOT / "static" / "icons" / "icon.svg").read_text(encoding="utf-8")
    svg = svg.replace('id="g"', 'id="icon-g"').replace("url(#g)", "url(#icon-g)")
    return svg.replace("<svg ", f'<svg x="{x}" y="{y}" width="{size}" height="{size}" ', 1)


def phone(x: float, y: float, pw: float) -> str:
    """Same proportions as the CSS bezel on the page (site/site.css)."""
    b, r = pw * 0.042, pw * 0.17
    sw = pw - 2 * b
    sh = sw * 844 / 390
    img = base64.b64encode(SCREEN.read_bytes()).decode()
    isl_w, isl_h = sw * 0.31, pw * 0.085
    return f'''<defs><clipPath id="screen"><rect x="{x + b}" y="{y + b}" width="{sw}" height="{sh}" rx="{r - b}"/></clipPath>
<filter id="shadow" x="-30%" y="-30%" width="160%" height="160%"><feDropShadow dx="0" dy="24" stdDeviation="28" flood-color="#000" flood-opacity=".22"/></filter></defs>
<rect x="{x}" y="{y}" width="{pw}" height="{sh + 2 * b}" rx="{r}" fill="#1d1d1f" filter="url(#shadow)"/>
<image href="data:image/png;base64,{img}" x="{x + b}" y="{y + b}" width="{sw}" height="{sh}" clip-path="url(#screen)" preserveAspectRatio="xMidYMin slice"/>
<rect x="{x + b + (sw - isl_w) / 2}" y="{y + b + pw * .028}" width="{isl_w}" height="{isl_h}" rx="{isl_h / 2}" fill="#000"/>'''


lines = "".join(f'<tspan x="80" dy="{0 if i == 0 else 44}">{html.escape(t)}</tspan>' for i, t in enumerate(tagline))
SVG = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">
<rect width="{W}" height="{H}" fill="{BG}"/>
{phone(800, 72, 350)}
{icon(80, 112, 112)}
{stitched(title, 80, 340, 64)}
<text y="420" font-family="{UI_FONT}" font-size="34" font-weight="600" fill="{FG}" letter-spacing="-.3">{lines}</text>
<text x="80" y="{420 + 44 * len(tagline) + 34}" font-family="{UI_FONT}" font-size="26" fill="{FG2}">{html.escape(fine)}</text>
</svg>
'''

out = ROOT / "site" / "img"
(out / "share.svg").write_text(SVG, encoding="utf-8")
with sync_playwright() as p:
    b = p.webkit.launch()
    pg = b.new_page(viewport={"width": W, "height": H})
    pg.set_content(f"<html><body style='margin:0'>{SVG}</body></html>")
    pg.wait_for_timeout(300)
    pg.screenshot(path=str(out / "share.png"))
    b.close()
print("ok", out / "share.svg", out / "share.png")

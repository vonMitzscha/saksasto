"""SUPERSEDED 2026-12-14 by scripts/icon_stitch.py. Former icon (2026-12-13): white lowercase 's' on an Apple systemBlue squircle.
Writes static/icons/icon.svg, static/icons/icon_48.png and icon_96.png (rendered with Brave/Chromium)."""
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
BRAVE = Path("/Applications/Brave Browser.app/Contents/MacOS/Brave Browser")
FONT = "-apple-system,'SF Pro Display','Helvetica Neue',Arial,sans-serif"
SQ = "M50,0 H150 C185,0 200,15 200,50 V150 C200,185 185,200 150,200 H50 C15,200 0,185 0,150 V50 C0,15 15,0 50,0 Z"
SVG = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 200">
<defs><linearGradient id="g" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#1a8cff"/><stop offset="1" stop-color="#0066dd"/></linearGradient></defs>
<path d="{SQ}" fill="url(#g)"/>
<text x="100" y="100" dominant-baseline="central" text-anchor="middle" font-family="{FONT}" font-weight="700" font-size="170" fill="#fff" dy="-6">s</text>
</svg>'''

out = ROOT / "static" / "icons"
out.mkdir(parents=True, exist_ok=True)
(out / "icon.svg").write_text(SVG, encoding="utf-8")
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=str(BRAVE)) if BRAVE.exists() else p.webkit.launch()
    pg = b.new_page()
    for size in (48, 96, 400):
        pg.set_viewport_size({"width": size, "height": size})
        pg.set_content("<html><body style='margin:0;background:transparent'>"
                       + SVG.replace("<svg ", f'<svg width="{size}" height="{size}" ', 1) + "</body></html>")
        target = out / f"icon_{size}.png" if size < 400 else ROOT / "docs/design/icons/icon_s_400.png"
        pg.screenshot(path=str(target), omit_background=True)
    b.close()
print("ok")

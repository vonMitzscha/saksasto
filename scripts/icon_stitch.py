"""Saksasto icon (2026-12-14): white 'S' in Hovden Stitch on systemBlue, rounded to match Kiwix.

Kiwix for iOS/macOS draws a ZIM illustration at 20–22 pt with cornerRadius 3 pt (13.6–15 %) and,
in dark mode, a white rounded rectangle behind it (kiwix-apple Views/BuildingBlocks/Favicon.swift).
The icon therefore fills its square and uses a slightly smaller radius (13.5 %): Kiwix's own clip
defines the corners and no white shows through. Kiwix for Android shows the image unclipped.

The glyph is converted to an SVG path (no font needed to display icon.svg).
Font: Hovden Stitch by Rasmus Andersson, SIL OFL 1.1 (site/fonts/).
Writes static/icons/icon.svg, icon_48.png, icon_96.png and docs/design/icons/icon_stitch_*.png.
Usage: uv run --with fonttools python scripts/icon_stitch.py <HovdenStitch-Regular.otf|.woff2>"""
import sys
from pathlib import Path

from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
RADIUS = 27          # of 200 = 13.5 %
GLYPH_HEIGHT = 136   # of 200

font = TTFont(sys.argv[1] if len(sys.argv) > 1 else ROOT / "site/fonts/HovdenStitch-Regular.woff2")
gs = font.getGlyphSet()
glyph = gs[font.getBestCmap()[ord("S")]]
bp = BoundsPen(gs)
glyph.draw(bp)
x0, y0, x1, y1 = bp.bounds
pen = SVGPathPen(gs)
glyph.draw(pen)
s = GLYPH_HEIGHT / (y1 - y0)
tx, ty = 100 - (x0 + x1) / 2 * s, 100 + (y0 + y1) / 2 * s

SVG = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 200">
<defs><linearGradient id="g" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#1a8cff"/><stop offset="1" stop-color="#0066dd"/></linearGradient></defs>
<rect width="200" height="200" rx="{RADIUS}" fill="url(#g)"/>
<path transform="translate({tx:.2f} {ty:.2f}) scale({s:.5f} {-s:.5f})" fill="#fff" d="{pen.getCommands()}"/>
</svg>
'''

icons = ROOT / "static" / "icons"
design = ROOT / "docs" / "design" / "icons"
design.mkdir(parents=True, exist_ok=True)
(icons / "icon.svg").write_text(SVG, encoding="utf-8")


def sized(px: int) -> str:
    return SVG.replace("<svg ", f'<svg width="{px}" height="{px}" ', 1)


# Kiwix preview: 20 pt cell at @2x/@3x, light and dark (white plate + 3 pt clip as in Favicon.swift)
def kiwix_cell(pt: int, scale: int, dark: bool) -> str:
    px, r = pt * scale, 3 * scale
    plate = f'<div style="position:absolute;inset:0;background:#fff;border-radius:{r}px"></div>' if dark else ""
    return (f'<div style="display:inline-flex;align-items:center;gap:12px;margin:8px;padding:10px 14px;border-radius:10px;'
            f'background:{"#1c1c1e" if dark else "#fff"};color:{"#fff" if dark else "#000"};font:600 {13 * scale // 2}px -apple-system">'
            f'Saksasto<span style="position:relative;width:{px}px;height:{px}px">{plate}'
            f'<span style="position:absolute;inset:0;border-radius:{r}px;overflow:hidden">{sized(px)}</span></span></div>')


with sync_playwright() as p:
    b = p.webkit.launch()
    pg = b.new_page()
    for px in (48, 96, 400):
        pg.set_viewport_size({"width": px, "height": px})
        pg.set_content(f"<html><body style='margin:0;background:transparent'>{sized(px)}</body></html>")
        target = icons / f"icon_{px}.png" if px < 400 else design / "icon_stitch_400.png"
        pg.screenshot(path=str(target), omit_background=True)
    pg.set_viewport_size({"width": 640, "height": 260})
    pg.set_content("<html><body style='margin:0;padding:12px;background:#f2f2f7'>"
                   + kiwix_cell(20, 2, False) + kiwix_cell(20, 2, True) + "<br>"
                   + kiwix_cell(22, 3, False) + kiwix_cell(22, 3, True) + "</body></html>")
    pg.screenshot(path=str(design / "icon_stitch_kiwix.png"))
    b.close()
print("ok", icons)

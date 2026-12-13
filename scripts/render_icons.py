"""Render icon candidates (SVG -> PNG) with Brave/Chromium via Playwright."""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
BRAVE = Path("/Applications/Brave Browser.app/Contents/MacOS/Brave Browser")
FONT = "-apple-system,'SF Pro Display','Helvetica Neue',Arial,sans-serif"
SQ = 'M50,0 H150 C185,0 200,15 200,50 V150 C200,185 185,200 150,200 H50 C15,200 0,185 0,150 V50 C0,15 15,0 50,0 Z'
ICONS = {
 # A: shared letter ä (exists in Finnish and German) on systemBlue squircle
 "a": f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 200"><defs><linearGradient id="g" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#1a8cff"/><stop offset="1" stop-color="#0066dd"/></linearGradient></defs>
 <path d="{SQ}" fill="url(#g)"/><text x="100" y="146" text-anchor="middle" font-family="{FONT}" font-weight="700" font-size="150" fill="#fff">ä</text></svg>''',
 # B: two overlapping speech bubbles fi / de
 "b": f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 200"><path d="{SQ}" fill="#ffffff"/>
 <path d="M26,40 h88 a16,16 0 0 1 16,16 v44 a16,16 0 0 1 -16,16 h-50 l-22,20 v-20 h-16 a16,16 0 0 1 -16,-16 v-44 a16,16 0 0 1 16,-16 z" fill="#007aff"/>
 <text x="70" y="96" text-anchor="middle" font-family="{FONT}" font-weight="700" font-size="44" fill="#fff">fi</text>
 <path d="M86,84 h88 a16,16 0 0 1 16,16 v44 a16,16 0 0 1 -16,16 h-16 v20 l-22,-20 h-50 a16,16 0 0 1 -16,-16 v-44 a16,16 0 0 1 16,-16 z" fill="#34c759"/>
 <text x="130" y="140" text-anchor="middle" font-family="{FONT}" font-weight="700" font-size="44" fill="#fff">de</text></svg>''',
 # C: dictionary card: white squircle, bold "sa" + coloured case marks (the product's signature)
 "c": f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 200"><path d="{SQ}" fill="#ffffff" stroke="#e5e5ea" stroke-width="4"/>
 <text x="100" y="112" text-anchor="middle" font-family="{FONT}" font-weight="700" font-size="92" fill="#000">sa</text>
 <rect x="30" y="136" width="40" height="26" rx="7" fill="#ff3b30"/><rect x="80" y="136" width="40" height="26" rx="7" fill="#34c759"/><rect x="130" y="136" width="40" height="26" rx="7" fill="#ffcc00"/></svg>''',
}

with sync_playwright() as p:
    b = p.chromium.launch(executable_path=str(BRAVE)) if BRAVE.exists() else p.webkit.launch()
    pg = b.new_page()
    for name, svg in ICONS.items():
        (ROOT / "static" / "icons" / f"icon_{name}.svg").write_text(svg, encoding="utf-8")
        for size in (48, 96, 192):
            pg.set_viewport_size({"width": size, "height": size})
            pg.set_content(f"<html><body style='margin:0;background:transparent'>{svg.replace('<svg ', f'<svg width=\"{size}\" height=\"{size}\" ', 1)}</body></html>")
            pg.screenshot(path=str(ROOT / "docs" / "design" / "icons" / f"icon_{name}_{size}.png"), omit_background=True)
    # comparison sheet
    sheet = "".join(f"<div style='display:inline-block;margin:16px;text-align:center;font:14px -apple-system'>{svg.replace('<svg ', '<svg width=\"120\" height=\"120\" ', 1)}<br><img src='icon_{n}_48.png' width=48 height=48 style='margin-top:8px'><br>{n.upper()}</div>" for n, svg in ICONS.items())
    (ROOT / "docs/design/icons/sheet.html").write_text(f"<html><body style='background:#f2f2f7;margin:0;padding:8px'>{sheet}</body></html>", encoding="utf-8")
    pg.set_viewport_size({"width": 520, "height": 240})
    pg.goto((ROOT / "docs/design/icons/sheet.html").as_uri())
    pg.screenshot(path=str(ROOT / "docs/design/icons/sheet.png"))
    b.close()
print("ok")

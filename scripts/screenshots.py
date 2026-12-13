"""Screenshots of rendered pages at 390 px (phone), light and dark.
Uses Brave (Chromium) if installed, else Playwright WebKit.
Usage: screenshots.py <design> <page> [<page> ...]"""
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
BRAVE = Path("/Applications/Brave Browser.app/Contents/MacOS/Brave Browser")
variant, pages = sys.argv[1], sys.argv[2:]
src = ROOT / "docs" / "design" / variant
out_dir = ROOT / "docs" / "design" / "screenshots"
out_dir.mkdir(parents=True, exist_ok=True)

with sync_playwright() as p:
    b = p.chromium.launch(executable_path=str(BRAVE)) if BRAVE.exists() else p.webkit.launch()
    for scheme in ("light", "dark"):
        ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, color_scheme=scheme)
        page = ctx.new_page()
        for name in pages:
            f = src / f"{name}.html"
            if not f.exists():
                print("missing", f)
                continue
            page.goto(f.as_uri())
            page.screenshot(path=str(out_dir / f"{variant}_{name}_{scheme}.png"), full_page=True, timeout=30000)
        ctx.close()
    b.close()
print("ok")

"""Phone screenshots (first screen, 390x844 @2x, light + dark) for the product page and README.
Render the pages first:  uv run saksasto render --sample 3000 --preview talo --preview olla \
    --preview kuusi --preview mutsi --out data/tmp/preview
Usage: uv run python scripts/site_shots.py [page ...]   (default: index talo olla kuusi)"""
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
src = ROOT / "data" / "tmp" / "preview" / "a"
out_dir = ROOT / "site" / "img"
out_dir.mkdir(parents=True, exist_ok=True)
pages = sys.argv[1:] or ["index", "talo", "olla", "kuusi", "talo#h1-infl", "olla#h1-infl"]

with sync_playwright() as p:
    b = p.webkit.launch()
    for scheme in ("light", "dark"):
        ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, color_scheme=scheme)
        page = ctx.new_page()
        for name in pages:
            base, _, anchor = name.partition("#")
            page.goto((src / f"{base}.html").as_uri())
            if anchor:  # start the shot at this section (e.g. the inflection table)
                page.evaluate(f"document.getElementById('{anchor}').scrollIntoView()")
                page.evaluate("window.scrollBy(0, -16)")
            label = f"{base}_{anchor.split('-')[-1]}" if anchor else base
            page.screenshot(path=str(out_dir / f"{label}_{scheme}.png"))
        ctx.close()
    b.close()
print("ok", out_dir)

"""Phone screens (390x844 @2x, light + dark) for the product page and README.

Render the pages first:
  uv run saksasto render --sample 3000 --preview talo --preview olla --preview kuusi \
      --preview mutsi --out data/tmp/preview
Usage: uv run python scripts/site_shots.py
Each shot leaves a status-bar zone at the top (the page draws the phone frame and island)."""
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "data" / "tmp" / "preview" / "a"
OUT = ROOT / "site" / "img"
STATUS_BAR = 54  # px, room for the dynamic island drawn by site.css

# label, page, section to start at (None = top), <details> to open, screen height
# (olla is taller: the product page pans through the conjugation table)
SHOTS = [
    ("talo", "talo.html", None, None, 844),
    ("olla", "olla.html", "h1-infl", "details.all-forms", 1640),
    ("kuusi", "kuusi.html", None, None, 844),
    ("mutsi", "mutsi.html", None, None, 844),
]

CSS = (f"body{{padding-top:{STATUS_BAR}px!important}}"
       f"body::before{{content:'';position:fixed;inset:0 0 auto 0;height:{STATUS_BAR}px;"
       "background:var(--bg);z-index:99}")

OUT.mkdir(parents=True, exist_ok=True)
with sync_playwright() as p:
    b = p.webkit.launch()
    for scheme in ("light", "dark"):
        ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, color_scheme=scheme)
        page = ctx.new_page()
        for label, path, anchor, details, height in SHOTS:
            page.set_viewport_size({"width": 390, "height": height})
            page.goto((SRC / path).as_uri())
            page.add_style_tag(content=CSS)
            if details:
                page.evaluate(f"document.querySelectorAll('{details}').forEach(d => d.open = true)")
            if anchor:
                page.evaluate(f"window.scrollTo(0, document.getElementById('{anchor}').getBoundingClientRect().top"
                              f" + window.scrollY - {STATUS_BAR + 12})")
            page.screenshot(path=str(OUT / f"{label}_{scheme}.png"))
        ctx.close()
    b.close()
print("ok", OUT)

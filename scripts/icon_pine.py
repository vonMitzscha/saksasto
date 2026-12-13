"""Saksasto icon: a dwarf mountain pine (Pinus mugo) branch in S shape, Apple-emoji-like style.
Writes static/icons/icon_pine.svg and PNG renders (48/96/192) into docs/design/icons/."""
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
S_PATH = "M150,30 C100,18 52,42 70,80 C88,114 150,100 140,142 C132,172 92,182 58,170"


def bez(p0, p1, p2, p3, t):
    u = 1 - t
    return tuple(u**3*a + 3*u*u*t*b + 3*u*t*t*c + t**3*d for a, b, c, d in zip(p0, p1, p2, p3))


SEGS = [((150, 30), (100, 18), (52, 42), (70, 80)),
        ((70, 80), (88, 114), (150, 100), (140, 142)),
        ((140, 142), (132, 172), (92, 182), (58, 170))]


def point(s):          # s in [0,3]
    i = min(int(s), 2)
    p = bez(*SEGS[i], s - i)
    q = bez(*SEGS[i], min(s - i + 0.01, 1.0))
    return p, math.atan2(q[1] - p[1], q[0] - p[0])


def tuft(cx, cy, axis, length, n, spread, seed, width=6.0):
    """Bottle-brush needle tuft around a shoot axis: needles fan forward, dark below, light on top."""
    out = []
    for k in range(n):
        f = k / (n - 1) - 0.5
        a = axis + f * spread + 0.06 * math.sin(seed * 5 + k * 2.3)
        L = length * (0.72 + 0.28 * math.cos(f * 2.6)) * (0.9 + 0.1 * math.sin(seed * 3 + k * 1.7))
        x2, y2 = cx + L * math.cos(a), cy + L * math.sin(a)
        bend = 0.12 * (1 if f > 0 else -1)
        mx, my = cx + 0.55 * L * math.cos(a + bend), cy + 0.55 * L * math.sin(a + bend)
        shade = "url(#needleDark)" if (k % 3 == 0) else ("url(#needleLight)" if k % 3 == 1 and f > 0 else "url(#needle)")
        out.append(f'<path d="M{cx:.1f},{cy:.1f} Q{mx:.1f},{my:.1f} {x2:.1f},{y2:.1f}" stroke="{shade}" '
                   f'stroke-width="{width}" stroke-linecap="round" fill="none"/>')
    return "\n".join(out)


tufts_back, tufts_front = [], []
# big brushes at both shoot tips (pointing along the shoot), small ones on the outer bends
(x0, y0), a0 = point(0.0)
tip_start = a0 + math.pi              # pointing away from the branch at the upper end
(x3, y3), a3 = point(2.999)
for (x, y, axis, seed) in ((x0, y0, tip_start, 1), (x3, y3, a3, 9)):
    tufts_back.append(tuft(x, y, axis, 50, 23, 2.7, seed, 7.0))
    tufts_front.append(tuft(x, y, axis, 38, 11, 1.5, seed + 2, 6.2))
# short tufts along the outer side of every bend, so the whole S reads as a needled shoot
for s_, side, seed in ((0.35, -1, 2), (0.75, -1, 3), (1.25, 1, 4), (1.6, 1, 5), (1.95, 1, 6),
                       (2.35, -1, 7), (2.65, -1, 8)):
    (x, y), ang = point(s_)
    tufts_back.append(tuft(x, y, ang + side * math.pi / 2 * 0.7, 28, 11, 1.9, seed, 6.0))


import random as _r
_rng = _r.Random(4)


def width_at(s_):
    """Branch half-width: thicker in the middle of the S, tapering to the tips, slightly knobbly."""
    base = 5.4 + 4.4 * math.sin(math.pi * min(max(s_ / 3, 0), 1)) ** 0.8
    return base * (1 + 0.12 * math.sin(s_ * 6.3) + 0.07 * math.sin(s_ * 17.9))


N = 160
left, right, samples = [], [], []
for i in range(N + 1):
    s_ = 3 * i / N * 0.999
    (x, y), a = point(s_)
    w = width_at(s_)
    nx, ny = -math.sin(a), math.cos(a)
    jl = jr = 1.0
    left.append((x + nx * w * jl, y + ny * w * jl))
    right.append((x - nx * w * jr, y - ny * w * jr))
    samples.append((x, y, a, w))
outline = "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in left + right[::-1]) + " Z"

# Apple-emoji-style bark (after 🪾/🪵): volume across the width (dark edges, light middle) and
# long, fine grain streaks running lengthwise; no hard outline, no cross plates.
fissures, flakes = [], []


def offset_line(f, i0, i1):
    return " ".join(f"{x - math.sin(a) * f * w:.1f},{y + math.cos(a) * f * w:.1f}"
                    for x, y, a, w in samples[i0:i1])


# volume bands
flakes.append(f'<polyline points="{offset_line(0.78, 1, N)}" stroke="#4a2c16" stroke-opacity=".55" stroke-width="5" fill="none" stroke-linecap="round" stroke-linejoin="round"/>')
flakes.append(f'<polyline points="{offset_line(-0.85, 1, N)}" stroke="#5a3820" stroke-opacity=".35" stroke-width="3.5" fill="none" stroke-linecap="round" stroke-linejoin="round"/>')
flakes.append(f'<polyline points="{offset_line(-0.25, 4, N - 4)}" stroke="#e0a874" stroke-opacity=".45" stroke-width="4" fill="none" stroke-linecap="round" stroke-linejoin="round"/>')
# grain streaks
for k in range(26):
    f = _rng.uniform(-0.75, 0.75)
    i0 = _rng.randint(2, N - 30)
    i1 = min(N - 1, i0 + _rng.randint(18, 60))
    dark = _rng.random() < 0.7
    fissures.append(f'<polyline points="{offset_line(f, i0, i1)}" stroke="{"#4e2f18" if dark else "#e8b884"}" '
                    f'stroke-opacity="{_rng.uniform(.35, .6) if dark else _rng.uniform(.3, .5):.2f}" '
                    f'stroke-width="{_rng.uniform(.7, 1.3):.2f}" fill="none" stroke-linecap="round" stroke-linejoin="round"/>')

# two broken twig stubs
stubs = []
for s_, side in ((1.15, -1), (2.45, 1)):
    (x, y), a = point(s_)
    w = width_at(s_)
    an = a + side * math.pi / 2 * 0.8
    bx, by = x + math.cos(an) * w * 0.6, y + math.sin(an) * w * 0.6
    ex, ey = x + math.cos(an) * (w + 7), y + math.sin(an) * (w + 7)
    stubs.append(f'<path d="M{bx:.1f},{by:.1f} L{ex:.1f},{ey:.1f}" stroke="#8a5530" stroke-width="5" stroke-linecap="round"/>'
                 f'<circle cx="{ex:.1f}" cy="{ey:.1f}" r="2.2" fill="#e3b98c"/>')


svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 200">
<defs>
  <linearGradient id="bark" x1="0" y1="0" x2="1" y2="1">
    <stop offset="0" stop-color="#b9783f"/><stop offset=".5" stop-color="#9a6234"/><stop offset="1" stop-color="#7a4a26"/>
  </linearGradient>
  <filter id="rough" x="-5%" y="-5%" width="110%" height="110%">
    <feTurbulence type="fractalNoise" baseFrequency="0.22" numOctaves="2" seed="5" result="n"/>
    <feDisplacementMap in="SourceGraphic" in2="n" scale="3.2" xChannelSelector="R" yChannelSelector="G"/>
  </filter>
  <clipPath id="branchClip"><path d="{outline}"/></clipPath>
  <linearGradient id="needle" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0" stop-color="#3f9a48"/><stop offset="1" stop-color="#256b30"/>
  </linearGradient>
  <linearGradient id="needleLight" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0" stop-color="#7cc96e"/><stop offset="1" stop-color="#3f9a48"/>
  </linearGradient>
  <linearGradient id="needleDark" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0" stop-color="#22612b"/><stop offset="1" stop-color="#15461d"/>
  </linearGradient>
  <radialGradient id="cone" cx=".38" cy=".32" r=".8">
    <stop offset="0" stop-color="#c98a4e"/><stop offset=".6" stop-color="#8f5a2c"/><stop offset="1" stop-color="#5e3517"/>
  </radialGradient>
  <filter id="soft" x="-10%" y="-10%" width="120%" height="125%">
    <feDropShadow dx="0" dy="2.5" stdDeviation="2.5" flood-color="#000" flood-opacity=".18"/>
  </filter>
</defs>
<g filter="url(#soft)" transform="translate(100,102) scale(0.80) translate(-100,-100)">
  {chr(10).join(tufts_back)}
  {chr(10).join(stubs)}
  <g>
    <path d="{outline}" fill="url(#bark)" stroke="#5a3820" stroke-opacity=".5" stroke-width=".8" stroke-linejoin="round"/>
    <g clip-path="url(#branchClip)">
      {chr(10).join(flakes)}
      {chr(10).join(fissures)}
    </g>
  </g>
  <g transform="translate(92,186) rotate(70)">
    <ellipse cx="0" cy="0" rx="10" ry="15" fill="url(#cone)" stroke="#4a2a12" stroke-width="1.5"/>
    <path d="M-8,-7 L0,-3 L8,-7 M-9.5,1 L0,5 L9.5,1 M-7,8 L0,11.5 L7,8" stroke="#4a2a12" stroke-width="1.6" fill="none" stroke-linejoin="round" stroke-linecap="round"/>
    <ellipse cx="-3.5" cy="-6" rx="3" ry="4.5" fill="#fff" fill-opacity=".3"/>
  </g>
  {chr(10).join(tufts_front)}
</g>
</svg>'''

(ROOT / "static" / "icons").mkdir(parents=True, exist_ok=True)
(ROOT / "static" / "icons" / "icon_pine.svg").write_text(svg, encoding="utf-8")

if __name__ == "__main__":
    from playwright.sync_api import sync_playwright
    BRAVE = Path("/Applications/Brave Browser.app/Contents/MacOS/Brave Browser")
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=str(BRAVE)) if BRAVE.exists() else p.webkit.launch()
        pg = b.new_page()
        for size in (48, 96, 192):
            pg.set_viewport_size({"width": size, "height": size})
            pg.set_content("<html><body style='margin:0;background:transparent'>"
                           + svg.replace("<svg ", f'<svg width="{size}" height="{size}" ', 1) + "</body></html>")
            pg.screenshot(path=str(ROOT / "docs/design/icons" / f"icon_pine_{size}.png"), omit_background=True)
        sheet = ("<html><body style='margin:0;padding:12px;font:13px -apple-system;display:flex;gap:24px;align-items:end'>"
                 + "".join(f"<div style='background:{bg};padding:12px;border-radius:12px;text-align:center;color:{fg}'>"
                           f"{svg.replace('<svg ', '<svg width=\"160\" height=\"160\" ', 1)}<br>"
                           f"<img src='icon_pine_48.png' width=48><br>{lbl}</div>"
                           for bg, fg, lbl in (("#ffffff", "#000", "hell"), ("#1c1c1e", "#fff", "dunkel")))
                 + "</body></html>")
        (ROOT / "docs/design/icons/sheet_pine.html").write_text(sheet, encoding="utf-8")
        pg.set_viewport_size({"width": 440, "height": 270})
        pg.goto((ROOT / "docs/design/icons/sheet_pine.html").as_uri())
        pg.screenshot(path=str(ROOT / "docs/design/icons/sheet_pine.png"))
        b.close()
    print("ok")

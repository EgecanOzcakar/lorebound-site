import random, sys
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen

OUT = sys.argv[1]
NIGHT, NIGHT2, INK, GILT, OX = "#141a26", "#22304a", "#f1e8d8", "#d4a94e", "#8e2f2a"

def text_path(font, s, size, track_em, cx, baseline):
    """Text as one SVG path, centred on cx, tracked by track_em (in ems)."""
    f = TTFont(font); gs = f.getGlyphSet(); cmap = f.getBestCmap(); upm = f['head'].unitsPerEm
    k = size / upm; adv = []
    for ch in s:
        g = cmap[ord(ch)]; adv.append((g, gs[g].width * k))
    total = sum(a for _, a in adv) + track_em * size * (len(s) - 1)
    x = cx - total / 2; d = []
    for g, a in adv:
        pen = SVGPathPen(gs)
        gs[g].draw(TransformPen(pen, (k, 0, 0, -k, x, baseline)))
        d.append(pen.getCommands()); x += a + track_em * size
    return " ".join(d)

# --- the marks, both in a 160x160 box ---
OLD = '''<g transform="translate(16 0)"><g fill="none" stroke="{c}" stroke-width="13">
<path d="M 23 150 L 23 92 C 23 62 38 44 58 34"/><path d="M 105 150 L 105 92 C 105 62 90 44 70 34"/></g>
<path d="M 64 4 L 66.5 40 L 64 50 L 61.5 40 Z" fill="{c}"/>
<path d="M 64 68 L 68 88 L 86 92 L 68 96 L 64 116 L 60 96 L 42 92 L 60 88 Z" fill="{c}"/></g>'''
# New: same idea (arch legs that never meet, spire through the gap, star in the opening), redrawn
# square and heavy so it survives 32 px: legs 20 wide (was 13), a spire you can see, a star that fills the door.
NEW = '''<g fill="none" stroke="{c}" stroke-width="20" stroke-linejoin="round">
<path d="M 30 152 L 30 98 C 30 64 46 44 69 31"/><path d="M 130 152 L 130 98 C 130 64 114 44 91 31"/></g>
<path d="M 80 2 L 86.5 38 L 80 56 L 73.5 38 Z" fill="{c}"/>
<path d="M 80 72 L 85.5 98.5 L 112 104 L 85.5 109.5 L 80 136 L 74.5 109.5 L 48 104 L 74.5 98.5 Z" fill="{s}"/>'''

def mark(which, c, s=None):
    return (NEW if which == "new" else OLD).format(c=c, s=s or c)

def svg(w, h, body, defs=""):
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">\n<defs>{defs}</defs>\n{body}\n</svg>\n'

def stars(w, h, n, seed, ymax):
    r = random.Random(seed); out = []
    for _ in range(n):
        x, y = r.uniform(0, w), r.uniform(0, ymax) ** 1.0
        y = ymax * (r.random() ** 1.6)  # thicker near the top
        rad = r.choice([0.8, 1, 1, 1.3, 1.6, 2.2]) * (w / 1024)
        op = round(r.uniform(.25, .9), 2)
        if w > 2000 and 950 < x < 2100 and 600 < y < 880: continue  # keep the wordmark clean
        out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{rad:.2f}" fill="{INK}" opacity="{op}"/>')
    return "\n".join(out)

def avatar(which):
    S = 1024
    defs = f'''<radialGradient id="sky" cx="50%" cy="42%" r="62%"><stop offset="0" stop-color="{NIGHT2}"/><stop offset="1" stop-color="{NIGHT}"/></radialGradient>'''
    sc = 4.1 if which == "new" else 3.4   # mark ~576 px tall: inside the circle crop with room
    body = f'''<rect width="{S}" height="{S}" fill="url(#sky)"/>
{stars(S, S, 40, 7, 330)}
<circle cx="512" cy="512" r="470" fill="none" stroke="{GILT}" stroke-width="10" opacity=".55"/>
<g transform="translate({512-80*sc:.1f} {500-77*sc:.1f}) scale({sc})">{mark(which, INK, GILT if which=="new" else INK)}</g>'''
    return svg(S, S, body, defs)

def ridge(w, base, amp, seed, step):
    r = random.Random(seed); pts = []; x = 0; y = base
    while x <= w + step:
        y = base - abs(r.gauss(0, amp)) if r.random() < .5 else base - r.uniform(0, amp * .4)
        pts.append(f"{x:.0f},{y:.0f}"); x += r.uniform(step * .6, step * 1.4)
    return "M 0 1440 L " + " L ".join(pts) + f" L {w} 1440 Z"

def banner():
    W, H = 2560, 1440
    defs = f'''<linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#0d1119"/><stop offset=".55" stop-color="{NIGHT}"/><stop offset="1" stop-color="#2a3a57"/></linearGradient>
<radialGradient id="glow" cx="50%" cy="50%" r="50%"><stop offset="0" stop-color="{GILT}" stop-opacity=".16"/><stop offset="1" stop-color="{GILT}" stop-opacity="0"/></radialGradient>'''
    word = text_path("/tmp/fonts/as.ttf", "LOREBOUND", 130, .32, 1507, 760)
    sub = text_path("/tmp/fonts/as.ttf", "GAMES", 46, .6, 1507, 840)

    sc = 2.1
    body = f'''<rect width="{W}" height="{H}" fill="url(#sky)"/>
{stars(W, H, 260, 11, 900)}
<ellipse cx="1280" cy="720" rx="900" ry="380" fill="url(#glow)"/>
<path d="{ridge(W, 1210, 140, 3, 140)}" fill="#1d2840"/>
<path d="{ridge(W, 1260, 120, 5, 110)}" fill="#161f31"/>
<path d="{ridge(W, 1360, 70, 9, 90)}" fill="#0f1520"/>
<rect y="1432" width="{W}" height="8" fill="{OX}"/>
<g transform="translate({667-80*sc:.1f} {720-77*sc:.1f}) scale({sc})">{mark("new", INK, GILT)}</g>
<path d="{word}" fill="{INK}"/><path d="{sub}" fill="{GILT}"/>'''
    return svg(W, H, body, defs)

open(f"{OUT}/mark.svg", "w").write(svg(160, 160, "<!-- Lorebound gate, 2026-12 channel redraw: legs that never meet, a spire through the gap, a star in the door. Hand-drawn SVG. -->\n" + mark("new", "#ffffff")))
open(f"{OUT}/avatar.svg", "w").write(avatar("new"))
open(f"{OUT}/avatar-old.svg", "w").write(avatar("old"))
open(f"{OUT}/banner.svg", "w").write(banner())

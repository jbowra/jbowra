"""Draws art/*.svg. Run: python build.py (needs fonttools; fetches two OFL fonts on first run)."""
import math
import urllib.request
import xml.dom.minidom
from pathlib import Path

from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

ROOT = Path(__file__).parent
FONTS = {
    "script": "oleoscript/OleoScript-Bold.ttf",
    "label": "barlowcondensed/BarlowCondensed-Bold.ttf",
}


def font(key):
    path = ROOT / "fonts" / Path(FONTS[key]).name
    if not path.exists():
        path.parent.mkdir(exist_ok=True)
        urllib.request.urlretrieve(f"https://raw.githubusercontent.com/google/fonts/main/ofl/{FONTS[key]}", path)
    return TTFont(path)


LOADED = {k: font(k) for k in FONTS}


def text(s, key, size, x, y, anchor="middle", track=0):
    """Outline text as path data: GitHub blocks web fonts inside images."""
    f = LOADED[key]
    glyphs, cmap, k = f.getGlyphSet(), f.getBestCmap(), size / f["head"].unitsPerEm
    names = [cmap[ord(c)] for c in s]
    width = sum(glyphs[n].width * k + track for n in names) - track
    x -= {"start": 0, "middle": width / 2, "end": width}[anchor]
    pen = SVGPathPen(glyphs, ntos=lambda v: f"{v:.1f}".rstrip("0").rstrip("."))
    for n in names:
        glyphs[n].draw(TransformPen(pen, (k, 0, 0, -k, x, y)))
        x += glyphs[n].width * k + track
    return pen.getCommands()


DEFS = """
<pattern id="twill" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(38)">
  <path d="M0 1.5H6" stroke="#fff" stroke-opacity=".10" stroke-width="1.6"/><path d="M0 4.5H6" stroke="#000" stroke-opacity=".16" stroke-width="1.6"/></pattern>
<pattern id="satin" width="5" height="60" patternUnits="userSpaceOnUse" patternTransform="rotate(18)">
  <path d="M1 0V60" stroke="#fff" stroke-opacity=".34" stroke-width="1.3"/><path d="M3.6 0V60" stroke="#000" stroke-opacity=".22" stroke-width="1.3"/></pattern>
<filter id="lift" x="-10%" y="-10%" width="120%" height="125%"><feDropShadow dx="0" dy="5" stdDeviation="5" flood-color="#000" flood-opacity=".38"/></filter>
<filter id="raise" x="-5%" y="-10%" width="110%" height="130%"><feDropShadow dx="1.5" dy="3" stdDeviation="1.6" flood-color="#000" flood-opacity=".5"/></filter>
"""


def fill(d, color):
    return f'<path d="{d}" fill="{color}"/><path d="{d}" fill="url(#satin)"/>'


def line(d, color, w=16):
    """Satin-stitched stroke: dashes as wide as the line read as threads laid across it."""
    a = f'<path d="{d}" fill="none" stroke-linejoin="round"'
    return (f'{a} stroke="{color}" stroke-width="{w}"/>'
            f'{a} stroke="#000" stroke-opacity=".24" stroke-width="{w}" stroke-dasharray="1.3 3.7"/>'
            f'{a} stroke="#fff" stroke-opacity=".34" stroke-width="{w * .45:.1f}" stroke-dasharray="1.6 3.4" stroke-dashoffset="2.4"/>')


def circle(cx, cy, r):
    return f"M{cx} {cy - r}a{r} {r} 0 1 1 -.01 0Z"


def poly(*pts):
    return "M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in pts) + "Z"


def save(name, w, h, title, body, css=""):
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img">'
           f"<title>{title}</title><defs>{DEFS}</defs>{css}{body}</svg>")
    xml.dom.minidom.parseString(svg)  # fail here, not as a broken image on GitHub
    (ROOT / "art" / name).write_text(svg, encoding="utf-8", newline="\n")


def patch(name, outline, ground, edge, inside, words):
    """words: (text, size, baseline y, colour)"""
    body = (f'<g filter="url(#lift)"><path d="{outline}" fill="{ground}"/><path d="{outline}" fill="url(#twill)"/>'
            f'{line(outline, edge, 20)}</g><g filter="url(#raise)">{inside}'
            + "".join(fill(text(t, "label", s, 200, y, track=1), c) for t, s, y, c in words) + "</g>")
    save(f"{name}.svg", 400, 400, f"{name} patch", body)


CREAM, GOLD, RED, INK, SKY, GREEN, PINK = "#fbf0d9", "#ffb81c", "#e0402b", "#17233f", "#8fd0ea", "#1f7a55", "#f4a6b7"

# Performance history chart, drawn as flow lines
patch("streamline", circle(200, 200, 168), GREEN, GOLD,
      line("M62 192C110 192 120 120 172 134S250 176 338 104", CREAM, 15)
      + line("M52 218C112 218 128 152 176 164S262 204 336 138", GOLD, 15)
      + line("M52 244C116 244 134 184 180 194S272 232 338 172", PINK, 15),
      [("STREAMLINE", 54, 296, CREAM)])

# Shell prompt on a shield
patch("fiscripts", "M44 48H356V206C356 290 286 336 200 370C114 336 44 290 44 206Z", RED, CREAM,
      line("M118 100L176 146L118 192", CREAM, 24) + line("M196 192H284", GOLD, 24),
      [("FISCRIPTS", 60, 268, CREAM)])

# Noise on the left of the gate, clean signal on the right
bars = [(70, 40), (92, 84), (114, 52), (136, 108), (158, 70)]
patch("noisegate", "M66 40H334Q360 40 360 66V334Q360 360 334 360H66Q40 360 40 334V66Q40 40 66 40Z", INK, PINK,
      "".join(line(f"M{x} {160 - h / 2}V{160 + h / 2}", PINK, 13) for x, h in bars)
      + line("M200 84V236", GOLD, 22) + line("M232 160C248 112 264 112 280 160S312 208 330 160", SKY, 14),
      [("NOISEGATE", 64, 312, CREAM)])

# A till receipt with a photo on it
teeth = [(330 - i * 26, 372 if i % 2 else 346) for i in range(11)]
patch("takeout-receipt", poly((70, 32), (330, 32), *teeth), CREAM, SKY,
      fill("M112 74H288V206H112Z", SKY) + fill(circle(248, 110, 17), GOLD)
      + fill("M112 206L168 124L212 180L236 152L288 206Z", GREEN)
      + line("M112 74H288V206H112Z", INK, 9),
      [("TAKEOUT", 58, 268, INK), ("RECEIPT", 58, 322, RED)])

# Clock face set in a quartz crystal
ticks = "".join(line("M{:.1f} {:.1f}L{:.1f} {:.1f}".format(
    200 + 60 * math.sin(a), 160 - 60 * math.cos(a), 200 + 74 * math.sin(a), 160 - 74 * math.cos(a)), INK, 9)
    for a in (i * math.pi / 2 for i in range(4)))
patch("cron-to-quartz", poly((200, 22), (338, 104), (338, 296), (200, 378), (62, 296), (62, 104)), "#7a4fb0", SKY,
      fill(circle(200, 160, 86), CREAM) + ticks + line("M200 166V106", INK, 13) + line("M194 160H242", RED, 13),
      [("CRON TO", 44, 286, CREAM), ("QUARTZ", 44, 328, GOLD)])

# Save As: a floppy disk whose label is the Markdown M
patch("vividmark", "M44 44H312L356 88V356H44Z", GOLD, INK,
      fill("M118 56H270V126H118Z", INK) + fill("M224 68H250V114H224Z", CREAM)
      + fill("M84 160H316V342H84Z", CREAM)
      + line("M124 266V188L160 230L196 188V266", INK, 18) + line("M252 184V250", RED, 18) + line("M224 230L252 262L280 230", RED, 18),
      [("VIVIDMARK", 50, 326, INK)])

# Header: name sewn on bleu de travail
W, H = 1280, 460
name = text("Jack Bowra", "script", 208, 578, 250)
swash = "M150 332C400 300 780 300 1112 322"
seam = "".join(f'<path d="M0 {y}H{W}" stroke="{GOLD}" stroke-width="4" stroke-dasharray="15 8" stroke-linecap="round"/>' for y in (26, 42, H - 42, H - 26))
css = """<style>
@media (prefers-reduced-motion:no-preference){
.sew{animation:sew 3.4s cubic-bezier(.3,.1,.25,1) .3s backwards}
.needle{animation:run 3.4s cubic-bezier(.3,.1,.25,1) .3s backwards}
.bob{animation:bob .17s ease-in-out .3s 20 alternate}
}
@keyframes sew{from{transform:translateX(-1060px)}}
@keyframes run{from{transform:translateX(-1060px)}}
@keyframes bob{to{transform:translate(7px,-26px)}}
</style>"""
hero = f"""
<mask id="m" maskUnits="userSpaceOnUse" x="0" y="0" width="{W}" height="{H}"><rect class="sew" x="-400" width="1512" height="{H}" fill="#fff"/></mask>
<clipPath id="c"><rect width="{W}" height="{H}" rx="14"/></clipPath>
<g clip-path="url(#c)"><rect width="{W}" height="{H}" fill="#1d4fa8"/><rect width="{W}" height="{H}" fill="url(#twill)"/>{seam}
<path d="{name}" fill="none" stroke="#123a83" stroke-width="3" stroke-dasharray="7 6"/>
<g mask="url(#m)"><g filter="url(#raise)"><path d="{name}" stroke="{RED}" stroke-width="16" stroke-linejoin="round" fill="{RED}"/>
{fill(name, CREAM)}{line(swash, GOLD, 15)}</g></g>
{fill(text("Small fixes for other people’s software", "label", 46, 630, 394, track=1), CREAM)}
<g transform="translate(46 0)"><g class="needle"><g class="bob"><path d="M1066 322C1110 326 1090 250 1142 214S1190 120 1172 150" fill="none" stroke="{GOLD}" stroke-width="5"/>
<g filter="url(#raise)"><path d="M1066 322L1166 140Q1176 126 1184 132T1184 150L1072 325Z" fill="#dfe6ee"/><path d="M1066 322L1180 134" stroke="#fff" stroke-width="2"/><path d="M1168 158L1177 142" stroke="#1d4fa8" stroke-width="4" stroke-linecap="round"/></g></g></g></g></g>"""
save("header.svg", W, H, "Jack Bowra: small fixes for other people's software", hero, css)

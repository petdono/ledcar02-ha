"""Draw the README SVGs using Python 3 and Font Awesome Free 6.7.2."""
from pathlib import Path
import math
import sys
from urllib.request import urlopen
from xml.etree import ElementTree

out = Path(__file__).resolve().parents[1] / "docs"
out.mkdir(exist_ok=True)
credit = "Font Awesome Free 6.7.2 (c) 2024 Fonticons, Inc. https://fontawesome.com/license/free Icons CC BY 4.0. Scaled and recolored."


def icon(key, x, y, h, color):
    file = "brands/bluetooth-b" if key == "bluetooth" else "solid/" + key
    url = f"https://raw.githubusercontent.com/FortAwesome/Font-Awesome/6.7.2/svgs/{file}.svg"
    data = (Path(sys.argv[1]) / (key + ".svg")).read_bytes() if len(sys.argv)>1 else urlopen(url, timeout=20).read()
    root = ElementTree.fromstring(data)
    path = root.find("{http://www.w3.org/2000/svg}path").get("d")
    scale = h / 512
    return f'<path fill="{color}" transform="translate({x} {y}) scale({scale})" d="{path}"/>'


def label(x, y, text, size, color="#f7fbff", weight=700, spacing=0):
    return f'<text x="{x}" y="{y}" fill="{color}" font-family="DejaVu Sans,Arial,sans-serif" font-size="{size}" letter-spacing="{spacing}" font-weight="{weight}">{text}</text>'


def save(name, w, h, content):
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">\n<!-- {credit} -->\n{content}\n</svg>\n'
    ElementTree.fromstring(svg)
    (out / (name + ".svg")).write_text(svg, encoding="utf8")


hero = """<defs>
<linearGradient id="bg" x2="1" y2="0.6"><stop stop-color="#071220"/><stop offset="1" stop-color="#171433"/></linearGradient>
<linearGradient id="led" x1="0" y1="1" x2="1" y2="0">
<stop stop-color="#5cfbd0"/><stop offset=".32" stop-color="#2bdfff"/><stop offset=".62" stop-color="#957aff"/><stop offset=".87" stop-color="#ff5bc2"/><stop offset="1" stop-color="#ffbf74"/>
</linearGradient>
<pattern id="dots" width="24" height="24" patternUnits="userSpaceOnUse"><circle cx="12" cy="12" r="1.4" fill="#a5bbee" opacity=".20"/></pattern>
<clipPath id="frame"><rect width="1200" height="360" rx="26"/></clipPath></defs>
<g clip-path="url(#frame)"><rect width="1200" height="360" fill="url(#bg)"/><rect x="624" width="580" height="360" fill="url(#dots)"/>"""
for i in range(2):
    d = f"M{665+i*65} 404 l138 -138 c50 -50 -42 -78 19 -139 l60 -60 c50 -50 128 19 75 72 l-47 47 c-56 56 28 116 80 64 l260 -260"
    for width, alpha in [(62,.045),(34,.10),(21,.18),(12,1),(4,.85)]:
        paint = "#fff" if width == 4 else "url(#led)"
        hero += f'<path d="{d}" fill="none" stroke="{paint}" stroke-width="{width}" stroke-opacity="{alpha}"/>'
hero += icon("bluetooth",57,51,30,"#69f3dc") + label(91,74,"HOME ASSISTANT",21,"#69f3dc",700,4)
hero += label(49,188,"LEDCAR-02",91,spacing=-4)
hero += label(56,238,"Bluetooth RGB lighting",34,"#c6d2eb",400)
for x, key, color, title in [(58,"bolt","#f9c774","Local"),(206,"palette","#fa83c4","Effects"),(380,"sliders","#76d9ff","Two strands")]:
    hero += icon(key,x,288,25,color) + label(x+37,309,title,22)
save("hero",1200,360,hero+"</g>")
save("install",346,68,'<rect width="346" height="68" rx="16" fill="#6bf1dc"/>'+icon("download",26,19,30,"#071220")+label(76,43,"Add to HACS",28,"#071220"))
bar = '<rect width="1200" height="158" rx="20" fill="#0a1326"/>'
for j,name in enumerate(["Rainbow flow","Comet","Blue on green","Violet fade"]):
    x=32+290*j
    bar+=label(x,49,name,22)
    for i in range(19):
        t=i/18
        c=[f"hsl({int(t*320)},95%,65%)", "#49eced", "#57a5ff" if i%6<2 else "#32ec99", "#ea8aff"][j]
        a=[1, .09+.91*((t+.25)%1)**3, 1 if i%6<2 else .5, .1+.9*math.sin(t*math.pi)**2][j]
        bar+=f'<rect x="{x+i*14}" y="78" width="10" height="44" rx="5" fill="{c}" opacity="{a:.3f}"/>'
save("effects",1200,158,bar)

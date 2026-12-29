"""Rebuild both strand icons with Python and Pillow."""
from math import cos, sin, pi
from pathlib import Path
from PIL import Image, ImageDraw

out = Path(__file__).resolve().parents[1] / "custom_components/ledcar02/brand"
out.mkdir(exist_ok=True)
image = Image.new("RGBA", (1024, 1024))
draw = ImageDraw.Draw(image)
draw.rounded_rectangle((0, 0, 1023, 1023), radius=230, fill="#0b1429")
# Parallel light strips with round tips and a continuous S bend.
for offset, start, end in [(-130,(65,255,211),(43,166,255)), (130,(139,106,255),(255,101,193))]:
    for i in range(1001):
        t = i / 1000
        x = 512 + offset - 155 * cos(pi * t)
        y = 800 - 576 * t
        r = 64
        color = tuple(round(a + (b-a)*t) for a,b in zip(start,end))
        draw.ellipse((x-r,y-r,x+r,y+r),fill=color)
for size, name in [(256,"icon.png"),(512,"icon@2x.png")]:
    image.resize((size,size), Image.Resampling.LANCZOS).save(out/name, optimize=True)

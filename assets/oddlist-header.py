#!/usr/bin/env python3
"""Плашка-полоса ODD·LIST по шаблону obsidian-header.webp:
оранжевая лента ODDFRAME + имя приложения под ней."""
from PIL import Image, ImageDraw, ImageFont

BRAND = "/root/design/brand"
FONT = f"{BRAND}/daysone.ttf"
W, H = 600, 150
ORANGE, INK, CREAM = (244, 81, 19), (24, 22, 21), (247, 239, 225)

img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
d = ImageDraw.Draw(img)
band_h = 92
d.rectangle((0, 0, W, band_h), fill=ORANGE + (255,))
d.rectangle((0, band_h, W, H), fill=INK + (255,))

def fit(text, target, start=100):
    s = start
    while s > 8:
        f = ImageFont.truetype(FONT, s)
        if d.textlength(text, font=f) <= target:
            return f
        s -= 2
    return ImageFont.truetype(FONT, 8)

f1 = fit("ODDFRAME", W - 60)
t1 = d.textlength("ODDFRAME", font=f1)
b1 = f1.getbbox("ODDFRAME")
d.text(((W - t1) / 2, (band_h - (b1[3] - b1[1])) / 2 - b1[1]), "ODDFRAME", font=f1, fill=INK)

f2 = fit("ODD·LIST", 340)
t2 = d.textlength("ODD·LIST", font=f2)
b2 = f2.getbbox("ODD·LIST")
mid = band_h + (H - band_h) / 2
d.text(((W - t2) / 2, mid - (b2[3] - b2[1]) / 2 - b2[1]), "ODD·LIST", font=f2, fill=CREAM)

img.save(f"{BRAND}/oddlist-header.webp", quality=92)
print("готово:", img.size)

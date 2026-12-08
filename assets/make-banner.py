#!/usr/bin/env python3
"""Бренд-баннер README: чёрная бумага + кейлайн-локап + полоса ODDFRAME/ODD·LIST."""
from PIL import Image

BRAND = "/root/design/brand"
W, H = 1200, 200

# фон — плоское поле мастера (тот же тон, что у плиток)
master = Image.open(f"{BRAND}/bg-jobs-black.webp").convert("RGB")
S = 46
interior = master.crop((S + 14, S + 14, master.width - S - 14, master.height - S - 14))
bg = interior.resize((W, H), Image.LANCZOS)

logo = Image.open(f"{BRAND}/logo-keyline-small.webp").convert("RGBA")
strip = Image.open(f"{BRAND}/oddlist-header.webp").convert("RGBA")
lh = 150
lw = int(logo.width * lh / logo.height)
sw = int(strip.width * lh / strip.height)
gap = (W - lw - sw) // 3
ly = (H - lh) // 2
bg.paste(logo, (gap, ly), logo)
bg.paste(strip, (gap * 2 + lw, ly), strip)

bg.save("/root/projects/oddlist/docs/banner.png", optimize=True)
import os
print("banner:", W, "x", H, os.path.getsize("/root/projects/oddlist/docs/banner.png") // 1024, "KB")

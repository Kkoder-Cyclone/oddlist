#!/usr/bin/env python3
"""Ассеты ODD·LIST по брендбуку: ровный тёмный фон с заломами из мастера
bg-jobs-black.webp + эмблема CYCLONE (кроп прозрачного локапа)."""
import numpy as np
from PIL import Image

BRAND = "/root/design/brand"
MASTER = Image.open(f"{BRAND}/bg-jobs-black.webp").convert("RGB")
S = 46  # зона рваной каемки в мастере
W0, H0 = MASTER.size

# --- 1. фон: плоское поле мастера -> 1080x2340, без рваной рамки (края даёт окно) ---
interior = MASTER.crop((S + 14, S + 14, W0 - S - 14, H0 - S - 14))
w, h = 1080, 2340
base = np.asarray(interior.resize((w, h), Image.LANCZOS), np.float32)

x = np.arange(w, dtype=np.float32)[None, :]
y = np.arange(h, dtype=np.float32)[:, None]

# --- 2. небошльшие заломы: мягкие ступени света на сгибах (tanh-кромка) ---
rng = np.random.default_rng(7)
shade = np.zeros((h, w), np.float32)
CREASES = [
    # px, py, угол (рад), полуширина, сила (+ светлее / - темнее)
    (0.18 * w, 0.22 * h, 0.45, 130.0, 2.6),
    (0.85 * w, 0.34 * h, -0.30, 170.0, -2.2),
    (0.25 * w, 0.62 * h, 0.20, 220.0, 1.8),
    (0.75 * w, 0.82 * h, -0.52, 150.0, -2.6),
    (0.45 * w, 0.95 * h, 0.35, 190.0, 1.4),
]
for px, py, ang, half, amp in CREASES:
    d = (x - px) * np.cos(ang) + (y - py) * np.sin(ang)
    shade += amp * np.tanh(d / half)
# широкая волна освещения — бумага не «пустая», но ровная
broad = 1.6 * np.sin(y / 900.0 + x / 2100.0) + 1.1 * np.sin(x / 1500.0 - y / 1700.0)
img = base + (shade + broad)[..., None]

# --- 3. мелкое зерно (глаже, чем у плиток: 1.4 против 2.3) ---
g = rng.normal(0, 1.4, (h, w)).astype(np.float32)[..., None]
img = np.clip(img + g + g * 0.35 * (img[..., 1:2] / 60.0), 0, 255).astype(np.uint8)
out = Image.fromarray(img)
out.save(f"{BRAND}/paper-smooth-screen.webp", quality=88)
print("фон:", out.size, "тон(среднее):", img.reshape(-1, 3).mean(axis=0).round(1))

# --- 4. эмблема CYCLONE: левый квадрат прозрачного локапа ---
logo = Image.open(f"{BRAND}/logo-keyline-small.webp").convert("RGBA")
emblem = logo.crop((0, 0, 123, 123))
emblem.save(f"{BRAND}/logo-emblem.png")
print("эмблема:", emblem.size)

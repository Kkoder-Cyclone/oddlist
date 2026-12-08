#!/usr/bin/env python3
"""Бренд-графика репо: архитектурные схемы на ru/en/zh, бейджи, разделитель-squiggle."""
import glob
from PIL import Image, ImageDraw, ImageFont

BRAND = "/root/projects/oddlist/docs"
FONT_H = "/root/design/brand/daysone.ttf"
INK, ORANGE, CREAM, MUTED = (24, 22, 21), (244, 81, 19), (243, 233, 215), (138, 125, 109)
GREEN, BLUE, YELLOW = (107, 143, 74), (90, 122, 168), (217, 154, 15)

def cjk_font(size):
    for p in glob.glob("/usr/share/fonts/noto-cjk/*.ttc") + glob.glob("/usr/share/fonts/noto-cjk/*.otf"):
        return ImageFont.truetype(p, size)
    return None

master = Image.open("/root/design/brand/bg-jobs-black.webp").convert("RGB")
S = 60

def paper(w, h):
    return master.crop((S, S, master.width - S, master.height - S)).resize((w, h), Image.LANCZOS)

L = {
 "ru": {
  "title": "ODD·LIST — АРХИТЕКТУРА", "input": "ВВОД",
  "input_l": ["галерея (omalauncher pick)", "share-щит Android -> ~/Downloads", "ручной ввод пути", "клавиатура / диктовка"],
  "app": "OWL APP 47-oddlist", "app_l": ["список: категории, кол-во, заметки", "магазин: Days One, кольцо-прогресс", "черновик импорта: галочки, дедуп", "история, шеринг, язык интерфейса", "состояние: view/opt/lang (persist)"],
  "tile": "ПЛИТКА 48-oddlist-todo", "tile_l": ["остаток + первые 3 пункта", "двойной режим: демо / файл", "тап -> приложение через drawer"],
  "be": "БЭКЕНД  oddlist.py", "be_l": ["хранилище: list/history(30)/import", "атомарная запись (tmp+fsync+flock)", "воркер: фото -> движок -> черновик", "notify по готовности", "текст шеринга, merge-draft"],
  "ocr": "OCR ЗАПАС", "ocr_l": ["tesseract -l rus", "-negate для тёмных фото", "ODDLIST_NO_GLM=1 — принудительно"],
  "vis": "VISION-АГЕНТ", "vis_l": ["настроенный endpoint", "мультимодальная модель", "JSON-черновик пунктов"], "vis_n": "ключ: окружение/config, не диск",
  "data": "ДАННЫЕ  ~/.local/share/oddlist", "data_l": ["list.json     активный список", "history.json  завершённые, cap 30", "import.json   черновик + стадия", "photo-<ts>.jpg  удаляется после merge"],
  "store": "МАГАЗИН  omarchy-widgets", "store_l": ["слот: widgets/kkoder-cyclone", "oddlist-todo v1.2 dual-mode", "PR #844 merged"],
  "phone": "ТРУБКА ВЛАДЕЛЬЦА", "phone_l": ["omalauncher", "Arch ARM в proot"],
  "a1": "путь фото", "a2": "читает json", "a3": "запуск воркера", "a4": "LLM недоступен", "a5": "vision", "a6": "открывает app", "a7": "публикация", "a8": "атомарная запись -> file() перечитывает живьём",
 },
 "en": {
  "title": "ODD·LIST — ARCHITECTURE", "input": "INPUT",
  "input_l": ["gallery  (omalauncher pick)", "Android share sheet -> ~/Downloads", "manual path input", "keyboard / dictation"],
  "app": "OWL APP 47-oddlist", "app_l": ["list view: categories, qty, notes", "shop mode: Days One, progress ring", "import draft: take-checks, dedup", "history, share, UI language", "state: view/opt/lang (persist)"],
  "tile": "TILE 48-oddlist-todo", "tile_l": ["counter + next 3 preview", "dual mode: demo persist / file", "tap -> open app via drawer"],
  "be": "BACKEND  oddlist.py", "be_l": ["store: list/history(30)/import", "atomic writes (tmp+fsync+flock)", "worker: photo -> engine -> draft", "notify on done", "share text, merge-draft dedup"],
  "ocr": "OCR FALLBACK", "ocr_l": ["tesseract -l rus", "-negate for dark photos", "ODDLIST_NO_GLM=1 forces it"],
  "vis": "VISION AGENT", "vis_l": ["configured endpoint", "multimodal model", "JSON item draft"], "vis_n": "key: env/config, never disk",
  "data": "DATA  ~/.local/share/oddlist", "data_l": ["list.json     active items", "history.json  done lists, cap 30", "import.json   draft + stage", "photo-<ts>.jpg  deleted on merge"],
  "store": "STORE  omarchy-widgets", "store_l": ["slot: widgets/kkoder-cyclone", "oddlist-todo v1.2 dual-mode", "PR #844 merged"],
  "phone": "OWNER PHONE", "phone_l": ["omalauncher", "Arch ARM in proot"],
  "a1": "photo path", "a2": "reads json", "a3": "spawns worker", "a4": "llm unavailable", "a5": "vision", "a6": "opens app", "a7": "publish", "a8": "atomic write -> file() re-reads live",
 },
 "zh": {
  "title": "ODD·LIST — 架构", "input": "输入",
  "input_l": ["相册 (omalauncher pick)", "Android 分享 → ~/Downloads", "手动输入路径", "键盘 / 语音输入"],
  "app": "OWL 应用 47-oddlist", "app_l": ["列表：分类、数量、备注", "购物模式：Days One、进度环", "导入草稿：勾选、去重", "历史、分享、界面语言", "状态：view/opt/lang (persist)"],
  "tile": "小组件 48-oddlist-todo", "tile_l": ["剩余数 + 前 3 项预览", "双模式：演示 / 文件", "点按 → 经 drawer 打开应用"],
  "be": "后端  oddlist.py", "be_l": ["存储：list/history(30)/import", "原子写入 (tmp+fsync+flock)", "工作进程：照片 → 引擎 → 草稿", "完成后 notify", "分享文本、合并去重"],
  "ocr": "OCR 备用", "ocr_l": ["tesseract -l rus", "深色照片先 -negate", "ODDLIST_NO_GLM=1 强制使用"],
  "vis": "视觉代理", "vis_l": ["已配置的端点", "多模态模型（带视觉）", "JSON 条目草稿"], "vis_n": "密钥：环境/config，不入盘",
  "data": "数据  ~/.local/share/oddlist", "data_l": ["list.json     当前清单", "history.json  已完成，上限 30", "import.json   草稿 + 阶段", "photo-<ts>.jpg  合并后删除"],
  "store": "商店  omarchy-widgets", "store_l": ["槽位：widgets/kkoder-cyclone", "oddlist-todo v1.2 双模式", "PR #844 已合并"],
  "phone": "机主手机", "phone_l": ["omalauncher", "Arch ARM (proot)"],
  "a1": "照片路径", "a2": "读取 json", "a3": "启动工作进程", "a4": "LLM 不可用", "a5": "视觉", "a6": "打开应用", "a7": "发布", "a8": "原子写入 → file() 实时重读",
 },
}

def draw(lang):
    T = L[lang]
    W, H = 1400, 790
    img = paper(W, H)
    d = ImageDraw.Draw(img)
    fzh = cjk_font(19) if lang == "zh" else None
    fb = fzh or ImageFont.truetype("/usr/share/fonts/TTF/DejaVuSans.ttf", 17)
    fzh_s = cjk_font(14) if lang == "zh" else None
    fs = fzh_s or ImageFont.truetype("/usr/share/fonts/TTF/DejaVuSans.ttf", 14)
    d.text((40, 26), T["title"], font=ImageFont.truetype(FONT_H, 30), fill=ORANGE)
    d.line((40, 72, W - 40, 72), fill=ORANGE, width=2)

    def box(x, y, w, h, title, lines, border=ORANGE):
        d.rounded_rectangle((x, y, x + w, y + h), 14, fill=(12, 11, 10), outline=border, width=3)
        d.text((x + 18, y + 12), title, font=ImageFont.truetype(FONT_H, 19), fill=ORANGE)
        yy = y + 52
        for ln in lines:
            d.text((x + 18, yy), ln, font=fb, fill=CREAM)
            yy += 26

    def arrow(x1, y1, x2, y2, label="", color=ORANGE):
        import math
        d.line((x1, y1, x2, y2), fill=color, width=3)
        ang = math.atan2(y2 - y1, x2 - x1)
        dx, dy = math.cos(ang), math.sin(ang)
        d.polygon([(x2, y2), (x2 - 14 * dx + 7 * dy, y2 - 14 * dy - 7 * dx), (x2 - 14 * dx - 7 * dy, y2 - 14 * dy + 7 * dx)], fill=color)
        if label:
            d.text(((x1 + x2) / 2 + 8, (y1 + y2) / 2 - 22), label, font=fs, fill=MUTED)

    box(40, 120, 300, 150, T["input"], T["input_l"])
    box(400, 100, 330, 200, T["app"], T["app_l"])
    box(400, 340, 330, 130, T["tile"], T["tile_l"])
    box(790, 100, 330, 230, T["be"], T["be_l"])
    box(790, 370, 330, 110, T["ocr"], T["ocr_l"], border=YELLOW)
    box(1180, 100, 180, 130, T["vis"], T["vis_l"], border=GREEN)
    d.text((1180 + 18, 240), T["vis_n"], font=fs, fill=MUTED)
    box(400, 540, 330, 150, T["data"], T["data_l"], border=YELLOW)
    box(790, 520, 330, 120, T["store"], T["store_l"], border=BLUE)
    box(40, 540, 300, 130, T["phone"], T["phone_l"], border=MUTED)

    arrow(340, 195, 400, 195, T["a1"])
    arrow(340, 605, 400, 605, T["a2"])
    arrow(730, 180, 790, 180, T["a3"])
    arrow(955, 330, 955, 370, T["a4"])
    arrow(1120, 165, 1180, 165, T["a5"])
    arrow(565, 340, 565, 305, T["a6"])
    arrow(730, 560, 790, 580, T["a7"])
    arrow(400, 615, 340, 615, "")
    d.text((300, 700), T["a8"], font=fs, fill=MUTED)
    arrow(955, 490, 955, 520, "")
    img.save(f"{BRAND}/architecture-{lang}.png", optimize=True)

for lg in ("ru", "en", "zh"):
    draw(lg)
    import os
    print(lang_tail := f"{BRAND}/architecture-{lg}.png", os.path.getsize(f"{BRAND}/architecture-{lg}.png") // 1024, "KB")

# бейджи и разделитель — как раньше
bw, bh = 220, 34
badges = paper(bw * 3, bh)
bd = ImageDraw.Draw(badges)
for i, (t1, t2, col) in enumerate([("version", "1.1 / 1.2", ORANGE), ("owl engine", "1.17 ok", GREEN), ("store", "merged + v1.2", BLUE)]):
    x = i * bw
    bd.rectangle((x, 0, x + bw - 1, bh - 1), outline=col, width=2)
    bd.text((x + 12, 8), t1, font=ImageFont.truetype("/usr/share/fonts/TTF/DejaVuSans.ttf", 13), fill=MUTED)
    bd.text((x + 90, 7), t2, font=ImageFont.truetype(FONT_H, 15), fill=CREAM)
badges.save(f"{BRAND}/badges.png", optimize=True)

dw, dh = 1200, 30
import math
div = paper(dw, dh)
dd = ImageDraw.Draw(div)
pts = [(x, 15 + math.sin(x / 60) * 4 + math.sin(x / 17) * 1.5) for x in range(10, dw - 60, 6)]
dd.line(pts, fill=ORANGE, width=2)
cx, cy = dw - 45, 15
arc = [(cx + math.cos(-3.14 + t / 19 * 4.4) * (14 - t / 19 * 11), cy + math.sin(-3.14 + t / 19 * 4.4) * (14 - t / 19 * 11) * 0.85) for t in range(20)]
dd.line(arc, fill=ORANGE, width=2)
div.save(f"{BRAND}/divider.png", optimize=True)
print("badges + divider ok")
import os
os.remove(f"{BRAND}/architecture.png")

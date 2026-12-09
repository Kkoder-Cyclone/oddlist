<div align="center">
  <img src="docs/banner.png" alt="CYCLONE ODDFRAME — ODD·LIST" width="100%">
</div>

# ODD·LIST — списки покупок

owl-приложение + плитка 2x2 для omalauncher. Фирменный стиль **CYCLONE ODDFRAME**: чёрная рваная бумага, шрифт Days One, росчерк-Squiggle, оранжевый `#F45113`.

![](docs/badges.png)

**Версии:** app 1.2 · tile 1.2 · **Магазин:** слот `widgets/kkoder-cyclone/oddlist-todo` (PR #844 смёржен; v1.2 — PR #853)
> Ревьюер-аудитор: **Kelvin · qwen · Arch Linux ARM** — ревью 09.12.2026, отчёт: [REVIEW.md](REVIEW.md).

![](docs/divider.png)

---

## 🇷🇺 Русский

### Функции
- **Список** — пункты с категориями (продукты / аптека / бытовое / другое), количеством, заметками и флагом «если будет». Тап по кружку — куплено, тап по имени — правка.
- **Импорт из фото** — список из скриншота переписки или бумажного списка: LLM-зрение (мультимодальная модель из твоего конфига) вытаскивает пункты, категории, «3 кг» → количество, комментарий → заметку, «если будет» → флаг. Черновик с галочками «взять», дедупликация (регистр, ё→е, пунктуация не мешают). Без сети — офлайн tesseract.
- **Магазин** — отдельный экран для похода: чёрная бумага, типография Days One, кольцо-прогресс с остатком, крупные строки, вычёркивание одним тапом.
- **Завершение** — «завершить» → подтверждение → весь список в **историю** (30 последних), оттуда «скопировать в новый».
- **Поделиться** — текст списка ☑/☐ в буфер или в шеринг Android.

### Как работает импорт из фото
```
галерея (omalauncher pick) ─┐
share-щит Android ──────────┼─→ копия фото → vision-модель (из конфига) → черновик → правки → слияние в список
ручной ввод пути ───────────┘                     ↓ ошибка сети
                                              tesseract -l rus → черновик
```
Ключ и endpoint vision-модели — в `config.json` (`VISION_API_KEY` или свой `key_env`); живёт только в памяти воркера. Фото удаляется после слияния.

### Архитектура

![](docs/architecture-ru.png)

### Скриншоты
| Список | Магазин — вычёркивание купленного | Плитка |
|---|---|---|
| ![](docs/screenshots/app-list.jpg) | ![](docs/screenshots/shop.jpg) | ![](docs/screenshots/tile.png) |

### Разработчики
- **CYCLONE ODDFRAME** — студия дизайна и разработки · GitHub: [Kkoder-Cyclone](https://github.com/Kkoder-Cyclone)
- **Claude Code** — со-разработчик: интерфейс, бэкенд, бренд-ассеты. Коммиты несут `Co-Authored-By: Claude Code`.


> **Ограничение переносимости:** виджеты читают данные из `~/.local/share/oddlist/` и используют шрифты/ассеты бренда из системных путей omalauncher — рассчитано на установку внутри omalauncher/Mistral Launcher у root-пользователя. Магазинная версия плитки (`oddlist-todo`) самодостаточна и работает у любого пользователя.

### Установка
```bash
# виджеты → ~/.config/omalauncher/widgets/, скрипт → ~/scripts/ (chmod +x)
pacman -S tesseract tesseract-data-rus imagemagick   # офлайн-OCR
owl-check widgets/47-oddlist.owl                      # 0 ошибок
```
Vision-модель: `~/.local/share/oddlist/config.json` — url, models, key_env. Модель — мультимодальная, со зрением (что пропишешь, то и работает). Без конфига — tesseract. Данные: `~/.local/share/oddlist/` — схемы в [docs/DATA.md](docs/DATA.md), бренд в [docs/BRAND.md](docs/BRAND.md), публикация в [docs/PUBLISH.md](docs/PUBLISH.md).

---

## 🇬🇧 English

**ODD·LIST** — a shopping-list owl app + 2x2 tile for omalauncher / Mistral Launcher, in the **CYCLONE ODDFRAME** brand style (torn black paper, Days One, squiggle, orange `#F45113`).

**Features:** manual list with categories, quantities, notes and an "if available" flag · **photo import** (a chat screenshot or a paper list) via a configured multimodal vision model with an offline tesseract fallback, draft with checkboxes and dedup · a dedicated **shopping mode**: dark paper, Days One typography, progress ring, big tap targets · **list completion** to a 30-entry history with "copy into new" · share as ☑/☐ text.

**Architecture**

![](docs/architecture-en.png)

**Photo import flow:** gallery (`omalauncher pick`) / Android share sheet / manual path → local copy → your configured vision model (items, categories, qty, notes, flags) → editable draft with "take" checkboxes → merge with dedup. Network fail → tesseract. The vision key (`VISION_API_KEY` or your own `key_env`) lives only in the worker's memory; the photo is deleted after merge.

**Install:** copy `widgets/*.owl` to `~/.config/omalauncher/widgets/`, `scripts/oddlist.py` to `~/scripts/`; `pacman -S tesseract tesseract-data-rus imagemagick` for offline OCR. Data schemas: [docs/DATA.md](docs/DATA.md).

**Developers:** CYCLONE ODDFRAME studio ([Kkoder-Cyclone](https://github.com/Kkoder-Cyclone)) and **Claude Code** as co-author — commits carry `Co-Authored-By: Claude Code`.

---

## 🇨🇳 中文

**ODD·LIST** — 适用于 omalauncher / Mistral Launcher 的购物清单 owl 应用和 2x2 小组件，采用 **CYCLONE ODDFRAME** 品牌风格（黑色撕纸、Days One、橙色 `#F45113`）。

**功能：** 手动列表，支持分类、数量、备注和"如有"标记 · **照片导入**（聊天截图或纸质清单）通过多模态视觉模型识别，离线 tesseract 作为备用，草稿带勾选和去重 · 独立的**购物模式**：深色纸张、Days One 字体、进度环、大点击区域 · **清单完成**归入历史（30 条），可"复制为新清单" · 以 ☑/☐ 文本分享。

**导入流程：** 相册 (`omalauncher pick`) / Android 分享 / 手动路径 → 本地副本 → 视觉模型（条目、分类、数量、备注、标记）→ 可编辑草稿 → 去重合并。网络失败 → tesseract。视觉密钥仅存在于工作进程内存中（`VISION_API_KEY` 或自定义 `key_env`）；合并后照片即删除。

**架构**

![](docs/architecture-zh.png)

**开发者：** CYCLONE ODDFRAME 工作室 ([Kkoder-Cyclone](https://github.com/Kkoder-Cyclone)) 与 **Claude Code** — 联合作者，提交带有 `Co-Authored-By: Claude Code`。

---

<div align="center">

MIT · CYCLONE ODDFRAME · 2026

</div>

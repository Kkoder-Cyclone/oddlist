#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ODD·LIST backend — списки покупок для omalauncher (python3, только stdlib).

Команды:
  init                                  создать пустые файлы, если нет
  add <name> [cat] [qty] [note] [maybe] пункт в активный список;
                                        те же поля можно ключ=значение (name=… cat=…)
  toggle <id>                           куплено/не куплено
  del <id>                              удалить пункт
  edit <id> поле=значение…              поля: name/cat/qty/note/maybe/done
  archive                               список уходит в history.json (cap 30), list.json очищается
  restore <hist-id>                     пункты истории -> активный список (done=false, новые id)
  merge-draft [id,id…]                  import.json.draft -> list.json (дедуп), фото удаляется;
                                        без аргументов — весь черновик, с ними — только эти id
  draft-edit <id> поле=значение…        правка строки черновика (name/cat/qty/note/maybe)
  share                                 текст списка в stdout (для owl share())
  import-pick                           воркер: omalauncher pick -> распознавание
  import-start <path>                   воркер: путь дан сразу -> распознавание
  import-cancel                         убить воркер, stage=idle
  _worker pick|start <path>             внутренняя команда (отдельная сессия)

Правила: этот скрипт — единственный писатель /root/.local/share/oddlist/*.json;
все записи атомарные (tmp + os.replace) под flock. Категории:
продукты|аптека|бытовое|другое (неизвестное -> другое).
Vision-бэкенд задается в config.json (каталог данных): url, models,
key_env, key_file — кто какие прописывает, такие и на борту. Модель
должна быть мультимодальной (со зрением). Ключ живет только в памяти
процесса, в логи не пишется. ODDLIST_NO_VISION=1 форсирует tesseract.
"""
import base64
import fcntl
import glob
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import urllib.request
from contextlib import contextmanager

DATA = os.path.join(os.path.expanduser("~"), ".local/share/oddlist")
F_LIST = os.path.join(DATA, "list.json")
F_HIST = os.path.join(DATA, "history.json")
F_IMP = os.path.join(DATA, "import.json")
F_PID = os.path.join(DATA, "worker.pid")
F_LOG = os.path.join(DATA, "worker.log")
F_LOCK = os.path.join(DATA, ".lock")
ENV_FILE = "/root/.infra/env"

CATS = ("продукты", "аптека", "бытовое", "другое")
# vision-бэкенд: endpoint/models/ключ — только из config.json данных
DEFAULT_VISION = {"url": "", "models": [], "key_env": "VISION_API_KEY", "key_file": ""}

def vision_cfg():
    cfg = dict(DEFAULT_VISION)
    try:
        user = json.load(open(os.path.join(DATA, "config.json"), encoding="utf-8")).get("vision", {})
        cfg.update(user)
    except Exception:
        pass
    return cfg
MEDIA = {".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png", ".webp": "image/webp"}
HIST_CAP = 30
TRUE_SET = {"1", "true", "yes", "y", "on", "да", "ок"}
FALSE_SET = {"0", "false", "no", "n", "off", "нет", ""}
EDIT_KEYS = ("name", "cat", "qty", "note", "maybe", "done")

PROMPT = """Вытащи из изображения список покупок. Это скриншот переписки; UI-хром (время, батарея, кнопки, «изменено», служебные сообщения) игнорируй.
Верни СТРОГО JSON без markdown: {"items":[{"name":"...","cat":"продукты|аптека|бытовое|другое","qty":"...","note":"...","maybe":true|false}]}
Правила: тёмный скриншот = светлый текст на тёмном фоне; «если будет» -> maybe=true (в note её НЕ писать); «маме», «Наташе», «несколько видов» -> note; вес/количество («3 кг») -> qty; аптечное (таблетки, лосьон, мазь) -> cat=аптека; корм для животных, бытовая химия, хозтовары -> cat=бытовое."""

USAGE = __doc__.split("Команды:")[1].split("Правила:")[0].strip()


def now():
    return int(time.time())


def die(msg, code=1):
    print(msg, file=sys.stderr)
    sys.exit(code)


# ---------- файлы: атомарная запись под flock ----------

@contextmanager
def locked():
    os.makedirs(DATA, exist_ok=True)
    fd = os.open(F_LOCK, os.O_RDWR | os.O_CREAT, 0o600)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX)
        yield
    finally:
        fcntl.flock(fd, fcntl.LOCK_UN)
        os.close(fd)


def load(path, default):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return default
    except Exception as e:
        print(f"предупреждение: {os.path.basename(path)} не читается ({e}), начинаю с чистого",
              file=sys.stderr)
        return default


def save(path, obj):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
        f.write("\n")
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)
    try:
        os.chmod(path, 0o600)
    except OSError:
        pass


def fresh_list(name="покупки"):
    t = now()
    return {"v": 1, "id": f"l-{t}", "name": name, "created": t, "updated": t, "items": []}


def fresh_import(stage="idle", **kw):
    d = {"v": 1, "stage": stage, "engine": "", "photo": "", "draft": [], "error": "", "ts": now()}
    d.update(kw)
    return d


def load_list():
    return load(F_LIST, fresh_list())


def load_hist():
    return load(F_HIST, {"v": 1, "lists": []})


def load_imp():
    return load(F_IMP, fresh_import())


# ---------- мелкие помощники ----------

def parse_cat(s):
    s = str(s or "").strip().lower()
    return s if s in CATS else "другое"


def parse_bool(s, field="значение"):
    t = str(s).strip().lower()
    if t in TRUE_SET:
        return True
    if t in FALSE_SET:
        return False
    die(f"{field}: непонятное значение «{s}» (жду 1/0, да/нет)")


def norm(s):
    """Ключ дедупа: нижний регистр, ё->е, без пунктуации-скобок, сжатые пробелы."""
    s = re.sub(r"[()\"'.,!?;:«»]", " ", str(s))
    return " ".join(s.split()).lower().replace("ё", "е")


def next_id(items):
    base = now()
    taken = {i.get("id") for i in items}
    n = 1
    while f"i-{base}{n}" in taken:
        n += 1
    return f"i-{base}{n}"


def find(items, iid):
    for i in items:
        if i.get("id") == iid:
            return i
    return None


def split_kv(args):
    """аргументы вида поле=значение для известных полей -> dict, остальное -> список."""
    kv, pos = {}, []
    for a in args:
        k, eq, v = a.partition("=")
        if eq and k in EDIT_KEYS:
            kv[k] = v
        else:
            pos.append(a)
    return kv, pos


def prune_photos(keep_n=3):
    photos = sorted(glob.glob(os.path.join(DATA, "photo-*")), key=os.path.getmtime, reverse=True)
    for p in photos[keep_n:]:
        try:
            os.remove(p)
        except OSError:
            pass


def notify(text):
    try:
        subprocess.run(["omalauncher", "notify", "ODD·LIST", text], timeout=20,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception:
        pass


def tag_ids(items):
    """черновику нужны стабильные id: owl правит строки и передаёт «взять» списком id."""
    base = now()
    for n, d in enumerate(items):
        if isinstance(d, dict) and not d.get("id"):
            d["id"] = f"d-{base}{n + 1}"
    return items


# ---------- команды ----------

def cmd_init(args):
    os.makedirs(DATA, exist_ok=True)
    with locked():
        if not os.path.exists(F_LIST):
            save(F_LIST, fresh_list())
        if not os.path.exists(F_HIST):
            save(F_HIST, {"v": 1, "lists": []})
        if not os.path.exists(F_IMP):
            save(F_IMP, fresh_import())
    print("init: ок, данные в " + DATA)


def cmd_add(args):
    kv, pos = split_kv(args)
    name = (kv.get("name") or (pos[0] if pos else "")).strip()
    if not name:
        die("add: нужно имя пункта")
    cat = kv.get("cat", "")
    qty = kv.get("qty", "")
    note = kv.get("note", "")
    maybe_raw = kv.get("maybe", "")
    done_raw = kv.get("done", "")
    for tok in (t.strip() for t in pos[1:]):
        low = tok.lower()
        if not cat and low in CATS:
            cat = tok
        elif not qty and any(ch.isdigit() for ch in tok):
            qty = tok
        elif low in ("maybe", "да", "если будет"):
            maybe_raw = maybe_raw or "1"
        else:
            note = (note + " " + tok).strip()
    item = {"id": "", "name": name, "cat": parse_cat(cat), "qty": qty.strip(),
            "note": note.strip(), "maybe": parse_bool(maybe_raw or "0", "maybe"),
            "done": parse_bool(done_raw or "0", "done"), "src": "hand", "ts": now()}
    with locked():
        lst = load_list()
        item["id"] = next_id(lst["items"])
        lst["items"].append(item)
        lst["updated"] = now()
        save(F_LIST, lst)
    print(f"добавлено: {name} ({item['cat']}) [{item['id']}]")


def cmd_toggle(args):
    if not args:
        die("toggle: нужен id пункта")
    iid = args[0]
    with locked():
        lst = load_list()
        it = find(lst["items"], iid)
        if not it:
            die(f"toggle: нет пункта {iid}")
        it["done"] = not it.get("done", False)
        lst["updated"] = now()
        save(F_LIST, lst)
    print(("☑ куплено: " if it["done"] else "☐ не куплено: ") + it["name"])


def cmd_del(args):
    if not args:
        die("del: нужен id пункта")
    iid = args[0]
    with locked():
        lst = load_list()
        before = len(lst["items"])
        lst["items"] = [i for i in lst["items"] if i.get("id") != iid]
        if len(lst["items"]) == before:
            die(f"del: нет пункта {iid}")
        lst["updated"] = now()
        save(F_LIST, lst)
    print("удалено: " + iid)


def apply_fields(obj, args):
    """поле=значение для name/cat/qty/note/maybe/done — общее для edit и draft-edit."""
    for a in args:
        k, eq, v = a.partition("=")
        if not eq:
            die(f"edit: жду поле=значение, пришло «{a}»")
        k = k.strip()
        if k == "name":
            if not v.strip():
                die("edit: пустое имя")
            obj["name"] = v.strip()
        elif k == "cat":
            if v.strip().lower() not in CATS:
                obj["cat"] = "другое"
            else:
                obj["cat"] = v.strip().lower()
        elif k == "qty":
            obj["qty"] = v.strip()
        elif k == "note":
            obj["note"] = v.strip()
        elif k == "maybe":
            obj["maybe"] = parse_bool(v, "maybe")
        elif k == "done":
            obj["done"] = parse_bool(v, "done")
        else:
            die(f"edit: неизвестное поле «{k}» (name/cat/qty/note/maybe/done)")


def cmd_edit(args):
    if len(args) < 2:
        die("edit: нужен id и хотя бы одно поле=значение (" + "/".join(EDIT_KEYS) + ")")
    iid = args[0]
    with locked():
        lst = load_list()
        it = find(lst["items"], iid)
        if not it:
            die(f"edit: нет пункта {iid}")
        apply_fields(it, args[1:])
        lst["updated"] = now()
        save(F_LIST, lst)
    print(f"правка: {it['name']} [{iid}]")


def cmd_draft_edit(args):
    if len(args) < 2:
        die("draft-edit: нужен id и хотя бы одно поле=значение (" + "/".join(EDIT_KEYS) + ")")
    did = args[0]
    with locked():
        imp = load_imp()
        d = find(imp.get("draft") or [], did)
        if not d:
            die(f"draft-edit: в черновике нет {did}")
        apply_fields(d, args[1:])
        imp["ts"] = now()
        save(F_IMP, imp)
    print(f"правка черновика: {d['name']} [{did}]")


def cmd_archive(args):
    with locked():
        lst = load_list()
        if not lst["items"]:
            die("archive: список пуст — архивировать нечего")
        t = now()
        entry = {"id": lst["id"], "name": lst["name"], "created": lst["created"],
                 "doneAt": t, "items": lst["items"]}
        hist = load_hist()
        hist["lists"].append(entry)
        if len(hist["lists"]) > HIST_CAP:
            hist["lists"] = hist["lists"][-HIST_CAP:]
        save(F_HIST, hist)
        save(F_LIST, fresh_list())
    print(f"архив: «{entry['name']}» — {len(entry['items'])} пунктов; "
          f"в истории {len(hist['lists'])} записей")


def cmd_restore(args):
    if not args:
        die("restore: нужен id записи истории")
    hid = args[0]
    with locked():
        hist = load_hist()
        entry = next((e for e in hist["lists"] if e.get("id") == hid), None)
        if not entry:
            die(f"restore: в истории нет {hid}")
        lst = load_list()
        new_items = []
        for src in entry.get("items", []):
            it = dict(src)
            it["id"] = next_id(lst["items"] + new_items)
            it["done"] = False
            it["ts"] = now()
            new_items.append(it)
        if lst["items"]:
            lst["items"].extend(new_items)
            lst["updated"] = now()
            how = f"добавлено {len(new_items)} к текущим {len(lst['items']) - len(new_items)}"
        else:
            lst = fresh_list(entry.get("name") or "покупки")
            lst["items"] = new_items
            lst["updated"] = now()
            how = f"новый список «{lst['name']}», {len(new_items)} пунктов"
        save(F_LIST, lst)
    print("restore: " + how)


def cmd_merge(args):
    want = None
    if args:
        want = set()
        for a in args:
            want.update(t for t in (tok.strip() for tok in a.split(",")) if t)
        if not want:
            die("merge-draft: не выбран ни один пункт (пустой список id)")
    with locked():
        imp = load_imp()
        draft = imp.get("draft") or []
        if not draft:
            die("merge-draft: черновик пуст")
        lst = load_list()
        have = {norm(i["name"]) for i in lst["items"]}
        added, dups = 0, 0
        for d in draft:
            if not isinstance(d, dict):
                continue
            if want is not None and str(d.get("id", "")) not in want:
                continue
            name = str(d.get("name", "")).strip()
            if not name:
                continue
            if norm(name) in have:
                dups += 1
                continue
            lst["items"].append({
                "id": next_id(lst["items"]), "name": name, "cat": parse_cat(d.get("cat", "")),
                "qty": str(d.get("qty", "") or "").strip(),
                "note": str(d.get("note", "") or "").strip(),
                "maybe": bool(d.get("maybe")), "done": False,
                "src": d.get("src") if d.get("src") in ("hand", "llm", "ocr") else "llm",
                "ts": now()})
            have.add(norm(name))
            added += 1
        lst["updated"] = now()
        save(F_LIST, lst)
        photo = imp.get("photo") or ""
        if photo and photo.startswith(DATA + os.sep + "photo-") and os.path.exists(photo):
            try:
                os.remove(photo)
            except OSError:
                pass
        save(F_IMP, fresh_import())
    print(f"merge: в список {added}, дубликатов пропущено {dups}")


def cmd_share(args):
    lst = load_list()
    lines = [lst.get("name") or "покупки"]
    for i in lst["items"]:
        mark = "☑" if i.get("done") else "☐"
        note = str(i.get("note") or "").strip()
        if i.get("maybe"):
            # «если будет» уже говорит сам за себя — из заметки убираем дубль
            note = ", ".join(p.strip() for p in note.split(",") if p.strip() and "если будет" not in p.lower())
        extra = ", ".join(p for p in (str(i.get("qty") or "").strip(), note) if p)
        s = str(i.get("name") or "")
        if i.get("maybe"):
            s += f" ({extra}, если будет)" if extra else " (если будет)"
        elif extra:
            s += f" ({extra})"
        lines.append(f"{mark} {s}")
    print("\n".join(lines))


# ---------- импорт: воркер ----------

def worker_running():
    try:
        with open(F_PID) as f:
            pid = int(f.read().strip())
    except Exception:
        return 0
    return pid if os.path.exists(f"/proc/{pid}") else 0


def spawn_worker(worker_args):
    os.makedirs(DATA, exist_ok=True)
    log = open(F_LOG, "wb")
    try:
        p = subprocess.Popen(
            [sys.executable, os.path.abspath(__file__), "_worker"] + worker_args,
            stdin=subprocess.DEVNULL, stdout=log, stderr=log,
            start_new_session=True, cwd="/", env=dict(os.environ))
    finally:
        log.close()
    with open(F_PID, "w") as f:
        f.write(str(p.pid))
    return p.pid


def cmd_import_pick(args):
    pid = worker_running()
    if pid:
        die(f"импорт уже идёт (pid {pid}); отменить: oddlist.py import-cancel")
    with locked():
        save(F_IMP, fresh_import(stage="pick"))
    pid = spawn_worker(["pick"])
    print(f"воркер запущен (pid {pid}); ждём выбор файла, ход в import.json")


def cmd_import_start(args):
    pid = worker_running()
    if pid:
        die(f"импорт уже идёт (pid {pid}); отменить: oddlist.py import-cancel")
    if not args:
        die("import-start: нужен путь к фото")
    path = args[0]
    if not os.path.isfile(path):
        die(f"файла нет: {path}")
    with locked():
        save(F_IMP, fresh_import(stage="pick"))
    pid = spawn_worker(["start", path])
    print(f"воркер запущен (pid {pid}); фото {os.path.basename(path)}, ход в import.json")


def cmd_import_cancel(args):
    pid = 0
    try:
        with open(F_PID) as f:
            pid = int(f.read().strip())
    except Exception:
        pid = 0
    stopped = ""
    if pid and os.path.exists(f"/proc/{pid}"):
        # воркер стартует с start_new_session — pid = лидер своей группы,
        # убиваем группу целиком (tesseract/magick тоже)
        def _kg(sig):
            try:
                os.killpg(pid, sig)
            except (ProcessLookupError, PermissionError):
                try:
                    os.kill(pid, sig)
                except (ProcessLookupError, PermissionError):
                    pass
        _kg(signal.SIGTERM)
        for _ in range(20):
            if not os.path.exists(f"/proc/{pid}"):
                break
            time.sleep(0.1)
        else:
            _kg(signal.SIGKILL)
        stopped = f" (воркер {pid} остановлен)"
    try:
        os.remove(F_PID)
    except OSError:
        pass
    with locked():
        save(F_IMP, fresh_import())
    print("импорт отменён" + stopped)


def finish_fail(msg):
    with locked():
        save(F_IMP, fresh_import(stage="fail", error=msg))
    print(f"воркер: fail — {msg}", file=sys.stderr)


def worker(mode, arg=None):
    try:
        if mode == "pick":
            with locked():
                save(F_IMP, fresh_import(stage="pick"))
            try:
                out = subprocess.run(["omalauncher", "pick"], capture_output=True,
                                     text=True, timeout=3600)
            except subprocess.TimeoutExpired:
                finish_fail("время выбора файла вышло; начни импорт заново")
                return
            except FileNotFoundError:
                finish_fail("команда omalauncher недоступна")
                return
            paths = [l.strip() for l in (out.stdout or "").splitlines() if l.strip()]
            if paths:
                # omalauncher pick печатает ответ JSON-списком: ["путь", …] — разворачиваем
                try:
                    arr = json.loads(paths[0])
                    if isinstance(arr, list):
                        paths = [str(p).strip() for p in arr if str(p).strip()] + paths[1:]
                except Exception:
                    pass
            if not paths:
                with locked():
                    save(F_IMP, fresh_import(stage="idle"))
                return
            src = paths[0]
        else:
            src = arg or ""
            if not os.path.isfile(src):
                finish_fail(f"файл не найден: {src}")
                return
        recognize(src)
    finally:
        try:
            os.remove(F_PID)
        except OSError:
            pass


def recognize(src):
    no_vision = os.environ.get("ODDLIST_NO_VISION") == "1"
    ext = os.path.splitext(src)[1].lower()
    if ext not in MEDIA:
        ext = ".jpg"
    dest = os.path.join(DATA, f"photo-{now()}{ext}")
    try:
        shutil.copyfile(src, dest)
    except Exception as e:
        finish_fail(f"не удалось скопировать фото: {e}")
        return
    prune_photos()
    engine = "ocr" if no_vision else "llm"
    with locked():
        save(F_IMP, fresh_import(stage=engine, engine=engine, photo=dest))

    vision_note = ""
    if engine == "llm":
        try:
            items = vision_items(dest)
        except Exception as e:
            vision_note = f"Vision не ответил ({str(e)[:150]}). "
            with locked():
                save(F_IMP, fresh_import(stage="ocr", engine="ocr", photo=dest))
        else:
            items = tag_ids(items)
            with locked():
                save(F_IMP, fresh_import(stage="done", engine="llm", photo=dest, draft=items))
            notify(f"распознано {len(items)} пунктов")
            return

    items, err = ocr_items(dest)
    if err:
        finish_fail(vision_note + err + " Добавьте пункты вручную или попробуйте другое фото.")
        return
    with locked():
        save(F_IMP, fresh_import(stage="done", engine="ocr", photo=dest, draft=tag_ids(items)))
    notify(f"распознано {len(items)} пунктов (tesseract, проверьте)")


def load_key(cfg):
    name = cfg.get("key_env") or "VISION_API_KEY"
    if os.environ.get(name):
        return os.environ[name]
    kf = cfg.get("key_file")
    if kf and os.path.isfile(kf):
        with open(kf, encoding="utf-8") as f:
            for line in f:
                t = line.strip()
                if t.startswith("export "):
                    t = t[len("export "):]
                if t.startswith(name + "="):
                    return t.split("=", 1)[1].strip().strip('"').strip("'")
    raise RuntimeError("ключ vision не найден: " + name + " (окружение или " + (kf or "key_file") + ")")


def vision_items(path):
    """LLM-зрение: endpoint/models/ключ — из config.json. Ключ только в памяти."""
    cfg = vision_cfg()
    if not cfg.get("url") or not cfg.get("models"):
        raise RuntimeError("vision не настроен: заполните config.json (модель мультимодальная, со зрением; docs/DATA.md)")
    key = load_key(cfg)
    with open(path, "rb") as f:
        b64 = base64.b64encode(f.read()).decode()
    media = MEDIA.get(os.path.splitext(path)[1].lower(), "image/jpeg")
    last = "нет попыток"
    for model in cfg["models"]:
        body = {
            "model": model,
            "max_tokens": 2000,
            "messages": [{"role": "user", "content": [
                {"type": "image",
                 "source": {"type": "base64", "media_type": media, "data": b64}},
                {"type": "text", "text": PROMPT}]}],
        }
        req = urllib.request.Request(
            cfg["url"], data=json.dumps(body).encode(),
            headers={"Content-Type": "application/json", "Authorization": "Bearer " + key,
                     "anthropic-version": "2023-06-01"})
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                out = json.loads(r.read())
        except Exception as e:
            last = f"{model}: {type(e).__name__}"
            continue
        text = "".join(b.get("text", "") for b in out.get("content", []) if isinstance(b, dict))
        s, e2 = text.find("{"), text.rfind("}")
        if s < 0 or e2 <= s:
            last = f"{model}: в ответе нет JSON"
            continue
        try:
            raw = json.loads(text[s:e2 + 1]).get("items") or []
        except Exception as ex:
            last = f"{model}: JSON не разобрался ({ex})"
            continue
        draft = []
        for d in raw:
            if not isinstance(d, dict):
                continue
            name = str(d.get("name", "")).strip()
            if not name:
                continue
            note = str(d.get("note", "") or "").strip()
            maybe = bool(d.get("maybe"))
            if maybe:
                # «если будет» живёт во флаге maybe — из заметки убираем, чтобы не дублировалась
                note = ", ".join(p.strip() for p in note.split(",")
                                 if p.strip() and "если будет" not in p.lower())
            # заметка, повторяющая имя или его часть («на развес» у корма), не нужна;
            # служебные префиксы из начала строки («в аптеке …») — тоже
            low = name.lower()
            note = ", ".join(p.strip() for p in note.split(",")
                             if p.strip() and p.strip().lower() not in low)
            note = re.sub(r"^\s*(в\s+)?аптеке[:;,]?\s*", "", note, flags=re.IGNORECASE).strip(" ,;")
            draft.append({"name": name, "cat": parse_cat(d.get("cat", "")),
                          "qty": str(d.get("qty", "") or "").strip(),
                          "note": note,
                          "maybe": maybe, "src": "llm"})
        if draft:
            return draft
        last = f"{model}: пустой список"
    raise RuntimeError(last)


def ocr_items(src):
    """tesseract -l rus; тёмное фото сначала -negate. Пустые и короче 2 символов — долой."""
    if shutil.which("tesseract") is None:
        return [], "tesseract не установлен (pacman -S tesseract tesseract-data-rus)"
    tmp = None
    try:
        inp = src
        try:
            out = subprocess.run(
                ["magick", src, "-colorspace", "Gray", "-format", "%[fx:mean]", "info:"],
                capture_output=True, text=True, timeout=60)
            mean = float((out.stdout or "1").strip() or 1)
            if 0 <= mean < 0.45:
                fd, tmp = tempfile.mkstemp(suffix=".png", dir=DATA)
                os.close(fd)
                neg = subprocess.run(["magick", src, "-negate", tmp],
                                     capture_output=True, timeout=120)
                if neg.returncode == 0:
                    inp = tmp
        except (FileNotFoundError, ValueError, subprocess.SubprocessError):
            pass  # без magick/оценки — распознаём как есть
        r = subprocess.run(["tesseract", inp, "stdout", "-l", "rus"],
                           capture_output=True, text=True, timeout=300)
        lines = [l.strip() for l in (r.stdout or "").splitlines()]
        lines = [l for l in lines if len(l) >= 2]
        if not lines:
            return [], "tesseract не нашёл текст на фото"
        return [{"name": l, "cat": "продукты", "qty": "", "note": "", "maybe": False,
                 "src": "ocr"} for l in lines], ""
    except FileNotFoundError:
        return [], "tesseract/magick не найдены в PATH"
    except subprocess.SubprocessError as e:
        return [], f"tesseract упал: {e}"
    finally:
        if tmp:
            try:
                os.remove(tmp)
            except OSError:
                pass


# ---------- запуск ----------

def main(argv):
    if not argv:
        die("ODD·LIST backend\n\n  " + USAGE.replace("\n", "\n  "), 2)
    cmd, rest = argv[0], argv[1:]
    if cmd == "_worker":
        if not rest or rest[0] not in ("pick", "start"):
            die("_worker: жду pick | start <path>", 2)
        worker(rest[0], rest[1] if len(rest) > 1 else None)
        return
    table = {
        "init": cmd_init, "add": cmd_add, "toggle": cmd_toggle, "del": cmd_del,
        "edit": cmd_edit, "archive": cmd_archive, "restore": cmd_restore,
        "merge-draft": cmd_merge, "share": cmd_share,
        "draft-edit": cmd_draft_edit,
        "import-pick": cmd_import_pick, "import-start": cmd_import_start,
        "import-cancel": cmd_import_cancel,
    }
    fn = table.get(cmd)
    if not fn:
        die(f"неизвестная команда «{cmd}»\n\n  " + USAGE.replace("\n", "\n  "), 2)
    fn(rest)


if __name__ == "__main__":
    main(sys.argv[1:])

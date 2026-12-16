#!/usr/bin/env python3
"""Очередь генерации автотестов по нескольким тест-кейсам (скилл orchestrator). Запуск из корня проекта:

  python3 <каталог скилла>/scripts/autotest_queue.py add <каталог | файл со списком ключей | ключ ...> - добавить в очередь
  python3 <каталог скилла>/scripts/autotest_queue.py status                - сводка очереди
  python3 <каталог скилла>/scripts/autotest_queue.py skip <№ | ключ> <причина> - пропустить пункт (решил человек)
  python3 <каталог скилла>/scripts/autotest_queue.py block <№ | ключ> <причина> - отказ разбора ТК или сборки класса
  python3 <каталог скилла>/scripts/autotest_queue.py retry <№ | ключ> - повторить заблокированный пункт после исправления
  python3 <каталог скилла>/scripts/autotest_queue.py clear                 - удалить очередь (пункты в работе не трогает)

Очередь - .gigacode/data/autotest/QUEUE.md, таблица «№ | Источник | Ключ | Статус | Примечание».
Статус пункта скрипт сам выводит из файлов генерации (.gigacode/data/autotest/<ключ>/):
todo - не начат, in-progress - есть TC.md или PLAN.md, done - запуск прошёл на текущем коде без заглушек, blocked - проверка ТК FAIL
или разбор не удался (команда block, примечание «разбор: ...»), skipped - пропущен человеком. Ключ у файла ТК находится по строке
«Файл источника» в TC.md (её пишет tc_convert.py).
Каталог: каждый файл .md .xml .json .log .txt - один пункт; тест-класс .java .kt - пункт на каждый тест-метод
(<файл>#<метод>): переносятся все тесты класса, вопроса «какой тест» нет. Каталог с *-result.json (Allure) -
один пункт. Каталог с кодом тестов - пакет переноса: строка в .gigacode/data/autotest/PACKAGES.md, по ней
tc_plan.py кладёт новые тесты в <пакет тестов>.<имя каталога>[.<подкаталог>]. Файл .txt, где каждая непустая строка - ключ ТК, - список ключей.
Ошибка в любом источнике отменяет весь add до записи очереди и пакетов.
Повторный add не дублирует пункты и возвращает 0 для известного источника. Python 3.8+, только стандартная библиотека.
Код выхода: 0 - выполнено, 1 - нечего добавить или очереди нет, 2 - неверные аргументы.
"""
import json
import os
import re
import sys
from datetime import date
from pathlib import Path

AUTOTEST = Path(".gigacode") / "data" / "autotest"
QUEUE = AUTOTEST / "QUEUE.md"
KEY = re.compile(r"[A-Z][A-Z0-9]*-T[0-9]+")
SUFFIXES = {".md", ".xml", ".json", ".log", ".txt", ".java", ".kt"}
SKIP_DIRS = {".git", ".gigacode", ".idea", ".gradle", "target", "build", "out", "node_modules"}
HEADER = "| № | Источник | Ключ | Статус | Примечание |"
PACKAGES = AUTOTEST / "PACKAGES.md"
CODE = {".java", ".kt"}
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "autotest-plan" / "scripts"))  # tc_convert: что такое тест-метод
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "autotest-plan" / "scripts" / "helpers"))  # tc_common: имя пакета


def read(path):
    try:
        return Path(path).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return ""


def norm(value):
    return Path(value).as_posix().rstrip("/")


def head_of(text):
    head = {}
    lines = text.split("\n")
    if not lines or lines[0].strip() != "---":
        return head
    for line in lines[1:]:
        if line.strip() == "---":
            break
        if ":" in line:
            name, value = line.split(":", 1)
            head[name.strip()] = value.strip()
    return head


class QueueError(ValueError):
    """Нельзя восстанавливать или перезаписывать частично прочитанную очередь."""


def load():
    """Каждая строка должна сохраниться при следующей записи."""
    if not QUEUE.exists():
        return []
    try:
        lines = QUEUE.read_text(encoding="utf-8-sig").splitlines()
    except (OSError, UnicodeDecodeError) as error:
        raise QueueError("не удалось прочитать QUEUE.md: " + str(error)) from error
    rows = []
    for number, line in enumerate(lines, 1):
        line = line.strip()
        if not line.startswith("|") and not re.match(r"\d+\s*\|", line):
            continue
        if line.startswith("| №") or re.fullmatch(r"[ |:\-]+", line):
            continue
        cells = [c.strip() for c in line.split("|")[1:-1]]
        if (not line.startswith("|") or not line.endswith("|") or len(cells) != 5
                or cells[0] != str(len(rows)+1) or not cells[1] or not re.fullmatch(r"[A-Za-z0-9_-]+", cells[2])
                or cells[3] not in ("todo", "in-progress", "blocked", "skipped", "done")):
            raise QueueError("повреждена строка %d в QUEUE.md. Очередь не изменена" % number)
        rows.append(dict(zip(("n", "source", "key", "status", "note"), cells)))
    if not rows:
        raise QueueError("не удалось прочитать пункты QUEUE.md. Очередь не изменена")
    return rows


def save(rows):
    QUEUE.parent.mkdir(parents=True, exist_ok=True)
    created = head_of(read(QUEUE)).get("created") or date.today().isoformat()
    out = ["---", "created: " + created, "---", "", "# Очередь генерации автотестов", "",
           "Статусы ведёт скрипт по файлам генерации и командам block, retry, skip.", "",
           HEADER, "|---|----------|------|--------|------------|"]
    for r in rows:
        out.append("| %s | %s | %s | %s | %s |" % (r["n"], r["source"], r["key"], r["status"], " ".join(r["note"].replace("|", "/").splitlines())))
    tmp = QUEUE.with_suffix(".tmp")
    tmp.write_text("\n".join(out) + "\n", encoding="utf-8")
    tmp.replace(QUEUE)


def source_id(value):
    import tc_convert
    return value if KEY.fullmatch(value) else tc_convert.source_id(value)


def origins():
    """Файл источника из TC.md -> ключ ТК."""
    found = {}
    for tc in sorted(AUTOTEST.glob("*/TC.md")) if AUTOTEST.is_dir() else []:
        m = re.search(r"(?m)^- Файл источника:\s*(.+?)\s*$", read(tc))
        if m and m.group(1) != "-":
            found[source_id(m.group(1))] = tc.parent.name
    return found


def readiness(key):
    # Один и тот же критерий для очереди, next_action и at_tools done.
    scripts = str(Path(__file__).resolve().parents[2] / "autotest-gen" / "scripts")
    if scripts not in sys.path:
        sys.path.insert(0, scripts)
    import at_tools
    return at_tools.readiness(key)


def state_of(key):
    """Статус и примечание пункта по файлам генерации ключа."""
    folder = AUTOTEST / key
    head = head_of(read(folder / "PLAN.md"))
    check = read(folder / "TC-CHECK.md")
    if head.get("tc_status") == "FAIL" or re.search(r"(?im)^\W*статус:\s*FAIL\b", check):
        return "blocked", "проверка ТК FAIL - нужен исправленный ТК (TC-CHECK.md)"
    if head.get("plan_status") == "reviewed":
        state, reason = readiness(key)
        return (state if state in ("done", "blocked") else "in-progress"), reason
    if head:
        return "in-progress", "plan_status: " + head.get("plan_status", "-")
    if (folder / "TC.md").is_file():
        return "in-progress", "ТК разобран, плана нет"
    return "todo", "-"


def sync(rows):
    """Ключи у файлов ТК и статусы - из файлов генерации. skipped не трогает."""
    links = origins()
    for r in rows:
        if r["status"] == "skipped":
            continue
        if r["key"] == "-" and source_id(r["source"]) in links:
            r["key"] = links[source_id(r["source"])]
        if r["key"] != "-":
            status, note = state_of(r["key"])
            if r["status"] == "blocked" and status in ("todo", "in-progress"):
                if r["note"].startswith("сборка:"):
                    continue  # повтор только по явной команде retry или после успешного запуска
                if r["note"].startswith("разбор:") and not (AUTOTEST / r["key"] / "PLAN.md").exists():
                    continue
            r["status"], r["note"] = status, note
        elif r["status"] not in ("todo", "blocked"):
            r["status"] = "todo"
    return rows


def is_allure(folder):
    return any(folder.glob("*-result.json"))


def collect(target):
    """Аргумент add -> список источников (путь или ключ)."""
    path = Path(target)
    if KEY.fullmatch(target):
        return [target]
    if path.is_dir():
        return walk(path, code_only=has_code(path))
    if path.is_file():
        return keys_or_file(path)
    if "#" in target:
        source = Path(target.partition("#")[0])
        if source.is_file() and source.suffix.lower() in CODE and source_id(target) in {source_id(m) for m in keys_or_file(source)}:
            return [target]
    return []


def walk(folder, code_only=False):
    """Каталог Allure - один пункт; иначе файлы по расширению и вложенные каталоги по порядку имён.
    code_only - каталог старых тестов: только тест-классы с тест-методами, остальные файлы пропускаются."""
    if is_allure(folder) and not code_only:
        return [norm(folder)]
    items = []
    for sub in sorted(folder.iterdir()):
        if sub.is_symlink() or sub.name.startswith(".") or sub.name in SKIP_DIRS:
            continue
        if sub.is_dir():
            items.extend(walk(sub, code_only))
        elif code_only:
            if sub.suffix.lower() in CODE:
                methods = [i for i in keys_or_file(sub) if "#" in i]
                items.extend(methods)
                SKIPPED[0] += int(not methods)
            else:
                SKIPPED[0] += 1
        elif sub.suffix.lower() in SUFFIXES:
            items.extend(keys_or_file(sub))
    return items


SKIPPED = [0]


def has_code(folder):
    return any(f.suffix.lower() in CODE for f in folder.rglob("*") if not any(p in SKIP_DIRS for p in f.parts))


def keys_or_file(path):
    if path.suffix.lower() in CODE:  # тест-класс: пункт на каждый тест-метод
        import tc_convert
        try:
            methods = tc_convert.test_methods(path.read_text(encoding="utf-8-sig"))
        except (OSError, UnicodeDecodeError) as error:
            raise ValueError("ФАЙЛ НЕ ЧИТАЕТСЯ: " + str(path) + " - " + str(error)) from error
        except LookupError as error:
            raise ValueError(str(error) + " (" + norm(path) + ")") from error
        return [norm(path) + "#" + m for m in methods]
    if path.suffix.lower() == ".txt":
        lines = [l.strip() for l in read(path).split("\n") if l.strip()]
        if lines and all(KEY.fullmatch(l) for l in lines):
            return lines
    return [norm(path)]


def package_name(part):
    import tc_common
    return tc_common.package_segment(part)


def source_root(folder):
    """Передан корень исходников (.../src/test/java): общий каталог всех тест-классов внутри и «-» - без своего
    сегмента пакета; подкаталоги от общего каталога - подпакеты."""
    parts = folder.resolve().parts
    if len(parts) < 3 or parts[-1] != "java" or parts[-2] not in ("test", "main"):
        return None
    dirs = [f.parent.resolve() for f in folder.rglob("*") if f.suffix.lower() in CODE]
    if not dirs:
        return None
    common = Path(os.path.commonpath([str(d) for d in dirs]))
    return common


def remember_package(folder):
    """Каталог с кодом тестов -> строка «| <каталог> | <пакет> |» в PACKAGES.md (повтор не дублирует)."""
    if is_allure(folder) or not has_code(folder):
        return ""
    common = source_root(folder)
    if common is not None:
        folder, pkg = common, "-"
    else:
        pkg = package_name(folder.resolve().name)
    text = read(PACKAGES) or ("# Пакеты переноса\n\nПишет autotest_queue.py add, читает tc_plan.py: тесты из каталога -"
                              " в <пакет тестов>.<пакет>[.<подкаталог>] (пакет «-» - без своего сегмента). Руками не правится.\n\n| Каталог | Пакет |\n|---|---|\n")
    row = "| " + norm(folder.resolve()) + " | " + pkg + " |"
    if row not in text:
        PACKAGES.parent.mkdir(parents=True, exist_ok=True)
        PACKAGES.write_text(text.rstrip("\n") + "\n" + row + "\n", encoding="utf-8")
    return pkg


REQUEST = AUTOTEST.parent / "REQUEST.json"


def save_request(args):
    REQUEST.parent.mkdir(parents=True, exist_ok=True)
    temp = REQUEST.with_suffix(".tmp")
    temp.write_text(json.dumps(args, ensure_ascii=False), encoding="utf-8")
    temp.replace(REQUEST)


def cmd_add(targets):
    rows = sync(load())
    links = origins()
    known = {source_id(r["source"]) for r in rows} | {r["key"] for r in rows if r["key"] != "-"}
    # Сначала проверить все аргументы. Иначе один неверный путь незаметно сокращает пакет переноса.
    batches, added = [], 0
    for target in targets:
        SKIPPED[0] = 0
        try:
            items = collect(target)
        except (ValueError, OSError) as error:
            print(str(error))
            return 1
        if not items:
            print("НЕ НАЙДЕНО: " + target + " - проверь путь, имя тест-метода или ключ вида CODE-T123")
            return 1
        if any(re.search(r"[|\n\r]", item) for item in items):
            print("НЕДОПУСТИМЫЙ ПУТЬ: в имени файла есть | или перевод строки")
            return 1
        batches.append((target, items, SKIPPED[0]))
    for target, items, skipped in batches:
        if Path(target).is_dir():
            pkg = remember_package(Path(target))
            if pkg:
                print("ПАКЕТ: " + norm(target) + " -> <пакет тестов>" + ("" if pkg == "-" else "." + pkg) + " (подкаталоги - подпакеты)")
            if skipped:
                print("ПРОПУЩЕНО: файлов без тест-методов " + str(skipped) + " (классы шагов, данные) - не пункты очереди")
        for item in items:
            identity = source_id(item)
            key = links.get(identity)
            if identity in known or key in known:
                continue
            known.add(identity)
            if key:
                known.add(key)
            rows.append({"n": str(len(rows) + 1), "source": item, "key": item if KEY.fullmatch(item) else "-",
                         "status": "todo", "note": "-"})
            added += 1
    if not rows:
        print("ОЧЕРЕДЬ ПУСТА: добавлять нечего")
        return 1
    save(sync(rows))
    save_request(["autotest", "queue"])
    print("ДОБАВЛЕНО: %d · УЖЕ БЫЛО: %d · ВСЕГО: %d" % (added, len(rows) - added, len(rows)))
    print("ФАЙЛ: " + QUEUE.as_posix())
    return 0


def summary(rows):
    counts = {s: 0 for s in ("done", "in-progress", "todo", "blocked", "skipped")}
    for r in rows:
        counts[r["status"]] = counts.get(r["status"], 0) + 1
    return "готово %d из %d · в работе %d · ждут %d · заблокировано %d · пропущено %d" % (
        counts["done"], len(rows), counts["in-progress"], counts["todo"], counts["blocked"], counts["skipped"])


def current(rows):
    """Следующий пункт: сначала в работе, потом первый todo."""
    for status in ("in-progress", "todo"):
        for r in rows:
            if r["status"] == status:
                return r
    return None


def cmd_status():
    rows = load()
    if not rows:
        print("ОЧЕРЕДИ НЕТ: " + QUEUE.as_posix())
        return 1
    sync(rows)  # Запрос статуса только читает. Таблицу обновляет переход к следующему пункту.
    print("ОЧЕРЕДЬ: " + summary(rows))
    for r in rows:
        if r["status"] in ("blocked", "skipped", "in-progress"):
            print("%s %s · %s · %s · %s" % (r["status"].upper(), r["n"], r["source"], r["key"], r["note"]))
    nxt = current(rows)
    print("СЛЕДУЮЩИЙ: " + ("%s · %s" % (nxt["n"], nxt["source"]) if nxt else "нет"))
    return 0


def cmd_mark(which, status, reason):
    rows = sync(load())
    matches = [r for r in rows if which != "-" and which in (r["n"], r["key"], r["source"])]
    if not matches:
        print("НЕТ ПУНКТА: " + which)
        return 1
    if len(matches) != 1:
        print("НЕОДНОЗНАЧНО: укажи номер одного пункта")
        return 1
    item = matches[0]
    if status == "retry":
        if item["status"] != "blocked" or not item["note"].startswith(("разбор:", "сборка:")):
            print("НЕЛЬЗЯ: повтор возможен только после block. Результат проверки или запуска исправляется по причине блокировки")
            return 1
        item["status"], item["note"] = "todo", "-"
        label = "ВОЗОБНОВЛЁН"
    elif status == "skipped":
        item["status"], item["note"] = status, reason or "пропущен человеком"
        label = "ПРОПУЩЕН"
    else:
        if item["status"] == "done":
            print("НЕЛЬЗЯ: пункт уже выполнен")
            return 1
        planned = item["key"] != "-" and (AUTOTEST / item["key"] / "PLAN.md").is_file()
        item["status"], item["note"] = "blocked", ("сборка: " if planned else "разбор: ") + (reason or "нет результата")
        label = "ЗАБЛОКИРОВАН"
    save(sync(rows))
    print("%s: %s · %s" % (label, item["n"], item["source"]))
    return 0


def cmd_clear():
    rows = load()
    if not rows:
        print("ОЧЕРЕДИ НЕТ")
        return 1
    QUEUE.unlink()
    print("ОЧЕРЕДЬ УДАЛЕНА: пунктов было %d; файлы генерации .gigacode/data/autotest/<ключ>/ не тронуты" % len(rows))
    return 0


def main(args):
    try:
        return dispatch(args)
    except QueueError as error:
        print("ОШИБКА: " + str(error))
        return 1


def dispatch(args):
    if args[:1] == ["add"] and len(args) > 1:
        return cmd_add(args[1:])
    if args == ["status"]:
        return cmd_status()
    if args[:1] in (["skip"], ["block"]) and len(args) > 1:
        return cmd_mark(args[1], "skipped" if args[0] == "skip" else "blocked", " ".join(args[2:]))
    if args[:1] == ["retry"] and len(args) == 2:
        return cmd_mark(args[1], "retry", "")
    if args == ["clear"]:
        return cmd_clear()
    print("Использование: autotest_queue.py add <каталог | файл со списком ключей | ключ ...> | status | retry <№ | ключ> | skip|block <№ | ключ> <причина> | clear")
    return 2


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv[1:]))

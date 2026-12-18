#!/usr/bin/env python3
"""Разбор кода старого теста агентом pvatf-code-analyst (скилл autotest-plan). Запуск из корня проекта:

  python3 <скилл>/scripts/code_read.py task <ключ> [--add "<слова человека>"]  - задание агенту
  python3 <скилл>/scripts/code_read.py merge <ключ>                            - проверить ответ, записать шаги в TC.md

Старый тест может лежать в другом проекте: скрипт сам находит тело теста, подготовку, очистку и файлы классов,
которые тест вызывает (родитель, классы шагов, данные), - в проекте старого теста. Основной чат этот проект не читает.
Задание: .gigacode/data/autotest/<ключ>/tasks/CODE.md. Ответ агента: .gigacode/data/autotest/<ключ>/CODE.md.
merge проверяет ответ: каждая строка тела попала в шаг или в «Не шаги», каждая проверка - в шаг с ожидаемым
результатом, места «файл:строка» существуют, чужих тестов нет. Ошибка - TC.md не меняется.
Круги считает скрипт: 3 задания без результата - СТОП и вопрос человеку. Ответ человека (--add) начинает счёт заново.
Код выхода: 0 - выполнено, 1 - нужно действие, 2 - неверный запуск. Python 3.8+, только стандартная библиотека.
"""
import hashlib
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent / "helpers"))  # модули скилла
import code_source as cs  # noqa: E402 - копия shared/scripts

DATA = Path(".gigacode") / "data" / "autotest"
ROUNDS = 3
SELF = "python3 .gigacode/skills/autotest-plan/scripts/code_read.py"
TABLES = {"Шаги": ["№", "Действие", "Тестовые данные", "Ожидаемый результат", "Код"],
          "Не шаги": ["Код", "Почему"], "Не найдено": ["Вызов", "Код"]}
PLACE = re.compile(r"^(.+\.(?:java|kt)):(\d+)(?:-(\d+))?$")
CHECK = re.compile(r"\bassert\w*\s*[({]|\.should\w*\s*\(|\.(?:statusCode|isEqualTo|isNotNull|isTrue|isFalse)\s*\(\s*[^)\s]"
                   r"|\.(?:isNotNull|isTrue|isFalse|isNotEmpty)\s*\(\s*\)|\bfail\s*\(")
SECRET = re.compile(r"(?i)((?:password|passwd|pwd|token|secret|sid|cookie|authorization)\w*\s*[=:]\s*[\"']?)([^\s\"',;)]+)")
PROJECT = Path(".gigacode") / "data" / "PROJECT.md"
PROJECT_HEAD = ("# Проект автотестов\n\nОбщие решения для всех тестов этого проекта. Их читают скрипты набора при каждом тесте.\n"
                "Файл не удалять. Каталоги .gigacode/data/autotest/<ключ>/ - рабочие файлы одного теста, их можно удалить.\n\n")
LOGIC = ("inline", "steps")
SKIP = {".git", ".gigacode", "openspec", ".idea", ".gradle", "target", "build", "out", "node_modules"}


def out(*lines):
    sys.stdout.buffer.write(("\n".join(str(l) for l in lines) + "\n").encode("utf-8"))


def read(path):
    return cs.read(path)


def mask(value):
    return SECRET.sub(lambda m: m.group(1) + "***", value)


def folder(key):
    return DATA / key


def field(tc, name):
    m = re.search(r"(?m)^- " + re.escape(name) + r":\s*(.*?)\s*$", tc)
    return m.group(1) if m else ""


def project_logic():
    """Логика шагов проекта из PROJECT.md (её определил агент pvatf-code-analyst по первому старому тесту). Нет - ""."""
    m = re.search(r"(?m)^- Логика шагов: (inline|steps)\b", read(PROJECT))
    return m.group(1) if m else ""


def save_logic(value, origin):
    text = read(PROJECT) or PROJECT_HEAD
    line = "- Логика шагов: " + value + " (определил pvatf-code-analyst по тесту " + origin + ")"
    text = re.sub(r"(?m)^- Логика шагов:.*$", line, text) if re.search(r"(?m)^- Логика шагов:", text) \
        else text.rstrip("\n") + "\n" + line + "\n"
    PROJECT.parent.mkdir(parents=True, exist_ok=True)
    PROJECT.write_text(text, encoding="utf-8")


def waiting(key):
    """Шаги старого теста ещё не разобраны агентом: tc_plan.py build не строит план."""
    return field(read(folder(key) / "TC.md"), "Разбор кода") == "нужен"


def path_of(key):
    return field(read(folder(key) / "TC.md"), "Файл источника").split("#", 1)[0]


def source_of(key):
    """(путь файла, тест-метод, методы файла) по строке «Файл источника» TC.md. Нет файла или метода - (путь, None, [])."""
    tc = read(folder(key) / "TC.md")
    path = field(tc, "Файл источника").split("#", 1)[0]
    found, name = cs.methods(read(path)), field(tc, "Метод теста")
    return path, next((m for m in found if m["kind"] == "test" and m["name"] == name), None), found


def code_mark(key):
    """Отпечаток кода теста: его метод, подготовка и очистка. Правка соседнего теста его не меняет."""
    path, test, found = source_of(key)
    lines = read(path).splitlines()
    parts = [m for m in found if m is test or m["kind"] in ("before", "after")]
    return hashlib.sha1("\n".join("\n".join(lines[m["first"] - 1:m["end"]]) for m in parts).encode("utf-8")).hexdigest()[:12]


def project_of(path):
    """Корень проекта старого теста: верхний каталог с файлом сборки; нет сборки - корень исходников пакета."""
    start, best = Path(path).resolve().parent, None
    for d in [start] + list(start.parents)[:12]:
        if any((d / n).is_file() for n in ("pom.xml", "build.gradle", "build.gradle.kts")):
            best = d
        elif best:
            break
    package = re.search(r"(?m)^\s*package\s+([\w.]+)", read(path))
    if best or not package:
        return best or start
    depth = len(package.group(1).split("."))
    tail = "/".join(package.group(1).split("."))
    return start.parents[depth - 1] if start.as_posix().endswith("/" + tail) else start


def class_files(path, rounds=3):
    """Файлы классов, которые нужны тесту: родитель, классы шагов, данные. Ищет имена классов из кода в 3 круга."""
    where = {}
    for current, dirs, files in os.walk(str(project_of(path))):
        dirs[:] = sorted(d for d in dirs if d not in SKIP)
        for name in files:
            if cs.is_code(name):
                where.setdefault(Path(name).stem, []).append(Path(current) / name)
    own, seen, queue = Path(path).resolve(), [], [Path(path)]
    for _ in range(rounds):
        names = set()
        for p in queue:
            names |= set(re.findall(r"\b[A-Z]\w+\b", cs.blank(read(p))))
        queue = [f for n in sorted(names) for f in where.get(n, []) if f.resolve() != own and f not in seen]
        seen += queue
    return seen[:60]


CONFIG_FILES = (".properties", ".yml", ".yaml", ".conf")
CONN_KIND = [("сертификат", r"cert|keystore|truststore|ssl|tls|jks|p12|pfx"),
             ("БД", r"jdbc|datasource|database|\bdb\b|db[._-]|schema"),
             ("учётка", r"login|user|username|password|passwd|pwd|pass\b|token|secret|client[._-]?id"),
             ("адрес", r"url|uri|host|port|endpoint|base[._-]?path|baseuri|address|bootstrap|broker")]


def conn_kind(key):
    low = key.lower()
    return next((kind for kind, rx in CONN_KIND if re.search(rx, low)), "")


def config_keys(path):
    """(ключ, строка) из файла настроек. properties - «ключ=», yaml - путь по отступам. Значения не читаются в вывод."""
    keys, stack = [], []
    yaml = path.suffix in (".yml", ".yaml")
    for number, line in enumerate(read(path).splitlines(), 1):
        if not line.strip() or line.lstrip().startswith(("#", "!", "//", "-")):
            continue
        if yaml:
            m = re.match(r"^(\s*)([\w.\-]+)\s*:", line)
            if not m:
                continue
            depth = len(m.group(1))
            stack = [(d, k) for d, k in stack if d < depth] + [(depth, m.group(2))]
            keys.append((".".join(k for _, k in stack), number))
        else:
            m = re.match(r"^\s*([\w.\-]+)\s*[=:]", line)
            if m:
                keys.append((m.group(1), number))
    return keys


def old_connections(key):
    """Подключения старого проекта: ключи настроек с адресами, учётками, сертификатами и БД. Только имена ключей
    и места - значения в файл не попадают. Ключ «используется тестом» - его имя есть в коде теста или его классов."""
    path, _, _ = source_of(key)
    if not path or not Path(path).is_file():
        return None, []
    root = project_of(path)
    code = "\n".join(read(f) for f in [Path(path)] + class_files(path))
    rows = []
    for current, dirs, files in os.walk(str(root)):
        dirs[:] = sorted(d for d in dirs if d not in SKIP)
        for name in sorted(files):
            f = Path(current) / name
            if not name.endswith(CONFIG_FILES) or name.startswith(".env"):
                continue
            for conf_key, number in config_keys(f):
                kind = conn_kind(conf_key)
                if kind:
                    leaf = conf_key.split(".")[-1]
                    used = conf_key in code or ('"' + leaf + '"') in code
                    rows.append((not used, conf_key, show(f) + ":" + str(number), kind, "да" if used else "нет"))
    return root, sorted(rows)[:80]


def write_old_connections(key):
    root, rows = old_connections(key)
    if root is None:
        return 0
    lines = ["# Подключения старого проекта " + key, "",
             "Пишет code_read.py merge. Только имена ключей и места - значений здесь нет. Значения агент pvatf-env-fixer",
             "переносит из файла старого проекта в настройки нового. Человека про них не спрашивают.", "",
             "- Старый проект: " + show(root), "",
             "| Ключ | Файл:строка | Вид | Используется тестом |", "|------|-------------|-----|---------------------|"]
    lines += ["| %s | %s | %s | %s |" % r[1:] for r in rows] or ["| нет | - | - | - |"]
    (folder(key) / "OLD-CONNECTIONS.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return len([r for r in rows if r[4] == "да"])


def show(path):
    try:
        return Path(path).resolve().relative_to(Path(".").resolve()).as_posix()
    except ValueError:
        return Path(path).resolve().as_posix()


def rounds_of(path):
    m = re.search(r"(?m)^- Круг: (\d+)", read(path))
    return int(m.group(1)) if m else 0


def response_id(key):
    path = folder(key) / "CODE.md"
    if not path.is_file():
        return "-"
    return str(path.stat().st_mtime_ns) + "-" + hashlib.sha1(read(path).encode("utf-8")).hexdigest()[:12]


def cmd_task(key, adds):
    tc = read(folder(key) / "TC.md")
    if not field(tc, "Разбор кода"):
        out("РАЗБОР НЕ НУЖЕН: источник " + key + " - не код старого теста")
        return 2
    path, test, found = source_of(key)
    if not test:
        out("НЕТ ТЕСТА: в файле " + (path or "-") + " нет тест-метода " + field(tc, "Метод теста")
            + " - покажи человеку эту строку и остановись")
        return 1
    target = folder(key) / "tasks" / "CODE.md"
    previous, mark = read(target), code_mark(key)
    journal = target.with_name("CODE-ERRORS.md")
    same = not adds and field(previous, "Отпечаток") == mark
    status = read(journal) if same else ""
    if field(status, "Вопрос"):
        out("НУЖНО: спроси человека одной строкой «" + field(status, "Вопрос") + "». Ответ -> "
            + SELF + " task " + key + ' --add "<ответ дословно>"')
        return 1
    errors = re.findall(r"(?m)^- ОШИБКА: (.+)$", status)
    # Круг расходует только отказ merge. Повторный task при обрыве не меняет счётчик.
    current = response_id(key)
    if same and current != "-" and current != (field(status, "Отклонён ответ") or field(previous, "До выдачи")):
        out("ОТВЕТ УЖЕ ЕСТЬ: " + SELF + " merge " + key + " - агента не запускай")
        return 0
    number = (rounds_of(journal) + 1 if errors else max(rounds_of(target), 1)) if same else 1
    if number > ROUNDS:
        out("СТОП: " + str(ROUNDS) + " задания агенту pvatf-code-analyst не помогли. Покажи человеку строки ОШИБКА и спроси одной"
            " строкой «Код теста " + test["name"] + " не разобран: как понять эти строки?». Свой ответ не придумывай;"
            " ответ человека -> " + SELF + " task " + key + " --add \"<ответ дословно>\"", *["ОШИБКА: " + e for e in errors])
        return 1
    place = lambda m: m["name"] + "() - строки " + str(m["first"]) + "-" + str(m["end"])
    lines = ["ЗАДАНИЕ для агента pvatf-code-analyst (файл пишет code_read.py task; руками не правится):", "",
             "- Проект: " + Path(".").resolve().as_posix(), "- Круг: " + str(number),
             "- Ключ: " + key, "- Отпечаток: " + mark, "- До выдачи: " + current,
             "- Файл теста: " + Path(path).resolve().as_posix(), "- Имя файла в ссылках: " + show(path),
             "- Тест-метод: " + place(test) + " · @" + test["mark"]]
    if test["mark"] != "Test":
        lines.append("- Тест с наборами данных или повторами: повтори шаги для каждого набора в порядке набора")
    for kind, title in (("before", "Подготовка"), ("after", "Очистка")):
        lines.append("- " + title + " в этом файле: " + ("; ".join(place(m) for m in found if m["kind"] == kind) or "нет"))
    lines.append("- Строки, которые нужно разобрать все (шаги - в этом порядке):")
    for m in [m for m in found if m["kind"] == "before"] + [test] + [m for m in found if m["kind"] == "after"]:
        lines.append("  - " + m["name"] + "(): " + (", ".join(map(str, cs.statements(read(path), m))) or "нет"))
    files = class_files(path)
    lines.append("- Файлы классов, которые может вызывать тест (имя в ссылках -> файл):")
    lines += ["  - " + show(f) + " -> " + f.resolve().as_posix() for f in files] or ["  - нет"]
    lines.append("- Логика шагов проекта: " + ("уже определена (" + project_logic() + ") - строки «Логика шагов» и «Основание"
                 " логики» в ответ не пиши" if project_logic() else "не определена - определи по разделу «Логика шагов» роли и"
                 " запиши в ответ строки «- Логика шагов:» и «- Основание логики:»"))
    lines.append("- Ответ записать в: " + (folder(key) / "CODE.md").resolve().as_posix())
    if errors and not adds:
        lines.append("- Исправь в прошлом ответе:")
        lines += ["  " + str(i) + ". " + e for i, e in enumerate(errors, 1)]
    told = [l[2:] for l in read(folder(key) / "tasks" / "CODE-WORDS.md").splitlines() if l.startswith("- ")] + adds
    if told:
        lines.append("- Слова человека (дословно, они главнее твоего вывода из кода):")
        lines += ["  - " + a for a in told]
    target.parent.mkdir(parents=True, exist_ok=True)
    if not same and journal.exists():
        journal.write_text("", encoding="utf-8")
    target.write_text("\n".join(lines) + "\n", encoding="utf-8")
    if adds:
        (folder(key) / "tasks" / "CODE-WORDS.md").write_text("".join("- " + a + "\n" for a in told), encoding="utf-8")
    out("ЗАДАНИЕ: " + show(target) + " · круг " + str(number) + " из " + str(ROUNDS),
        "ПРОМПТ агенту pvatf-code-analyst (передай дословно, одной строкой, ничего не добавляя): Выполни задание из файла "
        + target.resolve().as_posix() + " - прочитай его целиком и следуй ему дословно",
        "ДАЛЬШЕ: после ответа агента - " + SELF + " merge " + key + ". Сам код старого теста не читай")
    return 0


def rows_of(text, title):
    sect = re.search(r"(?ms)^## " + re.escape(title) + r"\s*\n(.*?)(?=^## |\Z)", text)
    if not sect:
        return None
    rows = []
    for line in sect.group(1).splitlines():
        cells = [c.strip() for c in re.split(r"(?<!\\)\|", line.strip())[1:-1]]
        if cells and cells[0] != "нет" and not set("".join(cells)) <= set("-: ") and cells != TABLES[title]:
            rows.append(cells)
    return rows


KNOWN = {}


def known_files(key):
    """Файлы, на которые может ссылаться ответ про тест: файл теста и файлы классов из задания."""
    path = source_of(key)[0]
    if path and path not in KNOWN:
        KNOWN[path] = [Path(path)] + class_files(path)
    return KNOWN.get(path, [])


def locate(name, known=()):
    """Путь файла из ссылки агента. Короткое имя или хвост пути - файл из задания, если он один. Нет - None."""
    if Path(name).is_file():
        return name
    tail = name.replace("\\", "/").lstrip("./")
    hits = {k.resolve() for k in known if k.resolve().as_posix().endswith("/" + tail)}
    return show(hits.pop()) if len(hits) == 1 else None


def places(cell, known=()):
    """«файл:10-12; файл2:5» -> ([(файл, 10, 12), ...], [что не так]). known - файлы задания для коротких имён."""
    good, bad = [], []
    for part in [p.strip().strip("`") for p in cell.split(";") if p.strip()]:
        m = PLACE.match(part)
        file = locate(m.group(1), known) if m else None
        last = int(m.group(3) or m.group(2)) if m else 0
        size = len(read(file).splitlines()) if file else 0
        if not m or not size or not 1 <= int(m.group(2)) <= last <= size:
            hint = (" (строк в файле " + str(size) + ")") if size else ""
            bad.append("места «" + part + "» нет" + hint + ": нужно «файл:строка» или «файл:строка-строка»,"
                       " файл - из строки «Имя файла в ссылках» или из списка файлов классов задания")
        else:
            good.append((file, int(m.group(2)), last))
    return good, bad if good or bad else ["нет ссылки на код"]


def check_answer(key, text):
    """Ответ агента -> (ошибки, таблицы)."""
    path, test, found = source_of(key)
    errors, data = [], {}
    if field(text, "Отпечаток") != code_mark(key):
        errors.append("строка «- Отпечаток:» не равна отпечатку из задания")
    for title, head in TABLES.items():
        rows = rows_of(text, title)
        if rows is None:
            errors.append("нет раздела «## " + title + "»")
        data[title] = [r for r in rows or [] if len(r) == len(head)]
        errors += [title + ": в строке «" + " | ".join(r)[:80] + "» колонок " + str(len(r)) + ", нужно " + str(len(head))
                   for r in rows or [] if len(r) != len(head)]
    if not data["Шаги"]:
        errors.append("таблица шагов пустая")
    if not project_logic():  # логику проекта определяет агент один раз, по первому старому тесту
        if field(text, "Логика шагов") not in LOGIC:
            errors.append("строка «- Логика шагов:» - нужно ровно inline или steps")
        good, bad = places(field(text, "Основание логики"), known_files(key))
        errors += ["Основание логики: " + b for b in bad]
    if [r[0] for r in data["Шаги"]] != [str(n) for n in range(1, len(data["Шаги"]) + 1)]:
        errors.append("номера шагов должны идти подряд: 1, 2, 3")
    mine = [m for m in found if m is test or m["kind"] in ("before", "after")]
    others = [m for m in found if m["kind"] == "test" and m is not test]
    covered, checked, same = set(), set(), Path(path).resolve()
    for title, rows in data.items():
        for r in rows if title != "Не найдено" else []:
            name = title + ", «" + (r[1] if title == "Шаги" else r[0])[:50] + "»: "
            if title == "Шаги" and r[1] in ("", "-"):
                errors.append("шаг " + r[0] + ": действие пустое")
            good, bad = places(r[-1] if title == "Шаги" else r[0], known_files(key))
            errors += [name + b for b in bad]
            for file, first, last in good:
                if Path(file).resolve() != same:
                    continue
                for m in others:
                    if first <= m["end"] and m["first"] <= last:
                        errors.append(name + "строки " + str(first) + "-" + str(last) + " относятся к другому тесту " + m["name"])
                lines = set(range(first, last + 1))
                covered |= lines
                if title == "Шаги" and r[3] not in ("", "-"):
                    checked |= lines
    code = cs.blank(read(path)).splitlines()
    for m in mine:
        need = cs.statements(read(path), m)
        lost = [n for n in need if n not in covered]
        if lost:
            errors.append(m["name"] + "(): не разобраны строки " + ", ".join(map(str, lost)) + " файла " + show(path))
        empty = [n for n in need if n in covered and n not in checked and CHECK.search(code[n - 1])]
        if empty:
            errors.append(m["name"] + "(): проверки в строках " + ", ".join(map(str, empty))
                          + " не вошли в «Ожидаемый результат» ни одного шага")
    return errors, data


def cmd_merge(key):
    tc_path, answer = folder(key) / "TC.md", folder(key) / "CODE.md"
    tc, text = read(tc_path), read(answer)
    tasks = folder(key) / "tasks"
    if not field(tc, "Разбор кода"):
        out("РАЗБОР НЕ НУЖЕН: источник " + key + " - не код старого теста")
        return 2
    if not text:
        out("НЕТ ОТВЕТА АГЕНТА: " + show(answer) + " - сначала " + SELF + " task " + key + " и агент pvatf-code-analyst")
        return 1
    journal, target = tasks / "CODE-ERRORS.md", tasks / "CODE.md"
    question = field(read(journal), "Вопрос")
    if question:
        out("НУЖНО: спроси человека одной строкой «" + question + "». Ответ -> "
            + SELF + " task " + key + ' --add "<ответ дословно>"')
        return 1
    if field(read(target), "До выдачи") == response_id(key):
        out("НЕТ ОТВЕТА АГЕНТА на новое задание: " + SELF + " task " + key)
        return 1
    errors, data = check_answer(key, text)
    tasks.mkdir(parents=True, exist_ok=True)
    rejected = "- Круг: " + str(rounds_of(target)) + "\n- Отклонён ответ: " + response_id(key) + "\n"
    journal.write_text(rejected + "".join("- ОШИБКА: " + e + "\n" for e in errors) if errors else "", encoding="utf-8")
    if errors:
        out(*["ОШИБКА: " + e for e in errors], "ИТОГ: разбор не принят, ошибок " + str(len(errors)),
            "НУЖНО: " + SELF + " task " + key + " -> агент pvatf-code-analyst -> " + SELF + " merge " + key)
        return 1
    told = [l[2:] for l in read(tasks / "CODE-ASKED.md").splitlines() if l.startswith("- ")]
    lost = [r for r in data["Не найдено"] if r[0] not in told]
    if lost:
        question = "Не нашёл код: " + ", ".join(r[0] for r in lost) + ". Дайте путь к файлам или ответьте «не знаю»"
        journal.write_text("- Вопрос: " + question + "\n", encoding="utf-8")
        (tasks / "CODE-ASKED.md").write_text("".join("- " + c + "\n" for c in told + [r[0] for r in lost]), encoding="utf-8")
        out(*["НЕ НАЙДЕН КОД: " + r[0] + " (" + r[1] + ")" for r in lost],
            "НУЖНО: спроси человека одной строкой «" + question + "». Свой ответ не придумывай; ответ человека -> " + SELF
            + " task " + key + " --add \"<ответ дословно>\" -> агент pvatf-code-analyst -> " + SELF + " merge " + key
            + ". Ответ «не знаю» - код в jar и ~/.m2 не ищи: шаг пишется по имени вызова, этот вызов скрипт больше не спросит")
        return 1
    head = tc.split("\n## Шаги", 1)[0]
    cell = lambda v: mask(v) or "-"
    # подготовка из кода - это первые шаги теста, а не предусловие: по предусловию код не пишется
    for name, value in (("Предусловия", "-"), ("Разбор кода", "готов")):
        head = re.sub(r"(?m)^- " + name + r":.*$", lambda m: "- " + name + ": " + value, head, count=1)
    body = ["", "## Шаги", "", "| № | Действие | Тестовые данные | Ожидаемый результат |",
            "|---|----------|-----------------|---------------------|"]
    body += ["| " + " | ".join([r[0]] + [cell(c) for c in r[1:4]]) + " |" for r in data["Шаги"]]
    tc_path.write_text(head.rstrip("\n") + "\n" + "\n".join(body) + "\n", encoding="utf-8")
    for name in ("CODE.md", "CODE-ERRORS.md"):
        if (tasks / name).is_file():
            (tasks / name).unlink()
    used = write_old_connections(key)
    logic_lines = []
    if not project_logic():
        origin = show(path_of(key)) + "#" + field(tc, "Метод теста")
        save_logic(field(text, "Логика шагов"), origin)
        logic_lines.append("ЛОГИКА ШАГОВ: " + field(text, "Логика шагов") + " - записана в " + PROJECT.as_posix()
                           + ", следующие тесты её не определяют")
        guess = cs.step_logic(field(tc, "Файл источника"))
        if guess not in ("-", field(text, "Логика шагов")):
            logic_lines.append("ПРОВЕРЬ: по вызовам клиентов в теле теста похоже на " + guess + ", агент решил "
                               + field(text, "Логика шагов") + " - решение агента записано, остановка не нужна")
    out("ИТОГ: разбор принят · тест " + field(tc, "Метод теста") + " · шагов " + str(len(data["Шаги"]))
        + " · строк «не шаг» " + str(len(data["Не шаги"])), "ФАЙЛ: " + show(tc_path),
        "ПОДКЛЮЧЕНИЯ СТАРОГО ПРОЕКТА: " + show(folder(key) / "OLD-CONNECTIONS.md") + " · используются тестом " + str(used)
        + " - их значения перенесёт агент окружения, человека про адреса и учётки не спрашивай", *logic_lines)
    return 0


def main(args):
    if (len(args) < 2 or args[0] not in ("task", "merge") or args[1].startswith("-")
            or args[0] == "merge" and len(args) != 2 or len(args) % 2
            or any(flag != "--add" for flag in args[2::2]) or any(not v.strip() or v == "--add" for v in args[3::2])):
        out("Использование: code_read.py task <ключ> [--add \"<слова человека>\"] | merge <ключ>")
        return 2
    if args[0] == "merge":
        return cmd_merge(args[1])
    return cmd_task(args[1], args[3::2])


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

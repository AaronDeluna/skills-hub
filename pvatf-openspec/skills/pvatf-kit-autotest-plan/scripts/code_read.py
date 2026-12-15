#!/usr/bin/env python3
"""Разбор кода старого теста агентом pvatf-code-analyst (скилл pvatf-kit-autotest-plan). Запуск из корня проекта:

  python3 <скилл>/scripts/code_read.py task <ключ> [--add "<слова человека>"]  - задание агенту
  python3 <скилл>/scripts/code_read.py merge <ключ>                            - проверить ответ, записать шаги в TC.md

Задание: outputs/tasks/CODE.md. Ответ агента: outputs/CODE.md. Скрипт сам находит тело теста, подготовку, очистку и файлы
классов, которые тест вызывает. merge проверяет ответ: каждая строка тела попала в шаг или в «Не шаги», каждая проверка -
в шаг с ожидаемым результатом, места «файл:строка» существуют, чужих тестов нет. Ошибка - TC.md не меняется.
Круги считает скрипт: 3 задания без результата - СТОП и вопрос человеку.
Код выхода: 0 - выполнено, 1 - нужно действие, 2 - неверный запуск. Python 3.8+, только стандартная библиотека.
"""
import hashlib
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pvatf_paths as pp  # noqa: E402 - копия shared/scripts
import code_source as cs  # noqa: E402 - копия shared/scripts
import log_parse as lp  # noqa: E402

ROUNDS = 3
SELF = "python3 .gigacode/skills/pvatf-kit-autotest-plan/scripts/code_read.py"
TABLES = {"Шаги": ["№", "Действие", "Тестовые данные", "Ожидаемый результат", "Код"],
          "Не шаги": ["Код", "Почему"], "Не найдено": ["Вызов", "Код"]}
PLACE = re.compile(r"^(.+\.(?:java|kt)):(\d+)(?:-(\d+))?$")
CHECK = re.compile(r"\bassert\w*\s*[({]|\.should\w*\s*\(|\.(?:statusCode|isEqualTo|isNotNull|isTrue|isFalse)\s*\(\s*[^)\s]"
                   r"|\.(?:isNotNull|isTrue|isFalse|isNotEmpty)\s*\(\s*\)|\bfail\s*\(")
SKIP = {".git", ".gigacode", "openspec", ".idea", ".gradle", "target", "build", "out", "node_modules"}


def out(*lines):
    sys.stdout.buffer.write(("\n".join(str(l) for l in lines) + "\n").encode("utf-8"))


def read(path):
    return cs.read(path)


def folder(key):
    return pp.autotest_dir(key, create=False)


def field(tc, name):
    m = re.search(r"(?m)^- " + re.escape(name) + r":\s*(.*?)\s*$", tc)
    return m.group(1) if m else ""


def waiting(key):
    """Шаги старого теста ещё не разобраны агентом."""
    return field(read(folder(key) / "TC.md"), "Разбор кода") == "нужен"


def analysed(key):
    return field(read(folder(key) / "TC.md"), "Разбор кода").startswith("готов")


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
    import os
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


def show(path):
    try:
        return Path(path).resolve().relative_to(Path(".").resolve()).as_posix()
    except ValueError:
        return Path(path).resolve().as_posix()


def rounds_of(path):
    m = re.search(r"(?m)^- Круг: (\d+)", read(path))
    return int(m.group(1)) if m else 0


def cmd_task(key, adds):
    tc, path = read(folder(key) / "TC.md"), ""
    if not field(tc, "Разбор кода"):
        out("РАЗБОР НЕ НУЖЕН: источник " + key + " - не код старого теста")
        return 2
    path, test, found = source_of(key)
    if not test:
        out("НЕТ ТЕСТА: в файле " + (path or "-") + " нет тест-метода " + field(tc, "Метод теста")
            + " - покажи человеку эту строку и остановись")
        return 1
    import plan_review  # замечания проверяющего к разбору
    remarks = plan_review.remarks(key, "разбор")
    target = folder(key) / "tasks" / "CODE.md"
    import asked
    # счёт кругов заново - только ответ на вопрос скрипта (СТОП или «Не нашёл код»); свои слова агента счёт не сбрасывают
    answer = bool(adds) and asked.answered(key, "code")
    number = 1 if answer else rounds_of(target) + 1
    if answer:
        plan_review.forget(key)
    if adds:
        asked.decide(key, "code", adds, answer)
    if adds and not answer:
        out("СЛОВА ДОБАВЛЕНЫ: вопроса скрипта не было - счёт кругов идёт дальше. В --add - только ответ человека дословно;"
            " ошибки разбора и замечания проверки скрипт передаёт агенту сам")
    errors = re.findall(r"(?m)^- ОШИБКА: (.+)$", read(folder(key) / "tasks" / "CODE-ERRORS.md"))
    if number > ROUNDS:
        if asked.stop(key, "code") >= asked.STOPS:
            out(*asked.final_lines(key, "code"), *["ОШИБКА: " + e for e in errors + remarks])
            return 1
        out("СТОП: " + str(ROUNDS) + " задания агенту pvatf-code-analyst не помогли. Покажи человеку строки ОШИБКА и спроси одной"
            " строкой «Код теста " + test["name"] + " не разобран: как понять эти строки?». Свой ответ не придумывай;"
            " ответ человека -> " + SELF + " task " + key + " --add \"<ответ дословно>\"", *["ОШИБКА: " + e for e in errors + remarks])
        return 1
    place = lambda m: m["name"] + "() - строки " + str(m["first"]) + "-" + str(m["end"])
    lines = ["ЗАДАНИЕ для агента pvatf-code-analyst (файл пишет code_read.py task; руками не правится):", "",
             "- Проект: " + Path(".").resolve().as_posix(), "- Круг: " + str(number),
             "- Ключ: " + key, "- Отпечаток: " + code_mark(key),
             "- Файл теста: " + Path(path).resolve().as_posix(), "- Имя файла в ссылках: " + show(path),
             "- Тест-метод: " + place(test) + " · @" + test["mark"]]
    if test["mark"] not in ("Test",):
        lines.append("- Тест с наборами данных или повторами: повтори шаги для каждого набора в порядке набора")
    for kind, title in (("before", "Подготовка"), ("after", "Очистка")):
        lines.append("- " + title + " в этом файле: " + ("; ".join(place(m) for m in found if m["kind"] == kind) or "нет"))
    lines.append("- Строки, которые нужно разобрать все (шаги - в этом порядке):")
    for m in [m for m in found if m["kind"] == "before"] + [test] + [m for m in found if m["kind"] == "after"]:
        lines.append("  - " + m["name"] + "(): " + (", ".join(map(str, cs.statements(read(path), m))) or "нет"))
    files = class_files(path)
    lines.append("- Файлы классов, которые может вызывать тест (имя в ссылках -> файл):")
    lines += ["  - " + show(f) + " -> " + f.resolve().as_posix() for f in files] or ["  - нет"]
    lines.append("- Ответ записать в: " + (folder(key) / "CODE.md").resolve().as_posix())
    if errors or remarks:
        lines.append("- Исправь в прошлом ответе:")
        lines += ["  " + str(i) + ". " + e for i, e in enumerate(errors + remarks, 1)]
    if adds:
        lines.append("- Слова человека (дословно, они главнее твоего вывода из кода):")
        lines += ["  - " + a for a in adds]
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text("\n".join(lines) + "\n", encoding="utf-8")
    out("ЗАДАНИЕ: " + show(target) + " · круг " + str(number) + " из " + str(ROUNDS),
        "ПРОМПТ агенту pvatf-code-analyst (передай дословно, одной строкой, ничего не добавляя): Выполни задание из файла "
        + target.resolve().as_posix() + " - прочитай его целиком и следуй ему дословно")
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


def full_places(text, known):
    """Короткие имена файлов в ссылках ответа -> путь от корня проекта. Следующие агенты открывают файл по ссылке."""
    def fix(m):
        file = locate(m.group(1), known)
        return (file or m.group(1)) + m.group(2)
    return re.sub(r"(?<![\w/.])([\w./\\-]+\.(?:java|kt))(:\d+(?:-\d+)?)", fix, text)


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
    errors_file = folder(key) / "tasks" / "CODE-ERRORS.md"
    if not field(tc, "Разбор кода"):
        out("РАЗБОР НЕ НУЖЕН: источник " + key + " - не код старого теста")
        return 2
    if not text:
        out("НЕТ ОТВЕТА АГЕНТА: " + show(answer) + " - сначала " + SELF + " task " + key + " и агент pvatf-code-analyst")
        return 1
    errors, data = check_answer(key, text)
    errors_file.parent.mkdir(parents=True, exist_ok=True)
    errors_file.write_text("".join("- ОШИБКА: " + e + "\n" for e in errors), encoding="utf-8")
    if errors:
        out(*["ОШИБКА: " + e for e in errors], "ИТОГ: разбор не принят, ошибок " + str(len(errors)),
            "НУЖНО: " + SELF + " task " + key + " -> агент pvatf-code-analyst -> " + SELF + " merge " + key)
        return 1
    fixed = full_places(text, known_files(key))
    if fixed != text:
        answer.write_text(fixed, encoding="utf-8")
    import asked
    # про вызов, о котором человек уже ответил («не знаю»), второй раз не спрашиваем: шаг пишется по имени вызова
    told = [c for c in asked.load(key).get("спрошен код", "").split(" ; ") if c]
    lost = [r for r in data["Не найдено"] if r[0] not in told or asked.asked(key, "code")]
    if lost:
        question = "Не нашёл код: " + ", ".join(r[0] for r in lost) + ". Дайте путь к файлам или ответьте «не знаю»"
        asked.ask(key, "code", question)
        state = asked.load(key)
        state["спрошен код"] = " ; ".join(told + [r[0] for r in lost if r[0] not in told])
        asked.save(key, state)
        out(*["НЕ НАЙДЕН КОД: " + r[0] + " (" + r[1] + ")" for r in lost],
            "НУЖНО: спроси человека одной строкой «" + question + "». Свой ответ не придумывай; ответ человека -> " + SELF
            + " task " + key + " --add \"<ответ дословно>\" -> агент pvatf-code-analyst -> " + SELF + " merge " + key
            + ". Ответ «не знаю» - код в jar и ~/.m2 не ищи: шаг пишется по имени вызова, этот вызов скрипт больше не спросит")
        return 1
    head = tc.split("\n## Шаги", 1)[0]
    cell = lambda v: lp.mask(v) or "-"
    # подготовка из кода - это первые шаги теста, а не предусловие: по предусловию код не пишется
    for name, value in (("Предусловия", "-"), ("Разбор кода", "готов")):
        head = re.sub(r"(?m)^- " + name + r":.*$", lambda m: "- " + name + ": " + value, head, count=1)
    body = ["", "## Шаги", "", "| № | Действие | Тестовые данные | Ожидаемый результат |",
            "|---|----------|-----------------|---------------------|"]
    body += ["| " + " | ".join([r[0]] + [cell(c) for c in r[1:4]]) + " |" for r in data["Шаги"]]
    new = head.rstrip("\n") + "\n" + "\n".join(body) + "\n"
    import plan_review
    if new != tc:
        tc_path.write_text(new, encoding="utf-8")
    asked.clear(key, "code")
    if not plan_review.remarks(key, "разбор"):  # замечания проверки остались - счёт кругов идёт дальше
        for name in ("CODE.md", "CODE-ERRORS.md"):
            if (folder(key) / "tasks" / name).is_file():
                (folder(key) / "tasks" / name).unlink()
    out("ИТОГ: разбор принят · тест " + field(tc, "Метод теста") + " · шагов " + str(len(data["Шаги"]))
        + " · строк «не шаг» " + str(len(data["Не шаги"])), "ФАЙЛ: " + show(tc_path))
    return 0


def main(args):
    if len(args) < 2 or args[0] not in ("task", "merge"):
        out("Использование: code_read.py task <ключ> [--add \"<слова человека>\"] | merge <ключ>")
        return 2
    if args[0] == "merge":
        return cmd_merge(args[1])
    return cmd_task(args[1], [b for a, b in zip(args, args[1:]) if a == "--add"])


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

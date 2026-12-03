#!/usr/bin/env python3
"""Проверки разделов 11-14а и разделы 15-16. Команды - tc_plan.py."""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tc_common as tcc  # noqa: E402
import plan_peers  # noqa: E402
from plan_common import (CHECK_KINDS, FILE_ACTIONS, FILL, IMPL, IMPL_FIELDS)  # noqa: E402
from plan_build import (config_class, impl_section, table)  # noqa: E402
from plan_state import (DERIVED, UPGRADE, generation_started, strip_derived)  # noqa: E402


def upgrade_tables(text):
    """План старого вида (раздел 12 без «Как на фрейме» и «Основание», раздел 14 без «Основание») -> колонки
    дописываются, клетки - ЗАПОЛНИТЬ: реализацию на фрейме решает план, а не генератор."""
    lines, title = text.split("\n"), ""
    for i, line in enumerate(lines):
        if line.startswith("## "):
            title = line[3:].strip()
            continue
        if title not in UPGRADE or not line.startswith("|"):
            continue
        width, extra = UPGRADE[title]
        cells = [c for c in re.split(r"(?<!\\)\|", line.strip())[1:-1]]
        if len(cells) != width:
            continue
        if re.match(r"^\|[-\s|]+\|$", line):
            add = ["-" * (len(x) + 2) for x in extra]
        elif cells[0].strip() in ("G", "Ключ"):
            add = [" " + x + " " for x in extra]
        else:
            add = [" " + ("-" if cells[0].strip() == "-" else FILL) + " " for _ in extra]
        lines[i] = line.rstrip().rstrip("|") + "|" + "|".join(add) + "|"
    text = "\n".join(lines)
    if "## 12. Методы шагов" in text and not re.search(r"(?m)^## " + re.escape(IMPL) + r"\s*$", text):
        gens = [(m[0], m[3]) for m in table(text, "12. Методы шагов") if len(m) >= 4 and m[0] not in ("-", "G")]
        block = "\n".join(impl_section(gens)).lstrip("\n") + "\n\n"
        m = re.search(r"(?m)^## (15\.|16\.|\d+\. Журнал)", text)
        text = text[:m.start()] + block + text[m.start():] if m else text.rstrip("\n") + "\n\n" + block
    return text

JAVA_STD = {"String", "Integer", "Long", "Boolean", "Double", "BigDecimal", "List", "Map", "Set", "Object", "Optional",
            "Path", "Paths", "Files", "Duration", "UUID", "LocalDate", "LocalDateTime", "Collections", "Arrays",
            "should"}  # .should(...) - проверка фрейма, её требует правило 6 autotest-rules.md


def frame_names(cell):
    """Имена фрейма в клетке: классы (CamelCase), вызовы методов (имя перед скобкой), аннотации."""
    names = set(re.findall(r"@?\b[A-Z][a-z0-9]+[A-Za-z0-9]*\b", cell))
    names = {n for n in names if not re.fullmatch(r"[A-Z0-9_]+", n.lstrip("@"))}
    names |= set(re.findall(r"\b([a-z][A-Za-z0-9]*)\s*\(", cell))
    return names


def note_records():
    """ID записи конспекта -> (статус, текст) по всем файлам doc-notes (общий и миграции)."""
    found = {}
    for folder in (tcc.pp.root() / "doc-notes", tcc.pp.migration_notes()):
        if not folder.is_dir():
            continue
        for path in sorted(folder.glob("*.md")):
            for m in re.finditer(r"(?ms)^#{2,3} (D-[A-Za-z0-9-]+-\d+)\b(.*?)(?=^#{2,3} |\Z)", path.read_text(encoding="utf-8")):
                status = re.search(r"(?m)^- Статус:\s*(.+?)\s*$", m.group(2))
                found[m.group(1)] = (status.group(1) if status else "-", m.group(0))
    return found


def head_key(text):
    m = re.search(r"(?m)^tc:[ \t]*(\S+)", text.split("\n---", 1)[0])
    return m.group(1) if m else "-"


def basis_text(cell, text, records):
    """Основание -> (текст источников, проблемы). Можно: D-<tech>-<n> (запись конспекта не «НЕТ В ДОКЕ»),
    examples/<метка>.md [вопрос n] (образцы проекта-примера), класс или путь .java проекта."""
    sources, problems, key = [], [], head_key(text)
    project = {Path(p).stem: p for p in re.findall(r"(?m)^- \w+ · `([^`]+)` ·", text)}
    parts = [x.strip() for x in re.split(r"[;,]", cell) if x.strip()]
    if not parts or parts == ["-"]:
        return "", ["нет основания"]
    for part in parts:
        rid = re.match(r"(D-[A-Za-z0-9-]+-\d+)", part)
        ex = re.search(r"examples/[\w-]+\.md", part)
        java = re.search(r"[\w./-]+\.java", part)
        if rid:
            status, body = records.get(rid.group(1), ("", ""))
            if not body:
                problems.append("записи " + rid.group(1) + " нет в конспекте")
            elif status == "НЕТ В ДОКЕ":
                problems.append("запись " + rid.group(1) + " - НЕТ В ДОКЕ, это не основание")
            sources.append(body)
        elif ex:
            path = tcc.pp.root() / ex.group(0)
            if path.is_file():
                sources.append(path.read_text(encoding="utf-8"))
            else:
                problems.append("файла " + ex.group(0) + " нет в " + str(tcc.pp.root()).replace("\\", "/"))
        elif java or part.split()[0] in project:
            path = Path(java.group(0) if java else project[part.split()[0]])
            ahead = plan_peers.planned_code(key, path)  # класс из плана другого теста того же класса
            if path.is_file() or ahead:
                sources.append((path.read_text(encoding="utf-8", errors="replace") if path.is_file() else "") + "\n" + ahead)
            else:
                problems.append("файла " + str(path) + " нет в проекте")
        else:
            problems.append("«" + part + "» - основание: D-<tech>-<n>, examples/<метка>.md или класс проекта")
    return "\n".join(sources), problems


def impl_blocks(text):
    """Раздел 14а -> {G: {поле: текст}}; «Как на фрейме» - список строк пунктов."""
    sect = re.search(r"(?ms)^## " + re.escape(IMPL) + r"\s*\n(.*?)(?=^## |\Z)", text)
    blocks = {}
    for chunk in re.split(r"(?m)^### ", sect.group(1) if sect else "")[1:]:
        gid = chunk.split()[0]
        fields, current = {}, None
        for line in chunk.splitlines()[1:]:
            m = re.match(r"^- ([^:]+):\s*(.*)$", line)
            if m and m.group(1) in IMPL_FIELDS:
                current = m.group(1)
                fields[current] = [m.group(2)] if current == "Как на фрейме" and m.group(2).strip() else ([] if current == "Как на фрейме" else m.group(2))
            elif current == "Как на фрейме" and re.match(r"^\s+\d+\.\s", line):
                fields[current].append(line.strip())
        blocks[gid] = fields
    return blocks


def impl_problems(text, head, records, own):
    """Раздел 14а: блок на каждую G раздела 12, все поля заполнены, класс из «Где» - класс G, каждая строка
    «Как на фрейме» с [основанием], имена фрейма - из основания."""
    if not re.search(r"(?m)^## " + re.escape(IMPL) + r"\s*$", text):
        return ["нет раздела «" + IMPL + "» - validate допишет шаблон, заполни по references/design-rules.md"]
    problems, blocks = [], impl_blocks(text)
    classes = {}
    for m in table(text, "12. Методы шагов"):
        if len(m) >= 3 and m[0] not in ("-", "G"):
            classes.setdefault(m[0], set()).add(m[1])
    for gid, names in classes.items():
        b = blocks.get(gid)
        if b is None:
            problems.append("раздел 14а: нет блока «### " + gid + "» - опиши реализацию G текстом")
            continue
        for field in IMPL_FIELDS:
            value = b.get(field)
            if value in (None, "", []) or FILL in (" ".join(value) if isinstance(value, list) else value):
                problems.append("раздел 14а, " + gid + ": поле «" + field + "» - заполни по references/design-rules.md")
        where = b.get("Где", "")
        if isinstance(where, str) and FILL not in where and not any(n in where for n in names):
            problems.append("раздел 14а, " + gid + ": в «Где» нет класса из раздела 12 (" + ", ".join(sorted(names)) + ")")
        for line in b.get("Как на фрейме", []):
            if FILL in line:
                continue
            m = re.search(r"\[([^\]]+)\]\s*$", line)
            if not m:
                problems.append("раздел 14а, " + gid + ": «" + line[:60] + "» - в конце строки [основание]: D-<tech>-<n>,"
                                " examples/<метка>.md или класс проекта")
                continue
            sources, bad = basis_text(m.group(1), text, records)
            problems.extend("раздел 14а, " + gid + ": " + x for x in bad)
            missing = sorted(n for n in frame_names(line[:m.start()]) if n.lstrip("@") not in own and n.lstrip("@") not in sources)
            if missing and not bad:
                problems.append("раздел 14а, " + gid + ": " + ", ".join(missing) + " - нет в основании [" + m.group(1)
                                + "]: имя фрейма только из конспекта, образца проекта-примера или кода проекта")
    return problems


def basis_problems(text, head):
    """Разделы 12 и 14: реализация на фрейме описана и каждое имя фрейма есть в основании (конспект, образец
    проекта-примера, код проекта) или в самом плане. Придуманных имён в договоре нет."""
    problems, records = [], note_records()
    own = {Path(f[0]).stem for f in table(text, "11. Файлы") if f and f[0].endswith(".java")}
    own |= {m[2] for m in table(text, "12. Методы шагов") if len(m) > 2}
    own |= {c[0] for c in table(text, "4. Константы") if c} | {v[0] for v in table(text, "5. Переменные") if v}
    own |= {v[4] for v in table(text, "10. Значения из выборки") if len(v) >= 5}
    own |= {head.get("base_fqn", "-").rsplit(".", 1)[-1], head.get("class", "-")} | JAVA_STD

    def check(where, how, cell):
        if how in ("", "-", FILL) or cell in ("", FILL):
            return
        sources, bad = basis_text(cell, text, records)
        problems.extend(where + ": " + b for b in bad)
        missing = sorted(n for n in frame_names(how) if n.lstrip("@") not in own and n.lstrip("@") not in sources)
        if missing and not bad:
            problems.append(where + ": " + ", ".join(missing) + " - нет в основании «" + cell + "»: имя фрейма только из"
                            " конспекта, образца проекта-примера или кода проекта (иначе - вопрос документации)")

    for m in table(text, "12. Методы шагов"):
        if m and m[0] not in ("-", "G"):
            if len(m) < 8:
                problems.append("метод " + m[2] + ": нет колонок «Как на фрейме» и «Основание» - validate допишет их, заполни")
                continue
            if m[6] in ("", "-"):
                problems.append("метод " + m[2] + ": «Как на фрейме» пусто - опиши вызовы фрейма по references/design-rules.md")
            check("метод " + m[1] + "." + m[2], m[6], m[7])
    for st in table(text, "14. Настройки"):
        if st and st[0] != "-" and len(st) >= 5:
            check("настройка " + st[0], st[3], st[4])
    return problems + impl_problems(text, head, records, own)


def detail_problems(text, head, steps):
    """Разделы 11-14 заполнены и сходятся друг с другом и с разделами 2-5, 9-10 (references/design-rules.md)."""
    problems = []
    started = generation_started(head.get("tc", "-"), text)  # файлы «создать» мог создать сам этот план
    for title in ("11. Файлы", "12. Методы шагов", "13. Проверки", "14. Настройки"):
        if not re.search(r"(?m)^## " + re.escape(title) + r"\s*$", text):
            problems.append("нет раздела «" + title + "» - перестрой план: tc_plan.py build " + head.get("tc", "<ключ>") + " --force")
            return problems
        for r in table(text, title):
            if FILL in " ".join(r):
                problems.append("раздел " + title + ": строка «" + " | ".join(r)[:120] + "» - заполни " + FILL
                                + " по references/design-rules.md")
    package = head.get("package", "-")
    root = package[:-len(".tests")] if package.endswith(".tests") else package
    files = [r for r in table(text, "11. Файлы") if len(r) >= 4 and r[0] != "-"]
    stems = {}
    for f in files:
        if "/-/" in f[0] or f[0].startswith("-/"):
            problems.append("файл " + f[0] + ": в пути «-» - пакет не был известен при build: tc_plan.py package "
                            + head.get("tc", "<ключ>") + " (покажет кандидатов и команду)")
        if f[1] not in FILE_ACTIONS:
            problems.append("файл " + f[0] + ": действие «" + f[1] + "» - одно из: " + ", ".join(FILE_ACTIONS))
        if f[1] in ("создать", "дополнить") and "src/main/" in f[0].replace("\\", "/"):
            problems.append("файл " + f[0] + ": набор пишет только в src/test/java и src/test/resources - путь в src/test"
                            " (правило 13 autotest-rules.md)")
        if f[1] == "создать" and f[0].endswith((".java", ".kt")) and Path(f[0]).is_file() and not started:
            problems.append("файл " + f[0] + ": уже есть в проекте - действие «дополнить»: новые методы добавляются в него,"
                            " существующие вызываются, а не пишутся заново (правило 16 autotest-rules.md)")
        if f[0].endswith(".java") and f[1] == "создать" and f[0] != head.get("test_file"):
            pkg = "/" + root.replace(".", "/") + "/"
            config = f[0].endswith("Configuration.java")
            want = pkg + ("config/" if config else "steps/")
            if root not in ("", "-") and want not in f[0] and (pkg + "data/") not in f[0]:
                problems.append("файл " + f[0] + ": новый " + ("класс конфигурации - в пакете " + root + ".config" if config else
                                "класс шагов - в пакете " + root + ".steps (данные - " + root + ".data)") + ", не в пакете тестов")
        if f[0].endswith(".java"):
            stems[Path(f[0]).stem] = f
        if f[0].endswith("perfeccionista.properties") and f[1] != "скрипт":
            problems.append("файл " + f[0] + ": perfeccionista.properties пишет только скрипт env_props.py - действие «скрипт»")
    if head.get("test_file") and head["test_file"] not in [f[0] for f in files]:
        problems.append("раздел 11: нет строки тест-класса " + head["test_file"])
    gens = {r[0]: r for r in table(text, "3. Порядок генерации")}
    types = {r[0]: r[3] for r in steps if len(r) > 3}
    methods = [m for m in table(text, "12. Методы шагов") if len(m) >= 6 and m[0] != "-"]
    for g, row in gens.items():
        need = {sid.strip() for sid in row[1].split(",") if types.get(sid.strip()) not in ("SERVICE", None)}
        got = {sid.strip() for m in methods if m[0] == g for sid in m[3].split(",")}
        if need - got:
            problems.append(g + ": шаги " + ", ".join(sorted(need - got)) + " не названы ни в одном методе раздела 12")
    for m in methods:
        if m[1] not in stems and FILL not in m[1]:
            problems.append("метод " + m[2] + ": класс «" + m[1] + "» не назван файлом .java в разделе 11")
        if FILL not in m[2] and not re.fullmatch(r"[a-z][A-Za-z0-9]*", m[2]):
            problems.append("метод «" + m[2] + "»: имя Java с маленькой буквы, латиницей, без скобок и транслита")
    consts = {c[0] for c in table(text, "4. Константы") if c and c[0] != "-"}
    variables = {v[0] for v in table(text, "5. Переменные") if v and v[0] != "-"}
    variables |= {v[4] for v in table(text, "10. Значения из выборки") if len(v) >= 5 and v[0] != "-"}
    seen = {}
    checks = [c for c in table(text, "13. Проверки") if len(c) >= 5 and c[0] != "-"]
    for c in checks:
        sid, obj, field, how, expected = c[:5]
        if FILL in " ".join(c):
            continue
        if not how.startswith(CHECK_KINDS):
            problems.append("проверка шага " + sid + ": «Как» = «" + how + "» - одно из: " + ", ".join(CHECK_KINDS))
        if how.startswith("проверено в шаге"):
            continue
        if how.startswith(("содержит", "равно")) and re.search(r"HH:mm(?!:ss)", expected):
            problems.append("проверка шага " + sid + ": время «" + field + "» сравнивается строкой до минуты - на смене минуты"
                            " тест падает: «Как» = «в диапазоне», «Ожидаемое» = «<время запроса> ± <допуск из ТК, нет - 1 минута>»"
                            " (MR-53)")
        key = (obj.lower(), field.lower())
        if key in seen:
            problems.append("проверка шага " + sid + ": поле «" + field + "» у «" + obj + "» уже проверяется в шаге " + seen[key]
                            + " - вторую строку замени на «проверено в шаге " + seen[key] + "»")
        seen.setdefault(key, sid)
        if re.fullmatch(r"[A-Z][A-Z0-9_]*", expected) and expected not in consts:
            problems.append("проверка шага " + sid + ": константы " + expected + " нет в разделе 4")
        elif re.fullmatch(r"[a-z][A-Za-z0-9]*", expected) and expected not in variables:
            problems.append("проверка шага " + sid + ": переменной " + expected + " нет в разделах 5 и 10")
        elif expected == "-" and not how.startswith(("ключ есть", "ключа нет", "не пусто", "пусто", "ожидание")):
            problems.append("проверка шага " + sid + ": у «" + how + "» нужно ожидаемое: константа раздела 4, переменная или \"значение\"")
    checked = {c[0] for c in checks}
    for r in steps:
        if len(r) > 3 and r[3] != "SERVICE" and r[2] not in ("", "-") and r[0] not in checked:
            problems.append("шаг " + r[0] + ": ожидаемый результат «" + r[2][:60] + "» без строки в разделе 13")
    problems += basis_problems(text, head) + plan_peers.conflicts(head.get("tc", "-"), text, head)
    file_names = {f[0] for f in files}
    for st in [x for x in table(text, "14. Настройки") if len(x) >= 4 and x[0] != "-"]:
        if FILL in " ".join(st):
            continue
        if st[0].startswith(("perfeccionista.", "session.")) or st[1].endswith("perfeccionista.properties"):
            problems.append("настройка " + st[0] + ": свои ключи - в своём файле настроек, не perfeccionista.* и не в perfeccionista.properties")
        if st[1] not in file_names:
            problems.append("настройка " + st[0] + ": файла " + st[1] + " нет в разделе 11")
    return problems

PARAM = re.compile(r"^\s*([a-z]\w*)\s+([A-Za-z][\w<>\[\], .?]*?)\s+-\s+(.+?)\s*$")


def params(cell):
    """«host String - настройки test.url; code BigDecimal - тест» -> [(имя, тип, откуда)]."""
    found = []
    for part in cell.split(";"):
        m = PARAM.match(part)
        if m:
            found.append(m.groups())
    return found


def signature(m):
    """Строка раздела 12 -> «Класс.метод(Тип имя, ...)»."""
    return m[1] + "." + m[2] + "(" + ", ".join(t + " " + n for n, t, _ in params(m[5])) + ")"


def java_package(path):
    m = re.search(r"/java/(.+)/[^/]+\.java$", path)
    return m.group(1).replace("/", ".") if m else "-"


def ids(cell):
    return [x.strip() for x in cell.split(",") if x.strip() and x.strip() != "-"]


def derived_sections(text, head):
    """Разделы 15-16 из подтверждаемых таблиц 2-14: что, где и как будет в коде. Ничего нового - только сводка."""
    steps = [r for r in table(text, "2. Шаги") if len(r) >= 11]
    gens = [g for g in table(text, "3. Порядок генерации") if len(g) >= 8]
    consts = [c for c in table(text, "4. Константы") if len(c) >= 6 and c[0] != "-"]
    reqs = [r for r in table(text, "9. Запросы из артефактов") if len(r) >= 8 and r[1] != "-"]
    files = [f for f in table(text, "11. Файлы") if len(f) >= 4 and f[0] != "-"]
    methods = [m for m in table(text, "12. Методы шагов") if len(m) >= 6 and m[0] != "-"]
    checks = [c for c in table(text, "13. Проверки") if len(c) >= 5 and c[0] != "-"]
    settings = [x for x in table(text, "14. Настройки") if len(x) >= 4 and x[0] != "-"]
    by_step = {}
    for m in methods:
        for sid in ids(m[3]):
            by_step.setdefault(sid, m)
    req_text = lambda sid: "; ".join(r[1] + " " + r[2] + " " + r[3] for r in reqs if r[0] == sid or r[0] == sid.split(".")[0]) or "-"
    check_text = lambda c: c[1] + " · `" + c[2] + "` " + c[3] + ("" if c[4] == "-" else " " + c[4])
    out = ["", "## " + DERIVED[0], "",
           "Пишет `tc_plan.py validate` из разделов 2-14, руками не правится. Каждый шаг ТК - место в коде и его проверки.", "",
           "| Шаг ТК | Действие | G | Где в коде | Запрос | Проверки |", "|--------|----------|---|------------|--------|----------|"]
    for r in steps:
        m = by_step.get(r[0])
        where = "тест-класс: служебный шаг, кода шага нет" if r[3] == "SERVICE" else ("`" + signature(m) + "`" if m else "-")
        cks = "; ".join(check_text(c) for c in checks if c[0] == r[0]) or "-"
        out.append("| %s | %s | %s | %s | %s | %s |" % (r[0], r[1], r[10], where, req_text(r[0]), cks))
    out += ["", "## " + DERIVED[1], "",
            "Пишет `tc_plan.py validate` из разделов 4, 9, 11-14. Файлы и public-методы только отсюда:"
            " лишнее `at_tools.py check` находит как ВНЕ ПЛАНА и МЕТОД ВНЕ ПЛАНА."]
    analogs = {}
    for line in re.findall(r"(?m)^- (\w+) · `([^`]+)` ·", text):
        if not config_class(line[1]):
            analogs.setdefault(line[0], line[1])
    g_group = {g[0]: g for g in gens}
    test_file = head.get("test_file", "-")
    order = sorted(methods, key=lambda m: [float(x) if re.fullmatch(r"[\d.]+", x) and x.count(".") <= 1 else 0 for x in ids(m[3])][:1])
    for f in files:
        path, action, what, g = f[:4]
        if action not in ("создать", "дополнить"):
            continue
        tag = "[ADDED]" if action == "создать" else "[MODIFIED]"
        name = Path(path).stem if path.endswith(".java") else path.rsplit("/", 1)[-1]
        out += ["", "### " + tag + " `" + name + "`",
                "- Файл: `" + path + "`" + (" (новый)" if action == "создать" else " (создаст другой тест класса, добавляются только методы ниже)" if not Path(path).is_file()
                                              else " (есть в проекте, добавляются только методы ниже;"
                                                                                  " существующие методы не меняются)")]
        if path.endswith(".java"):
            out.append("- Пакет: `" + java_package(path) + "`")
        if path == test_file:
            out.append("- Базовый класс: `" + head.get("base_fqn", "-") + "`")
            out.append("- Аннотации: " + ("ТК нет (ключ " + head.get("tc", "-") + ") - без @TmsLink"
                                          if not tcc.tms_link(head.get("tc", "-")) else "`@TmsLink(\"" + tcc.tms_link(head["tc"]) + "\")`"))
            own = [c for c in consts if c[2] == "TEST_CLASS_STATIC_FINAL"]
            out.append(("- Константы (стиль flow: EXPECTED_* - в тест-классе, параметром в .step; остальные - поля класса-флоу): "
                        if head.get("step_style") == "flow" else "- Константы класса: ")
                       + (", ".join("`" + c[0] + "` = `" + c[1] + "`" for c in own) or "нет"))
            other = [c for c in consts if c[2] != "TEST_CLASS_STATIC_FINAL"]
            if other:
                out.append("- Значения не в тест-классе: " + ", ".join("`" + c[0] + "` - " + c[2] for c in other))
            out.append("- Тест-метод: шаги ТК по порядку")
            done = set()
            for r in steps:
                m = by_step.get(r[0])
                if r[3] == "SERVICE":
                    out.append("  - шаг " + r[0] + ": служебный, кода нет")
                elif m and id(m) not in done:
                    done.add(id(m))
                    args = ", ".join(n + " (" + w + ")" for n, _, w in params(m[5])) or "без параметров"
                    out.append("  - шаги " + m[3] + ": `// Шаг n: <действие>` и вызов `" + m[1] + "." + m[2] + "(...)` - " + args)
            continue
        own_methods = [m for m in order if m[1] == name]
        if path.endswith(".java"):
            for m in own_methods:
                cks = [c for c in checks if c[0] in ids(m[3]) and not c[3].startswith("проверено в шаге")]
                out.append("- Метод (public): `" + signature(m).split(".", 1)[1] + "` - шаги " + m[3]
                           + ("; запрос " + m[4] if m[4] not in ("-", "") else ""))
                for n, t, w in params(m[5]):
                    out.append("  - параметр `" + n + "` (" + t + ") - " + w)
                if len(m) >= 8:
                    out.append("  - как на фрейме: " + m[6])
                    out.append("  - основание: " + m[7])
                for c in cks:
                    out.append("  - проверка шага " + c[0] + ": " + check_text(c))
            if not own_methods:
                out.append("- Методы: нет строк в разделе 12")
            if action == "создать":
                group = next((g_group[x][2] for x in ids(g) if x in g_group), "")
                ref = next((g_group[x][5] for x in ids(g) if x in g_group), "-")
                out.append("- Аналог: " + ("`" + analogs[group] + "`" if group in analogs else "в проекте нет - по справке " + ref))
        else:
            keys = [x for x in settings if x[1] == path]
            for x in keys:
                out.append("- Ключ: `" + x[0] + "` = `" + x[2] + "` - читает " + x[3]
                           + (" (основание: " + x[4] + ")" if len(x) >= 5 else ""))
            out.append("- Что: " + what)
        out.append("- G: " + g)
    rest = [f for f in files if f[1] not in ("создать", "дополнить")]
    if rest:
        out += ["", "### Без правок генерации"]
        out += ["- `" + f[0] + "` - " + f[1] + ": " + f[2] for f in rest]
    out += ["", "### Порядок и зависимости"]
    for n, g in enumerate(gens, 1):
        names = sorted({m[1] for m in methods if m[0] == g[0]})
        out.append(str(n) + ". " + g[0] + " (" + g[3] + ", шаги " + g[1] + "): " + (", ".join("`" + x + "`" for x in names) or "-"))
    out.append(str(len(gens) + 1) + ". Сборка тест-класса `" + Path(test_file).name + "` из фрагментов G, `at_tools.py check` - находок 0.")
    out.append(str(len(gens) + 2) + ". Запуск теста `at_tools.py run` - последняя задача, человека не спрашивать.")
    return out


def put_derived(text):
    """Записать разделы 15-16 перед журналом (повторный запуск их пересоздаёт)."""
    text = strip_derived(text)
    head = dict(re.findall(r"(?m)^(\w+):\s*(.*)$", text.split("\n---", 1)[0]))
    block = "\n".join(derived_sections(text, head)).lstrip("\n") + "\n\n"
    m = re.search(r"(?m)^## \d+\. Журнал", text)
    if not m:
        return text.rstrip("\n") + "\n\n" + block
    return text[:m.start()] + block + "## 17. Журнал" + text[m.end():]

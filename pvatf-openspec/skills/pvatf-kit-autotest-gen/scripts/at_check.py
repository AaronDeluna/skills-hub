#!/usr/bin/env python3
"""Проверка кода: правила, договор плана, покрытие шагов ТК. Команды - at_tools.py."""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from java_checks import CHECKS, TEST_ONLY, compile_project, duplicates as same_bodies, scan  # noqa: E402
import pvatf_paths as pp  # noqa: E402 - копия shared/scripts
from at_common import (BLOCK, MARK, VIEW, drop_run, fail, fix_files, folder, fragment, fragment_files, head_of, journal, plan,
    read, section_rows, set_head, shared_class, unapproved)  # noqa: E402
from at_tasks import (PLACE, human_groups, human_owners, line_steps, missing_fields, place_owners, step_groups,
    sync_tasks)  # noqa: E402


STAND_NAME = re.compile(r"(?i)(?:^|[_.\-/])(ift|psi|uat|preprod|prom|dev)(?:$|[_.\-/])")
LITERAL = re.compile(r'"((?:[^"\\]|\\.)*)"')
# код ответа (haveStatusCode) - не поле ответа: его сверяет проверка «статус» раздела 13
MATCHER_PATH = re.compile(r"\b(?:have|notHave)(?!StatusCode)\w*\(\s*\"([^\"]+)\"")
SHOULD = re.compile(r"^\s*(.+?)\.should\w*\(")
CONST_DEF = re.compile(r"static\s+final\s+([\w<>\[\], ?]+?)\s+([A-Z][A-Z0-9_]*)\s*=\s*(.+?);")
MATCHER_CONST = re.compile(r"\b(?:have|notHave)(?!StatusCode)\w*\(\s*([A-Z][A-Z0-9_]*)\b")
# размер выборки таблицы: tableHaveSize(N) проверяет поле «size» (число строк); строкового пути у matcher нет
MATCHER_SIZE = re.compile(r"\btableHaveSize\s*\(")
EXPRESSION_FIELD = re.compile(r"^\s*\$?\.?([A-Za-z_][\w.\[\]]*)\s*(?:[!=<>]=?|>|<)")
STD_HEADERS = {"content-type", "accept", "content-length", "host", "user-agent", "accept-encoding", "connection", "accept-charset"}


def code_lines(lines):
    """(номер, строка) без комментариев, import и package."""
    skip = set()
    in_block = False
    for number, line in enumerate(lines, 1):
        t = line.strip()
        if t.startswith("/*"):
            in_block = True
        if in_block or t.startswith("//") or t.startswith("*") or t.startswith("import ") or t.startswith("package "):
            skip.add(number)
        if "*/" in t:
            in_block = False
    return [(n, re.sub(r"\s//.*$", "", l)) for n, l in enumerate(lines, 1) if n not in skip]


def file_constants(lines):
    """{ИМЯ: (тип, значение без кавычек)} констант static final файла."""
    out = {}
    for _, line in code_lines(lines):
        m = CONST_DEF.search(line)
        if m:
            value = m.group(3).strip()
            out[m.group(2)] = (m.group(1).strip(), value[1:-1] if value.startswith('"') and value.endswith('"') else value)
    return out


def checked_fields(line, consts):
    """Поля, которые проверяет строка: путь в matcher литералом или константой; выражение «code != 0» -> code."""
    fields = MATCHER_PATH.findall(line) + [consts[n][1] for n in MATCHER_CONST.findall(line) if n in consts]
    if MATCHER_SIZE.search(line):
        fields.append("size")
    result = []
    for f in fields:
        m = EXPRESSION_FIELD.match(f)
        result.append(m.group(1) if m else f)
    return result


def repeated_checks(path, lines):
    """Одно поле одного объекта проверено дважды (и значением, и выражением по тому же полю) -> ПОВТОР."""
    found, seen, receiver = [], {}, ""
    consts = file_constants(lines)
    for number, line in code_lines(lines):
        m = SHOULD.match(line)
        if m:
            receiver = re.sub(r"\s+", "", m.group(1))
        if ".check(" in line and ".should" not in line:
            continue  # условие повтора repeatInvocation(...).check(...) - не второй ассерт того же поля
        for field in checked_fields(line, consts):
            key = (receiver, field)
            if key in seen:
                found.append("ПОВТОР %s:%d - поле «%s» у «%s» уже проверено в строке %d: оставь одну проверку, повторный шаг ТК -"
                             " только комментарий «// Шаг <n>: ... - проверено в шаге <m>»" % (path, number, field, receiver, seen[key]))
            else:
                seen[key] = number
    return found


def repeated_service(path, lines):
    """MR-35: один сервис фрейма получен через getForCurrentThread() в 2 и более местах файла -> находка на каждое место после
    первого. Разные сервисы (KafkaService, DatabaseService) - разные места, это не находка."""
    code = dict(code_lines(lines))
    found, first = [], {}
    for number in sorted(code):
        if "getForCurrentThread()" not in code[number]:
            continue
        ahead = " ".join(code.get(n, "") for n in range(number, number + 4))
        service = re.search(r"getService\(\s*(\w+)\.class", ahead.split("getForCurrentThread()", 1)[1])
        name = service.group(1) if service else "-"
        if name in first:
            found.append("MR-35 %s:%d - сервис фрейма %s уже получен в строке %d: один приватный метод на сервис, остальные"
                         " вызывают его: %s" % (path, number, name if name != "-" else "", first[name], code[number].strip()[:140]))
        else:
            first[name] = number
    return found


def value_names(path, lines, planned=frozenset()):
    """Константа названа по значению (EXPECTED_38_00, EXPECTED_513438364090) -> ИМЯ. Имя из раздела 4 плана (planned) -
    договор, подтверждённый человеком (JSON_PATH_<путь> план называет по пути), - не находка."""
    found = []
    for number, line in code_lines(lines):
        m = re.search(r"static\s+final\s+[\w<>\[\], ?]+\s+([A-Z][A-Z0-9_]*)\s*=\s*(.+);", line)
        if not m:
            continue
        name, value = m.group(1), m.group(2)
        if name in planned:
            continue
        literal = re.sub(r"[^A-Za-z0-9]", "", "".join(LITERAL.findall(value)) or value).upper()
        tail = re.search(r"_([0-9]+)$", name)
        if re.fullmatch(r"[A-Z]+_[0-9_]+", name) or (len(literal) >= 4 and literal in name.replace("_", "")) \
                or (tail and tail.group(1) == literal):
            found.append("ИМЯ %s:%d - константа %s названа по значению: назови по полю или смыслу (EXPECTED_ACC_STATE)" % (path, number, name))
    return found


def stand_names(path, lines):
    found = []
    for number, line in code_lines(lines):
        for lit in LITERAL.findall(line):
            if STAND_NAME.search(lit) and not lit.endswith((".json", ".sql", ".properties")):
                found.append("СТЕНД %s:%d - имя стенда в «%s»: стенд выбирается в настройках (app.properties), в коде и алиасах его нет" % (path, number, lit))
    return found


def run_literals(path, lines, values):
    found = []
    for number, line in code_lines(lines):
        for v in values:
            if re.search(r"(?<![\w.])" + re.escape(v[0]) + r"(?![\w]|\.\d)", line):
                found.append("ЛИТЕРАЛ %s:%d - значение %s из выборки шага %s (поле %s): в коде - переменная %s, не литерал" % (
                    path, number, v[0], v[1], v[2], v[4]))
    return found


def one_use_constants(path, lines, plan_values):
    """Строковая константа, которая в файле используется один раз и не взята из раздела 4 плана (данные ТК) -> РАЗОВАЯ."""
    found, text = [], "\n".join(l for _, l in code_lines(lines))
    for name, (kind, value) in file_constants(lines).items():
        if kind != "String" or value in plan_values or value.startswith("/") or value.endswith((".json", ".sql", ".xml")):
            continue
        if len(re.findall(r"\b" + name + r"\b", text)) <= 2:  # объявление + одно использование
            found.append("РАЗОВАЯ %s - константа %s = \"%s\" используется один раз и это не данные ТК: впиши значение на месте"
                         " вызова, константу удали" % (path, name, value))
    return found


def expected_in_steps(path, lines, plan_expected):
    """Ожидаемое значение ТК объявлено в классе шагов -> ОЖИДАЕМОЕ (приходит параметром из теста)."""
    found = []
    for name, (_, value) in file_constants(lines).items():
        if name.startswith("EXPECTED_") or value in plan_expected:
            found.append("ОЖИДАЕМОЕ %s - %s = %s в классе шагов: ожидаемое значение ТК объявляется в тест-классе и"
                         " передаётся в метод шага параметром" % (path, name, value))
    return found


def unused_methods(files):
    """public-методы классов шагов из этой генерации, которые нигде в тестах проекта не вызываются -> НЕ ИСПОЛЬЗУЕТСЯ."""
    texts = {}
    for p in list(Path(".").glob("**/src/test/java/**/*.java")) + [Path(f) for f in files]:
        if "target" not in p.parts and "build" not in p.parts:
            texts[str(p.resolve())] = read(p)
    found = []
    for f in files:
        text = read(f)
        if re.search(r"@(Test|ParameterizedTest)\b", text):
            continue
        for m in re.finditer(r"(?m)^\s*public\s+(?:static\s+)?[\w<>\[\], ?]+\s+([a-z]\w*)\s*\(", text):
            name = m.group(1)
            calls = sum(len(re.findall(r"\b" + name + r"\s*\(", t)) for t in texts.values())
            if calls <= 1:
                found.append("НЕ ИСПОЛЬЗУЕТСЯ %s - метод %s() нигде не вызывается: удали его" % (f, name))
    return found


def artifact_checks(key, text, target, step_files):
    """Проверки по описи артефактов и правилам набора: повтор, имена констант, стенд, литералы выборки,
    заголовки запросов, неиспользуемые методы."""
    findings = []
    files = [str(target)] + [f for f in sorted(step_files) if Path(f).is_file()]
    resources = set()
    for f in files:
        for lit in LITERAL.findall(read(f)):
            if lit.endswith(".json"):
                for found in Path(".").glob("**/src/test/resources/" + lit.lstrip("/")):
                    resources.add(str(found))
    values = [v for v in section_rows(text, "10. Значения из выборки") if len(v) >= 5 and v[0] != "-"]
    plan_consts = [c for c in section_rows(text, "4. Константы") if len(c) >= 2 and c[0] != "-"]
    plan_values = {c[1] for c in plan_consts}
    plan_expected = {c[1] for c in plan_consts if c[0].startswith("EXPECTED_")}
    for f in files:
        lines = read(f).splitlines()
        findings += repeated_checks(f, lines) + one_use_constants(f, lines, plan_values)
        if f != str(target):
            findings += expected_in_steps(f, lines, plan_expected)
        findings += value_names(f, lines, {c[0] for c in plan_consts}) + stand_names(f, lines) + run_literals(f, lines, values)
    for f in sorted(resources):
        findings += run_literals(f, read(f).splitlines(), values)
    blob = "\n".join(read(f) for f in files + sorted(resources)).lower()
    for r in section_rows(text, "9. Запросы из артефактов"):
        if len(r) < 5 or r[1] == "-":
            continue
        for name in [h.split("=", 1)[0].strip() for h in r[4].split(",") if "=" in h]:
            if name and name.lower() not in STD_HEADERS and name.lower() not in blob:
                findings.append("ЗАГОЛОВОК шаг %s - заголовка «%s» запроса %s (%s %s) нет в коде: перенеси все заголовки из"
                                " описи артефактов" % (r[0], name, r[1], r[2], r[3]))
    code_blob = "\n".join(read(f) for f in files)
    for r in section_rows(text, "9. Запросы из артефактов"):
        if len(r) >= 6 and r[1] != "-" and r[5] not in ("-", "") and r[2].upper() in ("POST", "PUT", "PATCH") \
                and not re.search(r"\.body\s*\(", code_blob):
            findings.append("ТЕЛО шаг %s - у запроса %s (%s %s) в артефактах есть тело (%s), а в коде запроса нет .body(...):"
                            " отправь тело из файла данных" % (r[0], r[1], r[2], r[3], r[5]))
    findings += unused_methods([f for f in files if f != str(target)])
    findings += duplicates([f for f in files if f != str(target)])
    return findings

DUP_LITERAL = re.compile(r'"((?:/[\w{}.-]+){2,}/?|(?:SELECT|INSERT|UPDATE|DELETE)\s[^"]{10,})"', re.I)


def duplicates(step_files):
    """Тот же путь запроса или тот же SQL в двух классах шагов / флоу проекта -> ДУБЛЬ (правило 16 autotest-rules.md):
    действие уже написано, его вызывают, а не пишут заново. Тест-классы (@Test) не сравниваются."""
    found, seen = [], {}
    for f in sorted(Path(".").glob("**/src/test/java/**/*.java"))[:600]:
        if any(part in ("target", "build") for part in f.parts):
            continue
        text = read(f)
        if re.search(r"@(Test|ParameterizedTest)\b", text):
            continue
        for lit in set(DUP_LITERAL.findall(text)):
            seen.setdefault(re.sub(r"\s+", " ", lit.strip()).lower(), set()).add(str(f).replace("\\", "/"))
    for f in step_files:
        mine = str(Path(f)).replace("\\", "/")
        for number, line in enumerate(read(f).splitlines(), 1):
            for lit in DUP_LITERAL.findall(line):
                others = sorted(o for o in seen.get(re.sub(r"\s+", " ", lit.strip()).lower(), set())
                                if not o.endswith(mine) and not mine.endswith(o))
                if others:
                    found.append("ДУБЛЬ %s:%d - «%s» уже есть в %s: вызывай существующий метод, не пиши заново (правило 16"
                                 " autotest-rules.md)" % (f, number, lit[:80], others[0]))
    return found


def peer_methods(text):
    """(класс, метод) из планов других тестов того же старого класса: общий класс шагов пишут по нескольким планам."""
    root = pp.class_of(head_of(text).get("tc", "-"))
    found = set()
    for row in pp.class_tests(root) if root else []:
        plan_text = read(pp.plan_file(row["key"], create=False))
        found |= {(m[1], m[2]) for m in section_rows(plan_text, "12. Методы шагов") if len(m) >= 6}
    return found


def without_methods(lines, names):
    """Строки файла, в которых методы names заменены пустыми: чужие проверки не в счёт, номера строк не сдвигаются."""
    kept, n = list(lines), 0
    while n < len(lines):
        m = re.match(r"^\s*(?:(?:public|protected|static|final)\s+)*[\w<>\[\], ?]+\s+([a-z]\w*)\s*\([^;]*$", lines[n])
        if not m or m.group(1) not in names:
            n += 1
            continue
        depth, opened = 0, False
        while n < len(lines):
            depth += lines[n].count("{") - lines[n].count("}")
            opened = opened or "{" in lines[n]
            kept[n] = ""
            n += 1
            if opened and depth <= 0:
                break
    return kept


def plan_checks(text, target, step_files):
    """Код против разделов 11-14 плана: файлы, методы, проверки, настройки. План - договор, код от него не отходит."""
    findings = []
    files = [r for r in section_rows(text, "11. Файлы") if len(r) >= 4 and r[0] != "-"]
    if not files:
        return findings  # план старого формата: разделов 11-14 нет
    planned = {r[0] for r in files}
    for f in sorted(step_files):
        if f not in planned:
            findings.append("ВНЕ ПЛАНА %s - файла нет в разделе 11 плана: код только в файлах плана (новый файл - сначала"
                            " правка плана и подтверждение человека)" % f)
    peers = peer_methods(text)
    by_stem = {Path(r[0]).stem: r for r in files if r[0].endswith(".java")}
    methods = [m for m in section_rows(text, "12. Методы шагов") if len(m) >= 6 and m[0] != "-"]
    for m in methods:
        row = by_stem.get(m[1])
        if row and Path(row[0]).is_file() and not re.search(r"\b" + re.escape(m[2]) + r"\s*\(", read(row[0])):
            findings.append("МЕТОД НЕТ %s - метода %s() из раздела 12 (шаги %s) нет в классе" % (row[0], m[2], m[3]))
    for r in files:
        if r[1] == "создать" and r[0].endswith(".java") and r[0] != str(target) and Path(r[0]).is_file():
            names = {m[2] for m in methods if m[1] == Path(r[0]).stem}
            for name in re.findall(r"(?m)^\s*public\s+(?:static\s+)?[\w<>\[\], ?]+\s+([a-z]\w*)\s*\(", read(r[0])):
                if name not in names and (Path(r[0]).stem, name) not in peers:
                    findings.append("МЕТОД ВНЕ ПЛАНА %s - public-метода %s() нет в разделе 12 плана" % (r[0], name))
    code_fields, own_fields = set(), set()
    mine = {(m[1], m[2]) for m in methods}
    for f in [str(target)] + sorted(step_files):
        if Path(f).is_file():
            lines = read(f).splitlines()
            consts = file_constants(lines)
            foreign = {name for stem, name in peers - mine if stem == Path(f).stem}
            for fields, part in ((code_fields, lines), (own_fields, without_methods(lines, foreign))):
                for _, line in code_lines(part):
                    fields.update(x.lower() for x in checked_fields(line, consts))
    plan_fields = set()
    code = [l for f in [str(target)] + sorted(step_files) if Path(f).is_file() for _, l in code_lines(read(f).splitlines())]
    for c in section_rows(text, "13. Проверки"):
        if len(c) >= 5 and c[0] != "-" and c[3] == "статус" and not status_checked(c[4], code):
            findings.append("ПРОВЕРКА НЕТ шаг %s - статус %s (%s) из раздела 13: в коде нет ни константы, ни значения" % (c[0], c[4], c[1]))
        if len(c) >= 5 and c[0] != "-" and c[3].startswith("ожидание"):
            plan_fields.add(c[2].strip("`").lstrip("$.").lower())  # повтор до появления - проверка самим ожиданием
            if SIZE_FIELD.search(c[2]):
                plan_fields.add("size")
            continue
        if len(c) < 5 or c[0] == "-" or c[3].startswith(("проверено в шаге", "статус")):
            continue
        field = c[2].strip("`").lstrip("$.").lower()
        plan_fields.add(field)
        if SIZE_FIELD.search(field):
            plan_fields.add("size")  # «количество строк» плана = tableHaveSize(N) в коде
        if field not in code_fields and not size_checked(field, c[4], code):
            findings.append("ПРОВЕРКА НЕТ шаг %s - поле «%s» (%s %s) из раздела 13 в коде не проверяется" % (c[0], c[2], c[3], c[4]))
    for field in sorted(own_fields - plan_fields):
        findings.append("ПРОВЕРКА ВНЕ ПЛАНА - поле «%s» проверяется в коде, а в разделе 13 плана его нет: убери проверку или"
                        " добавь строку в план с подтверждением человека" % field)
    for st in section_rows(text, "14. Настройки"):
        if len(st) >= 4 and st[0] != "-" and Path(st[1]).is_file() and not re.search(r"(?m)^\s*" + re.escape(st[0]) + r"\s*[=:]", read(st[1])):
            findings.append("НАСТРОЙКА НЕТ %s - ключа %s из раздела 14 в файле нет" % (st[1], st[0]))
    return findings

SIZE_FIELD = re.compile(r"(?i)количеств|число (строк|записей)|size|count")


def size_checked(field, expected, lines):
    """Проверка «количество строк / записей» (поле плана) - matcher размера с числом: tableHaveSize(1), haveSize(N).
    Путь поля у такого matcher нет, поэтому checked_fields его не видит. Ожидаемое - число -> оно же в matcher."""
    if not SIZE_FIELD.search(field):
        return False
    value = expected.strip().strip("`")
    number = re.escape(value) if re.fullmatch(r"[0-9]+|[A-Z][A-Z0-9_]*", value) else r"[\w.]+"
    return any(re.search(r"\b\w*[Hh]aveSize\s*\(\s*" + number + r"\s*\)", l) for l in lines)


def status_checked(expected, lines):
    """Проверка кода ответа (Как = статус) есть в коде: ожидаемое - константа, и её имя стоит в строке кода кроме
    объявления, или значение (число, строка), и оно стоит в строке кода или в константе, которую код использует.
    К какому ответу относится проверка, не сверяет (полная сверка проверок - отдельная задача)."""
    value = expected.strip().strip("`")
    decl = {}
    for line in lines:
        m = CONST_DEF.search(line)
        if m:
            decl[m.group(2)] = m.group(3).strip().strip('"')
    used = lambda name: any(re.search(r"\b" + name + r"\b", l) and not re.search(r"\b" + name + r"\s*=", l) for l in lines)
    if re.fullmatch(r"[A-Z][A-Z0-9_]*", value):
        return used(value)
    value = value.strip('"')
    if not value:
        return False
    pattern = r"(?<![\w.])" + re.escape(value) + r"(?![\w.])"
    return any(re.search(pattern, l) and not CONST_DEF.search(l) for l in lines) \
        or any(v == value and used(n) for n, v in decl.items())


def finding_owners(text, target, finding):
    """G находки check: по номеру шага (ПРОВЕРКА НЕТ, ТЕЛО, ЗАГОЛОВОК, ПОКРЫТИЕ), иначе по файлу, строке и методу."""
    step = re.match(r"(?:ПРОВЕРКА НЕТ|ТЕЛО|ЗАГОЛОВОК|ПОКРЫТИЕ) шаг ([\d.]+)", finding)
    if step:
        gid = step_groups(text).get(step.group(1), "")
        return [gid] if gid else []
    m = PLACE.search(finding)
    if not m:
        return []
    method = re.search(r"\bметода? (\w+)\(\)", finding)
    return place_owners(text, target, m.group(1), int(m.group(2) or 0), method.group(1) if method else "")


def route_findings(key, text, target, findings):
    """Находки в классах шагов -> fix/G-n-check.md: их исправляет агент pvatf-generator в задании своего G.
    Модель правит только тест-класс (через фрагменты). G stub и manual не получают находок: их код пишет
    человек. Возвращает {G: [находки]}."""
    humans, routed = human_groups(text), {}
    for f in findings:
        if f.startswith(("STUB ", "ЧЕЛОВЕК ", "ПЛАН ")) or str(target) in f:
            continue
        gid = next((g for g in finding_owners(text, target, f) if g not in humans), None)
        if gid:
            routed.setdefault(gid, []).append(f)
    for old in (folder(key) / "fix").glob("G-*-check.md") if (folder(key) / "fix").is_dir() else []:
        old.unlink()
    for gid, items in routed.items():
        target_file = fix_files(key, gid)[1]
        target_file.parent.mkdir(parents=True, exist_ok=True)
        target_file.write_text("# Находки check в файлах " + gid + "\n\n" + "\n".join("- " + i for i in items) + "\n", encoding="utf-8")
    return routed


def stray_comments(lines, flow):
    """Лишние комментарии в строках кода: [(номер, строка)]. Можно: метка pvatf-kit-autotest-gen, «// STUB», «// Шаг N:» в стиле
    steps (во flow - только над строкой STUB)."""
    found = []
    for number, line in enumerate(lines, 1):
        t = line.strip()
        if not t.startswith(("//", "/*", "*")) or t.startswith((MARK.strip(), BLOCK.strip())) or re.match(r"//\s*STUB\b", t):
            continue
        nxt = lines[number].strip() if number < len(lines) else ""
        if re.match(r"//\s*Шаг\s+[0-9.]+\s*:", t) and (not flow or re.match(r"//\s*STUB\b", nxt)):
            continue
        found.append((number, t))
    return found


def fragment_problems(key, text, gid):
    """Что не так во фрагменте G (для отметки задачи «проверка фрагмента» в tasks.md): константы, комментарии,
    во flow - тело только из .step по шагам G. Пусто - фрагмент в порядке."""
    frag = fragment(folder(key) / "fragments" / (gid + ".md"))
    flow = head_of(text).get("step_style") == "flow"
    problems = ["нет констант " + ", ".join(missing_fields(key, text, gid))] if missing_fields(key, text, gid) else []
    lines = frag["fields"].split("\n") + frag["body"].split("\n")
    problems += ["комментарий «%s»" % t for _, t in stray_comments(lines, flow)]
    if flow:
        steps = {r[0]: r for r in section_rows(text, "2. Шаги")}
        row = next((g for g in section_rows(text, "3. Порядок генерации") if g[0] == gid), None)
        need = [sid.strip() for sid in (row[1].split(",") if row else []) if steps.get(sid.strip(), [""] * 4)[3] != "SERVICE"]
        titled = {n.strip() for t in re.findall(r"\.step\(\s*\"Шаг\s+([0-9.,\s]+):", frag["body"]) for n in t.split(",")}
        problems += ["нет .step(\"Шаг %s: ...\")" % sid for sid in need if sid not in titled]
        problems += ["в body не .step: «%s»" % l.strip() for l in frag["body"].split("\n")
                     if l.strip() and not l.strip().startswith((".step(", "//", "f ->", ")")) and not l.startswith((" ", "\t"))]
    return problems


def comment_findings(text, target, flow):
    """Комментарии в сгенерированном коде: тест-класс и классы шагов, которые план создаёт (раздел 11 «создать»).
    Можно только: строка-метка pvatf-kit-autotest-gen, «// STUB» с меткой шага над ней, «// Шаг N:» в стиле steps."""
    created = [r[0] for r in section_rows(text, "11. Файлы") if len(r) >= 2 and r[1] == "создать" and r[0].endswith((".java", ".kt"))]
    found = []
    for f in [str(target)] + [c for c in created if Path(c).is_file() and c != str(target)]:
        for number, t in stray_comments(read(f).splitlines(), flow):
            found.append("КОММЕНТАРИЙ %s:%d - комментарий в сгенерированном коде не нужен: убери (%s): %s"
                         % (f, number, "в стиле flow - ни одного, кроме STUB" if flow else "оставь только «// Шаг N:»", t[:80]))
    return found

READING = re.compile(r"ConfigFactory\.create|getResourceAsStream|ResourceBundle\.getBundle|System\.getProperty|System\.getenv"
                     r"|readOptionalPropertyFileFromClasspath|readPropertyFileFromClasspath")


def planned_reading(text, finding):
    """Находка MR-47 (своё чтение настроек) на способ, который назван в плане, подтверждённом человеком: раздел 14
    «Кто читает» или раздел 12 «Как на фрейме» (с основанием - запись конспекта или класс проекта). Так проект,
    где настройки уже читают своим классом (Owner, ConfigFactory.create), продолжает свою архитектуру. Ключи в
    perfeccionista.properties - находка всегда."""
    if not finding.startswith("MR-47 ") or "perfeccionista.properties" in finding:
        return False
    m = READING.search(finding.split(" - ", 1)[-1])
    if not m:
        return False
    cells = [st[3] for st in section_rows(text, "14. Настройки") if len(st) >= 4]
    cells += [mt[6] for mt in section_rows(text, "12. Методы шагов") if len(mt) >= 8]
    return any(m.group(0) in c for c in cells)


PLACE_OF = re.compile(r"^(MR-\d+а?) (\S+?):(\d+) - ")
METHOD_NAME = re.compile(r"(?<![\w.])([a-z]\w*)\s*\(")


def finding_method(finding):
    """Имя метода, на объявлении которого стоит находка: из строки файла по номеру (цитата в находке обрезана до 140 знаков)."""
    m = PLACE_OF.match(finding)
    if not m:
        return ""
    cross = re.search(r"тело метода (\w+) совпадает", finding)
    if cross:
        return cross.group(1)
    lines = read(m.group(2)).splitlines()
    number = int(m.group(3))
    line = lines[number - 1] if 0 < number <= len(lines) else finding.rsplit(": ", 1)[-1]  # файла нет - цитата из находки
    if not re.match(r"\s*(public|protected|private|static|final|[\w<>\[\],.?]+\s+[a-z]\w*\s*\()", line) or re.match(r"\s*(return|new|if|for|while)\b", line):
        return ""
    name = METHOD_NAME.search(line)
    return name.group(1) if name else ""


def plan_methods(text):
    return {r[2] for r in section_rows(text, "12. Методы шагов") if len(r) >= 3}


def contract_signature(text, finding):
    """Находка MR-40, MR-54 или MR-55 на объявлении метода из раздела 12 плана: исправление меняет сигнатуру
    из договора, его подтвердил человек. check её не пишет: генератор договор не меняет, находку с правилом
    ПЛАН пишет ревью слоя шагов, решает человек."""
    if finding.split(" ", 1)[0] not in ("MR-40", "MR-54", "MR-55"):
        return False
    return finding_method(finding) in plan_methods(text) - {""}


def human_code(text, finding, human_files):
    """Находка MR-55 (тело как у метода другого класса) на методе файла человека, которого нет в разделе 12 плана:
    это старый код человека, не код этого теста."""
    m = PLACE_OF.match(finding)
    return bool(m) and m.group(1) == "MR-55" and m.group(2) in human_files and finding_method(finding) not in plan_methods(text)


def needs_plan_file(text, finding):
    """Находка MR-55 «тело как у метода другого класса»: исправление - общий метод в классе utils. Класса utils нет
    в разделе 11 плана -> новый файл вне договора: строка «ПЛАН» человеку вместо задачи генератору."""
    if not re.match(r"MR-55 \S+ - тело метода \w+ совпадает", finding):
        return False
    return not any("/utils/" in r[0].replace("\\", "/") for r in section_rows(text, "11. Файлы") if r)


def expected_repeat(text, finding, target):
    """Находка MR-15а в классе шагов на ожидаемом значении ТК (константа EXPECTED_ раздела 4 плана) -> строка ОЖИДАЕМОЕ:
    константу в классе шагов не заводят, значение приходит параметром из теста. Иначе MR-15а и ОЖИДАЕМОЕ спорят.
    Возвращает новую строку находки или ""."""
    m = re.match(r"MR-15а (.+?):(\d+) - строка \"(.*?)\" в файле", finding)
    if not m or m.group(1) == str(target):
        return ""
    value = m.group(3)
    expected = [c[1].strip().strip('"') for c in section_rows(text, "4. Константы") if len(c) >= 2 and c[0].startswith("EXPECTED_")]
    if not any(e == value or (len(value) >= 40 and e.startswith(value)) for e in expected):
        return ""
    return ("ОЖИДАЕМОЕ %s:%s - ожидаемое значение ТК \"%s\" записано строкой в классе шагов: передай его параметром из теста,"
            " константу в классе шагов не заводи" % (m.group(1), m.group(2), value))


def cmd_check(key, compile_on):
    path, text, head = plan(key)
    target = Path(head.get("test_file", "-")) if head else None
    if target is not None and shared_class(target, key):
        VIEW.update({"file": str(target), "key": key})  # общий тест-класс: check видит только блок этого ТК
    try:
        return check_key(key, compile_on, path, text, head)
    finally:
        VIEW.clear()


def check_key(key, compile_on, path, text, head):
    if text is None:
        return fail("НЕТ ПЛАНА (design.md изменения)")
    if unapproved(text, key) is not None:
        return 1
    target = Path(head.get("test_file", "-"))
    if not target.is_file():
        return fail("НЕТ ТЕСТ-КЛАССА " + str(target) + " - сначала assemble")
    if "run_status:" in text.split("\n---", 1)[0] or head.get("plan_status") == "checked":
        # прошлый итог не в счёт: checked вернётся, только если чист этот check
        text = set_head(drop_run(text), "plan_status", "assembled") if head.get("plan_status") == "checked" else drop_run(text)
        path.write_text(text, encoding="utf-8")
        sync_tasks(key)
    findings = []
    lines = read(target).splitlines()
    findings += scan(str(target), lines, CHECKS + TEST_ONLY) + repeated_service(str(target), lines)
    if head.get("package", "-") not in read(target).split("\n", 1)[0]:
        findings.append("ПАКЕТ %s - первая строка не package %s" % (target, head.get("package")))
    steps_files, created, changed = fragment_files(key)
    # файл человека: G только дописал в него метод, создавал его не G этого теста. Проверки слоя шагов
    # (имена, повторы, близнецы) не смотрят чужой код; методы этого теста в нём проверяет агент pvatf-step-reviewer
    human_files = changed - created
    for item in sorted(steps_files):
        if Path(item).is_file():
            findings += scan(item, read(item).splitlines(), CHECKS, item not in human_files) + repeated_service(item, read(item).splitlines())
        else:
            findings.append("ФАЙЛ %s - назван во фрагменте, но его нет" % item)
    test_root = Path("src") / "test" / "java"
    project_java = sorted(str(f) for f in test_root.rglob("*.java")) if test_root.is_dir() else []
    # MR-55: метод с тем же телом уже есть в другом классе проекта. Тест-класс не сравнивается: тесты с одной
    # цепочкой шагов - не дубль, блок соседнего теста в общем классе - не код этого теста
    test_real = target.resolve()
    touched = [f for f in sorted(steps_files) if Path(f).is_file() and f.endswith(".java") and Path(f).resolve() != test_real]
    findings += same_bodies(touched, [f for f in project_java if Path(f).resolve() != test_real])
    findings = [f for f in findings if not planned_reading(text, f) and not contract_signature(text, f)
                and not human_code(text, f, human_files)]
    findings = [expected_repeat(text, f, target) or f for f in findings]
    findings = ["ПЛАН " + f + " · класса utils нет в разделе 11 плана - правка плана решает человек" if needs_plan_file(text, f)
                else f for f in findings]
    findings += artifact_checks(key, text, target, steps_files)
    findings += plan_checks(text, target, steps_files)
    body = read(target)
    flow = head.get("step_style") == "flow"
    # flow: шаги в названии .step("Шаг 9, 18, 22: ...") - повторная проверка того же поля названа в шаге, где она есть
    titled = {n.strip() for t in re.findall(r"\.step\(\s*\"Шаг\s+([0-9.,\s]+):", body) for n in t.split(",") if n.strip()}
    titled |= {n for line in body.splitlines() for n in line_steps(line)}
    for row in section_rows(text, "2. Шаги"):
        if flow and len(row) > 3 and row[3] == "SERVICE":
            continue  # flow: служебного шага в цепочке нет
        if flow and row[0] in titled:
            continue
        if not re.search(r"(?://\s*|\.step\(\s*\")Шаг\s+" + re.escape(row[0]) + r"(?=\s|:|$)", body, re.M):
            findings.append(("ПОКРЫТИЕ шаг %s - в цепочке FlowRunner нет .step шага %s (название из фрагмента G): шаг не сгенерирован" if flow else
                             "ПОКРЫТИЕ шаг %s - в тест-методе нет комментария «// Шаг %s: ...»: шаг не сгенерирован") % (row[0], row[0]))
    if flow and not re.search(r"FlowRunner\.flowRunnerFor\(", body):
        findings.append("FLOW %s - стиль flow, а цепочки FlowRunner в тест-классе нет: assemble заново" % target)
    findings += comment_findings(text, target, flow)
    status, details = ("skipped", ["--no-compile"]) if not compile_on else compile_project(540)
    humans = human_groups(text)
    owners = human_owners(text, target, details) if status == "failed" else set()
    if owners:  # ошибки только в коде заглушек и человека: уходят человеку
        label = "STUB" if all(humans[o] == "STUB" for o in owners) else "ЧЕЛОВЕК"
        findings += [label + " " + ", ".join(sorted(owners)) + ": КОМПИЛЯЦИЯ " + d for d in details]
    elif status == "failed":
        findings += ["КОМПИЛЯЦИЯ " + d for d in details]
    by_hand = head.get("test_owner") == "human"  # accept не смог перенести код человека во фрагменты
    for i, f in enumerate(findings):
        # находки в коде G stub и manual (файл, метод, строка тест-класса или номер шага): код пишет человек
        if f.startswith(("STUB ", "ЧЕЛОВЕК ", "ПЛАН ")):
            continue
        gs = finding_owners(text, target, f)
        if gs and all(g in humans for g in gs):
            findings[i] = humans[gs[0]] + " " + gs[0] + ": " + f
        elif by_hand and str(target) in f:
            findings[i] = "ЧЕЛОВЕК тест-класс: " + f
    routed = route_findings(key, text, target, findings)
    report = ["# Проверка автотеста " + key, "", "- Тест-класс: " + str(target), "- Компиляция: " + status,
              "- Находок: " + str(len(findings)), "", "| Находка |", "|---------|"]
    report += ["| " + f.replace("|", "\\|") + " |" for f in findings] or ["| нет |"]
    (folder(key) / "CHECK.md").write_text("\n".join(report) + "\n", encoding="utf-8")
    for f in findings:
        print(f)
    print("КОМПИЛЯЦИЯ: " + status + (" · " + details[0] if details else ""))
    for gid, items in sorted(routed.items()):
        print("НУЖНО: " + gid + " - находок в классах шагов " + str(len(items)) + ": mark " + key + " " + gid
              + " todo, next - задание агенту pvatf-generator (находки уже в нём, раздел ИСПРАВЬ); классы шагов сам не правишь")
    mine = [f for f in findings if not f.startswith(("STUB ", "ЧЕЛОВЕК ", "ПЛАН "))]
    person = [f for f in findings if f.startswith("ЧЕЛОВЕК ")]
    if any(f.startswith("ПЛАН ") for f in findings):
        print("ПЛАН: строки ПЛАН - замечания к договору плана: не исправляй, они в итоге человеку; запуск они не держат")
    print("ИТОГ: находок " + str(len(findings)) + (" - чисто" if not mine and not person and not [f for f in findings if f.startswith("STUB ")] else
          " - исправь и запусти снова" if mine else
          " - только строки STUB и ЧЕЛОВЕК: не исправляй, итог человеку: находки в коде, который он дописывает" if person
          else " - только строки STUB: не исправляй, тест не запускается, итог с заглушками человеку"))
    if not mine and not person and (status in ("ok", "skipped") or owners):
        path.write_text(journal(set_head(text, "plan_status", "checked"), "check -> чисто"), encoding="utf-8")
        print("plan_status: checked")
    else:
        print("plan_status: assembled - check не чист, запуск после чистого check")
    sync_tasks(key)
    return 0 if not findings and status in ("ok", "skipped") else 1

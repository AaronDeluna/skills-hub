#!/usr/bin/env python3
"""Отпечатки и подтверждение плана, имя класса и пакет. Команды - tc_plan.py."""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tc_common as tcc  # noqa: E402
from plan_common import (IMPL, JAVA_NAME, JAVA_PACKAGE, load_env)  # noqa: E402
from plan_build import (find_files, project_layout, table, tc_hash)  # noqa: E402


def set_style(key, style):
    """Ответ человека об архитектуре тестов -> openspec/pvatf/env/STYLE.md и шапка плана."""
    if style not in ("steps", "flow"):
        print("Использование: tc_plan.py style <ключ ТК> <steps|flow>")
        return 2
    target = tcc.pp.env_dir() / "STYLE.md"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text("# Архитектура тестов проекта\n\n- Стиль шагов: " + style + "\n- Откуда: ответ человека\n", encoding="utf-8")
    plan = tcc.pp.plan_file(key, create=False)
    if plan.is_file():
        text = plan.read_text(encoding="utf-8")
        plan.write_text(re.sub(r"(?m)^step_style:.*$", "step_style: " + style, text, count=1), encoding="utf-8")
    print("АРХИТЕКТУРА: " + style + " · ФАЙЛ: " + str(target).replace("\\", "/"))
    return 0


def set_package(key, package):
    """Пакет тестов в шапку плана: package, test_file и пути раздела 11 с «-» вместо корня пакетов.
    Без пакета - кандидаты: пакеты тест-классов проекта по частоте."""
    if not package:
        from collections import Counter
        found = Counter()
        for f in find_files("**/src/test/**/*.java"):
            m = re.search(r"(?m)^\s*package\s+([\w.]+)\s*;", Path(f).read_text(encoding="utf-8", errors="replace"))
            if m and (f.endswith("Test.java") or "/tests/" in f):
                found[m.group(1)] += 1
        if not found:  # тестов нет: пакет из координат сборки (ENV.json, pvatf-kit-env-check), вопроса человеку нет
            pkg = load_env().get("project", {}).get("test_package", "-")
            if not JAVA_PACKAGE.fullmatch(pkg or ""):
                print("КАНДИДАТОВ НЕТ: тестов в проекте нет и ENV.json без пакета - pvatf-kit-env-check (режим check),"
                      " потом снова tc_plan.py package " + key)
                return 1
            print("КАНДИДАТ: " + pkg + " · из координат сборки (тестов в проекте нет)")
            print("ДАЛЬШЕ: tc_plan.py package " + key + " " + pkg)
            return 0
        for pkg, n in found.most_common(3):
            print("КАНДИДАТ: " + pkg + " · тест-классов " + str(n))
        print("ДАЛЬШЕ: tc_plan.py package " + key + " " + found.most_common(1)[0][0])
        return 0
    if not JAVA_PACKAGE.fullmatch(package):
        print("НЕВЕРНО: пакет «" + str(package) + "» - нужен пакет Java, например ru.sber.demo.tests")
        return 2
    plan = tcc.pp.plan_file(key, create=False)
    if not plan.is_file():
        print("НЕТ ПЛАНА: сначала tc_plan.py build " + key)
        return 2
    text = plan.read_text(encoding="utf-8")
    head = dict(re.findall(r"(?m)^(\w+):\s*(.*)$", text.split("\n---", 1)[0]))
    lay = project_layout(load_env(), package)
    old_test = head.get("test_file", "-")
    new_test = lay["dir"](package) + "/" + head.get("class", "-") + ".java"
    root_dir = lay["root"].replace(".", "/")
    text = text.replace("| " + old_test + " |", "| " + new_test + " |")
    text = re.sub(r"(?m)^(\| [^|\n]*?)/-/", lambda m: m.group(1) + "/" + root_dir + "/", text)
    text = re.sub(r"(?m)^package:.*$", "package: " + package, text, count=1)
    text = re.sub(r"(?m)^test_file:.*$", "test_file: " + new_test, text, count=1)
    plan.write_text(text.rstrip("\n") + "\n| package | пакет тестов " + package + " |\n", encoding="utf-8")
    print("ПАКЕТ: " + package + " · test_file: " + new_test)
    print("ДАЛЬШЕ: tc_plan.py validate " + key)
    return 0


def rename_class(key, name):
    """Новое имя тест-класса (имя занято классом человека): class, test_file, строка раздела 11. План меняется -
    подтверждение снимет validate, нужно новое «да»."""
    if not (JAVA_NAME.fullmatch(name or "") and name.endswith("Test")):
        print("НЕВЕРНО: имя «" + str(name) + "» - имя Java с большой буквы и окончанием Test, например Cmn120GenTest")
        return 2
    plan = tcc.pp.plan_file(key, create=False)
    text = plan.read_text(encoding="utf-8") if plan.is_file() else ""
    head = dict(re.findall(r"(?m)^(\w+):\s*(.*)$", text.split("\n---", 1)[0]))
    if tcc.pp.class_of(key):
        print("НЕЛЬЗЯ: переносится весь старый класс, его имя остаётся прежним")
        return 1
    old = head.get("test_file", "-")
    new = old.rsplit("/", 1)[0] + "/" + name + ".java" if "/" in old else name + ".java"
    if not text or Path(new).exists():
        print("НЕЛЬЗЯ: " + ("нет плана" if not text else "файл " + new + " уже есть - другое имя"))
        return 1
    text = text.replace("| " + old + " |", "| " + new + " |")
    text = re.sub(r"(?m)^class:.*$", "class: " + name, text, count=1)
    text = re.sub(r"(?m)^test_file:.*$", "test_file: " + new, text, count=1)
    plan.write_text(text.rstrip("\n") + "\n| rename | тест-класс " + name + " |\n", encoding="utf-8")
    print("ИМЯ: " + name + " · test_file: " + new)
    print("ДАЛЬШЕ: tc_plan.py validate " + key + ", потом «да» человека (план изменился) - tc_plan.py approve " + key)
    return 0


def approved_ok(text):
    """План подтверждён человеком и с тех пор не менялся: approved: yes <отпечаток текущего текста>, и ТК тот же,
    по которому план построен (tc_hash в шапке; старый план без tc_hash - только отпечаток плана)."""
    head = text.split("\n---", 1)[0] if text.startswith("---") else ""
    m = re.search(r"(?m)^approved:\s*yes\s+(\w+)\s*$", head)
    return bool(m) and m.group(1) == plan_hash(text) and not tc_changed(text)


def contract_hash(text):
    """Отпечаток договора для кода G: план без шапки, имя и путь тест-класса заменены меткой. Новое имя тест-класса
    (rename) договор G не меняет - код G остаётся; правка шагов, файлов, методов, проверок, настроек - меняет."""
    head = dict(re.findall(r"(?m)^(\w+):[ \t]*(.*)$", text.split("\n---", 1)[0]))
    body = text.split("\n---", 1)[1] if text.startswith("---") and "\n---" in text else text
    for name, mark in (("test_file", "<TEST_FILE>"), ("class", "<CLASS>")):
        if head.get(name, "-") not in ("-", ""):
            body = body.replace(head[name], mark)
    return plan_hash(body)


def tc_changed(text):
    """ТК изменился после построения плана: tc_hash шапки не равен отпечатку TC.md."""
    head = dict(re.findall(r"(?m)^(\w+):[ \t]*(.*)$", text.split("\n---", 1)[0]))
    return head.get("tc_hash", "-") not in ("-", "") and head.get("tc_hash") != tc_hash(head.get("tc", "-"))


def plan_body(text):
    """Содержание плана без статусов (plan_status, approved, статусы G), служебных строк шапки и журнала."""
    body = re.sub(r"(?ms)^## \d+\. Журнал.*\Z", "", strip_derived(text))
    # строки запуска и сборки появляются и исчезают - на отпечаток не влияют
    body = re.sub(r"(?m)^(run_status|assembled|test_owner|contract|contracts|reviewed):.*\n", "", body)
    body = re.sub(r"(?m)^(plan_status|approved):.*$", "", body)
    # причина заглушки в разделе 7 - статус, а не договор: запись не снимает «да» человека и не сбрасывает G
    body = re.sub(r"(?m)^- (G-\d+|шаг [\d.]+): stub - .*\n", "", body)
    return re.sub(r"(?m)\| (todo|ok|stub|blocked|manual) \|\s*$", "| |", body)


def sha(data):
    import hashlib
    return hashlib.sha1(data.encode("utf-8")).hexdigest()[:12]


def plan_hash(text):
    """Отпечаток содержания плана: без статусов (plan_status, approved, статусы G) и журнала."""
    return sha(plan_body(text))


def contract_map(text):
    """Отпечаток договора по каждой G: {"*": общее, "G-1": ..., ...}. Строка плана, привязанная к G (строка G в
    разделе 3, шаги G в 2, 9, 10, 13, константы шагов G в 4, файлы и методы G в 11-12, блок G в 14а), меняет только
    отпечаток этой G (строка для двух G - обеих). Остальные строки (шапка, разделы 1, 5-8, 14, файлы без G) - общие:
    их правка меняет «*», и тогда заново все G. Имя и путь тест-класса заменены меткой, как в contract_hash."""
    head = dict(re.findall(r"(?m)^(\w+):[ \t]*(.*)$", text.split("\n---", 1)[0]))
    body = plan_body(text)
    for name, mark in (("test_file", "<TEST_FILE>"), ("class", "<CLASS>")):
        if head.get(name, "-") not in ("-", ""):
            body = body.replace(head[name], mark)
    gens = [g for g in table(text, "3. Порядок генерации") if len(g) >= 2]
    nums = {g[0]: {s.strip().split(".")[0] for s in g[1].split(",") if s.strip()} for g in gens}
    stems = {}
    for m in table(text, "12. Методы шагов"):
        if len(m) >= 2:
            stems.setdefault(m[0], set()).add(m[1])
    owned = {g: [] for g in nums}
    common = []
    section, block = "", ""
    for line in body.splitlines():
        if line.startswith("## "):
            section, block = line[3:].strip(), ""
            common.append(line)
            continue
        if section == IMPL and line.startswith("### "):
            block = line[4:].split()[0] if line[4:].split() else ""
        cells = [c.strip() for c in re.split(r"(?<!\\)\|", line.strip())[1:-1]] if line.strip().startswith("|") else []
        step_nums = set()
        owners = set()
        if section == IMPL and block in owned:
            owners = {block}
        elif cells and not set(cells[0]) <= set("-:"):
            title = section.split(".")[0]
            if title == "3":
                owners = {cells[0]} & set(owned)
            elif title == "2" and len(cells) >= 11:
                owners = {cells[10]} & set(owned)
            elif title in ("9", "13"):
                step_nums = {cells[0].split(".")[0]}
            elif title == "10" and len(cells) >= 4:
                step_nums = {cells[1]} | set(re.findall(r"\d+", cells[3]))
            elif title == "4" and len(cells) >= 6:
                step_nums = {s.strip().split(".")[0] for s in cells[5].split(",")}
            elif title == "11" and len(cells) >= 4:
                owners = ({cells[3]} & set(owned)) | {g for g, st in stems.items() if Path(cells[0]).stem in st and g in owned}
            elif title == "12":
                owners = {cells[0]} & set(owned)
        owners |= {g for g, n in nums.items() if step_nums & n}
        for g in owners:
            owned[g].append(line)
        if not owners:
            common.append(line)
    result = {"*": sha("\n".join(common))}
    result.update({g: sha("\n".join(lines)) for g, lines in owned.items()})
    return result


def contracts_line(text):
    return "contracts: " + " ".join(k + "=" + v for k, v in contract_map(text).items())


def changed_gens(text):
    """Какие G задела правка плана после «да»: (все G, [G-n]). Нет строки contracts (план до этой версии) или
    изменилось общее, или набор G - все G заново."""
    head = dict(re.findall(r"(?m)^(\w+):[ \t]*(.*)$", text.split("\n---", 1)[0]))
    now = contract_map(text)
    gens = [g for g in now if g != "*"]
    old = dict(p.split("=", 1) for p in head.get("contracts", "").split() if "=" in p)
    if not old or old.get("*") != now["*"] or set(old) != set(now):
        return True, gens
    return False, [g for g in gens if old.get(g) != now[g]]


def generation_started(key, text):
    """Есть что сбрасывать: G не todo или файлы генерации (фрагменты, компиляция, находки, CHECK.md, RUN.md)."""
    folder = tcc.pp.autotest_dir(key, create=False)
    busy = [g[0] for g in table(text, "3. Порядок генерации") if len(g) >= 8 and g[7] != "todo"]
    files = [f for d in ("fragments", "compile", "fix") if (folder / d).is_dir() for f in (folder / d).glob("G-*.md")]
    return bool(busy or files or any((folder / n).is_file() for n in ("CHECK.md", "RUN.md")))

UPGRADE = {"12. Методы шагов": (6, ["Как на фрейме", "Основание"]), "14. Настройки": (4, ["Основание"])}
DERIVED = ("15. Привязка шагов ТК к коду", "16. Планируемые изменения")


def strip_derived(text):
    """Без разделов 15-16: их пишет validate из разделов 2-14, руками они не правятся."""
    for title in DERIVED:
        text = re.sub(r"(?ms)^## " + re.escape(title) + r"\s*\n.*?(?=^## |\Z)", "", text)
    return text

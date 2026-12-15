#!/usr/bin/env python3
"""Изменение «весь класс»: все тесты старого тест-класса планируются вместе, потом пишется код. Сам не запускается:
команды - os_work.py и os_artifacts.py.

Раскладка openspec/changes/autotest-class-<класс>/:
  proposal.md, tc/, design.md, tasks.md - по всем тестам класса;
  outputs/TESTS.md - список тестов: № | Метод | Ключ | Вид | Состояние;
  tests/<ключ>/ - план (design.md), задачи и рабочие файлы одного теста, в том же виде, что у одиночного автотеста.
Состояние: «-» - в работе, «исключён: ...» и «оставлен: ...» - решил человек, «готов раньше: ...» - сделан в другом изменении.
"""
import contextlib
import hashlib
import io
import re
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pvatf_paths as pp  # noqa: E402 - копия shared/scripts
import code_source as cs  # noqa: E402 - копия shared/scripts
import code_read  # noqa: E402
import os_artifacts as oa  # noqa: E402
import plan_peers  # noqa: E402
import tc_convert  # noqa: E402
import tc_plan  # noqa: E402

out, read, rel, write = oa.out, oa.read, oa.rel, oa.write
NAMES = ("proposal", "tc", "design", "tasks")
OW = "python3 .gigacode/skills/pvatf-kit-orchestrator/scripts/os_work.py"


def sha(text):
    return hashlib.sha1(text.encode("utf-8")).hexdigest()[:12]


# ---------- список тестов ----------

def source(root):
    return pp.meta(root).get("x-pvatf-object", "-")


def unit(root, row):
    return Path(root) / "tests" / row["key"]


def included(root):
    """Тесты, которые входят в план: все, кроме исключённых и готовых раньше."""
    return [r for r in pp.class_tests(root) if r["key"] != "-" and not r["state"].startswith("исключён")]


def save(root, rows):
    lines = ["# Тесты класса " + Path(source(root)).stem, "", "- Файл: " + source(root), "- Тестов в классе: " + str(len(rows)), "",
             "Список пишет скрипт. Состояние меняет только команда `os_work.py skip` по слову человека.", "",
             pp.TESTS_HEAD, "|---|-------|------|-----|-----------|"]
    lines += ["| %d | %s | %s | %s | %s |" % (n, r["method"], r["key"], r["mark"], r["state"].replace("|", "/"))
              for n, r in enumerate(rows, 1)]
    write(Path(root) / "outputs" / "TESTS.md", "\n".join(lines) + "\n")


def works_of(path, found):
    """{метод: (каталог, meta)} по строке «Файл источника» среди изменений found, кроме тестов этого же класса."""
    result = {}
    for folder, m in found:
        tc = read(folder / "outputs" / "TC.md")
        origin = code_read.field(tc, "Файл источника").split("#", 1)
        if origin[0] and pp.same(origin[0], path):
            result[code_read.field(tc, "Метод теста") or (origin[1] if len(origin) > 1 else "")] = (folder, m)
    return result


def done_before(folder, path, method):
    """Архивный тест уже лежит в проекте в классе с прежним именем."""
    test_file = oa.front(read(folder / "design.md")).get("test_file", "-")
    return Path(test_file).stem == Path(path).stem and any(m["name"] in (method, tc_plan.java_name(method)) for m in cs.tests(test_file))


def new_key(path, method):
    """Ключ работы: из кода теста, если он свободен, иначе служебный NOTC-<n>. Человека не спрашиваем."""
    try:
        key = tc_convert.from_code(cs.read(path), method).get("key", "")
    except (LookupError, ValueError):
        key = ""
    return key if oa.KEY.match(key) and not pp.find_change("autotest", key) else pp.next_no_tc_key()


def parse(root, row):
    """Тест старого класса -> TC.md в tests/<ключ>/outputs/."""
    folder = unit(root, row)
    fresh = not folder.is_dir()
    if fresh:
        pp.new_folder(folder, "autotest", row["key"])
    code, text = oa.run_script("pvatf-kit-autotest-plan", "tc_convert.py",
                               [source(root) + "#" + row["method"], "--key", row["key"]])
    if code:
        if fresh:
            shutil.rmtree(str(folder))
        out(text.rstrip())
        return False
    meta = re.sub(r"(?m)^x-pvatf-source:.*\n?", "", read(folder / ".openspec.yaml")).rstrip("\n")
    write(folder / ".openspec.yaml", meta + '\nx-pvatf-source: "' + code_read.code_mark(row["key"]) + '"\n')
    return True


def create(path, task=""):
    """Изменение на весь класс. Повторный запуск продолжает его: добавляет новые тесты, готовое не трогает."""
    path = Path(path).as_posix()
    found, unclear = cs.tests(path), cs.unclear(path)
    if unclear:
        out(*["НЕЯСНО: " + u for u in unclear],
            "НУЖНО: покажи человеку строки НЕЯСНО и спроси одной строкой «Список тестов класса " + Path(path).stem
            + " не определяется точно. Исправите имена в старом классе или дадите список тестов?»; исправил -> "
            + OW + " new autotest " + path + " --all; дал имя теста -> " + OW + " new autotest " + path + "#<имя>")
        return None
    root = pp.find_change(pp.CLASS, path)
    single = {m: f for m, (f, _) in works_of(path, pp.changes("autotest")).items() if not pp.in_class(f)}
    if single and not root:
        out("УЖЕ В РАБОТЕ: " + "; ".join(m + " - " + f.name for m, f in sorted(single.items())),
            "НУЖНО: спроси человека одной строкой «По тестам этого класса уже есть изменения: "
            + ", ".join(sorted(f.name for f in single.values())) + ". Сначала закончим их?»; «да» -> " + OW
            + " next <имя изменения> до архива, потом снова эта команда")
        return None
    before = works_of(path, pp.archived("autotest"))
    if not root and found and all(m["name"] in before and done_before(before[m["name"]][0], path, m["name"]) for m in found):
        out("ВСЕ ТЕСТЫ ПЕРЕНЕСЕНЫ РАНЬШЕ: " + ", ".join(m["name"] for m in found) + " - скажи человеку, новая работа не нужна")
        return None
    root = root or pp.ensure_change(pp.CLASS, path, task)
    rows = pp.class_tests(root)
    known = {r["method"]: r for r in rows}
    for m in found:
        row = known.get(m["name"])
        if row is None:
            row = {"method": m["name"], "key": "-", "mark": "@" + m["mark"], "state": "-"}
            old = before.get(m["name"])
            if old and done_before(old[0], path, m["name"]):
                row["state"] = "готов раньше: " + pp.work_name(old[0])
            else:
                row["key"] = new_key(path, m["name"])
                if not parse(root, row):
                    return None
            rows.append(row)
            save(root, rows)
        elif row["key"] != "-" and row["state"] == "-" and pp.meta(unit(root, row)).get("x-pvatf-source") != code_read.code_mark(row["key"]):
            if tc_plan.generation_started(row["key"], read(unit(root, row) / "design.md")):
                out("КОД СТАРОГО ТЕСТА ИЗМЕНИЛСЯ: " + m["name"] + " - новый код уже пишется по прежнему плану, скажи об этом человеку")
            elif not parse(root, row):
                return None
    order = [m["name"] for m in found]
    rows.sort(key=lambda r: order.index(r["method"]) if r["method"] in order else len(order))
    save(root, rows)
    gone = [r["method"] for r in rows if r["method"] not in order and r["state"] == "-"]
    if gone:
        out("НЕТ В СТАРОМ КЛАССЕ: " + ", ".join(gone) + " - скажи человеку; убрать из работы -> " + skip_command(root, gone[0]))
    ready = [r for r in rows if r["state"].startswith("готов раньше")]
    out("ТЕСТОВ В КЛАССЕ: " + str(len(found)) + " · в работе " + str(len(included(root)))
        + (" · готовы раньше: " + ", ".join(r["method"] for r in ready) if ready else ""),
        "СПИСОК: " + rel(Path(root) / "outputs" / "TESTS.md"))
    return root


def skip_command(root, who="<метод>"):
    return OW + " skip " + Path(root).name + " " + who + " \"<слова человека>\""


def skip(root, who, reason):
    """Человек исключил тест (код ещё не начат) или оставил как есть (код уже есть)."""
    rows = pp.class_tests(root)
    row = next((r for r in rows if who in (r["method"], r["key"]) and r["key"] != "-"), None)
    if row is None or not reason.strip():
        out("НЕТ ТЕСТА: " + who if row is None else "НУЖНЫ СЛОВА ЧЕЛОВЕКА: " + skip_command(root, who))
        return 2
    started = tc_plan.generation_started(row["key"], read(unit(root, row) / "design.md"))
    row["state"] = ("оставлен: " if started else "исключён: ") + " ".join(reason.split())
    save(root, rows)
    refresh_tasks(root)
    out("ЗАПИСАНО: " + row["method"] + " - " + row["state"], "ДАЛЬШЕ: os_work.py next " + Path(root).name)
    return 0


# ---------- свежесть артефактов ----------

def stamps(root):
    return dict(l.split("=", 1) for l in read(Path(root) / "outputs" / "STAMPS").splitlines() if "=" in l)


def set_stamp(root, name):
    known = stamps(root)
    known[name] = stamp(root, name)
    write(Path(root) / "outputs" / "STAMPS", "".join(k + "=" + known[k] + "\n" for k in sorted(known)))


def stamp(root, name):
    """Отпечаток того, по чему написан артефакт: список тестов и их шаги, для design и tasks - ещё планы."""
    parts = [r["method"] + r["key"] for r in included(root)]
    for r in included(root):
        parts.append(read(unit(root, r) / "outputs" / "TC.md"))
        if name in ("design", "tasks"):
            parts.append(tc_plan.plan_hash(read(unit(root, r) / "design.md")))
    return sha("\n".join(parts))


def artifact_done(root, name):
    files = {"proposal": "proposal.md", "tc": "tc", "design": "design.md", "tasks": "tasks.md"}
    if not (Path(root) / files[name]).exists() or stamps(root).get(name) != stamp(root, name):
        return False
    return name != "design" or all(plan_ready(root, r) for r in included(root))


def plan_ready(root, row):
    """План теста сошёлся, проверен другим агентом, окружение готово, с планами прошлых тестов не спорит."""
    key, text = row["key"], read(unit(root, row) / "design.md")
    head = oa.front(text)
    if head.get("plan_status", "draft") == "draft" or tc_plan.tc_changed(text) or not tc_plan.plan_review.reviewed_ok(text):
        return False
    if row["state"] != "-" or tc_plan.approved_ok(text):
        return True
    env = oa.front(read(unit(root, row) / "outputs" / "ENV-TC.md"))
    return env.get("env_tc") == "ready" and not plan_peers.conflicts(key, text, head)


def title(root, row):
    rows = included(root)
    return "ТЕСТ: " + str(rows.index(row) + 1) + " из " + str(len(rows)) + " · " + row["method"] + " · " + row["key"]


def quiet(func, *args):
    """Вызов команды одного теста без её вывода: (код, вывод)."""
    said, keep = io.StringIO(), oa.out
    oa.out = lambda *lines: said.write("\n".join(str(l) for l in lines) + "\n")
    try:
        with contextlib.redirect_stdout(said):
            code = func(*args)
    finally:
        oa.out = keep
    return code, said.getvalue()


# ---------- артефакты класса ----------

def cmd_new(root):
    out("ИЗМЕНЕНИЕ: " + Path(root).name)
    return 0


def need_code(root):
    """Первый тест, код которого агент ещё не разобрал."""
    return next((r for r in included(root) if code_read.waiting(r["key"])), None)


def cmd_proposal(root):
    row = need_code(root)
    if row:
        out("НУЖНО: сначала разбор кода всех тестов - os_work.py next " + Path(root).name)
        return 1
    rows, every = included(root), pp.class_tests(root)
    if not rows:
        out("НЕТ ТЕСТОВ: все тесты класса исключены или готовы раньше - покажи человеку outputs/TESTS.md")
        return 1
    name, count = Path(source(root)).stem, {}
    for r in rows:
        oa.run_script("pvatf-kit-autotest-plan", "tc_check.py", [r["key"]])
        count[r["key"]] = len(oa.tc_steps(read(unit(root, r) / "outputs" / "TC.md")))
    text = ["# Proposal: " + Path(root).name, "", "## Зачем",
            "Перенести старый тест-класс `" + name + "` (`" + source(root) + "`) на фрейм целиком.",
            "Источник шагов - код старых тестов. ТК не нужен.", "",
            "## Тесты класса", "| № | Метод | Ключ | Вид | Шагов | Состояние |", "|---|-------|------|-----|-------|-----------|"]
    text += ["| " + " | ".join([r["n"], "`" + r["method"] + "`", r["key"], r["mark"], str(count.get(r["key"], "-")),
                                "в работе" if r["state"] == "-" else r["state"]]) + " |" for r in every]
    special = [r for r in rows if r["mark"] != "@Test"]
    text += ["", "## Что меняется",
             "- Тест-класс `" + name + "`: имя класса и имена методов - как в старом коде. Нижнее подчёркивание"
             " в имени метода убирается (MR-45): `test_one_1` -> `testOne1`.",
             "- Классы шагов, данные и настройки - из `design.md` и планов тестов `tests/<ключ>/design.md`.", "",
             "## Критерии приёмки",
             "1. В классе есть каждый тест из таблицы, кроме исключённых.",
             "2. Каждый шаг и каждая проверка старого теста есть в новом. Новых шагов и проверок нет.",
             "3. Общие шаги написаны один раз. Следующие тесты их вызывают.",
             "4. Проверка кода каждого теста - без находок. Каждый тест прошёл.", "",
             "## Вне scope", "- Изменение старого класса.", "- Шаги, проверки и данные, которых нет в старых тестах.", "",
             "## Допущения"]
    text += ["- `" + r["method"] + "`: в старом классе " + r["mark"] + ", в новом - `@Test`, наборы данных идут шагами по порядку."
             for r in special] or ["- нет"]
    out("ИТОГ: proposal записан · тестов " + str(len(rows)) + " · шагов " + str(sum(count.values())),
        "ФАЙЛ: " + write(Path(root) / "proposal.md", "\n".join(text) + "\n"))
    set_stamp(root, "proposal")
    return 0


def cmd_tc(root):
    folder, rows = Path(root) / "tc", included(root)
    for old in folder.glob("*.md") if folder.is_dir() else []:
        old.unlink()
    for r in rows:
        code, said = quiet(oa.cmd_tc, [pp.work_name(unit(root, r))])
        if code:
            out(title(root, r), said.rstrip(), "ИСКЛЮЧИТЬ ТЕСТ (только по слову человека): " + skip_command(root, r["method"]))
            return code
        write(folder / (r["key"] + ".md"), read(unit(root, r) / "tc" / (r["key"] + ".md")))
    set_stamp(root, "tc")
    out("ИТОГ: шаги всех тестов записаны · тестов " + str(len(rows)), "ФАЙЛ: " + rel(folder))
    return 0


def cmd_design(root):
    """Планы всех тестов по порядку, потом общий design.md. Останавливается на первом тесте, которому что-то нужно."""
    rows = included(root)
    for r in rows:
        if plan_ready(root, r):
            continue
        out(title(root, r))
        code = oa.cmd_design([pp.work_name(unit(root, r))])
        if code:
            out("ИСКЛЮЧИТЬ ТЕСТ (только по слову человека): " + skip_command(root, r["method"]))
            return code
    files, methods, text = {}, {}, []
    plans = {r["key"]: read(unit(root, r) / "design.md") for r in rows}
    for r in rows:
        for f in plan_peers.rows(plans[r["key"]], "11. Файлы", 4):
            files.setdefault(f[0], {"action": f[1], "what": f[2], "keys": []})["keys"].append(r["key"])
        for m in plan_peers.rows(plans[r["key"]], "12. Методы шагов", 6):
            methods.setdefault(m[1] + "." + m[2] + "(" + m[5] + ")", []).append(r["key"] + ": шаги " + m[3])
    head = oa.front(plans[rows[0]["key"]])
    text += ["# Design: " + Path(root).name, "", "## Тест-класс", "- Имя: `" + head.get("class", "-") + "`",
             "- Файл: `" + head.get("test_file", "-") + "`", "- Старый класс: `" + source(root) + "`", "",
             "## Тесты и планы", "Код пишется в этом порядке. План каждого теста сошёлся, его проверил другой агент.", "",
             "| № | Метод | Ключ | Шагов | G | План |", "|---|-------|------|-------|---|------|"]
    for n, r in enumerate(rows, 1):
        steps = len(tc_plan.table(plans[r["key"]], "2. Шаги"))
        text.append("| %d | `%s` | %s | %d | %d | `tests/%s/design.md` |" % (
            n, r["method"], r["key"], steps, len(oa.gen_rows(plans[r["key"]])), r["key"]))
    text += ["", "## Файлы", "| Файл | Действие | Что в нём | Тесты |", "|------|----------|-----------|-------|"]
    text += ["| `%s` | %s | %s | %s |" % (p, f["action"], f["what"], ", ".join(f["keys"])) for p, f in files.items()]
    text += ["", "## Методы шагов", "Метод, который нужен двум и более тестам, пишет первый из них. Остальные его вызывают.", "",
             "| Метод | Тесты |", "|-------|-------|"]
    text += ["| `%s` | %s |" % (m.replace("|", "\\|"), "; ".join(k)) for m, k in methods.items()]
    text += ["", "## Не входит в работу"]
    text += ["- `" + r["method"] + "` - " + r["state"] for r in pp.class_tests(root) if r not in rows] or ["- нет"]
    out("ИТОГ: design готов · планов " + str(len(rows)) + " · файлов " + str(len(files)) + " · методов " + str(len(methods)),
        "ФАЙЛ: " + write(Path(root) / "design.md", "\n".join(text) + "\n"))
    set_stamp(root, "design")
    return 0


def cmd_tasks(root):
    if not artifact_done(root, "design"):
        out("НУЖНО: планы всех тестов не готовы - сначала артефакт design")
        return 1
    for r in included(root):
        plan_text, folder = read(unit(root, r) / "design.md"), unit(root, r)
        if "plan: " + tc_plan.plan_hash(plan_text) + "\n" not in read(folder / "tasks.md"):
            code, said = quiet(oa.cmd_tasks, [pp.work_name(folder)])
            if code:
                out(title(root, r), said.rstrip())
                return code
    total = refresh_tasks(root, force=True)
    set_stamp(root, "tasks")
    out("ИТОГ: tasks записан · тестов " + str(len(included(root))) + " · задач " + str(total),
        "ФАЙЛ: " + rel(Path(root) / "tasks.md"))
    return 0


def all_there(root):
    """Тесты, которых нет в новом классе: [метод]. Исключённые и оставленные человеком не считаются."""
    lost = []
    for r in included(root):
        head = oa.front(read(unit(root, r) / "design.md"))
        names = [m["name"] for m in cs.tests(head.get("test_file", "-"))]
        if r["state"] == "-" and r["method"] not in names and head.get("method", "-") not in names:
            lost.append(r["method"])
    return lost


def refresh_tasks(root, force=False):
    """Общий tasks.md - из списков задач тестов: группы по порядку тестов, отметки те же. Число задач."""
    target, rows = Path(root) / "tasks.md", included(root)
    if not force and not target.is_file():
        return 0
    lines = ["apply-mode: subagents", "", "## Цель",
             "Перенести класс `" + Path(source(root)).stem + "`, тестов: " + str(len(rows)) + ". Все задачи записаны до кода."
             " Тесты делаются по порядку. Изменение завершается, когда готовы все тесты.", ""]
    group = 0
    for n, r in enumerate(rows, 1):
        label, inside = "Тест " + str(n) + " из " + str(len(rows)) + " · " + r["method"], False
        for line in read(unit(root, r) / "tasks.md").splitlines():
            head = re.match(r"^## \d+\. (.*)$", line)
            if line.startswith("## "):
                inside = bool(head)
                if head:
                    group += 1
                    lines += ["## " + str(group) + ". " + label + " · " + head.group(1)
                              + (" (" + r["state"] + ")" if r["state"] != "-" else "")]
            elif inside and line.strip():
                line = re.sub(r"^(- \[[ x]\]) \d+\.(\d+) ", lambda m: m.group(1) + " " + str(group) + "." + m.group(2) + " ", line)
                lines.append(line.replace("(design.md:", "(tests/" + r["key"] + "/design.md:"))
            elif inside:
                lines.append("")
        if lines[-1]:
            lines.append("")
    group += 1
    lost = all_there(root)
    lines += ["## " + str(group) + ". Весь класс",
              "- [" + (" " if lost else "x") + "] " + str(group) + ".1 В классе есть все тесты: " + ", ".join(r["method"] for r in rows), ""]
    rest = [r for r in pp.class_tests(root) if r not in rows]
    if rest:
        lines += ["## Не входит в работу"] + ["- " + r["method"] + " - " + r["state"] for r in rest] + [""]
    write(target, "\n".join(lines))
    return sum(1 for l in lines if l.startswith("- ["))


def cmd_sync(root):
    for r in included(root):
        if (unit(root, r) / "tasks.md").is_file():
            quiet(oa.sync, unit(root, r))
    refresh_tasks(root)
    out("СИНХРОНИЗАЦИЯ: tasks.md класса")
    return 0


# ---------- «да» человека ----------

def question(root):
    """Вопрос человеку по планам, которые он ещё не подтвердил."""
    rows = included(root)
    wait = [r for r in rows if r["state"] == "-" and not tc_plan.approved_ok(read(unit(root, r) / "design.md"))]
    if not wait:
        return ""
    changed = [(r, tc_plan.impact_of(r["key"], read(unit(root, r) / "design.md"))) for r in wait]
    if len(wait) < len(rows):
        what = "; ".join(r["method"] + (": код " + i if i else "") for r, i in changed)
        ask = ("покажи человеку изменённые строки планов tests/<ключ>/design.md и спроси «План изменён: " + what
               + ". План верен? да / тест и как исправить»")
    else:
        ask = ("покажи человеку design.md (тесты, файлы, методы), число задач из tasks.md и раздел «Допущения» из proposal.md."
               " Шаги каждого теста - в tc/<ключ>.md. Спроси «План на весь класс готов: тестов " + str(len(rows))
               + ". План верен? да / тест и как исправить»")
    return (ask + "; «да» -> " + OW + " approve " + Path(root).name + "; правка плана -> " + tc_plan.SELF
            + " task <ключ теста> --add \"<правка дословно>\" -> агент pvatf-planner; правка шага -> " + code_read.SELF
            + " task <ключ теста> --add \"<правка дословно>\" -> агент pvatf-code-analyst -> " + code_read.SELF
            + " merge <ключ теста>; исключить тест -> " + skip_command(root) + "; после правки - os_work.py next " + Path(root).name)


def approve(root):
    late = [n for n in NAMES if not artifact_done(root, n)]
    if late or need_code(root):
        out("НЕЛЬЗЯ: не готово - " + ", ".join(late or ["разбор кода"]) + " - os_work.py next " + Path(root).name)
        return 1
    for r in included(root):
        if r["state"] == "-" and not tc_plan.approved_ok(read(unit(root, r) / "design.md")):
            code, said = oa.run_script("pvatf-kit-autotest-plan", "tc_plan.py", ["approve", r["key"], "--class"])
            out(*[l for l in said.splitlines() if code or l.startswith(("СБРОС", "НЕЛЬЗЯ"))])
            if code:
                return code
    cmd_sync(root)
    out("ПОДТВЕРЖДЕНО: планы всех тестов класса · " + str(len(included(root))), "ДАЛЬШЕ: os_work.py next " + Path(root).name)
    return 0


COMMANDS = {"new": cmd_new, "proposal": cmd_proposal, "tc": cmd_tc, "design": cmd_design, "tasks": cmd_tasks, "sync": cmd_sync}

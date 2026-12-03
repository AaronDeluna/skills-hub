#!/usr/bin/env python3
"""Следующее действие процесса (скилл de-pvatf-orchestrator). Запуск из корня проекта:

  python3 <каталог скилла>/scripts/next_action.py              - миграция: что делать дальше
  python3 <каталог скилла>/scripts/next_action.py M-012        - миграция: можно ли взять этот юнит
  python3 <каталог скилла>/scripts/next_action.py M-001..M-005 - миграция: пачка (или список через запятую)
  python3 <каталог скилла>/scripts/next_action.py autotest     - генерация автотестов: что делать дальше
  python3 <каталог скилла>/scripts/next_action.py autotest TC-123 - генерация: состояние этого тест-кейса
  python3 <каталог скилла>/scripts/next_action.py autotest queue - очередь ТК: следующий пункт (QUEUE.md)
  python3 <каталог скилла>/scripts/next_action.py autotest run TC-123 - запуск сгенерированного тест-класса
  python3 <каталог скилла>/scripts/next_action.py env [check|setup|update|init] - окружение: что делать дальше
  python3 <каталог скилла>/scripts/next_action.py review [файл теста] - проверка существующего автотеста

Печатает строку «ДЕЙСТВИЕ: ...» и строку «ПОЧЕМУ: ...», иногда «ЗАМЕТКА: ...». Файлы процессов не
меняет (QUEUE.md пишет autotest_queue.py). Первым делом проверяет, что агенты набора стоят в .gigacode/agents/ проекта
или в ~/.gigacode/agents/ (их кладёт человек вместе с набором: папка agents/ набора -> .gigacode/agents/).
Python 3.8+, только стандартная библиотека. Код выхода: 0 всегда, кроме неверных аргументов (2).
"""
import json
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import autotest_queue as queue  # noqa: E402 - очередь ТК, тот же каталог
import pvatf_paths as pp  # noqa: E402 - копия shared/scripts

# interactive - pvatf-skillkit (вопросы человеку), auto - pvatf-skillkit-auto (решения без человека)
KIT_MODE = "interactive"

DATA = pp.root()
AGENTS = Path(".gigacode") / "agents"
AGENT_NAMES = ["pvatf-artifacts", "pvatf-code-analyst", "pvatf-planner", "pvatf-plan-checker", "pvatf-checker", "pvatf-docs", "pvatf-examples", "pvatf-executor", "pvatf-generator", "pvatf-marker", "pvatf-markup-analyst", "pvatf-reviewer"]
BATCH_LIMIT = 5
STATUSES = ["todo", "in-progress", "done", "blocked"]


def say(action, why):
    print("ДЕЙСТВИЕ: " + action)
    print("ПОЧЕМУ: " + why)


def read(path):
    try:
        return path.read_text(encoding="utf-8")
    except OSError:
        return None


# ---------- общий разбор markdown ----------

def front_matter(text):
    head = {}
    lines = text.split("\n")
    if not lines or lines[0].strip() != "---":
        return head
    for line in lines[1:]:
        if line.strip() == "---":
            break
        colon = line.find(":")
        if colon > 0:
            head[line[:colon].strip()] = line[colon + 1:].strip()
    return head


def section(text, number):
    start = re.search(r"(?m)^## " + re.escape(number), text)
    if not start:
        return ""
    end = re.compile(r"(?m)^## ").search(text, start.end())
    return text[start.start():end.start() if end else len(text)]


def cells(line):
    trimmed = line.strip()
    if not trimmed.startswith("|"):
        return []
    raw = trimmed[1:].split("|")
    while raw and raw[-1] == "":
        raw.pop()  # хвостовые пустые ячейки отбрасываются
    return [c.strip() for c in raw]


def parse_int(value):
    try:
        return int(str(value).strip())
    except ValueError:
        return 0


# ---------- агенты ----------

def missing_agents():
    home_agents = Path.home() / ".gigacode" / "agents"
    return [name + ".md" for name in AGENT_NAMES
            if not (AGENTS / (name + ".md")).is_file() and not (home_agents / (name + ".md")).is_file()]


# ---------- миграция ----------

class Unit:
    def __init__(self, uid, utype, status, deps):
        self.id, self.type, self.status, self.deps = uid, utype, status, deps


def units_of(text, broken):
    units = []
    for line in section(text, "4.").split("\n"):
        row = cells(line)
        if line.strip().startswith("| M-") and (len(row) < 8 or not re.fullmatch(r"M-[0-9]+", row[0])
                                                 or row[-1] not in STATUSES):
            broken.append(line.strip())
            continue
        if len(row) >= 8 and re.fullmatch(r"M-[0-9]+", row[0]):
            units.append(Unit(row[0], row[2], row[7], re.findall(r"M-[0-9]+", row[5])))
    return units


def archived_of(text):
    ids = []
    line = re.search(r"(?m)^В архиве[^:]*:(.*)$", text)
    if not line:
        return ids
    for part in re.finditer(r"M-([0-9]+)(?:\s*\.\.\s*M-([0-9]+))?", line.group(1)):
        start = int(part.group(1))
        stop = int(part.group(2)) if part.group(2) else start
        width = len(part.group(1))
        for i in range(start, stop + 1):
            uid = "M-" + str(i).zfill(width)
            if uid not in ids:
                ids.append(uid)
    return ids


def questions(text, markup_only):
    found = []
    current = None
    markup = False
    for line in section(text, "6.").split("\n"):
        q = re.match(r"^- (Q-[0-9]+)", line) if line.strip() else None
        if q:
            current = q.group(1)
            markup = "относится к: разметка:" in line
        elif current and re.fullmatch(r"- ответ:\s*-\s*", line.strip()) and (markup or not markup_only):
            found.append(current)
    return found


def markup_questions(text):
    return questions(text, True) if KIT_MODE == "auto" else []


def open_questions(text):
    found = questions(text, False)
    if KIT_MODE == "auto":
        marks = markup_questions(text)
        found = [q for q in found if q not in marks]
    return found


def open_questions_note(text):
    found = open_questions(text)
    if not found:
        return ""
    if KIT_MODE == "auto":
        return "; вопросы без ответа: " + ", ".join(found) + " - доведи их до решения без человека (de-pvatf-orchestrator, references/questions.md)"
    return "; вопросы без ответа: " + ", ".join(found) + " - если пользователь ответил, передай ответы в de-pvatf-migration-map дословно"


def card_rows(uid):
    card = read(pp.migration_dir(create=False) / "units" / (uid + ".md"))
    if card is None:
        return None
    return [row for row in (cells(line) for line in card.split("\n"))
            if len(row) >= 5 and re.fullmatch(r"S-[0-9]+", row[0])]


def core_steps_left(uid):
    rows = card_rows(uid)
    if not rows:
        return 1   # карточки нет или в ней нет подшагов - ядро юнита не сделано, юнит нужно запустить
    return sum(1 for row in rows if re.fullmatch(r"разбор|env|core", row[1]) and row[4] != "done")


def allowed(unit, core):
    if not core or unit.type == "env":
        return True
    return unit.type == "tech" and core_steps_left(unit.id) > 0


def next_step(unit):
    if unit.type != "tech":
        return ""
    rows = card_rows(unit.id)
    if rows is None:
        return "; карточки units/" + unit.id + ".md нет"
    done = sum(1 for row in rows if row[4] == "done")
    pending = [row for row in rows if row[4] != "done"]
    nxt = ", следующий " + pending[0][0] + " · " + pending[0][1] if pending else ""
    return "; подшагов done " + str(done) + " из " + str(len(rows)) + nxt


def find(units, uid):
    for unit in units:
        if unit.id == uid:
            return unit
    return None


def dep_satisfied(dep, units, archived, core):
    """Зависимость выполнена: юнит done или в архиве. При scope: core юнит tech считается
    выполненным, когда сделаны его подшаги разбор, env и core."""
    if dep in archived:
        return True
    unit = find(units, dep)
    if unit is None:
        return False
    if unit.status == "done":
        return True
    return core and unit.type == "tech" and core_steps_left(dep) == 0


def deps_done(unit, units, archived, core):
    return all(dep_satisfied(dep, units, archived, core) for dep in unit.deps)


def map_size_note(text):
    lines = len(text.splitlines())
    if lines > 600:
        print("ЗАМЕТКА: карта " + str(lines) + " строк - в итоговом ответе предложи: «напишите: сожми карту»")


def requested(request, units, archived, core):
    ids = []
    rng = re.search(r"(M-[0-9]+)\s*\.\.\s*(M-[0-9]+)", request)
    if rng:
        inside = False
        for unit in units:
            if unit.id == rng.group(1):
                inside = True
            if inside:
                ids.append(unit.id)
            if unit.id == rng.group(2):
                break
    else:
        ids = re.findall(r"M-[0-9]+", request)
    notes, batch, earlier = [], [], []
    for uid in ids:
        unit = find(units, uid)
        if unit is None:
            notes.append(uid + " нет в таблице" + (" (в архиве - done)" if uid in archived else ""))
            continue
        if unit.status == "done":
            notes.append(uid + " уже done - пропущен")
            continue
        if not allowed(unit, core):
            notes.append(uid + " недоступен при scope: core")
            continue
        if len(batch) == BATCH_LIMIT:
            notes.append(uid + " - следующей пачкой (больше " + str(BATCH_LIMIT) + ")")
            continue
        for dep in unit.deps:
            if not (dep in earlier or dep_satisfied(dep, units, archived, core)):
                dep_unit = find(units, dep)
                say("нельзя", uid + " ждёт " + dep + " (" + ("нет в таблице" if dep_unit is None else dep_unit.status) + ")"
                    + ("; " + "; ".join(notes) if notes else ""))
                return
        batch.append(uid)
        earlier.append(uid)
    tail = "; " + "; ".join(notes) if notes else ""
    if not batch:
        say("нечего делать", "; ".join(notes) if notes else "юниты не найдены")
    elif len(batch) == 1:
        say("de-pvatf-migration-step " + batch[0], "назван пользователем" + tail)
    else:
        say("de-pvatf-migration-step пачка: " + ", ".join(batch), "пачка проверена" + tail)


def migration(args):
    map_file = pp.map_file(create=False)
    text = read(map_file)
    if text is None:
        say("de-pvatf-migration-map", "карты нет - строим с Этапа 1")
        return
    head = front_matter(text)
    status = head.get("map_status", "-")
    if KIT_MODE == "auto":
        marks = markup_questions(text)
        if marks:
            say("вопросы разметки", "ждём ответов человека: " + ", ".join(marks)
                + " - запусти de-pvatf-migration-map: он выведет блок вопросов (Этап 2, шаг 1б) и остановится;"
                + " ответы приходят сообщением с JSON {\"answers\": {\"Q-<n>\": \"<значение>\"}}")
            return
    if status == "building":
        say("de-pvatf-migration-map", "карта строится, продолжить с этапа " + head.get("map_stage", "?") + open_questions_note(text))
        return
    if status == "review":
        if KIT_MODE == "auto":
            say("одобрение карты", "карта построена, но не утверждена: запусти de-pvatf-migration-map - самопроверка Этапа 6 и утверждение без человека")
        else:
            say("одобрение карты", "карта построена, но не одобрена: покажи сводку и спроси «Карту утверждаем? да/нет»")
        return
    found = open_questions(text)
    if found:
        if KIT_MODE == "auto":
            say("вопросы", "в разделе 6 без ответа: " + ", ".join(found) + " - доведи их до решения без человека (references/questions.md), потом снова next_action.py")
        else:
            say("вопросы", "в разделе 6 без ответа: " + ", ".join(found) + " - юниты не запускаются")
        return
    broken = []
    units = units_of(text, broken)
    archived = archived_of(text)
    core = head.get("scope", "full") == "core"
    if broken:
        say("карта повреждена", "в разделе 4 строки юнитов не разбираются (нужно 8 колонок и статус "
            + "/".join(STATUSES) + "): " + " | ".join(broken) + " - исправь таблицу, юниты не запускаются")
        return
    if not units and not archived:
        say("карта повреждена", "в разделе 4 нет ни одного юнита и строки «В архиве» - исправь таблицу, юниты не запускаются")
        return
    if args:
        requested(args[0], units, archived, core)
        map_size_note(text)
        return
    for unit in units:
        if unit.status == "in-progress" and allowed(unit, core):
            say("de-pvatf-migration-step " + unit.id, "юнит in-progress - продолжить с места остановки" + next_step(unit))
            map_size_note(text)
            return
    for unit in units:
        if unit.status == "todo" and allowed(unit, core) and deps_done(unit, units, archived, core):
            say("de-pvatf-migration-step " + unit.id, "первый todo сверху, все зависимости done" + next_step(unit))
            map_size_note(text)
            return
    all_done = all(u.status == "done" for u in units)
    if core and all(not allowed(u, True) for u in units if u.status != "done"):
        say("ядро готово", "scope: core - ядро переведено, тесты не тронуты; дальше - только по просьбе о полной миграции")
        return
    if not all_done:
        blocked = [u.id for u in units if u.status == "blocked"]
        say("заблокировано", "доступных юнитов нет; blocked: " + (", ".join(blocked) if blocked else "-")
            + "; остальные todo ждут их. Покажи блокеры из карточек и строки «решить человеку»")
        return
    review = head.get("review_status", "-")
    rnd = parse_int(head.get("review_round", "0"))
    if review == "clean":
        say("финал", "все юниты done, проверка миграции чистая (круг " + str(rnd) + ")")
    elif review in ("findings", "incomplete") and rnd >= 3:
        say("проверка не сходится", "три круга проверки с находками или незаконченные - покажи сводку последнего круга, дальше решает человек")
    else:
        say("de-pvatf-migration-review", "все юниты done, проверка миграции " + ("ещё не запускалась" if rnd == 0 else "круг " + str(rnd + 1)))
    map_size_note(text)


# ---------- окружение ----------

def env_state():
    env = pp.env_dir() / "ENV.json"
    try:
        return json.loads(env.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def env(args):
    """Окружение: незаконченное обновление продолжается; иначе - запрошенный режим (check / setup / update)."""
    mode = args[0] if args and args[0] in ("check", "setup", "update", "init") else "check"
    update = read(pp.env_dir() / "ENV-UPDATE.md")
    if update is not None:
        head = front_matter(update)
        status = head.get("update_status", "-")
        if status == "in-progress":
            say("de-pvatf-env-update", "обновление фрейма не закончено (этап " + head.get("update_stage", "?") + ", "
                + head.get("from", "-") + " -> " + head.get("to", "-") + ") - продолжить с этого этапа")
            return
    state = env_state()
    if mode == "update":
        if state is not None and state.get("compile", {}).get("status") == "failed":
            say("env-setup", "последняя проверка: компиляция failed - обновлять фрейм на неработающем проекте нельзя;"
                " сначала настройка окружения или правка человеком")
            return
        say("de-pvatf-env-update", "обновить фрейм до последней версии из release notes")
        return
    if mode == "init":
        if any(Path(name).is_file() for name in ("pom.xml", "build.gradle", "build.gradle.kts")):
            say("env-setup", "файл сборки уже есть - каркас не нужен; проверить окружение и доставить недостающее")
        else:
            say("env-init", "файла сборки нет - создать каркас проекта (pom.xml, каталоги тестов), затем настройка по документации")
        return
    if mode == "setup":
        say("env-setup", "проверить окружение и доставить недостающее" + (
            "" if state is None else "; последняя проверка: " + str(state.get("status", "-"))))
        return
    say("de-pvatf-env-check", "проверка окружения" + ("" if state is None else "; прошлая: " + str(state.get("status", "-"))
        + " (" + str(state.get("checked_at", "-")) + ")"))


# ---------- генерация автотестов ----------

PLAN_STATUSES = ["draft", "planned", "generating", "assembled", "checked"]


def foreign_why(foreign):
    return ("проект не на фрейме PVATF: в сборке нет зависимостей фрейма (environment-junit5), а тест-классов "
            + str(foreign[0]) + " на других инструментах (" + (", ".join(foreign[1]) or "не распознаны") + ")"
            " - генерировать тест на фрейме в такой проект нельзя, сначала миграция")


def openspec_autotest(args):
    """Режим OpenSpec: следующий шаг автотеста решает только os_work.py next. Здесь - лишь какое изменение взять."""
    want = args[1] if args[:1] == ["run"] and len(args) > 1 else args[0] if args else None
    if want == "queue":
        queue_next(explicit=True)
    elif want and want != "run":
        if Path(want).is_dir() and not any(Path(want).glob("*-result.json")):
            say("очередь " + want, "каталог тест-кейсов - добавить в очередь (autotest_queue.py add " + want
                + "), потом снова next_action.py autotest queue")
        else:
            say("openspec " + want, "os_work.py new autotest " + want + " (есть изменение - найдёт его), потом os_work.py next <имя изменения>")
    elif not (queue.load() and queue_next(explicit=False)):
        say("openspec", "os_work.py next - активное изменение или вопрос, какое продолжить")


def autotest(args):
    """Генерация автотестов: сначала окружение, потом незаконченный план или новый тест-кейс.
    Аргумент - ключ ТК (CODE-T123) или путь к файлу ТК (новый тест-кейс)."""
    foreign = foreign_tests()
    if foreign:
        say("нужна миграция", foreign_why(foreign))
        return
    if pp.on():
        openspec_autotest(args)
        return
    state = env_state()
    if state is None or state.get("status") == "failed":
        if not any(Path(name).is_file() for name in ("pom.xml", "build.gradle", "build.gradle.kts")):
            say("env-init", "файла сборки нет - сначала каркас проекта и настройка окружения по документации,"
                " потом генерация")
            return
        codes = [p.get("code", "-") for p in (state or {}).get("problems", []) if p.get("severity") == "critical"]
        why = "окружение не проверено" if state is None else "проверка окружения failed: " + ", ".join(codes[:3])
        say("env-setup", why + " - сначала настроить окружение (зависимости, конфигурация), потом генерация")
        return
    want = args[0] if args else None
    if want == "run":
        run(args[1] if len(args) > 1 else None)
        return
    if want == "queue":
        queue_next(explicit=True)
        return
    if want and Path(want).is_dir() and not any(Path(want).glob("*-result.json")):
        say("очередь " + want, "каталог тест-кейсов - добавить в очередь (autotest_queue.py add " + want
            + "), потом снова next_action.py autotest queue")
        return
    if want and ("/" in want or "\\" in want or re.search(r"\.(md|xml|json|log|txt|java|kt)$", want) or Path(want).is_dir()):
        say("de-pvatf-autotest-plan", "новый тест-кейс из артефакта " + want + " - разбор, проверка, план")
        return
    rows = []
    for key, plan in pp.plan_files():
        head = front_matter(read(plan) or "")
        rows.append((key, head.get("plan_status", "-"), head.get("tc_status", "-")))
    if want:
        for tc, status, tc_status in rows:
            if tc == want:
                say(*autotest_step(tc, status, tc_status))
                return
        tc_file = pp.autotest_dir(want, create=False) / "TC.md"
        if tc_file.is_file():
            say("de-pvatf-autotest-plan " + want, "тест-кейс разобран, плана нет - проверка, план")
        else:
            say("de-pvatf-autotest-plan " + want, "тест-кейса " + want + " в проекте нет - загрузить из Zephyr по ключу"
                " (MCP zephyr_get_testcase), потом разбор, проверка, план")
        return
    if queue.load() and queue_next(explicit=False):
        return
    for tc, status, tc_status in rows:
        if status != "checked" and tc_status != "FAIL":
            say(*autotest_step(tc, status, tc_status))
            return
    failed = [tc for tc, _, tc_status in rows if tc_status == "FAIL"]
    note = "; тест-кейсы с FAIL ждут исправления: " + ", ".join(failed) if failed else ""
    say("de-pvatf-autotest-plan", "незаконченных тест-кейсов нет - нужен новый: попроси путь к файлу ТК (md, xml или json) или ключ ТК в Zephyr" + note)


def queue_next(explicit):
    """Следующий пункт очереди. explicit - человек прямо просил очередь. Возвращает True, если что-то сказал."""
    rows = queue.sync(queue.load())
    if not rows:
        if explicit:
            say("нечего делать", "очереди нет - добавить: «/opsx-de-pvatf сгенерируй автотесты по каталогу <путь>»"
                " или «по ключам CODE-T1, CODE-T2»")
        return explicit
    item = queue.current(rows)
    if item is None:
        if not explicit:
            return False
        blocked = [r["n"] + " " + (r["key"] if r["key"] != "-" else r["source"]) for r in rows if r["status"] == "blocked"]
        say("очередь пройдена", queue.summary(rows) + ("; заблокированы: " + ", ".join(blocked) if blocked else ""))
        return True
    where = "пункт %s из %d (%s)" % (item["n"], len(rows), queue.summary(rows))
    if pp.on():  # режим OpenSpec: каждый пункт очереди - своё изменение со всеми артефактами и архивом
        obj = item["key"] if item["key"] != "-" else item["source"]
        every = " --all" if queue.cs.is_code(obj) else ""  # файл старого класса - все его тесты одним изменением
        say("openspec " + obj, "очередь, " + where + " - os_work.py new autotest " + obj + every + ", потом os_work.py next <имя"
            " изменения> (references/work.md) до архива")
        print("ЗАМЕТКА: очередь ТК - весь пункт и следующие идут в этом же чате: после архива - строка ДАЛЬШЕ архива."
              " Состояние в файлах: после сжатия контекста перечитай SKILL.md de-pvatf-orchestrator и снова next_action.py autotest queue")
        return True
    if item["key"] == "-":
        say("de-pvatf-autotest-plan " + item["source"], "очередь, " + where + " - новый тест-кейс из артефакта, разбор, проверка, план")
    else:
        head = front_matter(read(pp.plan_file(item["key"], create=False)) or "")
        if head:
            action, why = autotest_step(item["key"], head.get("plan_status", "-"), head.get("tc_status", "-"))
        elif (pp.autotest_dir(item["key"], create=False) / "TC.md").is_file():
            action, why = "de-pvatf-autotest-plan " + item["key"], "тест-кейс разобран, плана нет - проверка, план"
        else:
            action, why = "de-pvatf-autotest-plan " + item["key"], "загрузить ТК из Zephyr по ключу, потом разбор, проверка, план"
        say(action, "очередь, " + where + " - " + why)
    print("ЗАМЕТКА: очередь ТК - после итога пункта сразу next_action.py autotest queue в этом же чате (следующий пункт)."
          " После сжатия контекста перечитай SKILL.md de-pvatf-orchestrator")
    return True


def run(key):
    """Запуск сгенерированного тест-класса: только после чистой проверки."""
    if not key:
        checked = [k for k, p in pp.plan_files() if front_matter(read(p) or "").get("plan_status") == "checked"]
        say("нельзя", "не назван ключ ТК - запусти: «/opsx-de-pvatf запусти автотест <ключ>»"
            + ("; проверены: " + ", ".join(checked[:10]) if checked else ""))
        return
    head = front_matter(read(pp.plan_file(key, create=False)) or "")
    if not head:
        say("нельзя", "плана " + key + " нет - сначала «/opsx-de-pvatf сгенерируй автотест по ТК " + key + "»")
        return
    if head.get("plan_status") != "checked":
        action, why = autotest_step(key, head.get("plan_status", "-"), head.get("tc_status", "-"))
        say(action, "запуск только после чистой проверки; сейчас plan_status " + head.get("plan_status", "-") + " - " + why)
        return
    say("de-pvatf-autotest-gen " + key + " запуск", "тест-класс прошёл проверку - запустить тест и разобрать падения"
        + ("; прошлый запуск: " + head["run_status"] if head.get("run_status") else ""))


# импорт в тест-классе -> инструмент (для сообщения «нужна миграция»)
FOREIGN_TOOLS = [("io.restassured", "RestAssured"), ("okhttp3", "OkHttp"), ("org.apache.http", "Apache HttpClient"),
                 ("retrofit2", "Retrofit"), ("feign", "Feign"), ("org.springframework", "Spring"), ("java.sql", "JDBC"),
                 ("org.apache.kafka", "Kafka client"), ("com.codeborne.selenide", "Selenide"),
                 ("org.openqa.selenium", "Selenium"), ("com.microsoft.playwright", "Playwright"), ("org.testng", "TestNG"),
                 ("io.cucumber", "Cucumber")]
SKIP_DIRS = {".git", ".gigacode", ".idea", ".gradle", "target", "build", "out", "node_modules"}


def foreign_tests():
    """Проект с тестами, но без фрейма: (число тест-классов, [инструменты]) или None.
    Фрейм есть - environment-junit5 в файлах сборки. Тестов нет (пустой проект, только каркас) - None."""
    builds, tests = [], []
    for current, dirs, files in os.walk("."):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for name in files:
            path = Path(current) / name
            if name in ("pom.xml", "build.gradle", "build.gradle.kts", "libs.versions.toml"):
                builds.append(read(path) or "")
            elif name.endswith((".java", ".kt")) and "test" in path.parts:
                text = read(path) or ""
                if re.search(r"@(Test|ParameterizedTest)\b", text):
                    tests.append(text)
    if not tests or "environment-junit5" in "\n".join(builds):
        return None
    joined = "\n".join(tests)
    if "ru.sber.pvat" in joined or "PerfeccionistaExtension" in joined:
        return None
    tools = [tool for prefix, tool in FOREIGN_TOOLS if re.search(r"import\s+(static\s+)?" + re.escape(prefix) + r"\b", joined)]
    return (len(tests), tools)


def env_tc_ready(tc):
    """Окружение под ТК проверено env_tc.py и готово: ENV-TC.md с env_tc: ready."""
    return front_matter(read(pp.autotest_dir(tc, create=False) / "ENV-TC.md") or "").get("env_tc") == "ready"


def plan_approved(text):
    """Подтверждение плана с отпечатком (tc_plan.py); нет скилла de-pvatf-autotest-plan - по строке approved."""
    try:
        sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "de-pvatf-autotest-plan" / "scripts"))
        import tc_plan
        return tc_plan.approved_ok(text)
    except ImportError:
        return front_matter(text).get("approved", "no").startswith("yes")


def autotest_step(tc, status, tc_status):
    if tc_status == "FAIL":
        return ("заблокировано", tc + ": проверка тест-кейса FAIL - покажи находки из " + str(pp.autotest_dir(tc, create=False) / "TC-CHECK.md").replace("\\", "/")
                + ", нужен исправленный ТК")
    if status not in PLAN_STATUSES or status == "draft":
        return ("de-pvatf-autotest-plan " + tc, "plan_status: " + status + " - план не утверждён, достроить и проверить")
    plan_text = read(pp.plan_file(tc, create=False)) or ""
    if status in ("planned", "generating") and not plan_approved(plan_text):
        return ("de-pvatf-autotest-plan " + tc, "план сошёлся, но не подтверждён человеком - раздел «Подтверждение» references/plan.md скилла de-pvatf-autotest-plan: показать разделы 11-16,"
                " после «да» tc_plan.py approve " + tc)
    if status in ("planned", "generating") and not env_tc_ready(tc):
        return ("env-setup " + tc, "окружение под ТК не готово (нет " + str(pp.autotest_dir(tc, create=False) / "ENV-TC.md").replace("\\", "/")
                + " с env_tc: ready) - модули фрейма, драйвер, сервисы и подключения по документации, потом генерация")
    if status == "planned":
        return ("de-pvatf-autotest-gen " + tc, "план готов - сгенерировать шаги и собрать тест-класс")
    if status == "generating":
        return ("de-pvatf-autotest-gen " + tc, "генерация не закончена - продолжить с первого G со статусом todo")
    if status == "assembled":
        return ("de-pvatf-autotest-gen " + tc, "тест-класс собран - проверка (at_tools.py check)")
    run_status = front_matter(plan_text).get("run_status", "")
    if run_status == "env":
        return ("env-setup " + tc, "тест не запускался: окружение под ТК не готово - настроить, потом at_tools.py run " + tc)
    if not run_status:
        return ("de-pvatf-autotest-gen " + tc, "проверка чистая, тест не запускался - шаги 7-9 de-pvatf-autotest-gen: запуск без вопроса человеку")
    if run_status != "passed":
        return ("de-pvatf-autotest-gen " + tc, "тест не прошёл (" + run_status + ") - шаг 8 de-pvatf-autotest-gen: разбор падений из RUN.md")
    if KIT_MODE == "auto":
        return ("финал " + tc, "тест-класс прошёл проверку - покажи итог из CHECK.md")
    return ("финал " + tc, "тест-класс прошёл проверку - покажи итог из CHECK.md и предложи разметку: «/opsx-de-pvatf разметь тесты»"
            " и проверку по правилам: «/opsx-de-pvatf проверь автотест <test_file>»")


# ---------- проверка существующего автотеста ----------

def review(args):
    """Проверка автотеста: окружение, потом незаконченная проверка или новая по файлу."""
    state = env_state()
    if state is None or state.get("status") == "failed":
        why = "окружение не проверено" if state is None else "проверка окружения failed"
        say("de-pvatf-env-check", why + " - проверка автотеста компилирует проект, сначала окружение ok или warning")
        return
    want = args[0] if args else None
    rows = []
    for plan in pp.review_plans():
        head = front_matter(read(plan) or "")
        rows.append((head.get("file", "-"), head.get("review_status", "-")))
    if want:
        if not Path(want).is_file():
            say("нельзя", "файла " + want + " нет - нужен путь к тест-классу .java от корня проекта")
            return
        for file, status in rows:
            if Path(file).resolve() == Path(want).resolve() and status in ("found", "approved", "fixing"):
                say("de-pvatf-autotest-review " + file, "review_status: " + status + " - продолжить проверку с того же места")
                return
        say("de-pvatf-autotest-review " + want, "новая проверка - находки, план правок, правки, компиляция")
        return
    for file, status in rows:
        if status in ("found", "approved", "fixing"):
            say("de-pvatf-autotest-review " + file, "review_status: " + status + " - проверка не закончена, продолжить")
            return
    say("de-pvatf-autotest-review", "незаконченных проверок нет - нужен путь к тест-классу")


def deps(args):
    """Ревью зависимостей: незаконченное продолжается; иначе - новое."""
    if not any(Path(n).is_file() for n in ("pom.xml", "build.gradle", "build.gradle.kts", "settings.gradle", "settings.gradle.kts")):
        say("нельзя", "в корне нет pom.xml, build.gradle и settings.gradle - ревью зависимостей нечего проверять;"
            " проект с нуля - /opsx-de-pvatf создай проект автотестов")
        return
    head = front_matter(read(pp.kind_dir("deps-review", "dependency", create=False) / "FINDINGS.md") or "")
    status = head.get("deps_status", "-")
    if status in ("scanned", "tree-done"):
        say("de-pvatf-dependency-review", "deps_status: " + status + " - ревью не закончено, продолжить с того же места")
        return
    say("de-pvatf-dependency-review", "новое ревью зависимостей" + ("" if status == "-" else "; прошлое: " + head.get("date", "-")))


def main(args):
    missing = missing_agents()
    if missing:
        say("нет агентов", "нет в .gigacode/agents/ и ~/.gigacode/agents/: " + ", ".join(missing)
            + " - скопируйте всё содержимое папки набора (agents/ и skills/) в .gigacode/ проекта, перезапустите GigaCode"
            " и введите тот же запрос: /opsx-de-pvatf <запрос человека дословно>")
        return 0
    if args and args[0] == "autotest":
        autotest(args[1:])
    elif args and args[0] == "env":
        env(args[1:])
    elif args and args[0] == "review":
        review(args[1:])
    elif args and args[0] == "deps":
        deps(args[1:])
    elif args and args[0] == "update-map":
        say("de-pvatf-migration-map", "карта устарела по словам человека - режим обновления (Этап 6)")
    elif args and args[0] == "check-migration":
        say("de-pvatf-migration-review", "проверка миграции по просьбе человека; карта не обязательна")
    elif args and args[0].startswith("-"):
        print("Использование: next_action.py [M-<n> | M-<a>..M-<b> | autotest [ключ ТК | queue | run <ключ ТК>] | env [check|setup|update|init] | review [файл теста] | deps | check-migration | update-map]")
        return 2
    else:
        migration(args)
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv[1:]))

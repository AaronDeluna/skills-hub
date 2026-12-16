#!/usr/bin/env python3
"""Следующее действие процесса (скилл orchestrator). Запуск из корня проекта:

  python3 <каталог скилла>/scripts/next_action.py start map-only - только построить карту
  python3 <каталог скилла>/scripts/next_action.py migration    - миграция: что делать дальше
  python3 <каталог скилла>/scripts/next_action.py M-012        - миграция: можно ли взять этот юнит
  python3 <каталог скилла>/scripts/next_action.py M-001..M-005 - миграция: пачка (или список через запятую)
  python3 <каталог скилла>/scripts/next_action.py autotest     - генерация автотестов: что делать дальше
  python3 <каталог скилла>/scripts/next_action.py autotest TC-123 - генерация: состояние этого тест-кейса
  python3 <каталог скилла>/scripts/next_action.py autotest queue - очередь ТК: следующий пункт (QUEUE.md)
  python3 <каталог скилла>/scripts/next_action.py autotest run TC-123 - запуск сгенерированного тест-класса
  python3 <каталог скилла>/scripts/next_action.py env [check|read-only|setup|update|rollback|init] - окружение
  python3 <каталог скилла>/scripts/next_action.py start <задача> | resume [migration|check-migration] | agents | assess <ТК> | report <ключ>
  python3 <каталог скилла>/scripts/next_action.py review [файл теста] - проверка существующего автотеста

Печатает строку «ДЕЙСТВИЕ: ...» и строку «ПОЧЕМУ: ...», иногда «ЗАМЕТКА: ...». Сохраняет аргументы в REQUEST.json.
Очередь ведёт autotest_queue.py. Первым делом проверяет, что агенты набора стоят в .gigacode/agents/ проекта
или в ~/.gigacode/agents/ (их кладёт человек вместе с набором: папка agents/ набора -> .gigacode/agents/).
Python 3.8+, только стандартная библиотека. Код выхода: 0 всегда, кроме неверных аргументов (2).
"""
import json
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent / "helpers"))  # модули скилла
import map_state  # noqa: E402
import autotest_queue as queue  # noqa: E402 - очередь ТК, тот же каталог

# interactive - pvatf-skillkit (вопросы человеку), auto - pvatf-skillkit-auto (решения без человека)
KIT_MODE = "auto"

DATA = Path(".gigacode") / "data"
MIGRATION = DATA / "migration"
AUTOTEST = DATA / "autotest"
REVIEW = DATA / "autotest-review"
AGENTS = Path(".gigacode") / "agents"
AGENT_NAMES = ["pvatf-checker", "pvatf-code-analyst", "pvatf-docs", "pvatf-env-fixer", "pvatf-examples", "pvatf-executor", "pvatf-generator", "pvatf-marker", "pvatf-reviewer", "pvatf-step-reviewer"]
BATCH_LIMIT = 5
STATUSES = map_state.STATUSES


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


def questions(text, markup_only):
    return [qid for qid, title in map_state.pending_questions(section(text, "6."))
            if not markup_only or "относится к: разметка:" in title]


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
        return "; вопросы без ответа: " + ", ".join(found) + " - доведи их до решения без человека (orchestrator, references/questions.md)"
    return "; вопросы без ответа: " + ", ".join(found) + " - если пользователь ответил, передай ответы в migration-map дословно"


def card_rows(uid):
    card = read(MIGRATION / "units" / (uid + ".md"))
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


def next_step(unit, core):
    if unit.type != "tech":
        return ""
    rows = card_rows(unit.id)
    if rows is None:
        return "; карточки units/" + unit.id + ".md нет"
    done = sum(1 for row in rows if row[4] == "done")
    pending = [row for row in rows if row[4] != "done" and (not core or row[1] in ("разбор", "env", "core"))]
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
    rng = re.fullmatch(r"(M-[0-9]+)\s*\.\.\s*(M-[0-9]+)", request)
    if rng:
        order = [unit.id for unit in units]
        first, last = rng.groups()
        # После сжатия границы диапазона могут быть в архиве. Сами архивные юниты пропускаем.
        if (first not in order and first in archived) or (last not in order and last in archived):
            if order != sorted(order, key=lambda uid: int(uid[2:])):
                say("нельзя", "граница диапазона в архиве, а строки идут не по номерам. Укажите список активных юнитов")
                return
            order = sorted(set(order) | {uid for uid in (first, last) if uid in archived},
                           key=lambda uid: int(uid[2:]))
        if first not in order or last not in order or order.index(first) > order.index(last):
            say("нельзя", "неверные границы диапазона " + request + " - укажите доступные юниты по порядку")
            return
        ids = order[order.index(first):order.index(last) + 1]
    else:
        ids = list(dict.fromkeys(re.findall(r"M-[0-9]+", request)))
    notes, batch, earlier = [], [], []
    for uid in ids:
        if uid in archived.skipped:
            notes.append(uid + " пропущен при scope: tests")
            continue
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
        if unit.status == "blocked":
            say("заблокировано", uid + " в статусе blocked. Покажи причину из карточки и "
                + ("остановись: решает человек" if KIT_MODE == "auto" else "дождись решения"))
            return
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
        say("migration-step " + batch[0], "назван пользователем" + tail)
    else:
        say("migration-step пачка: " + ", ".join(batch), "пачка проверена" + tail)


def migration(args, map_only=False):
    if map_only:
        print("ЗАМЕТКА: только карта. Не выполнять юниты и не менять код проекта")
    map_file = MIGRATION / "MIGRATION-MAP.md"
    text = read(map_file)
    if text is None:
        if args:
            say("нельзя", "юниты можно выбрать только по готовой карте")
            return
        say("migration-map", "карты нет - строим с Этапа 1")
        return
    problem = map_state.header_error(text)
    if problem:
        say("карта повреждена", problem)
        return
    head = front_matter(text)
    status = head.get("map_status", "-")
    if KIT_MODE == "auto":
        marks = markup_questions(text)
        if marks:
            say("вопросы разметки", "ждём ответов человека: " + ", ".join(marks)
                + " - запусти migration-map: он выведет блок вопросов (Этап 2, шаг 1б) и остановится;"
                + " ответы приходят сообщением с JSON {\"answers\": {\"Q-<n>\": \"<значение>\"}}")
            return
    if status == "building":
        say("migration-map", "карта строится, продолжить с этапа " + head.get("map_stage", "?") + open_questions_note(text))
        return
    if status not in ("review", "approved") or head.get("scope") not in ("core", "full", "tests"):
        say("карта повреждена", "нужны map_status: review или approved и scope: core, full или tests - юниты не запускаются")
        return
    if any(len(re.findall(r"(?m)^## " + n + r"\.", text)) != 1 for n in ("4", "6")):
        say("карта повреждена", "разделы 4 и 6 должны быть в одном экземпляре. Проверь полноту карты")
        return
    found = open_questions(text)
    if found:
        if KIT_MODE == "auto":
            say("вопросы", "в разделе 6 без ответа: " + ", ".join(found) + " - доведи их до решения без человека (references/questions.md), потом снова next_action.py")
        else:
            say("вопросы", "в разделе 6 без ответа: " + ", ".join(found) + " - юниты не запускаются")
        return
    broken = []
    rows, archived = map_state.units(section(text, "4."), broken)
    units = [Unit(row[0], row[2], row[7], map_state.UNIT_ID.findall(row[5])) for row in rows]
    core = head.get("scope", "full") == "core"
    if head.get("scope") == "tests":
        # Только для зависимостей. При выборе диапазона сохраняем исходный порядок всей таблицы.
        archived.skipped.update(u.id for u in units if u.type in ("arch", "core"))
    if broken:
        say("карта повреждена", "в разделе 4 строки юнитов не разбираются (нужно 8 колонок и статус "
            + "/".join(STATUSES) + "): " + " | ".join(broken) + " - исправь таблицу, юниты не запускаются")
        return
    if not units and not archived:
        say("карта повреждена", "в разделе 4 нет ни одного юнита и строки «В архиве» - исправь таблицу, юниты не запускаются")
        return
    if status == "review":
        if KIT_MODE == "auto":
            say("одобрение карты", "карта построена, но не утверждена: запусти migration-map - самопроверка Этапа 6 и утверждение без человека")
        else:
            say("одобрение карты", "карта построена, но не одобрена: покажи сводку и спроси «Карту утверждаем? да/нет»")
        return
    if map_only:
        say("карта готова", "карта утверждена. Покажи сводку и остановись до явной просьбы выполнять миграцию")
        return
    if args:
        if len(args) != 1 or not SELECTION.fullmatch(args[0]):
            say("нельзя", "ожидается M-001, M-001..M-003 или M-001,M-003 одним аргументом")
            return
        requested(args[0], units, archived, core)
        map_size_note(text)
        return
    units = [u for u in units if u.id not in archived.skipped]
    for unit in units:
        if unit.status == "in-progress" and allowed(unit, core):
            if not deps_done(unit, units, archived, core):
                say("нельзя", unit.id + " начат, но его зависимости не выполнены. Сверь карту и карточку")
                return
            say("migration-step " + unit.id, "юнит in-progress - продолжить с места остановки" + next_step(unit, core))
            map_size_note(text)
            return
    for unit in units:
        if unit.status == "todo" and allowed(unit, core) and deps_done(unit, units, archived, core):
            say("migration-step " + unit.id, "первый todo сверху, все зависимости done" + next_step(unit, core))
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
    if review == "manual" or (review == "findings" and rnd < 3 and head.get("review_actions") == "0"):
        say("решение человека", "нет доступных исправлений в текущем scope - покажи MIGRATION-REVIEW.md, не повторяй проверку")
    elif review == "clean":
        say("финал", "все юниты done, проверка миграции чистая (круг " + str(rnd) + ")")
    elif review in ("findings", "incomplete") and rnd >= 3:
        say("проверка не сходится", "три круга проверки с находками или незаконченные - покажи сводку последнего круга, дальше решает человек")
    else:
        say("migration-review", "все юниты done, проверка миграции " + ("ещё не запускалась" if rnd == 0 else "круг " + str(rnd + 1)))
    map_size_note(text)


# ---------- окружение ----------

def env_state():
    env = AUTOTEST / "ENV.json"
    try:
        state = json.loads(env.read_text(encoding="utf-8"))
        task = AUTOTEST / "env-fix" / "TASK.md"
        if task.is_file() and task.stat().st_mtime_ns > env.stat().st_mtime_ns and "- Статус задания: отменено" in (read(task) or ""):
            return None  # прежняя диагностика выполнена до отмены правок
        return state if isinstance(state, dict) and state.get("status") in ("ok", "warning", "failed") else None
    except (OSError, ValueError):
        return None


def update_conflict(args):
    report = read(AUTOTEST / "ENV-UPDATE.md")
    if report is None:
        return ""
    head = front_matter(report)
    if head.get("update_status") not in ("in-progress", "done", "failed", "rolled-back"):
        return "проверь шапку ENV-UPDATE.md. Сохрани отчёт и копии"
    target = head.get("to", "-")
    if head["update_status"] == "in-progress" and len(args) == 2 and target not in ("-", "", args[1]):
        return ("идёт обновление до " + target + ", запрошена " + args[1]
                + ". Сначала завершите текущее обновление или отдельно запросите его откат")
    return ""


def env(args):
    """Окружение: незаконченное обновление продолжается; иначе - запрошенный режим (check / setup / update)."""
    mode = args[0] if args and args[0] in ("check", "setup", "update", "init") else "check"
    update = read(AUTOTEST / "ENV-UPDATE.md")
    if args == ["fix-rollback"]:
        say("env-check откат", "только env_fix.py rollback для последнего принятого круга настройки, без сборки и повторного setup")
        return
    if args[:1] == ["rollback"]:
        work = AUTOTEST / "env-update"
        try:
            files = json.loads(read(work / "state.json") or "{}").get("backups", [])
        except (ValueError, AttributeError):
            files = []
        if (front_matter(update or "").get("update_status") not in ("in-progress", "done", "failed")
                or not isinstance(files, list) or not files
                or not all(isinstance(name, str) and (work / "backup" / name).is_file() for name in files)):
            say("нельзя", "нет истории обновления или полного комплекта копий для отката")
        else:
            say("env-update откат", "только этап 9 - откат, без reset и настройки")
        return
    conflict = update_conflict(args) if mode == "update" else ""
    if conflict:
        say("нельзя", conflict)
        return
    if mode == "update" and update is not None:
        head = front_matter(update)
        status = head.get("update_status", "-")
        if status == "in-progress":
            say("env-update", "обновление фрейма не закончено (этап " + head.get("update_stage", "?") + ", "
                + head.get("from", "-") + " -> " + head.get("to", "-") + ") - продолжить с этого этапа")
            return
    state = env_state()
    if mode == "update":
        if state is not None and state.get("compile", {}).get("status") == "failed":
            say("env-setup", "последняя проверка: компиляция failed - обновлять фрейм на неработающем проекте нельзя;"
                " сначала настройка окружения или правка человеком")
            return
        say("env-update", "обновить фрейм до " + (args[1] if len(args) == 2 else "последней версии из release notes"))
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
    say("env-check", "проверка окружения" + ("" if state is None else "; прошлая: " + str(state.get("status", "-"))
        + " (" + str(state.get("checked_at", "-")) + ")"))


# ---------- генерация автотестов ----------

PLAN_STATUSES = ["draft", "planned", "generating", "assembled", "checked", "reviewed"]


def autotest(args):
    """Генерация автотестов: сначала окружение, потом незаконченный план или новый тест-кейс.
    Аргумент - ключ ТК (CODE-T123) или путь к файлу ТК (новый тест-кейс)."""
    foreign = foreign_tests()
    if foreign:
        say("нужна миграция", "проект не на фрейме PVATF: в сборке нет зависимостей фрейма (environment-junit5), а тест-классов "
            + str(foreign[0]) + " на других инструментах (" + (", ".join(foreign[1]) or "не распознаны") + ")"
            " - генерировать тест на фрейме в такой проект нельзя, сначала миграция")
        return
    state = env_state()
    if not state or state.get("status") not in ("ok", "warning"):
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
            + "), после успешного add: next_action.py resume")
        return
    if want and "#" not in want and Path(want).suffix.lower() in (".java", ".kt") and Path(want).is_file():
        try:
            items = queue.keys_or_file(Path(want))
        except ValueError as error:
            say("нельзя", str(error))
            return
        if not items:
            say("нельзя", "нет тест-методов в " + want)
            return
        if len(items) > 1:
            say("очередь " + want, "в классе несколько тестов - переносятся все: каждый тест - пункт очереди (autotest_queue.py add "
                + want + "), после успешного add: next_action.py resume")
            return
    if want and ("/" in want or "\\" in want or re.search(r"\.(md|xml|json|log|txt|java|kt)(#\w+)?$", want) or Path(want).is_dir()):
        known = keys_of_origin(want)
        if known:  # этот артефакт уже разобран: дальше - по ключу, а не новый разбор (иначе круг autotest-plan)
            want = known[0]
            print("ЗАМЕТКА: " + args[0] + " уже разобран под ключом " + want + "")
        else:
            say("autotest-plan", "новый тест-кейс из артефакта " + want + " - разбор, проверка, план")
            return
    rows = []
    for plan in sorted(AUTOTEST.glob("*/PLAN.md")) if AUTOTEST.is_dir() else []:
        head = front_matter(read(plan) or "")
        rows.append((plan.parent.name, head.get("plan_status", "-"), head.get("tc_status", "-")))
    if want:
        for tc, status, tc_status in rows:
            if tc == want:
                say(*autotest_step(tc, status, tc_status))
                return
        tc_file = AUTOTEST / want / "TC.md"
        if tc_file.is_file():
            say("autotest-plan " + want, "тест-кейс разобран, плана нет - проверка, план")
        else:
            say("autotest-plan " + want, "тест-кейса " + want + " в проекте нет - загрузить из Zephyr по ключу"
                " (MCP zephyr_get_testcase), потом разбор, проверка, план")
        return
    if queue.load() and queue_next(explicit=False):
        return
    for tc, status, tc_status in rows:
        if tc_status != "FAIL" and (status != "reviewed" or queue.readiness(tc)[0] not in ("done", "blocked")):
            say(*autotest_step(tc, status, tc_status))
            return
    failed = [tc for tc, _, tc_status in rows if tc_status == "FAIL"]
    note = "; тест-кейсы с FAIL ждут исправления: " + ", ".join(failed) if failed else ""
    say("autotest-plan", "незаконченных тест-кейсов нет - нужен новый: "
        + ("итог со строкой Нужно от человека: путь к файлу ТК (md, xml или json) или ключ ТК в Zephyr" if KIT_MODE == "auto"
           else "попроси путь к файлу ТК (md, xml или json) или ключ ТК в Zephyr") + note)


def keys_of_origin(want):
    """Ключи, под которыми этот артефакт уже разобран (строка «Файл источника» в TC.md, её пишет tc_convert.py).
    Файл без метода находит и «<файл>#<метод>». Незаконченные ключи - первыми."""
    want = queue.source_id(want)
    found = []
    for tc in sorted(AUTOTEST.glob("*/TC.md")) if AUTOTEST.is_dir() else []:
        origin = re.search(r"(?m)^- Файл источника: (.+?)\s*$", read(tc) or "")
        if not origin:
            continue
        value = queue.source_id(origin.group(1))
        if value == want or value.startswith(want + "#"):
            head = front_matter(read(tc.parent / "PLAN.md") or "")
            done = head.get("plan_status") == "reviewed" and queue.readiness(tc.parent.name)[0] == "done"
            found.append((done, tc.parent.name))
    return [k for _, k in sorted(found)]


def queue_next(explicit):
    """Следующий пункт очереди. explicit - человек прямо просил очередь. Возвращает True, если что-то сказал."""
    previous = queue.load()
    rows = queue.sync([row.copy() for row in previous])
    if rows != previous:
        queue.save(rows)
    if not rows:
        if explicit:
            say("нечего делать", "очереди нет - добавить: «/orchestrator сгенерируй автотесты по каталогу <путь>»"
                " или «по ключам CODE-T1, CODE-T2»")
        return explicit
    item = queue.current(rows)
    if item is None:
        if not explicit:
            return False
        blocked = [r["n"] + " " + (r["key"] if r["key"] != "-" else r["source"]) for r in rows if r["status"] == "blocked"]
        complete = all(r["status"] == "done" for r in rows)
        say("очередь пройдена" if complete else "очередь неполна", queue.summary(rows) + ("; заблокированы: " + ", ".join(blocked) if blocked else ""))
        return True
    where = "пункт %s из %d (%s)" % (item["n"], len(rows), queue.summary(rows))
    if item["key"] == "-":
        say("autotest-plan " + item["source"], "очередь, " + where + " - новый тест-кейс из артефакта, разбор, проверка, план")
    else:
        head = front_matter(read(AUTOTEST / item["key"] / "PLAN.md") or "")
        if head:
            action, why = autotest_step(item["key"], head.get("plan_status", "-"), head.get("tc_status", "-"))
        elif (AUTOTEST / item["key"] / "TC.md").is_file():
            action, why = "autotest-plan " + item["key"], "тест-кейс разобран, плана нет - проверка, план"
        else:
            action, why = "autotest-plan " + item["key"], "загрузить ТК из Zephyr по ключу, потом разбор, проверка, план"
        say(action, "очередь, " + where + " - " + why)
    print("ЗАМЕТКА: очередь ТК - после итога этого пункта сразу запусти next_action.py resume в этом же чате."
          " Новый чат не предлагай: очередь идёт до конца по одной просьбе человека")
    return True


def run(key):
    """Запуск сгенерированного тест-класса: только после чистой проверки."""
    if not key:
        checked = [p.parent.name for p in sorted(AUTOTEST.glob("*/PLAN.md")) if AUTOTEST.is_dir()
                   and front_matter(read(p) or "").get("plan_status") == "reviewed"]
        say("нельзя", "не назван ключ ТК - запусти: «/orchestrator запусти автотест <ключ>»"
            + ("; проверены: " + ", ".join(checked[:10]) if checked else ""))
        return
    head = front_matter(read(AUTOTEST / key / "PLAN.md") or "")
    if not head:
        say("нельзя", "плана " + key + " нет - сначала «/orchestrator сгенерируй автотест по ТК " + key + "»")
        return
    if head.get("plan_status") != "reviewed" or queue.readiness(key)[0] == "check":
        action, why = autotest_step(key, head.get("plan_status", "-"), head.get("tc_status", "-"))
        say(action, "запуск только после чистой проверки и ревью кода; сейчас plan_status " + head.get("plan_status", "-") + " - " + why)
        return
    say("autotest-gen " + key + " запуск", "тест-класс прошёл проверку и ревью - запустить тест и разобрать падения"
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
    return front_matter(read(AUTOTEST / tc / "ENV-TC.md") or "").get("env_tc") == "ready"


def autotest_step(tc, status, tc_status):
    if tc_status == "FAIL":
        return ("заблокировано", tc + ": проверка тест-кейса FAIL - покажи находки из .gigacode/data/autotest/" + tc
                + "/TC-CHECK.md, нужен исправленный ТК")
    if status not in PLAN_STATUSES or status == "draft":
        return ("autotest-plan " + tc, "plan_status: " + status + " - план не утверждён, достроить и проверить")
    if status in ("planned", "generating") and not env_tc_ready(tc):
        return ("env-setup " + tc, "окружение под ТК не готово (нет " + str(AUTOTEST / tc / "ENV-TC.md").replace("\\", "/")
                + " с env_tc: ready) - модули фрейма, драйвер, сервисы и подключения по документации, потом генерация")
    if status == "planned":
        return ("autotest-gen " + tc, "план готов - сгенерировать шаги и собрать тест-класс")
    if status == "generating":
        return ("autotest-gen " + tc, "генерация не закончена - продолжить с первого G со статусом todo")
    if status == "assembled":
        return ("autotest-gen " + tc, "тест-класс собран - проверка (at_tools.py check), потом ревью кода агентом pvatf-reviewer")
    if status == "checked":
        return ("autotest-gen " + tc, "тест-класс прошёл проверку - ревью кода агентом pvatf-reviewer (at_tools.py review), потом ревью слоя шагов агентом pvatf-step-reviewer (at_tools.py layer)")
    state, reason = queue.readiness(tc)
    if state == "check":
        return "autotest-gen " + tc + " перепроверка", reason
    if state == "run":
        return "autotest-gen " + tc + " запуск", reason + " - запусти тест без вопроса, потом done"
    if state == "repair":
        return "autotest-gen " + tc + " разбор", reason + " - сначала at_tools.py done"
    if state == "blocked":
        return "заблокировано", tc + ": RUN.md - " + reason + ", покажи итог и причину"
    if KIT_MODE == "auto":
        return ("финал " + tc, "тест-класс прошёл проверку, ревью и запуск - покажи итог из CHECK.md, REVIEW.md и RUN.md")
    return ("финал " + tc, "тест-класс прошёл проверку, ревью и запуск - покажи итог из CHECK.md, REVIEW.md и RUN.md и предложи разметку: «/orchestrator разметь тесты»"
            " и проверку по правилам: «/orchestrator проверь автотест <test_file>»")


# ---------- проверка существующего автотеста ----------

def review(args, continuing=False):
    """Проверка автотеста: окружение, потом незаконченная проверка или новая по файлу."""
    state = env_state()
    if not state or state.get("status") not in ("ok", "warning"):
        why = "окружение не проверено" if state is None else "проверка окружения failed"
        say("env-check", why + " - проверка автотеста компилирует проект, сначала окружение ok или warning")
        return
    want = args[0] if args else None
    rows = []
    for plan in sorted(REVIEW.glob("*/REVIEW-PLAN.md")) if REVIEW.is_dir() else []:
        head = front_matter(read(plan) or "")
        file = head.get("file", "-")
        if not re.fullmatch(r".+-[0-9a-f]{16}", plan.parent.name):
            if head.get("review_status") in ("found", "approved", "fixing") and (not want or file == want):
                print("ЗАМЕТКА: старый план " + str(plan) + " не продолжать автоматически. Проверьте незавершённые правки вручную.")
            continue
        rows.append((file, head.get("review_status", "-")))
    if want:
        if not Path(want).is_file():
            say("нельзя", "файла " + want + " нет - нужен путь к тест-классу .java от корня проекта")
            return
        for file, status in rows:
            if Path(file).resolve() == Path(want).resolve() and status in ("found", "approved", "fixing"):
                say("autotest-review " + file, "review_status: " + status + " - продолжить проверку с того же места")
                return
        if continuing and any(Path(file).resolve() == Path(want).resolve() for file, _ in rows):
            say("нечего делать", "проверка уже завершена - см. REVIEW.md или REVIEW-PLAN.md")
            return
        say("autotest-review " + want, "новая проверка - находки, план правок, правки, компиляция")
        return
    for file, status in rows:
        if status in ("found", "approved", "fixing"):
            say("autotest-review " + file, "review_status: " + status + " - проверка не закончена, продолжить")
            return
    say("autotest-review", "незаконченных проверок нет - нужен путь к тест-классу")


def deps(args):
    """Ревью зависимостей: незаконченное продолжается; иначе - новое."""
    if not any(Path(n).is_file() for n in ("pom.xml", "build.gradle", "build.gradle.kts", "settings.gradle", "settings.gradle.kts")):
        say("нельзя", "в корне нет pom.xml, build.gradle и settings.gradle - ревью зависимостей нечего проверять;"
            " проект с нуля - /orchestrator создай проект автотестов")
        return
    head = front_matter(read(DATA / "dependency" / "FINDINGS.md") or "")
    status = head.get("deps_status", "-")
    if status in ("scanned", "tree-done"):
        say("dependency-review", "deps_status: " + status + " - ревью не закончено, продолжить с того же места")
        return
    say("dependency-review", "новое ревью зависимостей" + ("" if status == "-" else "; прошлое: " + head.get("date", "-")))


REQUEST = queue.REQUEST
REQUEST_TYPES = {"autotest", "assess", "report", "review-rollback", "review", "deps",
                 "env", "migration", "map-only", "check-migration", "update-map"}


SELECTION = re.compile(r"M-[0-9]+(?:(?:\s*,\s*M-[0-9]+)+|\s*\.\.\s*M-[0-9]+)?")


def valid_command(args):
    """Проверить форму команды до записи цели. Ошибочный флаг не включает сборку."""
    if not args or not all(isinstance(a, str) and a.strip() for a in args):
        return False
    task, rest = args[0], args[1:]
    if task == "deps":
        return rest in ([], ["--no-build"])
    if task == "env":
        if rest[:1] == ["update"]:
            return len(rest) == 1 or len(rest) == 2 and bool(re.fullmatch(r"[0-9]+(?:\.[0-9A-Za-z-]+)*", rest[1]))
        return not rest or len(rest) == 1 and rest[0] in ("check", "read-only", "setup", "rollback", "fix-rollback", "init")
    if task == "migration":
        return not rest or len(rest) == 1 and bool(SELECTION.fullmatch(rest[0]))
    if task in ("check-migration", "update-map", "map-only"):
        return not rest
    if task in ("assess", "autotest", "review", "review-rollback", "report"):
        if (task == "autotest" and rest[:1] == ["run"]) or (task == "review" and rest[:1] == ["--read-only"]):
            rest = rest[1:]
        return not rest or len(rest) == 1 and not rest[0].startswith("-")
    return False


def split_quoted(args):
    """Модель взяла запрос в кавычки целиком: ["autotest src/x.java#m"] или ["start", "autotest src/x.java#m"].
    Остаток после команды - существующий путь -> команда и путь отдельно (пробелы в пути сохраняются).
    Иначе - None: запрос с флагами в кавычках не угадываем. Без этого запрос уходил в migration."""
    head = args[:1] if args[:1] in (["start"], ["resume"]) else []
    rest = args[len(head):]
    if len(rest) != 1 or " " not in rest[0].strip():
        return args
    command, _, tail = rest[0].strip().partition(" ")
    tail = tail.strip()
    if command not in REQUEST_TYPES:
        return args
    if Path(tail.split("#")[0]).exists() or re.fullmatch(r"\w[\w-]*", tail):
        return head + [command, tail]
    return None


def resolve_request(args):
    """Только start открывает новую задачу. Вложенный вызов не заменяет цель."""
    split = split_quoted(args)
    if split is None:
        say("нельзя", "проверь аргументы и флаги запроса. В кавычках передавай только путь целиком")
        return None
    args = split
    if args == ["resume", "check-migration"]:
        report = read(MIGRATION / "MIGRATION-REVIEW.md")
        if not report:
            say("нечего делать", "нет отчёта проверки миграции")
            return None
        last = re.split(r"(?m)^## Круг [0-9]+\b", report)[-1]
        if re.search(r"(?m)^(?:- )?состояние: проверка закончена[ \t]*$", last):
            say("нечего делать", "проверка закончена. Покажи сохранённый итог из MIGRATION-REVIEW.md")
            return None
        if re.search(r"(?m)^(?:- )?режим: автоматический[ \t]*$", last):
            say("нельзя", "последний круг автоматический. Для продолжения используй resume migration")
            return None
        return ["check-migration"]
    if args[:1] == ["resume"] and args not in (["resume"], ["resume", "migration"]):
        say("нельзя", "ожидается resume, resume migration или resume check-migration")
        return None
    bare = args[1:] if args[:1] == ["start"] else args
    if bare[:1] == ["review"] and len(bare) == 3 and bare[-1] == "--read-only":
        bare = ["review", "--read-only", bare[1]]
        args = ["start"] + bare if args[:1] == ["start"] else bare
    if bare and bare[0] in REQUEST_TYPES and not valid_command(bare):
        say("нельзя", "проверь аргументы и флаги запроса. В кавычках передавай только путь целиком")
        return None
    if args[:1] == ["start"]:
        args = args[1:]
        if args == ["resume"]:
            return resolve_request(args)
        if not args or args[0] not in REQUEST_TYPES:
            say("нельзя", "укажите задачу после start")
            return None
        if args[:2] == ["review", "--read-only"]:
            return args
        if args[:2] == ["env", "update"]:
            conflict = update_conflict(args[1:])
            if conflict:
                say("нельзя", conflict)
                return None
        if args == ["update-map"]:
            # После редактирования и повторного согласования не переходить к исполнению карты.
            queue.save_request(["map-only"])
            return args
        if args == ["deps"]:
            # Продолжение по имени не должно снять ограничение незавершённой проверки.
            try:
                meta = json.loads(read(DATA / "dependency" / "DEPS.json") or "{}").get("meta") or {}
                old = json.loads(read(REQUEST) or "[]")
            except (ValueError, AttributeError):
                meta, old = {}, []
            if isinstance(meta, dict) and meta.get("deps_status") in ("scanned", "tree-done") and (
                    meta.get("no_build") or old == ["deps", "--no-build"]):
                args = ["deps", "--no-build"]
        if args[0] in ("autotest", "migration", "map-only", "review", "deps") or args[:2] == ["env", "update"]:
            queue.save_request(args)
        return args
    if args == ["migration-after-answers"]:
        try:
            saved = json.loads(read(REQUEST) or "[]")
        except ValueError:
            saved = None
        if not isinstance(saved, list) or saved[:1] in (["migration"], ["map-only"]):
            return resolve_request(["resume"])
        # Чужая или отсутствующая цель не даёт разрешения выполнить все юниты.
        return ["map-only"]
    if args[:1] != ["resume"]:
        # Старые вызовы без start не сбрасывают очередь и диапазон при вложенном переходе.
        if args == ["autotest", "queue"] or (not REQUEST.exists() and args and args[0] in ("autotest", "migration")):
            queue.save_request(args)
        return args
    try:
        saved = json.loads(read(REQUEST) or "[]")
    except ValueError:
        saved = None
    if not isinstance(saved, list) or (saved and not valid_command(saved)):
        say("нельзя", "повреждён REQUEST.json - назовите исходную задачу")
        return None
    if args == ["resume", "migration"] and saved[:1] not in (["migration"], ["map-only"]):
        if not saved and (MIGRATION / "MIGRATION-MAP.md").is_file():
            return resolve_request(["start", "migration"])
        say("нельзя", "нет сохранённой миграции. Укажите юниты либо явно запросите миграцию проекта")
        return None
    if not saved:
        if queue.current(queue.sync(queue.load())):
            return ["autotest", "queue"]
        say("нечего делать", "нет сохранённого запроса - укажите задачу")
        return None
    print("ЗАМЕТКА: продолжаю " + " ".join(saved))
    # Одноразовые действия старых версий не повторять после обрыва.
    if saved[:2] == ["autotest", "run"]:
        saved = ["autotest"] + saved[2:]
    if saved[0] == "env" and saved[1:2] == ["update"]:
        status = front_matter(read(AUTOTEST / "ENV-UPDATE.md") or "").get("update_status")
        if status in ("done", "failed", "rolled-back"):
            say("нечего делать", "обновление завершено: " + status)
            return None
    elif saved[0] == "deps":
        if front_matter(read(DATA / "dependency" / "FINDINGS.md") or "").get("deps_status") == "reported":
            say("нечего делать", "отчёт DEPENDENCY-ANALYSIS.md уже готов")
            return None
    elif saved[0] not in ("autotest", "review", "migration", "map-only"):
        say("нечего делать", "разовая команда - не повторяй её автоматически")
        return None
    return saved


def main(args):
    try:
        return dispatch(args)
    except queue.QueueError as error:
        say("нельзя", str(error))
        return 0


def dispatch(args):
    missing = missing_agents()
    if missing:
        say("нет агентов", "нет в .gigacode/agents/ и ~/.gigacode/agents/: " + ", ".join(missing)
            + " - скопируйте всё содержимое папки набора (agents/ и skills/) в .gigacode/ проекта, перезапустите GigaCode"
            " и введите тот же запрос: /orchestrator <запрос человека дословно>")
        return 0
    if args == ["agents"]:
        say("агенты готовы", "файлы агентов на месте")
        return 0
    continuing = args == ["resume"]
    args = resolve_request(args)
    if args is None:
        return 0
    if args[:1] == ["report"]:
        if len(args) != 2 or not re.fullmatch(r"[\w-]+", args[1]) or not (AUTOTEST / args[1] / "PLAN.md").is_file():
            say("нельзя", "для разбора отчёта нужен ключ с существующим планом")
        else:
            say("отчёт " + args[1], "только чтение XML, не запускать сборку или исправления")
    elif args[:1] == ["review-rollback"]:
        if len(args) != 2:
            say("нельзя", "укажите путь к тесту для отката")
        else:
            say("откат теста " + args[1], "только rollback для указанного файла")
    elif args == ["deps", "--no-build"]:
        print("ЗАМЕТКА: сборку не запускай. Для нового отчёта scan --no-build, для дерева tree --no-build")
        deps([])
    elif args == ["env", "read-only"]:
        say("env-check read-only", "диагностика без правки сборки, компиляции и записи ENV.json")
    elif args and args[0] == "assess":
        say("оценка ТК", "только autotest-plan до шага 3: " + " ".join(args[1:]))
    elif args and args[0] == "autotest":
        autotest(args[1:])
    elif args and args[0] == "env":
        if args[1:2] == ["update"] and len(args) == 3:
            print("ЗАМЕТКА: запрошенная версия " + args[2])
        env(args[1:])
    elif args[:2] == ["review", "--read-only"]:
        if len(args) != 3 or Path(args[2]).suffix != ".java" or not Path(args[2]).is_file():
            say("нельзя", "для проверки без правок нужен путь к одному существующему тест-классу .java от корня проекта")
        else:
            say("autotest-review read-only " + args[2], "только review.py find с --read-only, без записи плана, сборки и правок")
    elif args and args[0] == "review":
        review(args[1:], continuing)
    elif args and args[0] == "deps":
        deps(args[1:])
    elif args == ["map-only"]:
        migration([], map_only=True)
    elif args and args[0] == "update-map":
        say("migration-map", "карта устарела по словам человека - режим обновления (Этап 6)")
    elif args and args[0] == "check-migration":
        say("migration-review", "check-migration - только отчёт, без исправлений и записи карты. Карта не обязательна")
    elif args and args[0].startswith("-"):
        print("Использование: next_action.py resume | agents | start " + " | ".join(REQUEST_TYPES))
        return 2
    elif not args and not (MIGRATION / "MIGRATION-MAP.md").is_file() and AUTOTEST.is_dir() and any(AUTOTEST.glob("*/PLAN.md")):
        # Шаг 2 без аргумента после автотеста: карты миграции нет - ведём по последнему тесту, а не в migration-map
        last = max(AUTOTEST.glob("*/PLAN.md"), key=lambda p: p.stat().st_mtime)
        print("ЗАМЕТКА: аргумента нет, карты миграции нет - последний тест " + last.parent.name + "; дальше Шаг 2 с аргументом «autotest "
              + last.parent.name + "»")
        autotest([last.parent.name])
    else:
        migration(args[1:] if args[:1] == ["migration"] else args)
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv[1:]))

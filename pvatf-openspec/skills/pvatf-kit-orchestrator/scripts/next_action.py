#!/usr/bin/env python3
"""Следующее действие процесса (скилл pvatf-kit-orchestrator). Запуск из корня проекта:

  python3 <каталог скилла>/scripts/next_action.py              - только проверка агентов набора
  python3 <каталог скилла>/scripts/next_action.py autotest     - генерация автотестов: что делать дальше
  python3 <каталог скилла>/scripts/next_action.py autotest TC-123 - генерация: состояние этого тест-кейса
  python3 <каталог скилла>/scripts/next_action.py autotest queue - очередь ТК: следующий пункт (QUEUE.md)
  python3 <каталог скилла>/scripts/next_action.py autotest run TC-123 - запуск сгенерированного тест-класса
  python3 <каталог скилла>/scripts/next_action.py env [check|setup|update|init] - окружение: что делать дальше
  python3 <каталог скилла>/scripts/next_action.py review [файл теста] - проверка существующего автотеста

Печатает строку «ДЕЙСТВИЕ: ...» и строку «ПОЧЕМУ: ...», иногда «ЗАМЕТКА: ...». Файлы процессов не
меняет (QUEUE.md пишет autotest_queue.py). Миграции здесь нет: её ведёт набор pvatf-skillkit.
Первым делом проверяет, что агенты набора стоят в .gigacode/agents/ проекта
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

AGENTS = Path(".gigacode") / "agents"
AGENT_NAMES = ["pvatf-artifacts", "pvatf-code-analyst", "pvatf-planner", "pvatf-plan-checker", "pvatf-docs", "pvatf-examples", "pvatf-generator", "pvatf-marker", "pvatf-markup-analyst", "pvatf-reviewer", "pvatf-step-reviewer"]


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


# ---------- агенты ----------

def missing_agents():
    home_agents = Path.home() / ".gigacode" / "agents"
    return [name + ".md" for name in AGENT_NAMES
            if not (AGENTS / (name + ".md")).is_file() and not (home_agents / (name + ".md")).is_file()]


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
            say("pvatf-kit-env-update", "обновление фрейма не закончено (этап " + head.get("update_stage", "?") + ", "
                + head.get("from", "-") + " -> " + head.get("to", "-") + ") - продолжить с этого этапа")
            return
    state = env_state()
    if mode == "update":
        if state is not None and state.get("compile", {}).get("status") == "failed":
            say("env-setup", "последняя проверка: компиляция failed - обновлять фрейм на неработающем проекте нельзя;"
                " сначала настройка окружения или правка человеком")
            return
        say("pvatf-kit-env-update", "обновить фрейм до последней версии из release notes")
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
    say("pvatf-kit-env-check", "проверка окружения" + ("" if state is None else "; прошлая: " + str(state.get("status", "-"))
        + " (" + str(state.get("checked_at", "-")) + ")"))


# ---------- генерация автотестов ----------

PLAN_STATUSES = ["draft", "planned", "generating", "assembled", "checked"]


def foreign_why(foreign):
    return ("проект не на фрейме PVATF: в сборке нет зависимостей фрейма (environment-junit5), а тест-классов "
            + str(foreign[0]) + " на других инструментах (" + (", ".join(foreign[1]) or "не распознаны") + ")"
            " - генерировать тест на фрейме в такой проект нельзя, сначала миграция набором pvatf-skillkit")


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
        say("pvatf-kit-autotest-plan", "новый тест-кейс из артефакта " + want + " - разбор, проверка, план")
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
            say("pvatf-kit-autotest-plan " + want, "тест-кейс разобран, плана нет - проверка, план")
        else:
            say("pvatf-kit-autotest-plan " + want, "тест-кейса " + want + " в проекте нет - загрузить из Zephyr по ключу"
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
    say("pvatf-kit-autotest-plan", "незаконченных тест-кейсов нет - нужен новый: попроси путь к файлу ТК (md, xml или json) или ключ ТК в Zephyr" + note)


def queue_next(explicit):
    """Следующий пункт очереди. explicit - человек прямо просил очередь. Возвращает True, если что-то сказал."""
    rows = queue.sync(queue.load())
    if not rows:
        if explicit:
            say("нечего делать", "очереди нет - добавить: «/opsx-pvatf-kit сгенерируй автотесты по каталогу <путь>»"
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
              " Состояние в файлах: после сжатия контекста перечитай SKILL.md pvatf-kit-orchestrator и снова next_action.py autotest queue")
        return True
    if item["key"] == "-":
        say("pvatf-kit-autotest-plan " + item["source"], "очередь, " + where + " - новый тест-кейс из артефакта, разбор, проверка, план")
    else:
        head = front_matter(read(pp.plan_file(item["key"], create=False)) or "")
        if head:
            action, why = autotest_step(item["key"], head.get("plan_status", "-"), head.get("tc_status", "-"))
        elif (pp.autotest_dir(item["key"], create=False) / "TC.md").is_file():
            action, why = "pvatf-kit-autotest-plan " + item["key"], "тест-кейс разобран, плана нет - проверка, план"
        else:
            action, why = "pvatf-kit-autotest-plan " + item["key"], "загрузить ТК из Zephyr по ключу, потом разбор, проверка, план"
        say(action, "очередь, " + where + " - " + why)
    print("ЗАМЕТКА: очередь ТК - после итога пункта сразу next_action.py autotest queue в этом же чате (следующий пункт)."
          " После сжатия контекста перечитай SKILL.md pvatf-kit-orchestrator")
    return True


def run(key):
    """Запуск сгенерированного тест-класса: только после чистой проверки."""
    if not key:
        checked = [k for k, p in pp.plan_files() if front_matter(read(p) or "").get("plan_status") == "checked"]
        say("нельзя", "не назван ключ ТК - запусти: «/opsx-pvatf-kit запусти автотест <ключ>»"
            + ("; проверены: " + ", ".join(checked[:10]) if checked else ""))
        return
    head = front_matter(read(pp.plan_file(key, create=False)) or "")
    if not head:
        say("нельзя", "плана " + key + " нет - сначала «/opsx-pvatf-kit сгенерируй автотест по ТК " + key + "»")
        return
    if head.get("plan_status") != "checked":
        action, why = autotest_step(key, head.get("plan_status", "-"), head.get("tc_status", "-"))
        say(action, "запуск только после чистой проверки; сейчас plan_status " + head.get("plan_status", "-") + " - " + why)
        return
    say("pvatf-kit-autotest-gen " + key + " запуск", "тест-класс прошёл проверку - запустить тест и разобрать падения"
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
    """Подтверждение плана с отпечатком (tc_plan.py); нет скилла pvatf-kit-autotest-plan - по строке approved."""
    try:
        sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "pvatf-kit-autotest-plan" / "scripts"))
        import tc_plan
        return tc_plan.approved_ok(text)
    except ImportError:
        return front_matter(text).get("approved", "no").startswith("yes")


def autotest_step(tc, status, tc_status):
    if tc_status == "FAIL":
        return ("заблокировано", tc + ": проверка тест-кейса FAIL - покажи находки из " + str(pp.autotest_dir(tc, create=False) / "TC-CHECK.md").replace("\\", "/")
                + ", нужен исправленный ТК")
    if status not in PLAN_STATUSES or status == "draft":
        return ("pvatf-kit-autotest-plan " + tc, "plan_status: " + status + " - план не утверждён, достроить и проверить")
    plan_text = read(pp.plan_file(tc, create=False)) or ""
    if status in ("planned", "generating") and not plan_approved(plan_text):
        return ("pvatf-kit-autotest-plan " + tc, "план сошёлся, но не подтверждён человеком - раздел «Подтверждение» references/plan.md скилла pvatf-kit-autotest-plan: показать разделы 11-16,"
                " после «да» tc_plan.py approve " + tc)
    if status in ("planned", "generating") and not env_tc_ready(tc):
        return ("env-setup " + tc, "окружение под ТК не готово (нет " + str(pp.autotest_dir(tc, create=False) / "ENV-TC.md").replace("\\", "/")
                + " с env_tc: ready) - модули фрейма, драйвер, сервисы и подключения по документации, потом генерация")
    if status == "planned":
        return ("pvatf-kit-autotest-gen " + tc, "план готов - сгенерировать шаги и собрать тест-класс")
    if status == "generating":
        return ("pvatf-kit-autotest-gen " + tc, "генерация не закончена - продолжить с первого G со статусом todo")
    if status == "assembled":
        return ("pvatf-kit-autotest-gen " + tc, "тест-класс собран - проверка (at_tools.py check)")
    run_status = front_matter(plan_text).get("run_status", "")
    if run_status == "env":
        return ("env-setup " + tc, "тест не запускался: окружение под ТК не готово - настроить, потом at_tools.py run " + tc)
    if not run_status:
        return ("pvatf-kit-autotest-gen " + tc, "проверка чистая, тест не запускался - шаги 7-9 pvatf-kit-autotest-gen: запуск без вопроса человеку")
    if run_status != "passed":
        return ("pvatf-kit-autotest-gen " + tc, "тест не прошёл (" + run_status + ") - шаг 8 pvatf-kit-autotest-gen: разбор падений из RUN.md")
    if KIT_MODE == "auto":
        return ("финал " + tc, "тест-класс прошёл проверку - покажи итог из CHECK.md")
    return ("финал " + tc, "тест-класс прошёл проверку - покажи итог из CHECK.md и предложи разметку: «/opsx-pvatf-kit разметь тесты»"
            " и проверку по правилам: «/opsx-pvatf-kit проверь автотест <test_file>»")


# ---------- проверка существующего автотеста ----------

def review(args):
    """Проверка автотеста: окружение, потом незаконченная проверка или новая по файлу."""
    state = env_state()
    if state is None or state.get("status") == "failed":
        why = "окружение не проверено" if state is None else "проверка окружения failed"
        say("pvatf-kit-env-check", why + " - проверка автотеста компилирует проект, сначала окружение ok или warning")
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
                say("pvatf-kit-autotest-review " + file, "review_status: " + status + " - продолжить проверку с того же места")
                return
        say("pvatf-kit-autotest-review " + want, "новая проверка - находки, план правок, правки, компиляция")
        return
    for file, status in rows:
        if status in ("found", "approved", "fixing"):
            say("pvatf-kit-autotest-review " + file, "review_status: " + status + " - проверка не закончена, продолжить")
            return
    say("pvatf-kit-autotest-review", "незаконченных проверок нет - нужен путь к тест-классу")


def deps(args):
    """Ревью зависимостей: незаконченное продолжается; иначе - новое."""
    if not any(Path(n).is_file() for n in ("pom.xml", "build.gradle", "build.gradle.kts", "settings.gradle", "settings.gradle.kts")):
        say("нельзя", "в корне нет pom.xml, build.gradle и settings.gradle - ревью зависимостей нечего проверять;"
            " проект с нуля - /opsx-pvatf-kit создай проект автотестов")
        return
    head = front_matter(read(pp.kind_dir("deps-review", "dependency", create=False) / "FINDINGS.md") or "")
    status = head.get("deps_status", "-")
    if status in ("scanned", "tree-done"):
        say("pvatf-kit-dependency-review", "deps_status: " + status + " - ревью не закончено, продолжить с того же места")
        return
    say("pvatf-kit-dependency-review", "новое ревью зависимостей" + ("" if status == "-" else "; прошлое: " + head.get("date", "-")))


def main(args):
    missing = missing_agents()
    if missing:
        say("нет агентов", "нет в .gigacode/agents/ и ~/.gigacode/agents/: " + ", ".join(missing)
            + " - скопируйте всё содержимое папки набора (agents/ и skills/) в .gigacode/ проекта, перезапустите GigaCode"
            " и введите тот же запрос: /opsx-pvatf-kit <запрос человека дословно>")
        return 0
    if args and args[0] == "autotest":
        autotest(args[1:])
    elif args and args[0] == "env":
        env(args[1:])
    elif args and args[0] == "review":
        review(args[1:])
    elif args and args[0] == "deps":
        deps(args[1:])
    elif not args:
        say("агенты на месте", "работа не названа - аргумент autotest, env, review или deps; миграцию ведёт набор pvatf-skillkit")
    else:
        print("Использование: next_action.py [autotest [ключ ТК | queue | run <ключ ТК>] | env [check|setup|update|init]"
              " | review [файл теста] | deps]")
        return 2
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv[1:]))

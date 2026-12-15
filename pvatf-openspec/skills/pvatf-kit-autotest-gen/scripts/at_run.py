#!/usr/bin/env python3
"""Запуск теста, разбор отчёта, итог генерации. Команды - at_tools.py."""
import re
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pvatf_paths as pp  # noqa: E402 - копия shared/scripts
from at_common import (SKILL, fail, folder, fragment, journal, plan, read, section_rows, shared_class, unapproved)  # noqa: E402
from at_tasks import (file_groups, sync_tasks)  # noqa: E402
from at_assemble import (set_or_add_head, test_method_name, without_others)  # noqa: E402


RUN_TIMEOUT = 540
STAND = re.compile(r"ConnectException|Connection refused|Connection reset|UnknownHost|NoRouteToHost|No route to host|"
                   r"SocketTimeout|Read timed out|connect timed out|SSLHandshake|PKIX path|"
                   r"\b(?:status|code|статус)\D{0,12}(?:401|403|502|503|504)\b", re.I)
CHECK_FAIL = re.compile(r"AssertionError|AssertionFailedError|ComparisonFailure|MultipleFailuresError|SoftAssert", re.I)


def module_of(test_file):
    """Каталог модуля сборки: часть пути тест-класса до src/. Корень проекта -> ''."""
    parts = Path(test_file).parts
    if "src" not in parts:
        return ""
    return "/".join(parts[:parts.index("src")])


def run_argv(env, head, method=""):
    """Команда запуска тест-класса (общий класс - только метода method) из команды компиляции ENV.json.
    Возвращает (argv, отчёты) или (None, причина)."""
    project = env.get("project", {})
    base = project.get("compile_argv") or project.get("compile_command", "-").split()
    if not base or base == ["-"]:
        return None, "нет команды компиляции в ENV.json - запусти pvatf-kit-env-check"
    base = [shutil.which(base[0]) or base[0]] + list(base[1:])  # Windows: mvn -> полный путь к mvn.cmd
    tool = Path(base[0]).name.lower()
    module = module_of(head.get("test_file", ""))
    fqn = (head.get("package", "-") + "." if head.get("package", "-") != "-" else "") + head.get("class", "")
    root = Path(module) if module else Path(".")
    if "mvn" in tool:
        argv = [base[0], "-B"] + (["-pl", module, "-am"] if module else []) + [
            "test", "-Dtest=" + head.get("class", "") + ("#" + method if method else ""), "-Dsurefire.failIfNoSpecifiedTests=false", "-DfailIfNoTests=false"]
        return argv, [root / "target" / "surefire-reports" / ("TEST-" + fqn + ".xml")]
    if "gradle" in tool:
        task = (":" + module.replace("/", ":") + ":test") if module else "test"
        return [base[0], task, "--tests", fqn + ("." + method if method else "")], [root / "build" / "test-results" / "test" / ("TEST-" + fqn + ".xml")]
    return None, "сборка не Maven и не Gradle (" + base[0] + ") - команду запуска даст человек"


def kind_of(text):
    if STAND.search(text):
        return "СТЕНД"
    if CHECK_FAIL.search(text):
        return "ПРОВЕРКА"
    return "КОД"


def parse_report(path, method=""):
    """JUnit XML -> (счётчики, падения [(метод, вид, сообщение)]). method - общий тест-класс: в счёт идёт только этот
    тест (человек мог запустить весь класс); имени метода в отчёте нет (там @DisplayName) - весь отчёт."""
    import xml.etree.ElementTree as ET
    try:
        root = ET.parse(str(path)).getroot()
    except (OSError, ET.ParseError):
        return None, []
    suites = [root] if root.tag == "testsuite" else root.findall("testsuite")
    counts = {"tests": 0, "failures": 0, "errors": 0, "skipped": 0}
    falls = []
    for suite in suites:
        for name in counts:
            try:
                counts[name] += int(suite.get(name, "0"))
            except ValueError:
                pass
        for case in suite.iter("testcase"):
            for bad in list(case.findall("failure")) + list(case.findall("error")):
                body = (bad.get("type", "") + ": " + (bad.get("message") or "") + "\n" + (bad.text or "")).strip()
                first = next((l.strip() for l in body.splitlines() if l.strip()), "-")
                falls.append((case.get("name", "-"), kind_of(body), first[:300]))
    own = [c for c in root.iter("testcase") if method and re.match(re.escape(method) + r"(?!\w)", c.get("name", ""))]
    if own:
        names = {c.get("name", "-") for c in own}
        falls = [f for f in falls if f[0] in names]
        counts = {"tests": len(own), "failures": sum(c.find("failure") is not None for c in own),
                  "errors": sum(c.find("failure") is None and c.find("error") is not None for c in own),
                  "skipped": sum(c.find("skipped") is not None for c in own)}
    return counts, falls


def run_method(key, head):
    """Тест-метод для запуска: только в общем тест-классе, иначе пусто (класс целиком)."""
    return test_method_name(head) if shared_class(Path(head.get("test_file", "-")), key) else ""


def report_result(key, path, text, head, reports, since, run_status, command, tail):
    found = [r for r in reports if r.is_file() and r.stat().st_mtime >= since]
    counts, falls = (None, [])
    if found:
        counts, falls = parse_report(found[0], run_method(key, head))
    if counts is None:
        status = run_status if run_status != "ok" else "no-report"
    else:
        if falls:
            status = "failed"
        elif run_status in ("error", "timeout"):
            status = run_status  # сборка упала или не уложилась: XML мог остаться от прошлого запуска
        else:
            status = "passed" if counts["tests"] > counts["skipped"] else "no-tests"
    lines = ["# Запуск автотеста " + key, "", "- Тест-класс: " + head.get("test_file", "-"),
             "- Команда: " + command, "- Результат: " + status]
    if counts:
        lines.append("- Тестов: %d · упало: %d · пропущено: %d" % (counts["tests"], counts["failures"] + counts["errors"], counts["skipped"]))
    lines += ["", "| Тест-метод | Вид | Сообщение |", "|------------|-----|-----------|"]
    lines += ["| %s | %s | %s |" % (m, k, s.replace("|", "\\|")) for m, k, s in falls] or ["| нет | - | - |"]
    if status in ("no-report", "timeout", "error") and tail:
        lines += ["", "Последние строки вывода:", "", "```"] + tail + ["```"]
    (folder(key) / "RUN.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    path.write_text(journal(set_or_add_head(text, "run_status", status), "run -> " + status), encoding="utf-8")
    print("ЗАПУСК: " + command)
    if counts:
        print("РЕЗУЛЬТАТ: %s · тестов %d · упало %d · пропущено %d" % (status, counts["tests"], counts["failures"] + counts["errors"], counts["skipped"]))
    else:
        print("РЕЗУЛЬТАТ: " + status + " - отчёта " + str(reports[0]) + " нет или он старше кода (прогон старой версии не в счёт)")
        for line in tail[-15:]:
            print("  " + line)
    for m, k, s in falls:
        print("ПАДЕНИЕ " + m + " " + k + ": " + s)
    print("ОТЧЁТ: " + str(folder(key) / "RUN.md").replace("\\", "/"))
    return 0 if status == "passed" else 1


def cmd_run(key, args):
    import json
    import subprocess
    import time
    path, text, head = plan(key)
    if text is None:
        return fail("НЕТ ПЛАНА (design.md изменения)")
    if unapproved(text, key) is not None:
        return 1
    if head.get("plan_status") != "checked":
        return fail("СНАЧАЛА check: plan_status " + head.get("plan_status", "-") + " - запуск только после чистой проверки", 1)
    if not Path(head.get("test_file", "-")).is_file():
        return fail("НЕТ ТЕСТ-КЛАССА " + head.get("test_file", "-"))
    stubs = sorted(set(re.findall(r"//\s*STUB\s+(G-\d+)", without_others(Path(head["test_file"]), key))))
    if stubs:  # и для --report-only: прогон человека с заглушкой тоже не в счёт
        return fail("ЗАГЛУШКИ " + ", ".join(stubs) + ": тест с заглушкой не запускается - итог человеку (os_work.py next);"
                    " человек дописал код и убрал строки // STUB -> check, потом run", 1)
    if "--dry-run" not in args:  # и для --report-only: код без ревью не запускается
        from at_review import gate
        blocked = gate(key, text, head, whole=True)
        if blocked:
            return fail(blocked + "; потом run", 1)
    try:
        env = json.loads(read(pp.env_dir() / "ENV.json") or "{}")
    except ValueError:
        env = {}
    argv, reports = run_argv(env, head, run_method(key, head))
    if argv is None:
        return fail("НЕЛЬЗЯ ЗАПУСТИТЬ: " + reports, 1)
    command = " ".join(argv)
    env_tc = Path(__file__).resolve().parents[2] / "pvatf-kit-env-check" / "scripts" / "env_tc.py"
    if env_tc.is_file() and "--dry-run" not in args and "--report-only" not in args:
        checked = subprocess.run([sys.executable, str(env_tc), key, "--no-compile"], stdout=subprocess.PIPE,
                                 stderr=subprocess.STDOUT, timeout=120)
        if checked.returncode != 0:
            for line in checked.stdout.decode("utf-8", "replace").splitlines():
                if line.startswith(("НУЖНО", "ОКРУЖЕНИЕ")):
                    print(line)
            path.write_text(journal(set_or_add_head(text, "run_status", "env"), "run -> env: окружение не готово"), encoding="utf-8")
            return fail("ОКРУЖЕНИЕ НЕ ГОТОВО: тест не запущен - настрой окружение (pvatf-kit-env-check, режим setup с ключом "
                        + key + "), потом снова run", 1)
    if "--dry-run" in args:
        print("КОМАНДА: " + command)
        print("ОТЧЁТ СБОРКИ: " + str(reports[0]).replace("\\", "/"))
        return 0
    if "--report-only" in args:
        # отчёт - только прогона текущего кода: новее тест-класса и файлов шагов плана
        code = [head["test_file"]] + [f for f in file_groups(text, head["test_file"]) if Path(f).is_file()]
        newest = max(Path(f).stat().st_mtime for f in code)
        return report_result(key, path, text, head, reports, newest, "no-report",
                             command + " (запускал человек; отчёт новее кода)", [])
    since = time.time() - 1
    try:
        result = subprocess.run(argv, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=RUN_TIMEOUT)
        output = result.stdout.decode("utf-8", "replace").splitlines()
        run_status = "ok" if result.returncode == 0 else "error"
    except subprocess.TimeoutExpired:
        output, run_status = ["таймаут " + str(RUN_TIMEOUT) + " с"], "timeout"
    except OSError as error:
        output, run_status = [str(error)], "error"
    (folder(key) / "run.log").write_text("\n".join(output[-400:]) + "\n", encoding="utf-8")
    tail = [l for l in output if re.search(r"\bERROR\b|error:|FAILED|Exception", l)][:20] or output[-20:]
    return report_result(key, path, text, head, reports, since, run_status, command, tail)


def md_field(text, name):
    m = re.search(r"(?m)^- " + re.escape(name) + r":\s*(.+)$", text)
    return m.group(1).strip() if m else ""


def review_line(key):
    """Итог ревью pvatf-reviewer по REVIEW.md: находок всего и по статусам."""
    from at_review import log_rows
    rows = log_rows(key)
    if not rows:
        return "находок 0"
    count = lambda status: sum(1 for r in rows if r[8] == status)
    return "находок %d · исправлено %d · принято человеком %d · решить человеку %d · открыто %d" % (
        len(rows), count("исправлена"), count("принята человеком"), count("решить человеку"), count("открыта"))


def cmd_summary(key):
    """Итог генерации по шаблону SKILL.md из файлов изменения: модель печатает его дословно и заполняет только
    поля в <...> (конспект и правки этого чата - их в файлах нет)."""
    import subprocess
    path, text, head = plan(key)
    if text is None:
        return fail("НЕТ ПЛАНА (design.md изменения)")
    gens = [g for g in section_rows(text, "3. Порядок генерации") if len(g) >= 8]
    by = {s: [g[0] for g in gens if g[7] == s] for s in ("ok", "stub", "blocked", "manual", "todo")}
    stubs = [g + ": " + fragment(folder(key) / "fragments" / (g + ".md"))["reason"] for g in by["stub"]]
    files = [head.get("test_file", "-")]
    for g in gens:
        for item in re.findall(r"`?([\w./\\-]+\.(?:java|kt|json|xml|sql|properties))`?",
                               fragment(folder(key) / "fragments" / (g[0] + ".md"))["files"]):
            if item not in files:
                files.append(item)
    check, run = read(folder(key) / "CHECK.md"), read(folder(key) / "RUN.md")
    found = re.findall(r"(?m)^\| (.+) \|$", check.split("| Находка |", 1)[-1]) if check else []
    found = [f for f in found if not set(f) <= set("-") and f != "нет"]
    falls = re.findall(r"(?m)^\| (\S+) \| (СТЕНД|ПРОВЕРКА|КОД) \| (.*) \|$", run)
    result = md_field(run, "Результат") if run else ""
    if not result:
        result = ("окружение не готово" if head.get("run_status") == "env" else "не запускался (заглушки)" if by["stub"]
                  else "не запускался (находки check)")
    counts = re.search(r"Тестов: (\d+) · упало: (\d+)", run)
    human = ["заглушки " + ", ".join(by["stub"])] if by["stub"] else []
    human += [f for f in found if f.startswith(("STUB", "ЧЕЛОВЕК", "ПЛАН "))]
    human += [m + " - " + k + " - " + msg for m, k, msg in falls if k in ("СТЕНД", "ПРОВЕРКА")]
    import at_review
    human += ["ревью слоя шагов - " + r[3] + " " + r[4] + ": " + r[5] + ". Нужно: " + r[6] for r in at_review.log_rows(key)
              if r[1] == "LAYER" and r[8] == "решить человеку"]
    summary = folder(key) / "SUMMARY.md"
    summary.write_text("# Итог генерации " + key + "\n", encoding="utf-8")
    sync_tasks(key)  # задача «итог» отмечена до вопроса «Дальше» к os_work.py next и до печати итога
    nxt = ""
    os_work = SKILL.parent / "pvatf-kit-orchestrator" / "scripts" / "os_work.py"
    if pp.on() and os_work.is_file():
        try:
            out = subprocess.run([sys.executable, str(os_work), "next", pp.work_name(folder(key).parent)], stdout=subprocess.PIPE,
                                 stderr=subprocess.STDOUT, timeout=120).stdout.decode("utf-8", "replace")
            nxt = next((l.strip() for l in out.splitlines() if l.startswith("ДЕЙСТВИЕ:")), "")
        except (OSError, subprocess.TimeoutExpired):
            nxt = ""
    if not nxt:
        nxt = ("Напишите: /opsx-pvatf-kit разметь тесты" if result.startswith("passed")
               else "После исправления: /opsx-pvatf-kit запусти автотест " + key)
    lines = ["Автотест: " + key + " · " + head.get("test_file", "-"),
             "Шаги генерации: ok %d · stub %d%s · blocked %d" % (len(by["ok"]) + len(by["manual"]), len(by["stub"]),
                                                               " (" + "; ".join(stubs) + ")" if stubs else "", len(by["blocked"])),
             "Создано и изменено: " + ", ".join(files),
             "Конспект пополнен: <D-id из ответов pvatf-docs этого чата через запятую; нет - «нет»>",
             "Проверка: " + ("находок %s · компиляция %s" % (md_field(check, "Находок"), md_field(check, "Компиляция").split(" ")[0])
                             if check else "check не запускался"),
             "Ревью: " + review_line(key),
             "Запуск: " + (md_field(run, "Команда") or "-"),
             "Результат: " + result + (" · тестов %s · упало %s" % counts.groups() if counts else ""),
             "Падения: " + ("; ".join(m + " - " + k + " - " + msg for m, k, msg in falls) or "нет"),
             "Исправлено: <файл - что, правки этого чата; нет - «нет»>",
             "Осталось человеку: " + ("; ".join(human) or "нет"),
             "Дальше: " + nxt]
    summary.write_text("# Итог генерации " + key + "\n\n" + "\n".join(lines) + "\n", encoding="utf-8")
    print("ИТОГ (напечатай дословно, замени только поля в <...>):")
    print("\n".join(lines))
    return 0

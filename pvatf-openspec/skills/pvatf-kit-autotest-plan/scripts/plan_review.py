#!/usr/bin/env python3
"""Независимая проверка плана агентом pvatf-plan-checker. Команды - tc_plan.py review, review-merge, review-accept.

План пишет pvatf-planner, проверяет другой агент. Он сверяет план с источником (ТК или код старого теста).
Задание: outputs/tasks/PLAN-REVIEW.md. Ответ: outputs/PLAN-REVIEW.md. Скрипт проверяет, что ответ - про эту версию плана
и в нём есть каждый шаг. Итог - строка reviewed в шапке плана с отпечатком: изменился план - нужна новая проверка.
Круги считает скрипт: 3 проверки с замечаниями - СТОП и вопрос человеку.
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tc_common as tcc  # noqa: E402
import code_read  # noqa: E402
from plan_build import table  # noqa: E402
from plan_state import approved_ok, plan_hash, sha  # noqa: E402

ROUNDS = 3
SKILL = Path(__file__).resolve().parent.parent
SELF = "python3 .gigacode/skills/pvatf-kit-autotest-plan/scripts/tc_plan.py"
STEPS, NOTES = ["Шаг", "Источник", "Итог"], ["№", "Кто исправляет", "Где", "Что не так", "Как должно быть", "Основание"]


def read(path):
    return Path(path).read_text(encoding="utf-8") if Path(path).is_file() else ""


def folder(key):
    return tcc.pp.autotest_dir(key, create=False)


def reviewed_ok(text):
    """Эту версию плана проверил другой агент (или принял человек). План, который человек уже подтвердил, проверки не ждёт."""
    m = re.search(r"(?m)^reviewed:\s*(?:ok|human)\s+(\w+)\s*$", text.split("\n---", 1)[0])
    return bool(m) and m.group(1) == plan_hash(text) or approved_ok(text)


def stamp(key, text):
    """Отпечаток того, что проверяет агент: план и разбор кода."""
    return plan_hash(text) + "-" + sha(read(folder(key) / "CODE.md"))[:4]


def rows(text, title, head):
    sect = re.search(r"(?ms)^## " + re.escape(title) + r"\s*\n(.*?)(?=^## |\Z)", text)
    found = []
    for line in (sect.group(1) if sect else "").splitlines():
        cells = [c.strip() for c in re.split(r"(?<!\\)\|", line.strip())[1:-1]]
        if cells and cells[0] != "нет" and not set("".join(cells)) <= set("-: ") and cells != head:
            found.append(cells)
    return found if sect else None


def remarks(key, who):
    """Принятые скриптом замечания к текущей версии плана, которые исправляет «план» или «разбор»."""
    text, answer = read(tcc.pp.plan_file(key, create=False)), read(folder(key) / "PLAN-REVIEW.md")
    if not text or not answer or reviewed_ok(text) or problems(key, text, answer):
        return []
    return [n[2] + ": " + n[3] + ". Нужно: " + n[4] + " [" + n[5] + "]" for n in rows(answer, "Замечания", NOTES) or [] if n[1] == who]


def problems(key, text, answer):
    """Ответ не по шаблону или про другую версию плана: [что не так]."""
    found = []
    if not re.search(r"(?m)^- Отпечаток:\s*" + stamp(key, text) + r"\s*$", answer):
        found.append("отпечаток не равен отпечатку этой версии плана")
    steps, notes = rows(answer, "Сверка шагов", STEPS), rows(answer, "Замечания", NOTES)
    if steps is None or notes is None:
        return found + ["нужны разделы «## Сверка шагов» и «## Замечания»"]
    found += ["колонок должно быть " + str(len(h)) + ": " + " | ".join(r)[:80] for rr, h in ((steps, STEPS), (notes, NOTES))
              for r in rr if len(r) != len(h)]
    if found:
        return found
    plan_steps = [r[0] for r in table(text, "2. Шаги")]
    seen = [r[0] for r in steps]
    if sorted(seen) != sorted(plan_steps):
        found.append("в «Сверке шагов» нужна 1 строка на каждый шаг плана: " + ", ".join(plan_steps))
    from_code = code_read.analysed(key)
    for r in steps:
        if r[2] not in ("ok", "замечание"):
            found.append("шаг " + r[0] + ": итог - «ok» или «замечание»")
        if from_code:
            found += ["шаг " + r[0] + ": " + b for b in code_read.places(r[1], code_read.known_files(key))[1]]
        elif r[1] in ("", "-"):
            found.append("шаг " + r[0] + ": назови место в источнике")
    for n in notes:
        if n[1] != "план" and not (n[1] == "разбор" and from_code):
            found.append("замечание " + n[0] + ": «Кто исправляет» - " + ("«план» или «разбор»" if from_code else "«план»"))
        if "" in n or "-" in n[2:]:
            found.append("замечание " + n[0] + ": заполни все колонки")
    if any(r[2] == "замечание" for r in steps) and not notes:
        found.append("у шага итог «замечание», а таблица замечаний пустая")
    return found


def set_reviewed(key, text, mark):
    line = "reviewed: " + mark + " " + plan_hash(text)
    text = re.sub(r"(?m)^reviewed:.*\n", "", text, count=1)
    text = re.sub(r"(?m)^(plan_status:[^\n]*)$", r"\1\n" + line, text, count=1)
    tcc.pp.plan_file(key, create=False).write_text(text, encoding="utf-8")


def task_path(key):
    return folder(key) / "tasks" / "PLAN-REVIEW.md"


def forget(key):
    if task_path(key).is_file():
        task_path(key).unlink()


def cmd_review(key):
    """Задание проверяющему. План сначала должен пройти validate."""
    plan = tcc.pp.plan_file(key, create=False)
    text = read(plan)
    if not re.search(r"(?m)^plan_status:\s*(planned|generating|assembled|checked)\s*$", text):
        print("НЕЛЬЗЯ: план не сошёлся - сначала tc_plan.py validate " + key)
        return 1
    if reviewed_ok(text):
        print("УЖЕ ПРОВЕРЕН: эта версия плана проверена - снова os_work.py next <имя изменения>")
        return 0
    path, answer = task_path(key), folder(key) / "PLAN-REVIEW.md"
    found = read(path)
    number = int((re.search(r"(?m)^- Круг: (\d+)", found) or [0, "0"])[1]) + 1
    bad = re.findall(r"(?m)^- ОШИБКА: (.+)$", read(path.with_name("PLAN-REVIEW-ERRORS.md")))
    if number > ROUNDS:
        import asked
        if asked.stop(key, "review") >= asked.STOPS:
            print(*asked.final_lines(key, "review", "принять план как есть"), sep="\n")
            print("«принять» -> " + SELF + " review-accept " + key)
        else:
            print("СТОП: " + str(ROUNDS) + " проверки плана не помогли. Покажи человеку строки ниже и спроси одной"
                  " строкой «План не прошёл проверку: принять как есть или как исправить?». Свой ответ не придумывай;"
                  " «принять» -> " + SELF + " review-accept " + key + "; исправление -> " + SELF + " task " + key
                  + " --add \"<ответ человека дословно>\" -> агент pvatf-planner")
        for n in rows(answer.read_text(encoding="utf-8") if answer.is_file() else "", "Замечания", NOTES) or []:
            print("ЗАМЕЧАНИЕ: " + " · ".join(n[2:]))
        for b in bad:
            print("ОШИБКА В ОТВЕТЕ АГЕНТА: " + b)
        return 1
    import plan_peers
    absolute = lambda p: Path(p).resolve().as_posix()
    lines = ["ЗАДАНИЕ для агента pvatf-plan-checker (файл пишет tc_plan.py review; руками не правится):", "",
             "- Проект: " + absolute("."), "- Круг: " + str(number), "- Отпечаток: " + stamp(key, text),
             "- План (только читать): " + absolute(plan), "- Шаги теста: " + absolute(folder(key) / "TC.md")]
    if code_read.analysed(key):
        source, test, _ = code_read.source_of(key)
        lines += ["- Источник: код старого теста " + absolute(source) + " · метод "
                  + (test["name"] + "() - строки " + str(test["first"]) + "-" + str(test["end"]) if test else "-"),
                  "- Имя файла в ссылках: " + code_read.show(source),
                  "- Разбор кода (места каждого шага): " + absolute(folder(key) / "CODE.md")]
    else:
        origin = re.search(r"(?m)^- Файл источника:\s*(.+?)\s*$", read(folder(key) / "TC.md"))
        path_of = Path(origin.group(1).split("#", 1)[0]) if origin else Path("-")
        lines.append("- Источник: тест-кейс " + (absolute(path_of) if path_of.exists() else absolute(folder(key) / "TC.md")))
    if (folder(key) / "ARTIFACTS.md").is_file():
        lines.append("- Опись артефактов: " + absolute(folder(key) / "ARTIFACTS.md"))
    lines += ["- Правила плана: " + absolute(SKILL / "references" / "design-rules.md"),
              "- Конспект документации: " + absolute(tcc.pp.root() / "doc-notes"),
              "- Методы из планов других тестов класса (кода ещё может не быть):"]
    lines += ["  - " + m for m in plan_peers.method_lines(key)] or ["  - нет"]
    import asked
    lines.append("- Решения по тесту (строка «человек» - решение человека: замечание против него не пиши;"
                 " строка «чат» - сверь с источником):")
    lines += ["  - " + d for d in asked.decisions(key)] or ["  - нет"]
    lines.append("- Твои прошлые замечания к этому плану (замечание, обратное прошлому, не пиши. Прошлое замечание неверно -"
                 " напиши это в «Основании» нового с местом источника):")
    lines += ["  - " + h for h in asked.history(key)] or ["  - нет"]
    lines.append("- Ответ записать в: " + absolute(answer))
    if bad:
        lines += ["- Исправь в прошлом ответе:"] + ["  - " + b for b in bad]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    if answer.is_file():
        answer.unlink()  # прошлый ответ - про другую версию плана
    print("ЗАДАНИЕ: " + code_read.show(path) + " · круг " + str(number) + " из " + str(ROUNDS))
    print("ПРОМПТ агенту pvatf-plan-checker (передай дословно, одной строкой, ничего не добавляя): Выполни задание из файла "
          + absolute(path) + " - прочитай его целиком и следуй ему дословно")
    return 0


def cmd_merge(key):
    text, answer = read(tcc.pp.plan_file(key, create=False)), read(folder(key) / "PLAN-REVIEW.md")
    if not answer:
        print("НЕТ ОТВЕТА АГЕНТА: сначала " + SELF + " review " + key + " и агент pvatf-plan-checker")
        return 1
    bad, errors = problems(key, text, answer), task_path(key).with_name("PLAN-REVIEW-ERRORS.md")
    if bad:
        errors.parent.mkdir(parents=True, exist_ok=True)
        errors.write_text("".join("- ОШИБКА: " + b + "\n" for b in bad), encoding="utf-8")
        for b in bad:
            print("ОШИБКА: " + b)
        print("НУЖНО: ответ не принят - " + SELF + " review " + key + " -> агент pvatf-plan-checker -> " + SELF + " review-merge " + key)
        return 1
    if errors.is_file():
        errors.unlink()
    notes = rows(answer, "Замечания", NOTES)
    if not notes:
        set_reviewed(key, text, "ok")
        forget(key)
        import asked
        asked.clear(key, "review")
        print("ИТОГ: план проверен, замечаний нет · шагов " + str(len(rows(answer, "Сверка шагов", STEPS))))
        return 0
    import asked
    asked.remember(key, int((re.search(r"(?m)^- Круг: (\d+)", read(task_path(key))) or [0, "0"])[1]), notes)
    for n in notes:
        print("ЗАМЕЧАНИЕ: " + " · ".join(n))
    print("ИТОГ: план проверен, замечаний " + str(len(notes)))
    print("НУЖНО: снова os_work.py design <имя изменения> - скрипт скажет, кто исправляет")
    return 0


def cmd_accept(key):
    """Человек принял план с замечаниями проверяющего."""
    text = read(tcc.pp.plan_file(key, create=False))
    if not re.search(r"(?m)^plan_status:\s*(planned|generating|assembled|checked)\s*$", text):
        print("НЕЛЬЗЯ: план не сошёлся - сначала tc_plan.py validate " + key)
        return 1
    set_reviewed(key, text, "human")
    forget(key)
    import asked
    asked.clear(key, "review")
    print("ПРИНЯТО: человек принял план " + key + " с замечаниями проверки")
    return 0


def next_need(key):
    """Что нужно плану, который сошёлся: строка НУЖНО или пусто, если план проверен."""
    text = read(tcc.pp.plan_file(key, create=False))
    if reviewed_ok(text):
        return ""
    if remarks(key, "разбор"):
        return ("НУЖНО: разбор кода - " + code_read.SELF + " task " + key + " -> агент pvatf-code-analyst -> "
                + code_read.SELF + " merge " + key + ", потом снова")
    if remarks(key, "план"):
        return "НУЖНО: правка плана - " + SELF + " task " + key + " -> агент pvatf-planner, потом снова"
    return ("НУЖНО: проверка плана - " + SELF + " review " + key + " -> агент pvatf-plan-checker -> " + SELF
            + " review-merge " + key + ", потом снова")

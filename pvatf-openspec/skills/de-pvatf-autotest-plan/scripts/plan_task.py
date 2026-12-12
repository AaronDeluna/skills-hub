#!/usr/bin/env python3
"""Задание агенту pvatf-planner на заполнение плана. Команда - tc_plan.py task.

Агент правит только design.md и только строки из задания. Что править, решает validate (строки ПРОБЛЕМА), не модель.
Круги считает скрипт: 3 задания подряд без результата - СТОП и вопрос человеку.
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tc_common as tcc  # noqa: E402
from plan_build import table  # noqa: E402

SKILL = Path(__file__).resolve().parent.parent
ROUNDS = 3
# шаги ТК: тип, группа, технология - их правят до знакомства с технологиями (от них зависят метки)
STEP_PROBLEM = re.compile(r"^шаг [\d.]+: (тип или группа UNKNOWN|уверенность LOW)")
# эти строки закрывает команда или другой агент, планировщику они не нужны
NOT_PLANNER = ("package «", "test_file не лежит", "архитектура тестов не выбрана", "разбор артефактов не закончен", "ТК изменён",
               "tc_status FAIL", "class «")
NOT_PLANNER_PARTS = ("в пути «-» - пакет не был известен", "нет файла справки", "запрос без связи с описью")


def for_planner(problems, only_steps=False):
    """Строки ПРОБЛЕМА, которые закрывает правка design.md. only_steps - только тип, группа и технология шагов."""
    if only_steps:
        return [p for p in problems if STEP_PROBLEM.match(p)]
    return [p for p in problems if not p.startswith(NOT_PLANNER) and not any(x in p for x in NOT_PLANNER_PARTS)]


def task_path(key, only_steps):
    return tcc.pp.autotest_dir(key, create=False) / "tasks" / ("PLAN-STEPS.md" if only_steps else "PLAN.md")


def round_of(path):
    m = re.search(r"(?m)^- Круг: (\d+)", path.read_text(encoding="utf-8")) if path.is_file() else None
    return int(m.group(1)) if m else 0


def forget(key):
    """План сошёлся - следующее задание начинается с первого круга."""
    for only_steps in (True, False):
        path = task_path(key, only_steps)
        if path.is_file():
            path.unlink()


def labels(text):
    found = []
    for row in table(text, "3. Порядок генерации"):
        for label in re.split(r"[,\s]+", row[4] if len(row) >= 5 else ""):
            if label and label != "-" and label not in found:
                found.append(label)
    return found


def write_task(key, problems, adds, only_steps, facts=(), remarks=()):
    """adds - слова человека (счёт заново, только ответ на вопрос скрипта), facts - ответ документации (счёт идёт дальше)."""
    plan = tcc.pp.plan_file(key, create=False)
    if not plan.is_file():
        print("НЕТ ПЛАНА: сначала tc_plan.py build " + key)
        return 2
    lines = for_planner(problems, only_steps) + ["замечание проверки · " + r for r in remarks if not only_steps]
    if not lines and not adds:
        print("ЗАДАНИЕ НЕ НУЖНО: строк для pvatf-planner нет - снова os_work.py design <имя изменения>")
        return 1
    path = task_path(key, only_steps)
    import asked
    import plan_review
    # счёт кругов заново - только ответ на вопрос скрипта (СТОП плана или проверки); свои слова агента счёт не сбрасывают
    plan_answer, review_answer = adds and asked.answered(key, "plan"), adds and asked.answered(key, "review")
    number = 1 if plan_answer or review_answer else round_of(path) + 1
    if review_answer:
        plan_review.forget(key)  # ответ на СТОП проверки - проверка плана тоже с первого круга
    if adds:
        asked.decide(key, "review" if review_answer else "plan", adds, plan_answer or review_answer)
    if adds and not (plan_answer or review_answer):
        print("СЛОВА ДОБАВЛЕНЫ: вопроса скрипта не было - счёт кругов идёт дальше. В --add - только ответ человека дословно;"
              " замечания проверки и ошибки скрипт передаёт агенту сам")
    if number > ROUNDS:
        if asked.stop(key, "plan") >= asked.STOPS:
            print(*asked.final_lines(key, "plan"), sep="\n")
        else:
            print("СТОП: " + str(ROUNDS) + " задания агенту pvatf-planner не помогли. Покажи человеку строки ПРОБЛЕМА и спроси"
                  " одной строкой «План не сошёлся: как исправить?». Свой ответ не придумывай;"
                  " ответ человека -> tc_plan.py task " + key + " --add \"<ответ дословно>\"")
        for line in lines:
            print("ПРОБЛЕМА: " + line)
        return 1
    root, refs = Path(".").resolve(), SKILL / "references"
    absolute = lambda p: str((root / p) if not Path(p).is_absolute() else p).replace("\\", "/")
    folder, text = tcc.pp.autotest_dir(key, create=False), plan.read_text(encoding="utf-8")
    out = ["ЗАДАНИЕ для агента pvatf-planner (файл пишет tc_plan.py task; руками не правится):", "",
           "- Проект: " + absolute("."), "- Круг: " + str(number),
           "- План (правишь только его): " + absolute(plan), "- Тест-кейс: " + absolute(folder / "TC.md")]
    if (folder / "ARTIFACTS.md").is_file():
        out.append("- Опись артефактов: " + absolute(folder / "ARTIFACTS.md"))
    out.append("- Правила типов, групп и констант: " + absolute(refs / "classify.md"))
    if not only_steps:
        out.append("- Правила разделов 11-14а: " + absolute(refs / "design-rules.md"))
        out.append("- Раскладка кода и настройки: " + absolute(refs / "code-layout.md"))
        docs = [tcc.pp.root() / "doc-notes" / (x + ".md") for x in ["common", "env"] + labels(text)]
        examples = [tcc.pp.root() / "examples" / (x + ".md") for x in labels(text)]
        out.append("- Конспект документации: " + (", ".join(absolute(p) for p in docs if p.is_file()) or "нет"))
        out.append("- Образцы проекта-примера: " + (", ".join(absolute(p) for p in examples if p.is_file()) or "нет"))
        out.append("- Классы проекта: раздел 6 плана (открой файл класса, если план его дополняет)")
        if tcc.pp.peers(key):
            import plan_peers
            out.append("- Методы из планов других тестов класса (кода ещё может не быть; готовый метод вызывай, а не пиши заново):")
            out += ["  - " + m for m in plan_peers.method_lines(key)] or ["  - нет"]
    out.append("- Исправь строки (каждая строка - одно место плана):")
    out += ["  " + str(i) + ". " + p for i, p in enumerate(lines, 1)] or ["  нет"]
    if facts:
        out.append("- Ответ документации:")
        out += ["  - " + f for f in facts]
    if adds:
        out.append("- Слова человека (дословно, они главнее твоего решения):" if plan_answer or review_answer
                   else "- Слова из чата без вопроса скрипта (сверь с источником; против источника - не меняй план, пиши вопрос человеку):")
        out += ["  - " + a for a in adds]
    if asked.decisions(key):
        out.append("- Решения по тесту (строка «человек» главнее замечаний проверки; план не должен им противоречить):")
        out += ["  - " + d for d in asked.decisions(key)]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(out) + "\n", encoding="utf-8")
    print("ЗАДАНИЕ: " + str(path).replace("\\", "/") + " · круг " + str(number) + " из " + str(ROUNDS) + " · строк " + str(len(lines)))
    print("ПРОМПТ агенту pvatf-planner (передай дословно, одной строкой, ничего не добавляя): Выполни задание из файла "
          + absolute(path) + " - прочитай его целиком и следуй ему дословно")
    return 0

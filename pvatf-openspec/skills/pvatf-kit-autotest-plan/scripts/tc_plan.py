#!/usr/bin/env python3
"""План генерации автотеста по тест-кейсу (скилл pvatf-kit-autotest-plan). Запуск из корня проекта:

  python3 <скилл>/scripts/tc_plan.py build <ключ ТК> [--force]  - черновик плана design.md (plan_status: draft)
  python3 <скилл>/scripts/tc_plan.py validate <ключ ТК>         - проверка плана; всё сошлось -> plan_status: planned
  python3 <скилл>/scripts/tc_plan.py style <ключ ТК> <steps|flow> - записать архитектуру тестов проекта (ответ человека)
  python3 <скилл>/scripts/tc_plan.py package <ключ ТК> <пакет>  - пакет тестов в шапку и пути плана (пакет не определился)
  python3 <скилл>/scripts/tc_plan.py rename <ключ ТК> <Имя>Test  - новое имя тест-класса (имя занято классом человека)
  python3 <скилл>/scripts/tc_plan.py task <ключ ТК> [--steps] [--add "<слова человека>"] - задание агенту pvatf-planner
  python3 <скилл>/scripts/tc_plan.py review <ключ ТК>           - задание агенту pvatf-plan-checker (проверка плана)
  python3 <скилл>/scripts/tc_plan.py review-merge <ключ ТК>     - принять ответ проверяющего
  python3 <скилл>/scripts/tc_plan.py review-accept <ключ ТК>    - человек принял план с замечаниями
  python3 <скилл>/scripts/tc_plan.py approve <ключ ТК>          - человек подтвердил разделы 11-16 -> approved: yes

build: шаги TC.md делятся на подшаги (два действия в одном шаге), каждому - тип, группа,
технология, уверенность, связь данных; шаги группируются в шаги генерации G-n; константы из
данных и ожидаемых результатов - в матрицу с источником хранения; классы проекта по
технологиям - в индекс для переиспользования. Читает ENV.json (паспорт проекта), если есть.
Существующий план со статусом не draft не перезаписывает без --force.
Опись артефактов ARTIFACTS.md (artifacts.py): служебные шаги - тип SERVICE (кода нет), связи шагов с
запросами - раздел 9, значения из выборки - раздел 10 (в тесте - переменная шага-источника, не литерал).
Архитектура тестов (steps - классы шагов, flow - FlowRunner): ответ человека (style, файл
openspec/pvatf/env/STYLE.md или ENV-INIT.md) или код проекта (ENV.json).
validate: нет UNKNOWN в шагах, каждый шаг в G, у каждой G есть справка, у констант есть источник,
имя класса и пакет - допустимые имена Java, tc_status не FAIL, архитектура steps или flow, разбор
артефактов закончен, у каждого запроса и SQL есть строка в разделе 9; разделы 11-14 (файлы, методы шагов,
проверки, настройки) заполнены без ЗАПОЛНИТЬ и сходятся друг с другом и с разделами 2-5 (references/design-rules.md);
сошлось -> validate пишет разделы 15 (привязка шагов ТК к коду) и 16 (планируемые изменения по файлам).
Генерация - только по плану, который человек подтвердил (approve -> approved: yes); validate сбрасывает approved.
Python 3.8+, только стандартная библиотека. Код выхода: 0 - выполнено, 1 - план не сошёлся или
ТК FAIL, 2 - неверные аргументы или нет TC.md.
"""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tc_common as tcc  # noqa: E402
import frame_versions  # noqa: E402 - копия shared/scripts
import artifacts as art  # noqa: E402
from plan_common import *  # noqa: E402,F401,F403 - функции по этапам; здесь только команды
from plan_steps import *  # noqa: E402,F401,F403 - функции по этапам; здесь только команды
from plan_build import *  # noqa: E402,F401,F403 - функции по этапам; здесь только команды
from plan_state import *  # noqa: E402,F401,F403 - функции по этапам; здесь только команды
from plan_checks import *  # noqa: E402,F401,F403 - функции по этапам; здесь только команды
from plan_task import *  # noqa: E402,F401,F403
import plan_review  # noqa: E402
from plan_approve import *  # noqa: E402,F401,F403 - функции по этапам; здесь только команды


def planner_task(key, adds, only_steps, facts):
    """Задание pvatf-planner: строки ПРОБЛЕМА берёт из validate, список правок модель не составляет."""
    import contextlib
    import io
    said = io.StringIO()
    with contextlib.redirect_stdout(said):
        validate(key)
    problems = [l[len("ПРОБЛЕМА: "):] for l in said.getvalue().splitlines() if l.startswith("ПРОБЛЕМА: ")]
    return write_task(key, problems, adds, only_steps, facts, plan_review.remarks(key, "план"))


def main(args):
    if len(args) < 2 or args[0] not in ("build", "validate", "style", "approve", "package", "rename", "task",
                                           "review", "review-merge", "review-accept"):
        print("Использование: tc_plan.py build <ключ ТК> [--force] | validate <ключ ТК> | style <ключ ТК> <steps|flow>"
              " | task <ключ ТК> [--steps] [--add \"<слова человека>\"] [--note \"<ответ документации>\"] | review | review-merge | review-accept <ключ ТК> | approve <ключ ТК> | package <ключ ТК> <пакет тестов> | rename <ключ ТК> <Имя>Test")
        return 2
    if args[0] == "task":
        return planner_task(args[1], [b for a, b in zip(args, args[1:]) if a == "--add"], "--steps" in args,
                            [b for a, b in zip(args, args[1:]) if a == "--note"])
    if args[0] == "rename":
        return rename_class(args[1], args[2] if len(args) > 2 else "")
    if args[0] == "package":
        return set_package(args[1], args[2] if len(args) > 2 else "")
    if args[0] == "approve":
        return approve(args[1], "--class" in args)
    if args[0].startswith("review"):
        return {"review": plan_review.cmd_review, "review-merge": plan_review.cmd_merge,
                "review-accept": plan_review.cmd_accept}[args[0]](args[1])
    if args[0] == "style":
        return set_style(args[1], args[2] if len(args) > 2 else "")
    return build(args[1], "--force" in args) if args[0] == "build" else validate(args[1])


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv[1:]))

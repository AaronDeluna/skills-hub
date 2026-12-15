#!/usr/bin/env python3
"""Инструменты генерации автотеста по плану (скилл pvatf-kit-autotest-gen). Запуск из корня проекта:

  python3 <скилл>/scripts/at_tools.py rules <ключ ТК>              - правила кода и конспект в rules-now.md, docs-now.md
  python3 <скилл>/scripts/at_tools.py next <ключ ТК>               - задание агенту pvatf-generator на следующий G
  python3 <скилл>/scripts/at_tools.py mark <ключ ТК> <G-n> <статус> - статус G в плане: ok / stub / blocked / todo
  python3 <скилл>/scripts/at_tools.py compile <ключ ТК> <G-n>      - компиляция после G (mvn -q test-compile из ENV.json)
  python3 <скилл>/scripts/at_tools.py review <ключ ТК> <G-n|all|layer> - задание агенту: pvatf-reviewer - ревью кода G или всего
                                                                     теста; layer - pvatf-step-reviewer, ревью слоя шагов после all
  python3 <скилл>/scripts/at_tools.py review-merge <ключ ТК> <G-n|all|layer>  - принять ответ ревью: находки -> G в todo с ИСПРАВЬ
  python3 <скилл>/scripts/at_tools.py review-accept <ключ ТК> <G-n|all|layer> - человек принял код как есть после СТОП ревью
  python3 <скилл>/scripts/at_tools.py assemble <ключ ТК> [--force] - собрать тест-класс из фрагментов
  python3 <скилл>/scripts/at_tools.py accept <ключ ТК>             - человек дописал заглушки: G stub -> manual
  python3 <скилл>/scripts/at_tools.py check <ключ ТК> [--no-compile] - самопроверка кода, покрытие шагов, компиляция
  python3 <скилл>/scripts/at_tools.py run <ключ ТК> [--dry-run | --report-only] - запуск тест-класса, разбор отчёта JUnit
  python3 <скилл>/scripts/at_tools.py summary <ключ ТК>           - итог генерации по шаблону SKILL.md (из файлов изменения)

run: команда - из команды компиляции ENV.json (Maven: test -Dtest=<класс>, Gradle: test --tests <класс>),
таймаут 540 секунд; падения делит на СТЕНД (сеть, доступ), ПРОВЕРКА (ассерты), КОД (остальное);
--dry-run - только печать команды, --report-only - разобрать отчёт прогона, который запускал человек.
Пишет RUN.md, run.log и run_status в шапку плана (design.md изменения).

Файлы - в openspec/changes/<имя>/: design.md (план), outputs/: fragments/G-<n>.md (фрагменты от
агента), rules-now.md, docs-now.md, CHECK.md (итог проверки). Повторный запуск любой команды
ничего не ломает: assemble переписывает только файл, который сам создал (есть строка-метка) и
который после сборки не правили руками (отпечаток assembled в шапке плана).
Python 3.8+, только стандартная библиотека. Код выхода: 0 - выполнено / чисто, 1 - есть
находки или нечего делать, 2 - неверные аргументы или нет файлов.
"""
import re
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from java_checks import CHECKS, TEST_ONLY, TRUNCATED, compile_project, scan  # noqa: E402 - общий модуль набора
import pvatf_paths as pp  # noqa: E402 - копия shared/scripts
from at_common import *  # noqa: E402,F401,F403 - функции по этапам; здесь только команды
from at_tasks import *  # noqa: E402,F401,F403 - функции по этапам; здесь только команды
from at_assemble import *  # noqa: E402,F401,F403 - функции по этапам; здесь только команды
from at_check import *  # noqa: E402,F401,F403 - функции по этапам; здесь только команды
from at_run import *  # noqa: E402,F401,F403 - функции по этапам; здесь только команды
import at_review  # noqa: E402 - ревью кода агентом pvatf-reviewer


def main(args):
    if len(args) < 2 or args[0] not in ("rules", "next", "mark", "compile", "assemble", "accept", "check", "run", "summary",
                                                 "review", "review-merge", "review-accept"):
        print("Использование: at_tools.py rules|next|assemble|accept|check|run|summary <ключ ТК> | mark <ключ ТК> <G-n> <статус>"
              " | compile <ключ ТК> <G-n> | review|review-merge|review-accept <ключ ТК> <G-n|all|layer>")
        return 2
    if args[0] == "compile":
        return cmd_compile(args[1], args[2]) if len(args) >= 3 else fail("compile <ключ ТК> <G-n>")
    if args[0] == "mark":
        return cmd_mark(args[1], args[2], args[3]) if len(args) >= 4 else fail("mark <ключ ТК> <G-n> <статус>")
    if args[0] in ("review", "review-merge", "review-accept"):
        if len(args) < 3 or not (args[2] in ("all", "layer") or args[2].startswith("G-")):
            return fail(args[0] + " <ключ ТК> <G-n|all|layer>")
        return {"review": at_review.cmd_review, "review-merge": at_review.cmd_merge,
                "review-accept": at_review.cmd_accept}[args[0]](args[1], args[2])
    if args[0] == "check":
        return cmd_check(args[1], "--no-compile" not in args)
    if args[0] == "run":
        return cmd_run(args[1], args[2:])
    if args[0] == "assemble":
        return cmd_assemble(args[1], "--force" in args)
    if args[0] == "next":
        adds = [args[i + 1] for i, a in enumerate(args[:-1]) if a == "--add"]
        if args.count("--add") != len(adds) or any(not a.strip() for a in adds):
            return fail("next <ключ ТК> [--add \"<строка>\"]...")
        return cmd_next(args[1], adds)
    return {"rules": cmd_rules, "accept": cmd_accept, "summary": cmd_summary}[args[0]](args[1])


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv[1:]))

#!/usr/bin/env python3
"""Помощник workflow pvatf (скилл orchestrator). Запуск из корня проекта:

  python3 <каталог скилла>/scripts/wf_state.py root         - абсолютный путь к корню проекта
  python3 <каталог скилла>/scripts/wf_state.py fingerprint  - отпечаток файлов процесса (.gigacode/data/, без tmp/)
  python3 <каталог скилла>/scripts/wf_state.py ask <аргумент workflow> [--request <просьба в %-кодировке>]
                                                            - запомнить: workflow ждёт ответа человека
  python3 <каталог скилла>/scripts/wf_state.py pending      - ждёт ли workflow ответа, с каким аргументом его продолжить
                                                              и какой была исходная просьба (строка ПРОСЬБА:)
  python3 <каталог скилла>/scripts/wf_state.py clear        - снять ожидание и ответы (WF-QUESTION.json, WF-ANSWERS.md)
  python3 <каталог скилла>/scripts/wf_state.py clear-question - снять только ожидание, ответы оставить
  python3 <каталог скилла>/scripts/wf_state.py models       - модели под роли из .gigacode/workflows/models.json (JSON; нет файла - {})

Workflow сам не читает файлы: команды за него запускает агент pvatf-runner. Отпечаток нужен,
чтобы workflow заметил, что действие повторилось, а файлы процесса не изменились (нет прогресса).
Печатает одну строку. Python 3.8+, только стандартная библиотека.
Код выхода: 0 - выполнено, 2 - неверные аргументы.
"""
import hashlib
import json
import sys
from pathlib import Path
from urllib.parse import unquote

DATA = Path(".gigacode") / "data"
QUESTION = DATA / "WF-QUESTION.json"
ANSWERS = DATA / "WF-ANSWERS.md"
MODELS = Path(".gigacode") / "workflows" / "models.json"


def fingerprint():
    digest = hashlib.sha1()
    if DATA.is_dir():
        for path in sorted(p for p in DATA.rglob("*") if p.is_file()):
            parts = path.relative_to(DATA).parts
            if "tmp" in parts or path.suffix == ".pyc" or path == QUESTION:
                continue
            digest.update(path.relative_to(DATA).as_posix().encode("utf-8"))
            digest.update(b"\0")
            digest.update(path.read_bytes())
            digest.update(b"\0")
    return digest.hexdigest()


def main(args):
    if args == ["root"]:
        print(Path.cwd().resolve().as_posix())
        return 0
    if args == ["fingerprint"]:
        print("ОТПЕЧАТОК: " + fingerprint())
        return 0
    if args and args[0] == "ask":
        rest = args[1:]
        request = ""
        if "--request" in rest:
            i = rest.index("--request")
            request = unquote(" ".join(rest[i + 1:]))
            rest = rest[:i]
        DATA.mkdir(parents=True, exist_ok=True)
        QUESTION.write_text(json.dumps({"arg": " ".join(rest), "request": request}, ensure_ascii=False) + "\n", encoding="utf-8")
        print("ЖДЁТ ОТВЕТА: " + " ".join(rest))
        return 0
    if args == ["models"]:
        try:
            data = json.loads(MODELS.read_text(encoding="utf-8")) if MODELS.is_file() else {}
        except ValueError:
            data = {}
        if not isinstance(data, dict):
            data = {}
        print(json.dumps({k: v for k, v in data.items() if isinstance(k, str) and isinstance(v, str)}, ensure_ascii=False))
        return 0
    if args == ["pending"]:
        if not QUESTION.is_file():
            print("ВОПРОСА НЕТ")
            return 0
        try:
            data = json.loads(QUESTION.read_text(encoding="utf-8"))
        except ValueError:
            data = {}
        print("ВОПРОС ЖДЁТ ОТВЕТА: arg=" + str(data.get("arg", "")))
        print("ПРОСЬБА: " + " ".join(str(data.get("request", "")).split()))
        return 0
    if args == ["clear"]:
        for path in (QUESTION, ANSWERS):
            if path.is_file():
                path.unlink()
        print("ОЖИДАНИЕ СНЯТО")
        return 0
    if args == ["clear-question"]:
        if QUESTION.is_file():
            QUESTION.unlink()
        print("ВОПРОС СНЯТ")
        return 0
    print("Использование: wf_state.py root | fingerprint | ask <аргумент> [--request <просьба>] | pending | clear | clear-question | models")
    return 2


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv[1:]))

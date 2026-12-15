#!/usr/bin/env python3
"""Вопросы скрипта человеку и СТОП по одному тесту. Файл: outputs/tasks/ASKED.md, руками не правится.

Счёт кругов агента начинается снова только после ответа на вопрос, который задал скрипт (СТОП или «Не нашёл код»).
`--add` без такого вопроса слова передаёт, а счёт кругов идёт дальше: свои слова агента не обходят потолок.
Третий СТОП одного этапа - окончательный: `--add` счёт больше не сбрасывает, решает человек (исключить тест или принять).
Этапы: code - разбор кода, plan - план, review - проверка плана.
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pvatf_paths as pp  # noqa: E402 - копия shared/scripts

STOPS = 3  # третий СТОП этапа - окончательный
NAMES = {"code": "разбор кода", "plan": "план", "review": "проверка плана"}


def path(key):
    return pp.autotest_dir(key, create=False) / "tasks" / "ASKED.md"


def load(key):
    text = path(key).read_text(encoding="utf-8") if path(key).is_file() else ""
    return {m.group(1): m.group(2) for m in re.finditer(r"(?m)^- ([\w ]+): (.*)$", text)}


def save(key, data):
    if not data:
        if path(key).is_file():
            path(key).unlink()
        return
    path(key).parent.mkdir(parents=True, exist_ok=True)
    path(key).write_text("".join("- " + k + ": " + data[k] + "\n" for k in sorted(data)), encoding="utf-8")


def ask(key, who, text):
    """Скрипт задал вопрос человеку. Ответ через --add начнёт счёт кругов этапа снова."""
    data = load(key)
    data["вопрос " + who] = text
    save(key, data)


def stop(key, who):
    """Скрипт напечатал СТОП этапа. Номер этого СТОП (повтор той же команды до ответа - тот же номер)."""
    data = load(key)
    number = int(data.get("стопов " + who, "0"))
    if "вопрос " + who not in data and number < STOPS:
        number += 1
        data["стопов " + who] = str(number)
        if number < STOPS:
            data["вопрос " + who] = "СТОП " + str(number)
        save(key, data)
    return number


def final(key, who):
    return int(load(key).get("стопов " + who, "0")) >= STOPS


def answered(key, who):
    """Есть вопрос скрипта без ответа: ответ получен, вопрос закрыт. Иначе False."""
    data = load(key)
    if "вопрос " + who not in data:
        return False
    del data["вопрос " + who]
    save(key, data)
    return True


def asked(key, who):
    return load(key).get("вопрос " + who, "")


def clear(key, who):
    """Этап сошёлся: вопросы и СТОП этапа забыты."""
    data = load(key)
    for name in ("вопрос " + who, "стопов " + who):
        data.pop(name, None)
    save(key, data)


def final_lines(key, who, extra=""):
    """Окончательный СТОП: --add счёт не сбрасывает, человек решает судьбу теста."""
    return ["СТОП ОКОНЧАТЕЛЬНЫЙ: этап «" + NAMES[who] + "» теста " + key + " не сошёлся после " + str(STOPS)
            + " ответов человека. --add счёт кругов больше не сбрасывает. Свои правки не пиши, агента не запускай."
            " Покажи человеку строки ниже и спроси одной строкой «Тест " + key + ": " + NAMES[who]
            + " не сходится. Исключить тест" + (" или " + extra if extra else "") + "?»;"
            " исключить -> команда из строки «ИСКЛЮЧИТЬ ТЕСТ» вывода os_work.py design (тест класса) или остановись (один тест)"]


# ---------- решения человека и прошлые замечания: их видят планировщик и проверяющий ----------

def decisions_path(key):
    return pp.autotest_dir(key, create=False) / "DECISIONS.md"


def decide(key, who, words, human):
    """Слова из --add в файл решений теста. human - ответ на вопрос скрипта, иначе слова из чата без вопроса."""
    path = decisions_path(key)
    text = path.read_text(encoding="utf-8") if path.is_file() else "# Решения по тесту " + key + "\n\nПишет скрипт, руками не правится.\n\n"
    for w in words:
        line = "- " + ("человек" if human else "чат") + " · " + NAMES[who] + ": " + " ".join(w.split()) + "\n"
        if line not in text:
            text += line
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def decisions(key):
    path = decisions_path(key)
    return re.findall(r"(?m)^- ((?:человек|чат) · .+)$", path.read_text(encoding="utf-8")) if path.is_file() else []


def history_path(key):
    return pp.autotest_dir(key, create=False) / "PLAN-REVIEW-HISTORY.md"


def remember(key, number, notes):
    """Замечания проверяющего этого круга - в историю теста."""
    path = history_path(key)
    text = path.read_text(encoding="utf-8") if path.is_file() else "# Замечания проверки плана " + key + "\n\nПишет скрипт.\n\n"
    text += "".join("- круг " + str(number) + " · " + " · ".join(" ".join(c.split()) for c in n[2:5]) + "\n" for n in notes)
    path.write_text(text, encoding="utf-8")


def history(key, last=20):
    path = history_path(key)
    return re.findall(r"(?m)^- (круг .+)$", path.read_text(encoding="utf-8"))[-last:] if path.is_file() else []

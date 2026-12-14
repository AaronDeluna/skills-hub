#!/usr/bin/env python3
"""Ревью кода автотеста агентом pvatf-reviewer. Команды - at_tools.py review, review-merge, review-accept.

Код G пишет pvatf-generator, проверяет другой агент: весь тест после чистого check (plan_status checked).
Задание: review/TASK.md. Ответ агента: review/answer.md. Состояние: review/state.md (отпечаток кода, итог, круг).
Все находки - в REVIEW.md со статусом. Находка уходит в fix/<G-n>.md: её исправляет pvatf-generator в задании
своего G (раздел ИСПРАВЬ). После 3 кругов, для «ПЛАН» или места вне кода агента - «решить человеку»
в разделе 7 плана. Неверный ответ агента и устаревший результат не дают plan_status reviewed.
"""
import hashlib
import re
from pathlib import Path

import at_tools as at  # noqa: E402 - общие функции скилла

KIT_MODE = "interactive"
ROUNDS = 3
STEPS = ["Шаг", "Источник", "Код", "Итог"]
FINDS = ["№", "Правило", "Где", "Что сейчас", "Как должно быть", "Основание"]
RULE = re.compile(r"^(MR-\d+а?|ИСТОЧНИК|ДОГОВОР|ПЛАН)$")
VERDICTS = ("ok", "находка", "заглушка")
WHERE = re.compile(r"^`?([^`\r\n]+?):(\d+)(?:-(\d+))?`?$")
REVIEW_HEAD = ["№", "Круг", "Правило", "Где", "Что сейчас", "Как должно быть", "Основание", "Статус"]
STEP_MARK = re.compile(r"^\s*//\s*Шаг\s+([0-9]+(?:\.[0-9]+)?)\s*:")
TOOL = "python3 .gigacode/skills/autotest-gen/scripts/at_tools.py"
PASSED = ("ok", "принято человеком", "решить человеку", "не нужно")


def path_of(key, name):
    return at.folder(key) / "review" / name


def log_path(key):
    return at.folder(key) / "REVIEW.md"


def fix_path(key, gid):
    return at.folder(key) / "fix" / (gid + ".md")


def show(path):
    return str(path).replace("\\", "/")


def sha(text):
    return hashlib.sha1(text.replace("\r\n", "\n").encode("utf-8")).hexdigest()[:12]


# ---------- какой код смотрит ревью ----------

def gens(text):
    return [g for g in at.section_rows(text, "3. Порядок генерации") if len(g) >= 8]


def generated(text):
    """G, код которых писал агент (статус ok): только их смотрит ревью."""
    return [g[0] for g in gens(text) if g[7] == "ok"]


def step_files(key, text):
    """Файлы шагов из фрагментов G со статусом ok: {путь: [G]}."""
    files = {}
    for gid in generated(text):
        frag = at.fragment(at.folder(key) / "fragments" / (gid + ".md"))
        for item in at.fragment_sources(frag["files"]):
            if Path(item).is_file():
                files.setdefault(item, []).append(gid)
    return files


def code(key, text, head):
    """Код на ревью: тест-класс (его собрал assemble) и файлы шагов из фрагментов."""
    target = head.get("test_file", "-")
    return ([target] if Path(target).is_file() else []) + sorted(step_files(key, text))


STEP_LINE = re.compile(r"(?m)^[ \t]*//[ \t]*Шаг[ \t]+[\w.]+[ \t]*:.*\n?")
# метки блока autotest-gen: их тоже убирает done
MARK_LINE = re.compile(r"(?m)^[ \t]*//[ \t]*(?:Сгенерировано autotest-gen по тест-кейсу|Конец теста autotest-gen) .*\n?")


def stamp(key, text, head):
    """Отпечаток кода теста. Строки «// Шаг <n>:» и метки autotest-gen не входят: их убирает done, код от этого не меняется.
    В общем классе - только код своего теста (at_tools.own_code): тест, дописанный соседом, отпечаток не меняет."""
    target = head.get("test_file", "-")
    return sha("\n".join(p + "\n" + MARK_LINE.sub("", STEP_LINE.sub("", at.own_code(key, text, head) if p == target else at.read(p)))
                         for p in code(key, text, head)))


# ---------- состояние ----------

def load_state(key):
    return dict(re.findall(r"(?m)^- (Отпечаток|Итог|Круг):\s*(.*)$", at.read(path_of(key, "state.md"))))


def save_state(key, fp, verdict, number):
    path = path_of(key, "state.md")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("# Ревью теста\n\nПишет скрипт, руками не правится.\n\n- Отпечаток: " + fp + "\n- Итог: " + verdict
                    + "\n- Круг: " + str(number) + "\n", encoding="utf-8")


def reviewed_ok(key, text=None, head=None):
    """Ревью этого кода пройдено: итог из PASSED и отпечаток совпадает с кодом сейчас."""
    if text is None:
        _, text, head = at.plan(key)
        if text is None:
            return False
    state = load_state(key)
    return state.get("Итог") in PASSED and state.get("Отпечаток") == stamp(key, text, head)


def set_reviewed(key, what):
    path, text, head = at.plan(key)
    path.write_text(at.journal(at.set_head(text, "plan_status", "reviewed"), what), encoding="utf-8")
    print("plan_status: reviewed")


def drop_fixes(key):
    for fix in (at.folder(key) / "fix").glob("G-*.md") if (at.folder(key) / "fix").is_dir() else []:
        fix.unlink()


# ---------- журнал находок REVIEW.md ----------

def log_rows(key):
    rows = []
    for line in at.read(log_path(key)).splitlines():
        cells = [c.strip() for c in re.split(r"(?<!\\)\|", line.strip())[1:-1]]
        if len(cells) == len(REVIEW_HEAD) and cells != REVIEW_HEAD and not set("".join(cells)) <= set("-: "):
            rows.append(cells)
    return rows


def save_log(key, rows):
    text = ("# Ревью кода " + key + "\n\nПишет скрипт, руками не правится. Статус: открыта -> исправлена (следующее ревью"
            " без находок), принята человеком или решить человеку.\n\n| " + " | ".join(REVIEW_HEAD) + " |\n|"
            + "|".join("---" for _ in REVIEW_HEAD) + "|\n")
    text += "".join("| " + " | ".join(r) + " |\n" for r in rows)
    log_path(key).write_text(text, encoding="utf-8")


def close_found(key, status):
    rows = log_rows(key)
    for r in rows:
        if r[7] == "открыта":
            r[7] = status
    if rows:
        save_log(key, rows)


def history(key, last=30):
    return ["- " + " · ".join(["круг " + r[1]] + r[2:]) for r in log_rows(key)[-last:]]


def decisions(text):
    """Строки раздела 7 плана «Решения и блокеры»."""
    sect = re.search(r"(?ms)^## 7\. Решения и блокеры\s*\n(.*?)(?=^## |\Z)", text)
    return [l[2:].strip() for l in (sect.group(1) if sect else "").splitlines() if l.startswith("- ") and l.strip() != "- нет"]


def add_decisions(key, lines):
    """Строки «решить человеку» - в раздел 7 плана."""
    path, text, head = at.plan(key)
    sect = re.search(r"(?ms)^## 7\. Решения и блокеры\s*\n(.*?)(?=^## |\Z)", text)
    if not sect:
        return
    body = [l for l in sect.group(1).rstrip("\n").split("\n") if l.strip() and l.strip() != "- нет"]
    body += ["- " + l for l in lines if "- " + l not in body]
    text = text[:sect.start(1)] + "\n" + "\n".join(body) + "\n\n" + text[sect.end(1):]
    path.write_text(text, encoding="utf-8")


# ---------- задание ----------

def checked(key, text, head):
    if head.get("plan_status") not in ("checked", "reviewed") or not Path(head.get("test_file", "-")).is_file():
        return False
    report = at.read(at.folder(key) / "CHECK.md")
    # Старые проекты без отпечатка не требуют повторной проверки готовых тестов.
    return "- Отпечаток:" not in report or "- Отпечаток: " + stamp(key, text, head) in report.splitlines()


def cmd_review(key):
    path, text, head = at.plan(key)
    if text is None:
        return at.fail("НЕТ PLAN.md")
    if head.get("plan_status") not in ("checked", "reviewed"):
        return at.fail("ТЕСТ НЕ ПРОВЕРЕН: plan_status " + head.get("plan_status", "-") + " - сначала assemble и check " + key
                       + " (ИТОГ: находок 0), потом review " + key, 1)
    if not checked(key, text, head):
        return at.fail("СНАЧАЛА check " + key + " и review " + key + " - код изменился после проверки", 1)
    if reviewed_ok(key, text, head):
        print("РЕВЬЮ: ok · этот код уже прошёл ревью - агента не запускай")
        if head.get("plan_status") != "reviewed":
            set_reviewed(key, "review -> код уже прошёл ревью")
        return 0
    if not generated(text):
        save_state(key, stamp(key, text, head), "не нужно", 0)
        print("РЕВЬЮ НЕ НУЖНО: G со статусом ok нет - код писал человек или заглушки")
        set_reviewed(key, "review -> не нужно")
        return 0
    number = int(load_state(key).get("Круг", "0") or 0) + 1
    fp = stamp(key, text, head)
    root = str(Path(".").resolve())
    folder = at.folder(key)
    files = step_files(key, text)
    steps = {r[0]: r for r in at.section_rows(text, "2. Шаги")}
    lines = ["ЗАДАНИЕ для агента pvatf-reviewer (файл пишет at_tools.py review; руками не правится):", "",
             "- Проект: " + root,
             "- Тест: " + key + " · ревью всего теста после check",
             "- Круг: " + str(number) + " из " + str(ROUNDS),
             "- Отпечаток: " + fp,
             "- Тест-кейс: " + root + "/" + show(folder / "TC.md"),
             "- План: " + root + "/" + show(path),
             "- Правила кода: " + root + "/" + show(folder / "rules-now.md"),
             "- Конспект документации: " + root + "/" + show(folder / "docs-now.md"),
             "- Код на ревью (только он; находка - только в нём):",
             "  - " + head.get("test_file", "-") + " - метод " + at.method_of(head) +
             "() и относящиеся к нему поля, импорты, подготовка и очистка. Другие тесты не проверяй"]
    lines += ["  - " + p + " - файл шагов (" + ", ".join(g) + "): только методы, которые вызывает этот тест" for p, g in sorted(files.items())]
    lines.append("- Шаги на ревью (одна строка «Сверки шагов» на каждый):")
    lines += ["  - Шаг " + s + (" · " + r[3] + ": " + r[1] + " · ожидается: " + r[2] if len(r) > 3 else "") for s, r in steps.items()]
    humans = [g[0] + " " + g[7] for g in gens(text) if g[7] != "ok"]
    lines.append("- Заглушки и код человека (находки в нём не пиши, итог шага - «заглушка»): " + (", ".join(humans) or "нет"))
    lines.append("- Решения по тесту (раздел 7 плана; находку против решения человека не пиши):")
    lines += ["  - " + d for d in decisions(text)] or ["  - нет"]
    lines.append("- Прошлые находки ревью этого теста (не пиши находку, которая им противоречит; исправленную находку пиши снова,"
                 " только если код снова нарушает то же правило):")
    lines += ["  " + h for h in history(key)] or ["  - нет"]
    lines.append("- Ответ записать в: " + root + "/" + show(path_of(key, "answer.md")))
    task = path_of(key, "TASK.md")
    task.parent.mkdir(parents=True, exist_ok=True)
    payload = "\n".join(lines) + "\n"
    answer = at.read(path_of(key, "answer.md"))
    if answer and at.read(task) == payload and (not path_of(key, "bad.txt").exists() or not problems(key, text, head, answer)):
        print("ОТВЕТ УЖЕ ЕСТЬ: " + TOOL + " review-merge " + key + " - агента не запускай")
        return 0
    task.write_text(payload, encoding="utf-8")
    for old in (path_of(key, "answer.md"), path_of(key, "bad.txt")):
        if old.is_file():
            old.unlink()  # ответ прошлого круга не принимается за новый
    print("ЗАДАНИЕ: " + show(task) + " · круг " + str(number) + " из " + str(ROUNDS))
    print("ПРОМПТ агенту pvatf-reviewer (передай дословно, одной строкой, ничего не добавляя): Выполни задание из файла "
          + root + "/" + show(task) + " - прочитай его целиком и следуй ему дословно")
    print("Дальше: " + TOOL + " review-merge " + key + "; файл задания руками не правишь")
    return 0


# ---------- приём ответа ----------

def table_rows(text, title, head):
    sections = re.findall(r"(?ms)^## " + re.escape(title) + r"[ \t]*\n(.*?)(?=^## |\Z)", text)
    if len(sections) != 1:
        return None
    lines = [line.strip() for line in sections[0].splitlines() if line.strip()]
    if any(not line.startswith("|") or not line.endswith("|") for line in lines):
        return None
    rows = [[c.strip() for c in re.split(r"(?<!\\)\|", line)[1:-1]] for line in lines]
    if len(rows) < 3 or rows[0] != head or len(rows[1]) != len(head) or not all(re.fullmatch(r":?-+:?", c) for c in rows[1]):
        return None
    return [] if rows[2:] == [["нет"]] else rows[2:]


def locate(name, known):
    """Файл места: путь из списка кода на ревью или его уникальный конец («ProductSteps.java»). Нет - None."""
    name = name.replace("\\", "/")
    if name in known:
        return name
    ends = [k for k in known if k.endswith("/" + name) or name.endswith("/" + k)]
    return ends[0] if len(ends) == 1 else None


def place_of(cell, known):
    """(файл, первая строка) или строка ошибки."""
    m = WHERE.match(cell.strip())
    if not m:
        return "«" + cell + "» - нужно место «<файл>:<строка>» или «<файл>:<первая>-<последняя>»"
    path = locate(m.group(1), known)
    if not path:
        return "«" + cell + "» - файла нет в списке «Код на ревью» задания"
    size = len(at.read(path).splitlines())
    last = int(m.group(3) or m.group(2))
    if not 1 <= int(m.group(2)) <= last <= size:
        return "«" + cell + "» - в файле " + path + " строк " + str(size)
    return path, int(m.group(2))


def problems(key, text, head, answer):
    found = []
    if not re.search(r"(?m)^- Отпечаток:\s*" + stamp(key, text, head) + r"\s*$", answer):
        found.append("отпечаток не равен отпечатку кода сейчас (код меняли после задания - снова review)")
    steps, finds = table_rows(answer, "Сверка шагов", STEPS), table_rows(answer, "Находки", FINDS)
    if steps is None or finds is None:
        return found + ["нужны таблицы по шаблону в «## Сверка шагов» и «## Находки», без находок - строка | нет |"]
    found += ["колонок должно быть " + str(len(h)) + ": " + " | ".join(r)[:80] for rr, h in ((steps, STEPS), (finds, FINDS))
              for r in rr if len(r) != len(h)]
    if found:
        return found
    need = [r[0] for r in at.section_rows(text, "2. Шаги")]
    if sorted(r[0] for r in steps) != sorted(need):
        found.append("в «Сверке шагов» нужна 1 строка на каждый шаг: " + ", ".join(need))
    found += ["шаг " + r[0] + ": итог «" + r[3] + "» - нужно " + " / ".join(VERDICTS) for r in steps if r[3] not in VERDICTS]
    if any(r[3] == "находка" for r in steps) and not finds:
        found.append("у шага итог «находка», а таблица «Находки» пустая")
    known = code(key, text, head)
    own_steps = {s.strip() for g in gens(text) if g[7] == "ok" for s in g[1].split(",")}
    for step, source, cell, verdict in steps:
        if source in ("", "-", "нет"):
            found.append("шаг " + step + ": заполни «Источник»")
        if verdict == "заглушка" and step in own_steps:
            found.append("шаг " + step + ": G со статусом ok не заглушка")
        if cell != "нет" or verdict == "ok":
            place = place_of(cell, known)
            if isinstance(place, str):
                found.append("шаг " + step + ": " + place)
    for n in finds:
        if not RULE.match(n[1]):
            found.append("находка " + n[0] + ": правило «" + n[1] + "» - нужно MR-<n>, ИСТОЧНИК, ДОГОВОР или ПЛАН")
        place = place_of(n[2], known)
        if isinstance(place, str):
            found.append("находка " + n[0] + ": " + place)
        if not n[5] or n[5] == "-":
            found.append("находка " + n[0] + ": нет основания - находку без основания не пиши")
        if not n[3] or not n[4] or n[3] == "-" or n[4] == "-":
            found.append("находка " + n[0] + ": заполни «Что сейчас» и «Как должно быть»")
    return found


def owner(key, text, head, finding):
    """G, которая исправит находку: по комментарию «// Шаг» над местом в тест-классе, по строке фрагмента
    (поля, импорты) или по файлу шагов из фрагмента. Нет хозяина среди G со статусом ok - ''."""
    path, number = place_of(finding[2], code(key, text, head))
    ok = generated(text)
    if path == head.get("test_file"):
        lines = at.read(path).splitlines()
        by_step = {s.strip(): g[0] for g in gens(text) for s in g[1].split(",")}
        for line in reversed(lines[:number]):
            m = STEP_MARK.match(line)
            if m:
                g = by_step.get(m.group(1), "")
                return g if g in ok else ""
            if re.match(r"^\s*(@\w+|void |public |private |protected )", line) and "=" not in line:
                break
        wanted = lines[number - 1].strip()
        for gid in ok:
            frag = at.fragment(at.folder(key) / "fragments" / (gid + ".md"))
            if wanted and wanted in [l.strip() for l in (frag["imports"] + "\n" + frag["fields"]).split("\n")]:
                return gid
        return ""
    gs = step_files(key, text).get(path, [])
    return gs[0] if gs else ""


def finding_line(n):
    return n[1] + " " + n[2] + ": " + n[3] + ". Нужно: " + n[4] + " [" + n[5] + "]"


def defer_findings(key, fp, what):
    """Только содержательные находки из проверенного ответа передаются человеку в разделе 7."""
    save_state(key, fp, "решить человеку", 0)
    close_found(key, "решить человеку")
    drop_fixes(key)
    add_decisions(key, ["ревью: решить человеку - " + w for w in what])
    print("РЕВЬЮ: решить человеку · находки - в раздел 7 плана «Решения и блокеры», код принят как есть."
          " Человека не спрашивай: дальше запуск, находки - в «Осталось человеку»")
    set_reviewed(key, "review -> решить человеку")
    return 0


def cmd_merge(key):
    path, text, head = at.plan(key)
    if text is None:
        return at.fail("НЕТ PLAN.md")
    fp = stamp(key, text, head)
    if not checked(key, text, head) or "- Отпечаток: " + fp not in at.read(path_of(key, "TASK.md")).splitlines():
        return at.fail("СНАЧАЛА check и review " + key + " - нет задания для текущего кода", 1)
    answer = at.read(path_of(key, "answer.md"))
    if not answer:
        return at.fail("НЕТ ОТВЕТА АГЕНТА: " + show(path_of(key, "answer.md")) + " - агента pvatf-reviewer ещё раз с промптом из review " + key, 1)
    number = int(load_state(key).get("Круг", "0") or 0)
    bad = problems(key, text, head, answer)
    if bad:
        for b in bad:
            print("ОТВЕТ НЕ ПРИНЯТ: " + b)
        tries = path_of(key, "bad.txt")
        count = int(at.read(tries).strip() or "0") + 1
        tries.write_text(str(count) + "\n", encoding="utf-8")
        if count >= 2:
            return at.fail("СТОП: два некорректных ответа pvatf-reviewer. Ревью не пройдено, тест не запускай."
                           " Для новой попытки: " + TOOL + " review " + key, 1)
        print("НУЖНО: агента pvatf-reviewer ещё раз с тем же заданием (ответ - строго по шаблону агента)")
        return 1
    number += 1
    finds = table_rows(answer, "Находки", FINDS)
    taken = {tuple(r[2:7]) for r in log_rows(key) if r[7] in ("принята человеком", "решить человеку")}
    again = [n for n in finds if tuple(n[1:]) in taken]
    for n in again:  # Та же ошибка. Одного совпадения файла и номера правила недостаточно.
        print("ПРИНЯТО РАНЕЕ (не находка): " + finding_line(n))
    finds = [n for n in finds if n not in again]
    if not finds:
        save_state(key, fp, "ok", 0)
        close_found(key, "исправлена")
        drop_fixes(key)
        print("РЕВЬЮ: ok · находок 0")
        set_reviewed(key, "review -> ok")
        return 0
    rows = log_rows(key)
    for n in finds:
        rows.append([str(len(rows) + 1), str(number), n[1], n[2], n[3], n[4], n[5], "открыта"])
    save_log(key, rows)
    for n in finds:
        print("НАХОДКА РЕВЬЮ " + finding_line(n))
    routed = [(n, owner(key, text, head, n)) for n in finds if n[1] != "ПЛАН"]
    hard = [n for n in finds if n[1] == "ПЛАН"] + [n for n, g in routed if not g]
    if hard or number >= ROUNDS:
        return defer_findings(key, fp, [finding_line(n) for n in finds])
    save_state(key, fp, "находки", number)
    groups = {}
    for n, g in routed:
        groups.setdefault(g, []).append(n)
    drop_fixes(key)
    for g, items in groups.items():
        fix = fix_path(key, g)
        fix.parent.mkdir(parents=True, exist_ok=True)
        fix.write_text(at.fix_head(key, g, "Находки ревью в коде") + "\n".join("- РЕВЬЮ " + finding_line(n) for n in items) + "\n", encoding="utf-8")
        at.cmd_mark(key, g, "todo")
    print("НАХОДКИ РЕВЬЮ: " + str(len(finds)) + " · круг " + str(number) + " из " + str(ROUNDS) + " · вернул в todo: " + ", ".join(groups))
    print("НУЖНО: " + TOOL + " next " + key + " (находки уже в задании, раздел ИСПРАВЬ) -> агент pvatf-generator -> mark ok;"
          " потом assemble, check и снова review " + key + ". Человека не спрашиваешь, находки сам не правишь")
    return 1


def cmd_accept(key):
    """Человек принял код как есть после СТОП ревью."""
    path, text, head = at.plan(key)
    if text is None:
        return at.fail("НЕТ PLAN.md")
    state = load_state(key)
    if state.get("Итог") != "вопрос" or not checked(key, text, head) or state.get("Отпечаток") != stamp(key, text, head):
        return at.fail("ПРИНИМАТЬ НЕЧЕГО: у ревью нет СТОП - review-accept только по ответу человека на СТОП", 1)
    save_state(key, stamp(key, text, head), "принято человеком", 0)
    close_found(key, "принята человеком")
    drop_fixes(key)
    print("РЕВЬЮ: принято человеком · находки в REVIEW.md - «принята человеком»")
    set_reviewed(key, "review -> принято человеком")
    return 0


def fixes(key, gid):
    """Строки раздела ИСПРАВЬ задания G: находки ревью, проверки и запуска из fix/<G-n>.md."""
    return [l[2:] for l in at.read(fix_path(key, gid)).splitlines() if l.startswith(at.FIX_KINDS)]

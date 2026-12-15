#!/usr/bin/env python3
"""Генерация по шагам G: правила, задание агенту, статус G, компиляция G. Команды - at_tools.py."""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from java_checks import TRUNCATED, compile_project  # noqa: E402
import pvatf_paths as pp  # noqa: E402 - копия shared/scripts
from at_common import (GEN_RULES, GLOSSARY, NAMES, NOTE_DIRS, READY, SKILL, STATUSES, STEP_NAME, approved_ok,
    drop_run, fail, fix_files, folder, fragment, head_of, journal, park_stale, plan, read, section_rows, set_head,
    unpark)  # noqa: E402


def cmd_rules(key):
    path, text, head = plan(key)
    if text is None:
        return fail("НЕТ ПЛАНА (design.md изменения): сначала артефакт design / pvatf-kit-autotest-plan")
    source = read(SKILL / "references" / "code-rules.md")
    if not source:
        return fail("НЕТ references/code-rules.md в скилле pvatf-kit-autotest-gen - переустанови набор")
    ids = list(GEN_RULES) + (["MR-44"] if head.get("step_style") == "flow" else [])
    out, copying, found = ["# Правила кода для генерации " + key + "\n\n" + GLOSSARY], False, []
    for line in source.split("\n"):
        rule = re.match(r"^- \*\*(MR-[0-9H]+а?) ·", line)
        if rule:
            copying = rule.group(1) in ids
            if copying:
                found.append(rule.group(1))
        elif line.startswith("## ") or line.startswith("---"):
            copying = False
        if copying:
            out.append(line + "\n")
    human = re.search(r"(?m)^## Правила: добавлено человеком", source)
    if human:
        out.append("\n" + source[human.start():])
    (folder(key) / "rules-now.md").write_text("".join(out), encoding="utf-8")
    labels = sorted({r[4] for r in section_rows(text, "3. Порядок генерации") if len(r) > 4} | {"common"})
    docs, count = ["# Конспект документации для " + key + "\n\n"], 0
    for label in labels:
        for base in NOTE_DIRS:
            notes = read(base / (label + ".md"))
            for rec in re.finditer(r"(?ms)^#{2,3} (D-[A-Za-z0-9-]+-\d+)\b.*?(?=^#{1,3} |\Z)", notes):
                if "НЕТ В ДОКЕ" not in rec.group():
                    docs.append(rec.group().rstrip() + "\n\n")
                    count += 1
    (folder(key) / "docs-now.md").write_text("".join(docs), encoding="utf-8")
    print("ПРАВИЛА: " + str(len(found)) + " - " + ", ".join(found))
    missing = [i for i in ids if i not in found]
    if missing:
        print("ОШИБКА: нет в code-rules.md: " + ", ".join(missing))
    print("КОНСПЕКТ: записей " + str(count) + " по меткам " + ", ".join(labels))
    print("ФАЙЛЫ: " + str(folder(key) / "rules-now.md") + ", " + str(folder(key) / "docs-now.md"))
    return 1 if missing else 0


def task_file(key, gid):
    return folder(key) / "tasks" / (gid + ".md")


def task_sum(path):
    import hashlib
    return hashlib.sha1(read(path).replace("\r\n", "\n").encode("utf-8")).hexdigest()[:12]


def task_changed(key, gid):
    """Файл задания правили после next (отпечаток - в tasks/<G>.sum): агент получил не то, что выдал скрипт."""
    task, mark = task_file(key, gid), task_file(key, gid).with_suffix(".sum")
    return task.is_file() and mark.is_file() and read(mark).strip() != task_sum(task)


def cmd_next(key, adds=()):
    path, text, head = plan(key)
    if text is None:
        return fail("НЕТ ПЛАНА (design.md изменения): сначала артефакт design / pvatf-kit-autotest-plan")
    if head.get("plan_status") not in ("planned", "generating"):
        return fail("plan_status " + head.get("plan_status", "-") + " - генерация только по плану planned или generating", 1)
    if not approved_ok(text):
        return fail("ПЛАН НЕ ПОДТВЕРЖДЁН или изменён после подтверждения: approved " + head.get("approved", "no")
                    + " - os_work.py next <имя изменения> (проверка плана, задачи и «да» человека), код до этого не пишется", 1)
    env_tc = folder(key) / "ENV-TC.md"
    if head_of(read(env_tc)).get("env_tc") != "ready":
        return fail("ОКРУЖЕНИЕ ПОД ТК НЕ ГОТОВО: нет " + str(env_tc).replace("\\", "/") + " с env_tc: ready - задание не выдаю."
                    " Закончи строкой «Окружение под ТК не готово - /opsx-pvatf-kit продолжи генерацию " + key + "»."
                    " Окружение сам не настраиваешь: модули, конфигурацию и файлы настроек (*.properties) не пишешь", 1)
    gens = section_rows(text, "3. Порядок генерации")
    steps = {r[0]: r for r in section_rows(text, "2. Шаги")}
    todo = [g for g in gens if len(g) >= 8 and g[7] == "todo"]
    from at_review import TOOL, unreviewed  # ревью кода G - до следующего G
    if not todo:
        left = unreviewed(key, text, head)
        print("ВСЕ G ГОТОВЫ: " + ", ".join(g[0] + " " + g[7] for g in gens) + (
            " - дальше assemble" if not left else " - ревью не пройдено: " + ", ".join(left) + ". Сначала " + TOOL + " review "
            + key + " " + left[0] + " -> агент pvatf-reviewer -> review-merge, потом assemble"))
        return 1
    g = todo[0]
    left = unreviewed(key, text, head, g[0])
    if left:
        return fail("РЕВЬЮ НЕ ПРОЙДЕНО: " + ", ".join(left) + " - задание на " + g[0] + " не выдаю. Сначала " + TOOL + " compile "
                    + key + " " + left[0] + " (если не было), " + TOOL + " review " + key + " " + left[0]
                    + " -> агент pvatf-reviewer -> review-merge " + key + " " + left[0], 1)
    tc = read(folder(key) / "TC.md")
    consts = [c for c in section_rows(text, "4. Константы") if c[0] != "-" and set(c[5].replace(" ", "").split(",")) & set(g[1].replace(" ", "").split(","))]
    variables = [v for v in section_rows(text, "5. Переменные") if v[0] != "-"]
    root = str(Path(".").resolve())
    lines = ["ЗАДАНИЕ для агента pvatf-generator (файл пишет at_tools.py next; руками не правится):", "",
             "- Проект: " + root,
             "- Тест-кейс: " + read(folder(key) / "TC.md").split("\n", 1)[0].lstrip("# "),
             "- Шаг генерации: " + g[0] + " · " + g[2] + " · " + g[3] + " · метка " + g[4],
             "- Справка технологии: " + str(SKILL / "references" / g[5]),
             "- Правила кода: " + root + "/" + str(folder(key) / "rules-now.md"),
             "- Конспект документации: " + root + "/" + str(folder(key) / "docs-now.md"),
             "- Образец из проекта-примера (драфт; как раскладывают тест, шаги и проверки - не основание для имён): "
             + example_file(g[4], root),
             "- Как писать проверки: " + str(SKILL / "references" / "matchers.md"),
             "- Стиль шагов проекта: " + head.get("step_style", "-") + " · библиотека UI: " + head.get("ui_lib", "-"),
             "- Тест-класс (собирает скрипт, ты его не пишешь): " + head.get("test_file", "-") + " · пакет " + head.get("package", "-"),
             "- Фрагмент записать в: " + root + "/" + str(folder(key) / "fragments" / (g[0] + ".md")),
             "- Шаги тест-кейса этого G:"]
    for sid in [s.strip() for s in g[1].split(",")]:
        r = steps.get(sid)
        if r:
            number = sid.split(".")[0]
            data = re.search(r"(?m)^\| " + re.escape(number) + r" \|(?:[^|\\]|\\.)*\|((?:[^|\\]|\\.)*)\|", tc)
            lines.append("  - Шаг " + sid + " · " + r[3] + ": " + r[1] + " · данные: " + (data.group(1).strip() if data else "-")
                         + " · ожидается: " + r[2] + " · связь данных: " + r[9])
    ids = {s.strip().split(".")[0] for s in g[1].split(",")}
    service = [sid for sid in [s.strip() for s in g[1].split(",")] if steps.get(sid) and steps[sid][3] == "SERVICE"]
    if service:
        lines.append("- Служебные шаги старой реализации (кода нет, только комментарий «// Шаг <n>: <действие> - служебный шаг,"
                     " кода нет»): " + ", ".join(service))
    reqs = [r for r in section_rows(text, "9. Запросы из артефактов") if r[0] in ids and len(r) >= 8 and r[1] != "-"]
    lines.append("- Запросы из артефактов (метод, адрес, все заголовки и тело - отсюда; секрет *** - значение из сессии или"
                 " настроек по конспекту, не из артефакта):")
    lines += ["  - шаг %s · %s · %s %s · заголовки: %s · тело запроса: %s · код ответа: %s · тело ответа: %s" % (
        r[0], r[1], r[2], r[3], r[4], r[5], r[6], r[7]) for r in reqs] or ["  - нет"]
    values = [v for v in section_rows(text, "10. Значения из выборки") if len(v) >= 5 and v[0] != "-"]
    lines.append("- Значения из выборки (в коде и в файлах данных - переменная шага-источника, литерал значения запрещён):")
    lines += ["  - " + v[0] + " -> переменная " + v[4] + " (шаг " + v[1] + ", поле " + v[2] + "; шаги " + v[3] + ")" for v in values] or ["  - нет"]
    lines.append("- Константы этого G (имя - значение - источник - форма):")
    lines += ["  - " + c[0] + " - " + c[1] + " - " + c[2] + " - " + c[3] for c in consts] or ["  - нет"]
    lines.append("- Переменные теста (имя - шаг - откуда):")
    lines += ["  - " + v[0] + " - " + v[1] + " - " + v[2] for v in variables] or ["  - нет"]
    order = [x[0] for x in gens]
    ready = [folder(key) / "fragments" / (x[0] + ".md") for x in gens[:order.index(g[0])]
             if len(x) >= 8 and x[7] in READY and (folder(key) / "fragments" / (x[0] + ".md")).is_file()]
    lines.append("- Готовые фрагменты прошлых G (стоят в плане раньше этой; прочитай, их переменные доступны в теле теста): " + (", ".join(
        root + "/" + str(p).replace("\\", "/") for p in ready) or "нет"))
    files = [r for r in section_rows(text, "11. Файлы") if len(r) >= 4 and r[0] != "-"]
    if files:
        stems = {m[1] for m in section_rows(text, "12. Методы шагов") if len(m) >= 6 and m[0] == g[0]}
        lines.append("- ДОГОВОР ПЛАНА (подтверждён человеком; код только так, ничего сверх):")
        impl = re.search(r"(?ms)^## 14а\. Реализация по G\s*\n(.*?)(?=^## |\Z)", text)
        block = next((b for b in re.split(r"(?m)^### ", impl.group(1) if impl else "")[1:] if b.split()[0] == g[0]), "")
        if block:
            lines.append("  - РЕАЛИЗАЦИЯ " + g[0] + " (design.md, раздел 14а - что делаешь, как на фрейме по порядку, почему;"
                         " пиши код ровно по этому тексту):")
            lines += ["    " + ("### " if i == 0 else "") + l for i, l in enumerate(block.rstrip().splitlines())]
        lines.append("  - файлы этого G (путь - действие - что в нём):")
        absent = lambda r: " (файла ещё нет: создай его)" if r[1] == "дополнить" and not Path(r[0]).is_file() else ""
        lines += ["    - " + r[0] + " - " + r[1] + absent(r) + " - " + r[2] for r in files
                  if r[3] == g[0] or Path(r[0]).stem in stems or (r[1] == "создать" and "testdata/" in r[0])] or ["    - нет"]
        lines.append("  - методы (класс - сигнатура - шаги ТК - запрос - параметры и откуда; под методом - как на фрейме и основание:"
                     " вызовы фрейма - ровно эти, основание - записи конспекта, образец проекта-примера или класс проекта):")
        lines += ["    - " + m[1] + " - " + m[2] + "(" + ", ".join(
                      p.strip().split()[1] + " " + p.strip().split()[0] for p in m[5].split(";")
                      if len(p.strip().split()) >= 2 and p.strip() != "нет") + ") - " + m[3] + " - " + m[4] + " - " + m[5]
                  + ("\n      - как на фрейме: " + m[6] + "\n      - основание: " + m[7] if len(m) >= 8 else "")
                  for m in section_rows(text, "12. Методы шагов") if len(m) >= 6 and m[0] == g[0]] or ["    - нет"]
        lines.append("  - проверки (шаг - объект - поле - как - ожидаемое; одна строка = одна проверка в коде):")
        lines += ["    - " + " - ".join(c[:5]) for c in section_rows(text, "13. Проверки")
                  if len(c) >= 5 and c[0].split(".")[0] in ids] or ["    - нет"]
        lines.append("  - настройки (ключ - файл - кто читает - основание):")
        lines += ["    - " + st[0] + " - " + st[1] + " - " + st[3] + (" - " + st[4] if len(st) >= 5 else "") for st in section_rows(text, "14. Настройки")
                  if len(st) >= 4 and st[0] != "-"] or ["    - нет"]
        sect = re.search(r"(?ms)^## 16\. Планируемые изменения\s*\n(.*?)(?=^## |\Z)", text)
        blocks = [b for b in re.split(r"(?m)^### ", sect.group(1) if sect else "")[1:]
                  if re.search(r"(?m)^- G: .*\b" + re.escape(g[0]) + r"\b", b)]
        if blocks:
            lines.append("  - планируемые изменения (design.md, раздел 16; сигнатуры и параметры - ровно так):")
            for b in blocks:
                lines += ["    " + ("### " if i == 0 else "") + l for i, l in enumerate(b.rstrip().splitlines())]
    lines.append("- Утилиты проекта (метод уже есть - вызывай его, свою копию не пиши - MR-55):")
    lines += ["  - " + u for u in project_utils()] or ["  - нет"]
    fixes = [l for f in fix_files(key, g[0]) for l in read(f).splitlines() if l.startswith("- ")]
    if fixes:
        lines.append("- ИСПРАВЬ (прошлый круг этого G: ошибки компиляции, находки check, находки ревью теста (РЕВЬЮ <правило> <место>)"
                     " и ревью слоя шагов (СЛОЙ <правило> <место>)"
                     " в твоих файлах; исправь каждую строку; методы этого G из"
                     " договора правь, договор плана и методы, которые были в проекте до изменения, не меняй):")
        lines += ["  " + l for l in fixes]
    if adds:
        lines.append("- ДОПОЛНЕНИЕ ВЫЗЫВАЮЩЕГО (находка, задача или ПАДЕНИЕ - дословно; исправь по ним):")
        lines += ["  - " + a for a in adds]
    task = task_file(key, g[0])
    task.parent.mkdir(parents=True, exist_ok=True)
    task.write_text("\n".join(lines) + "\n", encoding="utf-8")
    task.with_suffix(".sum").write_text(task_sum(task) + "\n", encoding="utf-8")
    shown = str(task).replace("\\", "/")
    print("ЗАДАНИЕ: " + shown + " · " + g[0] + " · строк " + str(len(lines)) + (" · дополнений " + str(len(adds)) if adds else ""))
    print("ПРОМПТ агенту pvatf-generator (передай дословно, одной строкой, ничего не добавляя): Выполни задание из файла "
          + root + "/" + shown + " - прочитай его целиком и следуй ему дословно")
    print("Строку находки, задачи или ПАДЕНИЕ - только через next " + key + " --add \"<строка>\"; файл задания руками не правишь")
    return 0


def example_file(label, root):
    """Файл образцов проекта-примера по метке (intro.py скилла pvatf-kit-autotest-plan) или «нет»."""
    path = pp.root() / "examples" / (label + ".md")
    return (root + "/" + path.as_posix() if not path.is_absolute() else path.as_posix()) if path.is_file() else "нет"


def cmd_mark(key, gid, status):
    path, text, head = plan(key)
    if text is None:
        return fail("НЕТ ПЛАНА (design.md изменения)")
    if status not in STATUSES:
        return fail("статус - один из: " + ", ".join(STATUSES))
    pattern = re.compile(r"(?m)^(\| " + re.escape(gid) + r" \|(?:[^|\n]*\|){6}) *\w+ *\|$")
    if not pattern.search(text):
        return fail("в разделе 3 плана нет строки " + gid, 1)
    frag = folder(key) / "fragments" / (gid + ".md")
    if status in ("ok", "stub") and not approved_ok(text):
        return fail("ПЛАН НЕ ПОДТВЕРЖДЁН или изменён после подтверждения - os_work.py next <имя изменения>", 1)
    if status == "ok" and not frag.is_file():
        return fail("нет фрагмента fragments/" + gid + ".md - агент его не записал; статус не меняю", 1)
    if status in ("ok", "stub", "blocked") and task_changed(key, gid):
        return fail("ЗАДАНИЕ ИЗМЕНЕНО: tasks/" + gid + ".md правили после next - агент получил не то, что выдал скрипт;"
                    " статус не меняю. Снова next " + key + " (строки находок - через --add) и агенту промпт из вывода дословно", 1)
    if status == "ok":
        missing = missing_fields(key, text, gid)
        if missing:
            return fail("ФРАГМЕНТ НЕПОЛНЫЙ: " + gid + " - в ## fields нет констант из «Константы этого G»: " + ", ".join(missing)
                        + " (источник TEST_CLASS_STATIC_FINAL). Статус не меняю: агента ещё раз с тем же промптом (1 раз),"
                        " снова нет - mark " + key + " " + gid + " stub. Константы сам во фрагмент не дописываешь", 1)
    if status == "stub" and frag.is_file() and not (fragment(frag)["status"] == "stub"
                                                    and re.search(r"//\s*STUB\b", fragment(frag)["body"])):
        # фрагмент ok не прошёл компиляцию или check за 2 круга, фрагмент blocked без кода: в тест-класс -
        # заглушка с комментарием на каждый шаг G, код агента - рядом для человека
        frag.replace(frag.with_name(gid + ".rejected.md"))
    if status in ("stub", "blocked") and not frag.is_file():
        # заглушка с комментарием «// Шаг <n>» на каждый шаг G: проверка покрытия видит шаг,
        # а строка STUB уходит в итог человеку
        steps = {r[0]: r for r in section_rows(text, "2. Шаги")}
        row = next((g for g in section_rows(text, "3. Порядок генерации") if g[0] == gid), None)
        body = []
        for sid in (row[1].replace(" ", "").split(",") if row else []):
            action = steps[sid][1] if sid in steps and len(steps[sid]) > 1 else "-"
            body += ["// Шаг " + sid + ": " + action,
                     "// STUB " + gid + ": код не получен, шаг дописать вручную"
                     + (" (код агента - fragments/" + gid + ".rejected.md)" if frag.with_name(gid + ".rejected.md").is_file() else "")]
        if not body:
            body = ["// STUB " + gid + ": код не получен, шаг дописать вручную"]
        frag.parent.mkdir(parents=True, exist_ok=True)
        frag.write_text("# " + gid + "\n\n- Статус: " + status + "\n- Файлы шагов: -\n\n## imports\n```java\n```\n\n"
                        "## fields\n```java\n```\n\n## body\n```java\n" + "\n".join(body) + "\n```\n", encoding="utf-8")
    text = pattern.sub(lambda m: m.group(1) + " " + status + " |", text, count=1)
    if status == "todo":
        text = drop_run(text)
    else:
        for f in fix_files(key, gid):
            if f.is_file():
                f.unlink()  # агент ответил - прошлые ошибки этого G закрыты, check и compile проверят снова
    stale = folder(key) / "compile" / (gid + ".md")
    if stale.is_file():
        stale.unlink()  # код G меняется - прошлая компиляция не в счёт
    if head.get("plan_status") == "planned" or (status == "todo" and head.get("plan_status") in ("assembled", "checked")):
        text = set_head(text, "plan_status", "generating")
    path.write_text(journal(text, gid + " -> " + status), encoding="utf-8")
    left = [g[0] for g in section_rows(text, "3. Порядок генерации") if len(g) >= 8 and g[7] == "todo"]
    print("ОТМЕЧЕНО: " + gid + " " + status + " · осталось todo: " + (", ".join(left) or "нет - дальше assemble"))
    sync_tasks(key)
    gap = plan_gap(key, gid) if status == "blocked" else ""
    if gap:
        print("СТОП: " + gid + " - в плане не хватает: " + gap + ". Документация это не решит, stub не ставь: покажи человеку"
              " и спроси «В плане не хватает: " + gap + ". Добавить в design.md? да / как иначе»; ответ ->"
              " os_work.py next <имя изменения> (скажет, как исправить план)")
        return 1
    return 0


def missing_fields(key, text, gid):
    """Константы G с источником TEST_CLASS_STATIC_FINAL, которых нет в ## fields ни этого фрагмента, ни готовых фрагментов
    других G (общую константу объявляет одна из G): [имя]."""
    row = next((g for g in section_rows(text, "3. Порядок генерации") if g[0] == gid), None)
    if not row or len(row) < 2:
        return []
    steps = set(row[1].replace(" ", "").split(","))
    names = [c[0] for c in section_rows(text, "4. Константы") if len(c) >= 6 and c[0] != "-"
             and c[2] == "TEST_CLASS_STATIC_FINAL" and set(c[5].replace(" ", "").split(",")) & steps]
    fields = fragment(folder(key) / "fragments" / (gid + ".md"))["fields"]
    for g in section_rows(text, "3. Порядок генерации"):
        other = folder(key) / "fragments" / (g[0] + ".md")
        if g[0] != gid and len(g) >= 8 and g[7] in READY and other.is_file():
            fields += "\n" + fragment(other)["fields"]
    if head_of(text).get("step_style") == "flow":  # flow: константы шагов - поля класса-флоу
        name_f, path_f = flow_class(text)
        if path_f not in ("", "-") and Path(path_f).is_file():
            fields += "\n" + read(path_f)
    return [n for n in names if not re.search(r"\b" + re.escape(n) + r"\s*=", fields)]


def plan_gap(key, gid):
    """Фрагмент blocked с «Причина: план - <чего нет>» -> текст после «план -»; иначе ''."""
    frag = folder(key) / "fragments" / (gid + ".md")
    reason = fragment(frag)["reason"] if frag.is_file() else ""
    m = re.match(r"(?i)план\s*[-:]\s*(.+)", reason)
    return m.group(1).strip() if m and fragment(frag)["status"] == "blocked" else ""


def cmd_compile(key, gid):
    """Компиляция проекта после G: классы шагов этой G уже в проекте, ошибка видна на своей группе, а не в конце."""
    path, text, head = plan(key)
    if text is None:
        return fail("НЕТ ПЛАНА (design.md изменения)")
    row = next((g for g in section_rows(text, "3. Порядок генерации") if g[0] == gid), None)
    if not row:
        return fail("в разделе 3 плана нет строки " + gid, 1)
    if len(row) < 8 or row[7] not in READY:
        return fail(gid + " не готов (статус " + (row[7] if len(row) > 7 else "-") + ") - сначала задание агенту и mark " + gid + " ok", 1)
    parked = park_stale(key, head)
    try:
        status, details = compile_project(540)
    finally:
        unpark(key, head)
    if parked:
        print("ТЕСТ-КЛАСС: " + head["test_file"] + " (собран до этой G) на время компиляции убран из проекта и возвращён -"
              " его пересоберёт assemble после всех G; сам файл не правишь")
    target = folder(key) / "compile" / (gid + ".md")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text("# Компиляция после " + gid + "\n\n- Компиляция: " + status + "\n\n" + "\n".join("- " + d for d in details) + "\n",
                      encoding="utf-8")
    if status == "skipped":
        print("НУЖНО: нет команды компиляции в ENV.json - скилл pvatf-kit-env-check, режим check, потом снова compile " + key + " " + gid)
        return 1
    if status == "failed" and details and details[0].startswith("таймаут"):
        print("КОМПИЛЯЦИЯ: timeout · " + gid + " · " + details[0])
        print("НУЖНО: compile " + key + " " + gid + " ещё раз (сборка продолжит со скачанного); снова timeout - mark " + key
              + " " + gid + " stub, в итоге «компиляция " + gid + " не проверена»")
        return 1
    owners = human_owners(text, head.get("test_file", "-"), details) if status == "failed" else set()
    if owners and gid not in owners:
        # каждая строка ошибки - в файле прошлой заглушки или кода человека (или итоговая строка сборки): их допишет
        # человек, эта G не виновата. Сборка всё равно упала - статус «заглушки», не ok
        target.write_text("# Компиляция после " + gid + "\n\n- Компиляция: заглушки " + ", ".join(sorted(owners))
                          + " - сборка упала только в их файлах\n\n" + "\n".join("- " + d for d in details) + "\n", encoding="utf-8")
        print("КОМПИЛЯЦИЯ: заглушки · " + gid + " · сборка упала только в файлах " + ", ".join(sorted(owners))
              + " (заглушки или код человека) - уходят человеку, эту G не трогай, дальше next")
        sync_tasks(key)
        return 0
    fix = fix_files(key, gid)[0]
    if status == "failed":
        fix.parent.mkdir(parents=True, exist_ok=True)
        fix.write_text("# Ошибки компиляции после " + gid + "\n\n" + "\n".join("- КОМПИЛЯЦИЯ " + d for d in details) + "\n",
                       encoding="utf-8")
    elif fix.is_file():
        fix.unlink()
    for d in details if status == "failed" else []:
        print("КОМПИЛЯЦИЯ " + d)
    print("КОМПИЛЯЦИЯ: " + status + " · " + gid + (" · " + details[0] if details and status != "failed" else ""))
    if status == "failed":
        print("НУЖНО: mark " + key + " " + gid + " todo, затем next - задание агенту pvatf-generator (ошибки уже в нём, раздел"
              " ИСПРАВЬ); не больше 2 кругов, потом mark " + key + " " + gid + " stub")
    sync_tasks(key)
    return 0 if status == "ok" else 1


def sync_tasks(key):
    """OpenSpec: чекбоксы tasks.md изменения - сразу по статусам плана (os_artifacts.py sync)."""
    change = pp.find_change("autotest", key) if pp.on() else None
    script = SKILL.parent / "pvatf-kit-autotest-plan" / "scripts" / "os_artifacts.py"
    if change is None or not script.is_file() or not (change / "tasks.md").is_file():
        return
    import subprocess
    try:
        r = subprocess.run([sys.executable, str(script), "sync", pp.work_name(change)], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=120)
        print(r.stdout.decode("utf-8", "replace").strip())
    except (OSError, subprocess.TimeoutExpired):
        print("СИНХРОНИЗАЦИЯ: не выполнена - запусти os_artifacts.py sync " + pp.work_name(change))

STEP_MARK = re.compile(r"^\s*(?://\s*|\.step\(\s*\")Шаг\s+([0-9]+(?:\.[0-9]+)?)(?:\s*,\s*[0-9.]+)*\s*:")  # steps: «// Шаг N:», flow: «.step("Шаг N:»


def line_steps(line):
    """Номера шагов ТК, с которых начинается строка тест-класса: «// Шаг N:», «.step("Шаг N:» или (flow)
    «.step("<описание>"» из фрагментов. Не начало шага - []."""
    m = STEP_MARK.match(line)
    if m:
        return [m.group(1)]
    name = STEP_NAME.match(line)
    return list(NAMES.get(name.group(1), [])) if name else []


def flow_class(text):
    """Класс-флоу стиля flow: один класс раздела 12 на весь тест. (имя, путь из раздела 11 или "-"); не один - (None, ...)."""
    names = sorted({m[1] for m in section_rows(text, "12. Методы шагов") if len(m) >= 2 and re.fullmatch(r"[A-Z]\w*", m[1])})
    if len(names) != 1:
        return None, ", ".join(names) or "нет"
    path = next((r[0] for r in section_rows(text, "11. Файлы") if r and Path(r[0]).stem == names[0]), "-")
    return names[0], path


def step_groups(text):
    """Шаг ТК -> G по разделу 2 плана; ключи - номер шага как в плане («3», «3.1») и номер без подшага («3»)."""
    result = {}
    for r in section_rows(text, "2. Шаги"):
        if len(r) >= 11:
            result[r[0]] = r[10]
            result.setdefault(r[0].split(".")[0], r[10])
    return result


def gen_order(text):
    return [g[0] for g in section_rows(text, "3. Порядок генерации")]


def file_groups(text, target):
    """Файлы классов шагов и данных из раздела 11 -> список G, которые их пишут (тест-класс не входит), по порядку
    раздела 3. G - из колонки G раздела 11, из строк раздела 12 (класс -> G метода) и для файла тела запроса - G шага.
    Общий класс шагов - у нескольких G."""
    order, steps, file_g = gen_order(text), step_groups(text), {}
    for r in section_rows(text, "11. Файлы"):
        if len(r) >= 4 and r[0] != "-" and r[0] != str(target):
            gs = set(re.findall(r"G-\d+", r[3]))
            step = re.search(r"шага ([\d.]+)", r[2])
            if not gs and step and steps.get(step.group(1)):
                gs.add(steps[step.group(1)])
            file_g.setdefault(r[0], set()).update(gs)
    for m in section_rows(text, "12. Методы шагов"):
        if len(m) >= 6:
            for path in [f for f in file_g if Path(f).stem == m[1]]:
                file_g[path].add(m[0])
    return {f: sorted(gs, key=lambda g: order.index(g) if g in order else 999) for f, gs in file_g.items() if gs}


def human_groups(text):
    """G, код которых пишет человек: stub (заглушка) -> «STUB», manual (человек дописал заглушку, accept) -> «ЧЕЛОВЕК»."""
    return {g[0]: ("STUB" if g[7] == "stub" else "ЧЕЛОВЕК") for g in section_rows(text, "3. Порядок генерации")
            if len(g) >= 8 and g[7] in ("stub", "manual")}

PLACE = re.compile(r"([\w./\\:-]+\.(?:java|kt))(?::\[?(\d+))?")
METHOD_DECL = re.compile(r"^\s*(?:(?:public|protected|private|static|final)\s+)*([\w<>\[\], ?]+?)\s+([a-z]\w*)\s*\([^;]*$")
NOT_TYPE = {"return", "new", "else", "throw", "case", "if", "for", "while", "switch", "catch", "do", "try"}
# итоговые строки Maven и Gradle без своей ошибки: их можно не относить ни к одному файлу
BUILD_SUMMARY = re.compile(r"^\[ERROR\]\s*$|COMPILATION ERROR|Failed to execute goal \S*maven-compiler-plugin|Compilation failure"
                           r"|-> \[Help 1\]|^\[ERROR\]\s+(To see the full stack trace|Re-run Maven|For more information about"
                           r"|\[Help 1\])|^\[ERROR\]\s+(symbol|location|required|found|reason)\s*:|^\s*(symbol|location)\s*:"
                           r"|BUILD FAILED|BUILD FAILURE|FAILURE: Build failed|Execution failed for task '[^']*compile\w*'"
                           r"|Compilation failed; see the compiler|^\d+ errors?$")


def method_at(path, number):
    """Метод, внутри которого строка number файла: ближайшее объявление выше; нет - ''."""
    lines = read(path).splitlines()
    for i in range(min(number, len(lines)) - 1, -1, -1):
        m = METHOD_DECL.match(lines[i])
        words = m.group(1).split() if m else []  # тип из одних пробелов и запятых: split() пустой
        if words and words[-1] not in NOT_TYPE and "=" not in lines[i].split("(")[0]:
            return m.group(2)
    return ""


def project_utils():
    """Публичные статические методы классов в пакетах utils проекта: «Класс.метод(параметры)». Их вызывают, копию не пишут (MR-55)."""
    root, out = Path("src") / "test" / "java", []
    for f in sorted(root.rglob("*.java")) if root.is_dir() else []:
        if f.parent.name != "utils":
            continue
        for m in re.finditer(r"(?m)^\s*public static [\w<>\[\],.? ]+\s(\w+)\s*\(([^)]*)\)", read(f)):
            out.append(f.stem + "." + m.group(1) + "(" + " ".join(m.group(2).split()) + ")")
    return out


def place_owners(text, target, path, number=0, method=""):
    """G, которой может принадлежать место «файл:строка»: тест-класс - G шага по комментарию «// Шаг» выше строки;
    класс шагов - одна G файла, иначе G метода по разделу 12. Не определить точно - все G файла; файл не из плана - []."""
    path = path.replace("\\", "/")
    target = str(target).replace("\\", "/")
    if path.endswith(target) or target.endswith(path):
        lines = read(target).splitlines()
        for i in range(min(number, len(lines)) - 1, -1, -1):
            ids = line_steps(lines[i])
            if ids:
                gs = sorted({step_groups(text).get(n, "") for n in ids} - {""})
                return gs
        return []
    file_g = file_groups(text, target)
    known = next((f for f in file_g if path.endswith(f) or f.endswith(path)), None)
    if not known:
        return []
    if len(file_g[known]) == 1:
        return file_g[known]
    name = method or (method_at(known, number) if number else "")
    exact = [m[0] for m in section_rows(text, "12. Методы шагов") if len(m) >= 6 and m[1] == Path(known).stem and m[2] == name]
    return exact[:1] or file_g[known]


def human_owners(text, target, details):
    """Ошибки компиляции только в коде заглушек и человека -> их G (уходят человеку). Хоть одна строка в файле другой G,
    в файле без точной G, без файла и не итоговая строка сборки, или вывод обрезан - пустое множество: обычная ошибка."""
    humans, owners = human_groups(text), set()
    for d in details:
        if d.startswith(TRUNCATED):
            return set()
        m = PLACE.search(d)
        if not m:
            if BUILD_SUMMARY.search(d):
                continue
            return set()
        gs = place_owners(text, target, m.group(1), int(m.group(2) or 0))
        if not gs or not all(g in humans for g in gs):
            return set()
        owners.update(gs)
    return owners

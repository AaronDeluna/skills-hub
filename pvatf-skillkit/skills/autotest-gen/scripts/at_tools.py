#!/usr/bin/env python3
"""Инструменты генерации автотеста по плану (скилл autotest-gen). Запуск из корня проекта:

  python3 <скилл>/scripts/at_tools.py rules <ключ ТК>              - правила кода и конспект в rules-now.md, docs-now.md
  python3 <скилл>/scripts/at_tools.py docs <ключ ТК> [skip <метка> <причина>] - документация до кода: по каждой
      метке G со статусом todo в конспекте есть запись; нет - готовое задание агенту pvatf-docs (код 1)
  python3 <скилл>/scripts/at_tools.py next <ключ ТК>               - задание агенту pvatf-generator на следующий G
                                                                    (метка без конспекта - СНАЧАЛА ДОКУМЕНТАЦИЯ, код 1)
  python3 <скилл>/scripts/at_tools.py mark <ключ ТК> <G-n> <статус> - статус G в плане: ok / stub / blocked / todo
  python3 <скилл>/scripts/at_tools.py assemble <ключ ТК>           - собрать тест-класс из фрагментов
                                                                    (стиль flow - одна цепочка FlowRunner на тест)
  python3 <скилл>/scripts/at_tools.py check <ключ ТК> [--no-compile] - самопроверка кода, покрытие шагов, компиляция
  python3 <скилл>/scripts/at_tools.py review <ключ ТК>             - задание агенту pvatf-reviewer: ревью всего теста после check
  python3 <скилл>/scripts/at_tools.py review-merge <ключ ТК>       - принять ответ ревью: находки -> G в todo с ИСПРАВЬ
  python3 <скилл>/scripts/at_tools.py review-accept <ключ ТК>      - человек принял код как есть после СТОП ревью
  python3 <скилл>/scripts/at_tools.py run <ключ ТК> [--dry-run | --report-only] - запуск тест-класса, разбор отчёта JUnit
  python3 <скилл>/scripts/at_tools.py done <ключ ТК>              - можно ли писать итог: последний запуск - на текущем коде

run: команда - из команды компиляции ENV.json (Maven: test -Dtest=<класс>, Gradle: test --tests <класс>),
таймаут 540 секунд; падения делит на СТЕНД (сеть, доступ), ПРОВЕРКА (ассерты), КОД (остальное);
--dry-run - только печать команды, --report-only - разобрать отчёт прогона, который запускал человек.
Пишет RUN.md, run.log и run_status в шапку PLAN.md. Запуск - только после ревью (plan_status reviewed).
done: итог «Задача выполнена» - только если последний run прошёл на текущем коде; код менялся после запуска -
ДЕЙСТВИЕ: check, review, снова run; падения КОД - ДЕЙСТВИЕ: починка, не больше 2 кругов (3 запуска).

Файлы - в .gigacode/data/autotest/<ключ>/: PLAN.md (план), fragments/G-<n>.md (фрагменты от
агента), rules-now.md, docs-now.md, CHECK.md (итог проверки), REVIEW.md (находки ревью), review/, fix/. Повторный запуск любой команды
ничего не ломает: assemble переписывает только файл, который сам создал (есть строка-метка).
Python 3.8+, только стандартная библиотека. Код выхода: 0 - выполнено / чисто, 1 - есть
находки или нечего делать, 2 - неверные аргументы или нет файлов.
"""
import re
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from java_checks import CHECKS, TEST_ONLY, compile_project, scan  # noqa: E402 - общий модуль набора

DATA = Path(".gigacode") / "data" / "autotest"
SKILL = Path(__file__).resolve().parent.parent
NOTE_DIRS = [Path(".gigacode") / "data" / "doc-notes", Path(".gigacode") / "data" / "migration" / "doc-notes"]
MARK = "// Сгенерировано autotest-gen по тест-кейсу "
GEN_RULES = ["MR-1", "MR-2", "MR-3", "MR-4", "MR-5", "MR-8", "MR-12", "MR-13", "MR-14", "MR-15", "MR-15а", "MR-19", "MR-20",
             "MR-21", "MR-22", "MR-29", "MR-48", "MR-41", "MR-43", "MR-42", "MR-30", "MR-49", "MR-50", "MR-33", "MR-34",
             "MR-35", "MR-46", "MR-47", "MR-37", "MR-38", "MR-39", "MR-40", "MR-45", "MR-53", "MR-54"]
STATUSES = ("todo", "ok", "stub", "blocked")
GLOSSARY = """Правила общие с миграцией. При генерации автотеста слова в них значат:
- «карточка», «юнит», «подшаг» - задание агенту на один G и план PLAN.md;
- «Файлы юнита», «файлы подшага» - файлы, которые ты создаёшь или меняешь в этом G (классы шагов,
  страниц, файлы данных); существующие методы проекта не меняешь, только добавляешь новые;
- «Таблица подтверждений», «конспект» - docs-now.md (записи D-<tech>-<n>);
- «Входящие», «решить человеку» - строка «Причина» фрагмента со статусом stub или blocked;
- «старый код», «legacy», «удаляется» - к генерации не относится: ничего не удаляешь;
- исключение MR-29 (оставить стандартный ассерт) при генерации не действует: matcher нет в
  конспекте -> статус blocked с вопросом документации.

"""
def fail(message, code=2):
    print(message)
    return code


def folder(key):
    return DATA / key


def read(path):
    try:
        return Path(path).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return ""


def head_of(text):
    return dict(re.findall(r"(?m)^(\w+):[ \t]*(.*)$", text.split("\n---", 1)[0]))


def set_head(text, name, value):
    return re.sub(r"(?m)^" + name + r":[ \t]*.*$", name + ": " + value, text, count=1)


def section_rows(text, title):
    sect = re.search(r"(?ms)^## " + re.escape(title) + r"\s*\n(.*?)(?=^## |\Z)", text)
    rows = []
    for line in (sect.group(1) if sect else "").split("\n"):
        cells = [c.strip() for c in re.split(r"(?<!\\)\|", line.strip())[1:-1]]
        if cells and not set(cells[0]) <= set("-:") and cells[0] not in ("Шаг", "G", "Имя"):
            rows.append(cells)
    return rows


def journal(text, what):
    return text.rstrip("\n") + "\n| at_tools | " + what + " |\n"


def plan(key):
    path = folder(key) / "PLAN.md"
    text = read(path)
    if not text:
        return None, None, None
    head = head_of(text)
    return path, text, head


# ---------- rules ----------

def cmd_rules(key):
    path, text, head = plan(key)
    if text is None:
        return fail("НЕТ PLAN.md: сначала autotest-plan")
    source = read(SKILL / "references" / "code-rules.md")
    if not source:
        return fail("НЕТ references/code-rules.md в скилле autotest-gen - переустанови набор")
    ids = list(GEN_RULES) + (["MR-44"] if head.get("step_style") == "flow" else [])
    out, copying, found = ["# Правила кода для генерации " + key + "\n\n" + GLOSSARY], False, []
    for line in source.split("\n"):
        rule = re.match(r"^- \*\*(MR-[0-9H]+[а-я]?) ·", line)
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


# ---------- docs: документация до кода ----------

DOC_SKIP = re.compile(r"(?m)^\| at_tools \| docs skip (\S+):")
NO_DOCS = ("-", "", "common")


def note_records(label):
    """Записи конспекта по метке в обоих каталогах: [(ID, статус)]."""
    out = []
    for base in NOTE_DIRS:
        for rec in re.finditer(r"(?ms)^#{2,3} (D-[A-Za-z0-9-]+-\d+)\b(.*?)(?=^#{1,3} |\Z)", read(base / (label + ".md"))):
            status = re.search(r"(?m)^- Статус:\s*(.+?)\s*$", rec.group(2))
            out.append((rec.group(1), status.group(1) if status else "-"))
    return out


def doc_table():
    """Таблица правила 3 autotest-rules.md: метка -> (раздел документации, якорь)."""
    table = {}
    for line in read(SKILL / "references" / "autotest-rules.md").split("\n"):
        cells = [c.strip() for c in line.strip().strip("|").split("|")] if line.strip().startswith("| `") else []
        if len(cells) == 3:
            labels = re.findall(r"`([\w-]+)`", cells[0])
            sections, anchors = cells[1].split(" / "), cells[2].split(" / ")
            for i, label in enumerate(labels):
                table[label] = (sections[min(i, len(sections) - 1)], anchors[min(i, len(anchors) - 1)])
    return table


def docs_missing(key, text):
    """Метки G со статусом todo, по которым в конспекте нет ни одной записи и нет пропуска в журнале."""
    skipped = set(DOC_SKIP.findall(text))
    labels = []
    for g in section_rows(text, "3. Порядок генерации"):
        if len(g) >= 8 and g[7] == "todo" and g[4] not in NO_DOCS and g[4] not in labels:
            labels.append(g[4])
    return [l for l in labels if not note_records(l) and l not in skipped]


def cmd_docs(key, args):
    path, text, head = plan(key)
    if text is None:
        return fail("НЕТ PLAN.md: сначала autotest-plan")
    if args[:1] == ["skip"]:
        if len(args) < 3:
            return fail("docs <ключ ТК> skip <метка> <причина>")
        path.write_text(journal(text, "docs skip " + args[1] + ": " + " ".join(args[2:])), encoding="utf-8")
        print("ПРОПУСК ЗАПИСАН: метка " + args[1] + " - код по ней без конспекта, места без документации -> stub")
        return 0
    gens = section_rows(text, "3. Порядок генерации")
    steps = {r[0]: r for r in section_rows(text, "2. Шаги")}
    missing = docs_missing(key, text)
    table = doc_table()
    for label in sorted({g[4] for g in gens if len(g) >= 8 and g[4] not in NO_DOCS}):
        recs = note_records(label)
        mark = "пропуск в журнале" if label in DOC_SKIP.findall(text) else ("записей " + str(len(recs)) + " (" + ", ".join(
            r + " " + st for r, st in recs[:6]) + ("..." if len(recs) > 6 else "") + ")" if recs else "НЕТ ЗАПИСЕЙ")
        print("МЕТКА " + label + ": " + mark)
    if not missing:
        print("ДОКУМЕНТАЦИЯ ГОТОВА: по всем меткам G есть конспект - дальше at_tools.py next " + key)
        return 0
    for label in missing:
        section, anchor = table.get(label, ("нет в списке", "нет"))
        ids = [s.strip() for g in gens if len(g) >= 8 and g[4] == label for s in g[1].split(",")]
        acts = [steps[i][1] for i in ids if i in steps][:4]
        checks = [steps[i][2] for i in ids if i in steps and steps[i][2] not in ("-", "")][:3]
        print("")
        print("ЗАДАНИЕ для агента pvatf-docs по метке " + label + " (перед ним notes.py task " + label + " doc-notes, две строки вывода - в конец задания):")
        print("- Технология: " + label)
        print("- Раздел документации: " + section)
        print("- Вопросы:")
        print("  1. Как подключить и настроить " + (anchor if anchor != "нет" else "сервис раздела «" + section + "»")
              + ": зависимость, регистрация в конфигурации окружения, ключи настроек")
        print("  2. Каким классом и методами фрейма выполнить: " + "; ".join(acts or ["действия шагов этого раздела"]))
        print("  3. Какими matcher проверить: " + "; ".join(checks or ["ожидаемый результат шагов"]))
        print("- Якорь технологии: " + anchor)
        print("- Ключевые слова из прошлых ответов документации: нет")
        print("- Формулировки, которые уже пробовали и они НИЧЕГО не дали: нет")
        print("- Уже есть в конспекте: нет")
        print("- Артефакт: ТК: " + " | ".join("шаг " + i + " " + steps[i][1] + " -> " + steps[i][2] for i in ids if i in steps)[:1500])
    print("")
    print("ДАЛЬШЕ: по каждой метке - notes.py task, агент pvatf-docs, notes.py merge (ДАЛЬШЕ из merge - агент pvatf-examples), потом"
          " at_tools.py rules " + key + " и снова docs. Документация недоступна - at_tools.py docs " + key + " skip <метка> <причина>")
    return 1


# ---------- next / mark ----------

def package_root():
    import scaffold
    root, _ = scaffold.project_root()
    return root


def cmd_next(key):
    path, text, head = plan(key)
    if text is None:
        return fail("НЕТ PLAN.md: сначала autotest-plan")
    if head.get("plan_status") not in ("planned", "generating"):
        return fail("plan_status " + head.get("plan_status", "-") + " - генерация только по плану planned или generating", 1)
    gens = section_rows(text, "3. Порядок генерации")
    steps = {r[0]: r for r in section_rows(text, "2. Шаги")}
    todo = [g for g in gens if len(g) >= 8 and g[7] == "todo"]
    if not todo:
        print("ВСЕ G ГОТОВЫ: " + ", ".join(g[0] + " " + g[7] for g in gens) + " - дальше assemble")
        return 1
    missing = docs_missing(key, text)
    if missing:
        print("СНАЧАЛА ДОКУМЕНТАЦИЯ: по меткам " + ", ".join(missing) + " в конспекте нет записей. Код до документации не пишется."
              " Запусти at_tools.py docs " + key)
        return 1
    g = todo[0]
    tc = read(folder(key) / "TC.md")
    consts = [c for c in section_rows(text, "4. Константы") if c[0] != "-" and set(c[5].replace(" ", "").split(",")) & set(g[1].replace(" ", "").split(","))]
    variables = [v for v in section_rows(text, "5. Переменные") if v[0] != "-"]
    classes = [l[2:] for l in text.split("\n") if l.startswith("- " + g[2] + " · `")]
    root = str(Path(".").resolve())
    lines = ["ЗАДАНИЕ для агента pvatf-generator (передай дословно, всё ниже этой строки):", "",
             "- Проект: " + root,
             "- Тест-кейс: " + read(folder(key) / "TC.md").split("\n", 1)[0].lstrip("# "),
             "- Шаг генерации: " + g[0] + " · " + g[2] + " · " + g[3] + " · метка " + g[4],
             "- Справка технологии: " + str(SKILL / "references" / g[5]),
             "- Правила кода: " + root + "/" + str(folder(key) / "rules-now.md"),
             "- Конспект документации: " + root + "/" + str(folder(key) / "docs-now.md"),
             "- Как писать проверки: " + str(SKILL / "references" / "matchers.md"),
             "- Стиль шагов проекта: " + head.get("step_style", "-") + " · библиотека UI: " + head.get("ui_lib", "-"),
             "- Тест-класс (собирает скрипт, ты его не пишешь): " + head.get("test_file", "-") + " · пакет " + head.get("package", "-"),
             "- Корень пакетов: " + package_root() + " (куда класть классы - правило 13 autotest-rules.md; пакеты уже созданы скриптом)",
             "- Фрагмент записать в: " + root + "/" + str(folder(key) / "fragments" / (g[0] + ".md")),
             "- Шаги тест-кейса этого G:"]
    for sid in [s.strip() for s in g[1].split(",")]:
        r = steps.get(sid)
        if r:
            number = sid.split(".")[0]
            data = re.search(r"(?m)^\| " + re.escape(number) + r" \|(?:[^|\\]|\\.)*\|((?:[^|\\]|\\.)*)\|", tc)
            lines.append("  - Шаг " + sid + " · " + r[3] + ": " + r[1] + " · данные: " + (data.group(1).strip() if data else "-")
                         + " · ожидается: " + r[2] + " · связь данных: " + r[9])
    lines.append("- Константы этого G (имя - значение - источник - форма):")
    lines += ["  - " + c[0] + " - " + c[1] + " - " + c[2] + " - " + c[3] for c in consts] or ["  - нет"]
    lines.append("- Переменные теста (имя - шаг - откуда):")
    lines += ["  - " + v[0] + " - " + v[1] + " - " + v[2] for v in variables] or ["  - нет"]
    lines.append("- Готовые фрагменты прошлых G (их переменные доступны): " + (", ".join(
        p.stem for p in sorted((folder(key) / "fragments").glob("G-*.md"))) or "нет"))
    lines.append("- Классы шагов проекта для этой технологии (переиспользуй, если подходят):")
    lines += ["  - " + c for c in classes] or ["  - нет"]
    import at_review
    fixes = at_review.fixes(key, g[0])
    if fixes:
        lines.append("- ИСПРАВЬ (находки проверки, ревью или запуска в коде этого G; место в тест-классе правишь во фрагменте;"
                     " как исправлять - " + str(SKILL / "references" / "generation.md") + ", раздел «Исправление находок check»;"
                     " фрагмент перепиши целиком в тот же файл):")
        lines += ["  - " + f for f in fixes]
    print("\n".join(lines))
    return 0


FIX_KINDS = ("- РЕВЬЮ ", "- ПРОВЕРКА ", "- ЗАПУСК ")
FRAG_STAMP = re.compile(r"(?m)^- Фрагмент до исправления: (\S+)$")
PLACE = re.compile(r"([\w./\\:-]+?\.(?:java|kt)):\[?(\d+)")
CHECK_ROUNDS = 3


def frag_sha(key, gid):
    import hashlib
    return hashlib.sha1(read(folder(key) / "fragments" / (gid + ".md")).encode("utf-8")).hexdigest()[:12]


def fix_head(key, gid, title):
    """Шапка fix/<G-n>.md: отпечаток фрагмента до исправления. mark ok сверяет его - фрагмент должен переписать агент."""
    return "# " + title + " " + gid + "\n\n- Фрагмент до исправления: " + frag_sha(key, gid) + "\n\n"


def fix_pending(key, gid):
    stamp = FRAG_STAMP.search(read(folder(key) / "fix" / (gid + ".md")))
    return bool(stamp) and stamp.group(1) == frag_sha(key, gid)


def cmd_mark(key, gid, status):
    path, text, head = plan(key)
    if text is None:
        return fail("НЕТ PLAN.md")
    if status not in STATUSES:
        return fail("статус - один из: " + ", ".join(STATUSES))
    pattern = re.compile(r"(?m)^(\| " + re.escape(gid) + r" \|(?:[^|\n]*\|){6}) *\w+ *\|$")
    if not pattern.search(text):
        return fail("в разделе 3 плана нет строки " + gid, 1)
    frag = folder(key) / "fragments" / (gid + ".md")
    if status == "ok" and not frag.is_file():
        return fail("нет фрагмента fragments/" + gid + ".md - агент его не записал; статус не меняю", 1)
    if status == "ok" and fix_pending(key, gid):
        return fail("ФРАГМЕНТ НЕ ИЗМЕНЁН: у " + gid + " есть задание ИСПРАВЬ (fix/" + gid + ".md), а fragments/" + gid + ".md"
                    " тот же, что до него. Передай задание из next " + key + " агенту pvatf-generator дословно - исправляет он."
                    " Сам код и фрагмент не правь", 1)
    if status == "ok" and head.get("step_style") == "flow":
        problems = flow_fragment_problems(read(frag))
        if problems:
            return fail("ФРАГМЕНТ НЕ ПО СТИЛЮ flow: " + "; ".join(problems) + ". Цепочку FlowRunner собирает скрипт:"
                        " во фрагменте только строки .step(...) и комментарии «// Шаг». Верни " + gid + " агенту"
                        " pvatf-generator: mark " + key + " " + gid + " todo, потом next " + key + ". Сам фрагмент не правь", 1)
    if status in ("stub", "blocked") and not frag.is_file():
        # заглушка с комментарием «// Шаг <n>» на каждый шаг G: проверка покрытия видит шаг,
        # а строка STUB уходит в итог человеку
        steps = {r[0]: r for r in section_rows(text, "2. Шаги")}
        row = next((g for g in section_rows(text, "3. Порядок генерации") if g[0] == gid), None)
        body = []
        for sid in (row[1].replace(" ", "").split(",") if row else []):
            action = steps[sid][1] if sid in steps and len(steps[sid]) > 1 else "-"
            body += ["// Шаг " + sid + ": " + action,
                     "// STUB " + gid + ": фрагмент не получен, шаг дописать вручную"]
        if not body:
            body = ["// STUB " + gid + ": фрагмент не получен, шаг дописать вручную"]
        frag.parent.mkdir(parents=True, exist_ok=True)
        frag.write_text("# " + gid + "\n\n- Статус: " + status + "\n- Файлы шагов: -\n\n## imports\n```java\n```\n\n"
                        "## fields\n```java\n```\n\n## body\n```java\n" + "\n".join(body) + "\n```\n", encoding="utf-8")
    text = pattern.sub(lambda m: m.group(1) + " " + status + " |", text, count=1)
    if head.get("plan_status") == "planned" or (status == "todo" and head.get("plan_status") in ("assembled", "checked", "reviewed")):
        text = set_head(text, "plan_status", "generating")
    path.write_text(journal(text, gid + " -> " + status), encoding="utf-8")
    left = [g[0] for g in section_rows(text, "3. Порядок генерации") if len(g) >= 8 and g[7] == "todo"]
    print("ОТМЕЧЕНО: " + gid + " " + status + " · осталось todo: " + (", ".join(left) or "нет - дальше assemble"))
    return 0


# ---------- assemble ----------

def fragment(path):
    text = read(path)
    blocks = {}
    for name in ("imports", "fields", "body"):
        m = re.search(r"(?ms)^## " + name + r"\s*\n```(?:java|kotlin)?\n(.*?)```", text)
        blocks[name] = m.group(1).rstrip() if m else ""
    status = re.search(r"(?m)^- Статус:\s*(\w+)", text)
    files = re.search(r"(?m)^- Файлы шагов:\s*(.*)$", text)
    flow = re.search(r"(?m)^- Класс-флоу:\s*(\S+)", text)
    return {"status": status.group(1) if status else "-", "files": files.group(1) if files else "-",
            "flow": flow.group(1) if flow else "-", **blocks}


def brace_depths(lines):
    """Глубина фигурных скобок в начале и в конце каждой строки; скобки в строках "..." не считаются."""
    depth, out = 0, []
    for line in lines:
        start = depth
        code = re.sub(r'"(?:[^"\\]|\\.)*"', '""', line.split("//", 1)[0])
        depth += code.count("{") - code.count("}")
        out.append((start, depth))
    return out


def flow_fragment_problems(text):
    """Стиль flow: тело фрагмента - звенья одной цепочки. Список нарушений; пусто - фрагмент годен."""
    body = fragment_text_block(text, "body")
    problems = []
    if re.search(r"\bflowRunnerFor\s*\(", body):
        problems.append("в body есть flowRunnerFor")
    if re.search(r"\.run\s*\(\s*\)", body):
        problems.append("в body есть .run()")
    lines = body.split("\n")
    if not re.search(r"(?m)^\s*\.step\s*\(", body) and not re.search(r"//\s*STUB\b", body):
        problems.append("в body нет ни одного .step(...)")
    for line, (start, _) in zip(lines, brace_depths(lines)):
        code = line.split("//", 1)[0].strip()
        if code and start == 0 and code.endswith(";"):
            problems.append("строка с «;» вне .step: " + code[:60])
            break
    if not re.search(r"(?m)^- Класс-флоу:\s*[A-Z]\w*\s*$", text):
        problems.append("нет строки «- Класс-флоу: <Имя>»")
    return problems


def fragment_text_block(text, name):
    m = re.search(r"(?ms)^## " + name + r"\s*\n```(?:java|kotlin)?\n(.*?)```", text)
    return m.group(1).rstrip() if m else ""


def flow_class(head, parts):
    """Класс-флоу теста: строка «- Класс-флоу:» первого фрагмента, где она есть; нет - <тест без Test(s)>Flow."""
    for p in parts:
        if re.fullmatch(r"[A-Z]\w*", p.get("flow", "-")):
            return p["flow"]
    return re.sub(r"Tests?$", "", head["class"]) + "Flow"


def flow_chain(lines, flow):
    """Строки фазы (комментарии «// Шаг» и звенья .step) -> одна цепочка FlowRunner с .run() в конце."""
    if not [l for l in lines if l.strip()]:
        return []
    links = []
    for line in (l.strip() for l in lines if l.strip()):  # звено и комментарий - на отступе цепочки, продолжение - глубже
        links.append(("        " if line.startswith((".", "//")) else "                ") + line)
    return ["FlowRunner.flowRunnerFor(" + flow + ".class)"] + links + ["        .run();"]


STEP_MARK = re.compile(r"^\s*//\s*Шаг\s+([0-9]+(?:\.[0-9]+)?)\s*:")
DECL = re.compile(r"^(\s*)(?:final\s+)?([A-Z][\w.]*(?:<[^=;]*>)?(?:\[\])?)\s+([a-z]\w*)\s*=\s*(.*)$")
PHASE = {"SETUP": "before", "TEARDOWN_CLEANUP": "after"}


def split_phases(parts, types):
    """Тела фрагментов -> строки трёх методов: before (SETUP), test, after (TEARDOWN_CLEANUP).
    Граница - комментарий «// Шаг <id>:»; строки до первого комментария идут с первым шагом фрагмента."""
    phases = {"before": [], "test": [], "after": []}
    for p in parts:
        lines = p["body"].split("\n")
        first = next((STEP_MARK.match(l).group(1) for l in lines if STEP_MARK.match(l)), None)
        current = PHASE.get(types.get(first, ""), "test")
        chunk = []
        for line in lines:
            mark = STEP_MARK.match(line)
            if mark:
                nxt = PHASE.get(types.get(mark.group(1), ""), "test")
                if nxt != current and chunk:
                    phases[current].append(chunk)
                    chunk = []
                current = nxt
            chunk.append(line)
        if chunk:
            phases[current].append(chunk)
    return {k: [l for c in v for l in c + [""]][:-1] if v else [] for k, v in phases.items()}


def lift_shared(phases):
    """Переменная объявлена в одном методе и нужна в другом -> поле класса, в методе - присваивание."""
    fields = []
    for name, lines in phases.items():
        others = "\n".join(l for k, v in phases.items() if k != name for l in v)
        for index, line in enumerate(lines):
            m = DECL.match(line)
            if m and re.search(r"\b" + re.escape(m.group(3)) + r"\b", others):
                fields.append("private " + m.group(2) + " " + m.group(3) + ";")
                lines[index] = m.group(1) + m.group(3) + " = " + m.group(4)
    return fields


FIELD_NAME = re.compile(r"^(?:@\w+(?:\([^)]*\))?\s+)*(?:(?:private|public|protected|static|final)\s+)*"
                        r"[A-Za-z_][\w.]*(?:<[^=;]*>)?(?:\[\])?\s+([A-Za-z_]\w*)\s*(?:=|;)")


def field_statements(block):
    """Блок fields фрагмента -> объявления целиком: строки до «;» в конце. Строка продолжения (SQL, условия
    через «+») остаётся со своим объявлением - знак «=» внутри строки не считается новым полем."""
    out, current = [], []
    for line in block.split("\n"):
        line = line.strip()
        if not line:
            continue
        current.append(line)
        if line.endswith(";") or (len(current) == 1 and line.startswith(("//", "@")) and not FIELD_NAME.match(line)):
            out.append(current)
            current = []
    if current:
        out.append(current)
    return out


def cmd_assemble(key):
    path, text, head = plan(key)
    if text is None:
        return fail("НЕТ PLAN.md")
    gens = section_rows(text, "3. Порядок генерации")
    not_ready = [g[0] + " " + g[7] for g in gens if len(g) >= 8 and g[7] not in ("ok", "stub", "blocked")]
    if not_ready:
        return fail("НЕ ГОТОВЫ: " + ", ".join(not_ready) + " - сначала next/mark по каждому G", 1)
    parts = [fragment(folder(key) / "fragments" / (g[0] + ".md")) for g in gens]
    imports, fields, owners, clashes = [], [], {}, {}
    for g, p in zip(gens, parts):
        for line in p["imports"].split("\n"):
            line = line.strip()
            if line.startswith("import ") and line not in imports:
                imports.append(line)
        for statement in field_statements(p["fields"]):
            name = FIELD_NAME.match(statement[0])
            if name and name.group(1) in owners:
                first_g, first = owners[name.group(1)]
                if " ".join(first).split() != " ".join(statement).split():  # то же имя, другое значение - не теряем молча
                    clashes.setdefault(g[0], []).append("ПРОВЕРКА поле " + name.group(1) + " уже объявлено в " + first_g
                                                        + " с другим значением. Нужно: используй поле " + first_g
                                                        + " или дай своему полю другое имя (и замени его в теле)")
                continue  # то же объявление уже есть
            if not name and "\n".join(statement) in "\n".join(fields):
                continue  # тот же комментарий или аннотация уже есть
            fields += statement
            if name:
                owners[name.group(1)] = (g[0], statement)
    if clashes:
        import at_review
        for gid, lines in clashes.items():
            fix = at_review.fix_path(key, gid)
            fix.parent.mkdir(parents=True, exist_ok=True)
            fix.write_text(fix_head(key, gid, "Конфликт полей при сборке") + "\n".join("- " + l for l in lines) + "\n", encoding="utf-8")
            cmd_mark(key, gid, "todo")
            for l in lines:
                print("  - " + gid + ": " + l)
        path.write_text(journal(read(path), "assemble -> конфликт полей: " + ", ".join(sorted(clashes))), encoding="utf-8")
        return fail("КОНФЛИКТ ПОЛЕЙ: тест-класс не собран, " + ", ".join(sorted(clashes)) + " вернул в todo. ДАЛЬШЕ: next " + key
                    + " -> задание агенту pvatf-generator дословно -> mark ok -> assemble. Сам фрагменты не правь", 1)
    tc_head = read(folder(key) / "TC.md").split("\n", 1)[0].lstrip("# ")
    title = tc_head.split("·", 1)[1].strip() if "·" in tc_head else tc_head
    types = {r[0]: r[3] for r in section_rows(text, "2. Шаги") if len(r) > 3}
    phases = split_phases(parts, types)
    for line in lift_shared(phases):
        if line not in fields:
            fields.append(line)
    for extra, phase in (("import org.junit.jupiter.api.BeforeEach;", "before"), ("import org.junit.jupiter.api.AfterEach;", "after")):
        if phases[phase] and extra not in imports:
            imports.append(extra)
    target = Path(head["test_file"])
    appending = target.is_file() and MARK + key not in [line.strip() for line in read(target).splitlines()] and head.get("method", "-") != "-"
    if head.get("step_style") == "flow":
        # MR-44: одна цепочка FlowRunner на метод - один экземпляр флоу, его поля доступны всем шагам
        # подготовка и очистка - звенья той же цепочки в порядке ТК: отдельная цепочка в @BeforeEach или @AfterEach
        # получила бы новый экземпляр флоу без значений прошлых шагов
        flow = flow_class(head, parts)
        phases["test"] = flow_chain(phases["before"] + phases["test"] + phases["after"], flow)
        phases["before"], phases["after"] = [], []
        import scaffold
        for name in ("FlowRunner", flow):
            if any(re.search(r"\." + name + r";$", i) for i in imports):
                continue
            full = scaffold.resolve(name, head["package"])
            if full:
                imports.append("import " + full + ";")
            elif full == "":
                imports.append("// ЗАПОЛНИ: import <пакет>." + name + "; - пакета нет в проекте и в конспекте")
    for extra in ("import io.qameta.allure.TmsLink;", "import org.junit.jupiter.api.DisplayName;", "import org.junit.jupiter.api.Test;"):
        if extra not in imports:
            imports.append(extra)
    base_fqn = head.get("base_fqn", "-")
    if "." in base_fqn and base_fqn.rsplit(".", 1)[0] != head["package"] and ("import " + base_fqn + ";") not in imports:
        imports.append("import " + base_fqn + ";")  # BaseTest в <корень>, тест - в <корень>.tests
    name = head["class"]
    method = name[0].lower() + name[1:-4] if name.endswith("Test") and len(name) > 4 else "scenario"
    if re.fullmatch(r"[a-z][A-Za-z0-9_]*", head.get("method", "-")):
        method = head["method"]  # имя метода старого теста - один в один
    tms = [] if key.startswith("NOTC-") else ["    @TmsLink(\"" + key + "\")"]  # ТК нет: служебный ключ в тест не ставится
    shown = (title if key.startswith("NOTC-") else "[" + key + "] " + title).replace("\\", "\\\\").replace("\"", "\\\"")
    if appending:
        return append_test(path, text, key, target, imports, fields, phases, method, tms, shown, gens, parts)
    base = head.get("base_class", "-")
    out = ["package " + head["package"] + ";", ""] + sorted(imports) + ["", MARK + key,
           "public class " + name + (" extends " + base if base not in ("", "-") else "") + " {", ""]
    out += ["    " + f for f in fields] + ([""] if fields else [])
    suffix = method[0].upper() + method[1:]
    if phases["before"]:
        out += ["    @BeforeEach", "    void before" + suffix + "() {"]
        out += [("        " + l if l.strip() else "") for l in phases["before"]] + ["    }", ""]
    out += ["    @Test"] + tms + ["    @DisplayName(\"" + shown + "\")", "    void " + method + "() {"]
    out += [("        " + l if l.strip() else "") for l in phases["test"]]
    out += ["    }"]
    if phases["after"]:
        out += ["", "    @AfterEach", "    void after" + suffix + "() {"]
        out += [("        " + l if l.strip() else "") for l in phases["after"]] + ["    }"]
    out += ["}", ""]
    if target.is_file() and MARK + key not in [line.strip() for line in read(target).splitlines()]:
        return fail("ФАЙЛ ЕСТЬ: " + str(target) + " создан не autotest-gen - не перезаписываю; поменяй class в плане", 1)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text("\n".join(out), encoding="utf-8")
    stubs = [g[0] for g, p in zip(gens, parts) if p["status"] != "ok" or not p["body"].strip() or re.search(r"//\s*STUB\b", p["body"])]
    text = set_head(text, "plan_status", "assembled")
    path.write_text(journal(text, "assemble -> " + str(target)), encoding="utf-8")
    print("СОБРАНО: " + str(target) + " · фрагментов " + str(len(parts)) + " · импортов " + str(len(imports)) + " · полей " + str(len(fields)))
    print("ЗАГЛУШКИ: " + (", ".join(stubs) or "нет"))
    print("МЕТОДЫ: @BeforeEach %s · @Test · @AfterEach %s" % ("есть" if phases["before"] else "нет", "есть" if phases["after"] else "нет"))
    return 0


APPEND_END = "// Конец теста autotest-gen "


def append_test(path, text, key, target, imports, fields, phases, method, tms, shown, gens, parts):
    """Класс старого теста уже есть в проекте: тест дописывается в него между метками, остальной код класса не меняется.
    Подготовка и очистка теста - в его методе (try / finally): @BeforeEach класса выполнялся бы для всех его тестов."""
    source = read(target)
    lines = source.split("\n")
    start = [i for i, l in enumerate(lines) if l.strip() == MARK + key]
    if start:  # повторная сборка: старый блок этого теста убирается
        end = next((i for i in range(start[0], len(lines)) if lines[i].strip() == APPEND_END + key), start[0])
        first = start[0] - 1 if start[0] > 0 and not lines[start[0] - 1].strip() else start[0]
        del lines[first:end + 1]
    if re.search(r"\bvoid\s+" + re.escape(method) + r"\s*\(", "\n".join(lines)):
        return fail("МЕТОД ЕСТЬ: в " + str(target) + " уже есть метод " + method + " - тест не дописан."
                    " Покажи эту строку человеку и спроси одной строкой «Метод " + method + " уже есть в классе: заменить его?»", 1)
    have = set(l.strip() for l in lines)
    last_import = max([i for i, l in enumerate(lines) if l.startswith("import ")] or
                      [next((i for i, l in enumerate(lines) if l.startswith("package ")), 0)])
    new_imports = [i for i in sorted(imports) if i not in have and i not in ("import org.junit.jupiter.api.BeforeEach;",
                                                                              "import org.junit.jupiter.api.AfterEach;")]
    lines[last_import + 1:last_import + 1] = new_imports
    names = set(re.findall(r"\b([A-Za-z_]\w*)\s*[=;]", "\n".join(lines)))
    block = ["    " + MARK + key]
    block += ["    " + f for f in fields if not (re.search(r"\b([A-Za-z_]\w*)\s*[=;]", f) and re.search(r"\b([A-Za-z_]\w*)\s*[=;]", f).group(1) in names)]
    block += ["", "    @Test"] + tms + ["    @DisplayName(\"" + shown + "\")", "    void " + method + "() {"]
    pad = "            " if phases["after"] else "        "
    body = [(pad + l if l.strip() else "") for l in phases["before"] + phases["test"]]
    if phases["after"]:
        block += ["        try {"] + body + ["        } finally {"] + [("            " + l if l.strip() else "") for l in phases["after"]] + ["        }"]
    else:
        block += body
    block += ["    }", "    " + APPEND_END + key]
    close = max(i for i, l in enumerate(lines) if l.strip() == "}")
    lines[close:close] = [""] + block
    target.write_text("\n".join(lines), encoding="utf-8")
    stubs = [g[0] for g, p in zip(gens, parts) if p["status"] != "ok" or not p["body"].strip() or re.search(r"//\s*STUB\b", p["body"])]
    path.write_text(journal(set_head(text, "plan_status", "assembled"), "assemble -> дописан в " + str(target)), encoding="utf-8")
    print("ДОПИСАНО: " + str(target) + " · метод " + method + " · класс уже был в проекте, его остальной код не менялся")
    print("ЗАГЛУШКИ: " + (", ".join(stubs) or "нет"))
    print("МЕТОДЫ: @Test" + (" · подготовка и очистка - внутри метода (try / finally)" if phases["before"] or phases["after"] else ""))
    return 0


# ---------- check ----------

def norm(finding):
    """Находка без номеров строк: после пересборки класса строки сдвигаются, а находка та же."""
    return re.sub(r":\[?\d+\]?", "", finding.replace("\\", "/")).strip()


def accepted(key):
    """Находки, оставленные человеку (ACCEPTED.md): у места нет G-хозяина или так решил человек. check их не считает."""
    return {norm(l[2:].split(" · решение: ")[0]) for l in read(folder(key) / "ACCEPTED.md").splitlines() if l.startswith("- ")}


def accept(key, items, why):
    path = folder(key) / "ACCEPTED.md"
    old = read(path) or "# Оставлено человеку " + key + "\n\nНаходки, которые агент не исправляет. check их не считает, итог - «Осталось человеку».\n\n"
    have = accepted(key)
    new = ["- " + i + " · решение: " + why for i in items if norm(i) not in have]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(old + "".join(l + "\n" for l in new), encoding="utf-8")
    return len(new)


def cmd_check(key, compile_on):
    path, text, head = plan(key)
    if text is None:
        return fail("НЕТ PLAN.md")
    target = Path(head.get("test_file", "-"))
    if not target.is_file():
        return fail("НЕТ ТЕСТ-КЛАССА " + str(target) + " - сначала assemble")
    findings = []
    lines = read(target).splitlines()
    marks = [i for i, l in enumerate(lines) if l.strip() in (MARK + key, APPEND_END + key)]
    if len(marks) == 2:  # тест дописан в класс человека: проверяется только его блок, чужие строки - пустые
        lines = [l if marks[0] <= i <= marks[1] else "" for i, l in enumerate(lines)]
    findings += scan(str(target), lines, CHECKS + TEST_ONLY)
    if head.get("package", "-") not in read(target).split("\n", 1)[0]:
        findings.append("ПАКЕТ %s - первая строка не package %s" % (target, head.get("package")))
    steps_files = set()
    for frag in sorted((folder(key) / "fragments").glob("G-*.md")):
        for item in re.findall(r"`?([\w./\\-]+\.(?:java|kt))`?", fragment(frag)["files"]):
            steps_files.add(item)
    for item in sorted(steps_files):
        if Path(item).is_file():
            findings += scan(item, read(item).splitlines(), CHECKS)
        else:
            findings.append("ФАЙЛ %s - назван во фрагменте, но его нет" % item)
    body = read(target)
    for row in section_rows(text, "2. Шаги"):
        if not re.search(r"//\s*Шаг\s+" + re.escape(row[0]) + r"(?=\s|:|$)", body, re.M):
            findings.append("ПОКРЫТИЕ шаг %s - в тест-методе нет комментария «// Шаг %s: ...»: шаг не сгенерирован" % (row[0], row[0]))
    status, details = ("skipped", ["--no-compile"]) if not compile_on else compile_project(540)
    if status == "failed":
        findings += ["КОМПИЛЯЦИЯ " + d for d in details]
    left = accepted(key)
    real = [f for f in findings if not f.startswith("STUB ") and norm(f) not in left]  # заглушка и принятое - не находки
    kept = [f for f in findings if not f.startswith("STUB ") and norm(f) in left]
    stubs = [f for f in findings if f.startswith("STUB ")]
    report = ["# Проверка автотеста " + key, "", "- Тест-класс: " + str(target), "- Компиляция: " + status,
              "- Находок: " + str(len(real)), "- Заглушек: " + str(len(stubs)), "", "| Находка |", "|---------|"]
    report += ["| " + f.replace("|", "\\|") + " |" for f in findings] or ["| нет |"]
    (folder(key) / "CHECK.md").write_text("\n".join(report) + "\n", encoding="utf-8")
    for f in findings:
        print(f)
    print("КОМПИЛЯЦИЯ: " + status + (" · " + details[0] if details else ""))
    if stubs:
        print("ЗАГЛУШКИ: " + str(len(stubs)) + " - это не находки, агенту не уходят. Итог: строки STUB - в «Осталось человеку»")
    if kept:
        print("ОСТАВЛЕНО ЧЕЛОВЕКУ: " + str(len(kept)) + " (ACCEPTED.md) - не находки для агента. Итог: эти строки - в «Осталось человеку»")
    print("ИТОГ: находок " + str(len(real)) + (" - чисто" if not real else
          " - дальше at_tools.py fix " + key + ": находки уйдут агенту pvatf-generator. Сам код не правь"))
    if not real and status in ("ok", "skipped"):
        text = set_head(text, "plan_status", "checked")
        if "run_status:" in text.split("\n---", 1)[0]:
            text = set_head(text, "run_status", "-")  # код после проверки ещё не запускался
        path.write_text(journal(text, "check -> чисто"), encoding="utf-8")
        print("plan_status: checked")
    return 0 if not real and status in ("ok", "skipped") else 1


# ---------- run / report ----------

RUN_TIMEOUT = 540
STAND = re.compile(r"ConnectException|Connection refused|Connection reset|UnknownHost|NoRouteToHost|No route to host|"
                   r"SocketTimeout|Read timed out|connect timed out|SSLHandshake|PKIX path|"
                   r"\b(?:status|code|статус)\D{0,12}(?:401|403|502|503|504)\b", re.I)
CHECK_FAIL = re.compile(r"AssertionError|AssertionFailedError|ComparisonFailure|MultipleFailuresError|SoftAssert", re.I)
# окружение проекта: сервис не зарегистрирован, нет настроек или драйвера - чинит агент окружения, а не генератор
ENVIRONMENT = re.compile(r"ServiceNotFound|IllegalConfig|ConfigurationException|DatabaseConnectionError|No suitable driver|"
                         r"ClassNotFoundException\S*:\s*\S*(?:Driver|jdbc)|NoClassDefFoundError|"
                         r"(?:properties|\.yml|\.yaml)\S*\s*(?:not found|не найден)|Missing (?:configuration|property)", re.I)


def set_or_add_head(text, name, value):
    if re.search(r"(?m)^" + name + r":", text.split("\n---", 1)[0] if text.startswith("---") else ""):
        return set_head(text, name, value)
    return re.sub(r"(?m)^(plan_status:[^\n]*)$", r"\1\n" + name + ": " + value, text, count=1)


def module_of(test_file):
    """Каталог модуля сборки: часть пути тест-класса до src/. Корень проекта -> ''."""
    parts = Path(test_file).parts
    if "src" not in parts:
        return ""
    return "/".join(parts[:parts.index("src")])


def run_argv(env, head):
    """Команда запуска одного тест-класса из команды компиляции ENV.json. Возвращает (argv, отчёты) или (None, причина)."""
    project = env.get("project", {})
    base = project.get("compile_argv") or project.get("compile_command", "-").split()
    if not base or base == ["-"]:
        return None, "нет команды компиляции в ENV.json - запусти env-check"
    base = [shutil.which(base[0]) or base[0]] + list(base[1:])  # Windows: mvn -> полный путь к mvn.cmd
    tool = Path(base[0]).name.lower()
    module = module_of(head.get("test_file", ""))
    fqn = (head.get("package", "-") + "." if head.get("package", "-") != "-" else "") + head.get("class", "")
    root = Path(module) if module else Path(".")
    if "mvn" in tool:
        argv = [base[0], "-B"] + (["-pl", module, "-am"] if module else []) + [
            "test", "-Dtest=" + head.get("class", ""), "-Dsurefire.failIfNoSpecifiedTests=false", "-DfailIfNoTests=false"]
        return argv, [root / "target" / "surefire-reports" / ("TEST-" + fqn + ".xml")]
    if "gradle" in tool:
        task = (":" + module.replace("/", ":") + ":test") if module else "test"
        return [base[0], task, "--tests", fqn], [root / "build" / "test-results" / "test" / ("TEST-" + fqn + ".xml")]
    return None, "сборка не Maven и не Gradle (" + base[0] + ") - команду запуска даст человек"


def kind_of(text):
    if STAND.search(text):
        return "СТЕНД"
    if ENVIRONMENT.search(text):
        return "ОКРУЖЕНИЕ"
    if CHECK_FAIL.search(text):
        return "ПРОВЕРКА"
    return "КОД"


def parse_report(path, names=None):
    """JUnit XML -> (счётчики, падения [(метод, вид, сообщение, место)]). Место - первая строка стека в файле
    кода теста (names: имя файла -> путь), «<путь>:<строка>»; нет такой - «-»."""
    names = names or {}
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
                place = next((names[f] + ":" + n for f, n in re.findall(r"\((\w+\.(?:java|kt)):(\d+)\)", body) if f in names), "-")
                falls.append((case.get("name", "-"), kind_of(body), first[:300], place))
    return counts, falls


def report_result(key, path, text, head, reports, since, run_status, command, tail):
    found = [r for r in reports if r.is_file() and r.stat().st_mtime >= since]
    counts, falls = (None, [])
    import at_review
    if found:
        counts, falls = parse_report(found[0], {Path(c).name: c.replace("\\", "/") for c in at_review.code(key, text, head)})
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
             "- Команда: " + command, "- Результат: " + status, "- Отпечаток кода: " + at_review.stamp(key, text, head)]
    if counts:
        lines.append("- Тестов: %d · упало: %d · пропущено: %d" % (counts["tests"], counts["failures"] + counts["errors"], counts["skipped"]))
    lines += ["", "| Тест-метод | Вид | Сообщение | Место |", "|------------|-----|-----------|-------|"]
    lines += ["| %s | %s | %s | %s |" % (m, k, s.replace("|", "\\|"), w) for m, k, s, w in falls] or ["| нет | - | - | - |"]
    if status in ("no-report", "timeout", "error") and tail:
        lines += ["", "Последние строки вывода:", "", "```"] + tail + ["```"]
    (folder(key) / "RUN.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    path.write_text(journal(set_or_add_head(text, "run_status", status), "run -> " + status), encoding="utf-8")
    print("ЗАПУСК: " + command)
    if counts:
        print("РЕЗУЛЬТАТ: %s · тестов %d · упало %d · пропущено %d" % (status, counts["tests"], counts["failures"] + counts["errors"], counts["skipped"]))
    else:
        print("РЕЗУЛЬТАТ: " + status + " - отчёта " + str(reports[0]) + " нет")
        for line in tail[-15:]:
            print("  " + line)
    for m, k, s, w in falls:
        print("ПАДЕНИЕ " + m + " " + k + ": " + s + (" · место " + w if w != "-" else ""))
    print("ОТЧЁТ: " + str(folder(key) / "RUN.md").replace("\\", "/"))
    return 0 if status == "passed" else 1


def cmd_run(key, args):
    import json
    import subprocess
    import time
    path, text, head = plan(key)
    if text is None:
        return fail("НЕТ PLAN.md")
    import at_review
    if head.get("plan_status") != "reviewed" or not at_review.reviewed_ok(key, text, head):
        return fail("СНАЧАЛА check и review: plan_status " + head.get("plan_status", "-") + " - запуск только после чистой проверки"
                    " и ревью кода (код меняли после ревью - снова check и review)", 1)
    if not Path(head.get("test_file", "-")).is_file():
        return fail("НЕТ ТЕСТ-КЛАССА " + head.get("test_file", "-"))
    try:
        env = json.loads(read(DATA / "ENV.json") or "{}")
    except ValueError:
        env = {}
    argv, reports = run_argv(env, head)
    if argv is None:
        return fail("НЕЛЬЗЯ ЗАПУСТИТЬ: " + reports, 1)
    command = " ".join(argv)
    if "--dry-run" in args:
        print("КОМАНДА: " + command)
        print("ОТЧЁТ СБОРКИ: " + str(reports[0]).replace("\\", "/"))
        return 0
    if "--report-only" in args:
        return report_result(key, path, text, head, reports, 0, "no-report", command + " (запускал человек)", [])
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


RUNS = 3  # первый запуск и 2 круга починки кода
FIX_RUN_ROUNDS = RUNS - 1  # круги считаются только по fix -> ЗАПУСК: падения окружения и стенда их не тратят
ENV_ROUNDS = 2  # круги правки окружения после падений ОКРУЖЕНИЕ (агент pvatf-env-fixer)


def run_rounds(text):
    return len(re.findall(r"fix -> ЗАПУСК", text))


def code_items(run):
    """Строки RUN.md с падением КОД: (метод, сообщение, место)."""
    return re.findall(r"(?m)^\| (\S+) \| КОД \| (.*) \| (\S+) \|$", run)


def cmd_done(key):
    """Можно ли писать итог «Задача выполнена»: последний запуск прошёл на том коде, который сейчас в файлах."""
    import at_review
    path, text, head = plan(key)
    if text is None:
        return fail("НЕТ PLAN.md")
    if head.get("plan_status") != "reviewed" or not at_review.reviewed_ok(key, text, head):
        print("ДЕЙСТВИЕ: check и review - код не прошёл проверку и ревью в текущем виде (шаги 5-6), потом run")
        return 1
    run = read(folder(key) / "RUN.md")
    result = re.search(r"(?m)^- Результат: (\S+)", run)
    if head.get("run_status", "-") in ("", "-") or not result:
        print("ДЕЙСТВИЕ: run - тест ещё не запускался на этом коде. Запусти без вопроса человеку (шаг 8)")
        return 1
    mark = re.search(r"(?m)^- Отпечаток кода: (\S+)", run)
    if not mark or mark.group(1) != at_review.stamp(key, text, head):
        print("ДЕЙСТВИЕ: снова run - код менялся после последнего запуска")
        return 1
    if result.group(1) == "passed":
        print("ИТОГ: тест прошёл на текущем коде - итог «Задача выполнена»")
        return 0
    rounds = run_rounds(text)
    env_falls = re.findall(r"(?m)^\| (\S+) \| ОКРУЖЕНИЕ \|", run)
    setup = DATA / "ENV-SETUP.md"
    if env_falls and setup.is_file() and setup.stat().st_mtime > (folder(key) / "RUN.md").stat().st_mtime:
        print("ДЕЙСТВИЕ: снова run - окружение исправлено после последнего запуска (ENV-SETUP.md новее RUN.md)")
        return 1
    if env_falls and len(re.findall(r"done -> ОКРУЖЕНИЕ", text)) >= ENV_ROUNDS:
        print("ИТОГ: тест не прошёл (окружение) - " + str(ENV_ROUNDS) + " круга правки окружения не помогли."
              " Итог запуска, падения ОКРУЖЕНИЕ - в «Осталось человеку». Конфиги сам не правь")
        return 0
    if env_falls:
        if text.rfind("run -> ") > text.rfind("done -> ОКРУЖЕНИЕ"):  # повторный done на том же запуске круг не считает
            path.write_text(journal(text, "done -> ОКРУЖЕНИЕ: " + ", ".join(env_falls)), encoding="utf-8")
        print("ДЕЙСТВИЕ: env_fix.py task " + key + " - падения ОКРУЖЕНИЕ (" + ", ".join(env_falls) + "): сервис, настройки"
              " или драйвер. Скрипт env-check выдаст задание агенту pvatf-env-fixer, потом env_fix.py merge и снова run."
              " Конфиги и код сам не правь. Круги починки кода это не тратит")
        return 1
    left = accepted(key)
    code_falls = [m for m, msg, w in code_items(run) if norm(m + " КОД: " + msg + " · место " + w) not in left]
    if code_falls and rounds < FIX_RUN_ROUNDS:
        print("ДЕЙСТВИЕ: fix " + key + " - падения КОД (" + ", ".join(code_falls) + ") уйдут агенту pvatf-generator;"
              " потом next -> агент -> mark ok, assemble, check, review и снова run. Сам код не правь."
              " Кругов починки " + str(rounds) + " из " + str(FIX_RUN_ROUNDS))
        return 1
    print("ИТОГ: тест не прошёл (" + result.group(1) + ") - итог запуска, падения - в «Осталось человеку»"
          + (" (кругов починки больше нет)" if code_falls else ""))
    return 0


def cmd_fix(key):
    """Находки check или падения КОД запуска -> задания агенту pvatf-generator. Основной чат код не правит:
    G - хозяин места - возвращается в todo, строки находок - в fix/<G-n>.md, их покажет next в разделе ИСПРАВЬ."""
    import at_review
    path, text, head = plan(key)
    if text is None:
        return fail("НЕТ PLAN.md")
    status = head.get("plan_status")
    tail = text.split("check -> чисто")[-1]
    if status == "assembled":
        kind = "ПРОВЕРКА"
        items = [l[2:-2].replace("\\|", "|") for l in read(folder(key) / "CHECK.md").splitlines()
                 if l.startswith("| ") and l not in ("| Находка |", "| нет |") and not l.startswith("| STUB ")]
        if len(re.findall(r"fix -> ПРОВЕРКА", tail)) >= CHECK_ROUNDS:
            return fail("СТОП: " + str(CHECK_ROUNDS) + " круга исправления check не дали чистой проверки. Итог: находки из CHECK.md"
                        " - в «Осталось человеку». Сам код не правь", 1)
    elif status == "reviewed" and head.get("run_status") == "failed":
        kind = "ЗАПУСК"
        left = accepted(key)
        items = [i for i in (m + " КОД: " + msg + " · место " + w for m, msg, w in code_items(read(folder(key) / "RUN.md")))
                 if norm(i) not in left]
        if run_rounds(text) >= FIX_RUN_ROUNDS:
            return fail("СТОП: кругов починки кода больше нет (" + str(FIX_RUN_ROUNDS) + " из " + str(FIX_RUN_ROUNDS)
                        + "). Итог: падения КОД - в «Осталось человеку». Сам код не правь, свой fix-файл не пиши", 1)
    else:
        return fail("ИСПРАВЛЯТЬ НЕЧЕГО: fix - после check с находками (plan_status assembled) или после run с падениями КОД"
                    " (plan_status reviewed, run_status failed). Сейчас plan_status " + str(status), 1)
    if not items:
        return fail("ИСПРАВЛЯТЬ НЕЧЕГО: находок для агента нет (" + kind + ")", 1)
    ok = at_review.generated(text)
    by_step = {s.strip(): g[0] for g in at_review.gens(text) for s in g[1].split(",")}
    routed, lost = {}, []
    for item in items:
        g = ""
        cover = re.match(r"ПОКРЫТИЕ шаг (\S+)", item)
        named = re.match(r"ФАЙЛ (\S+) - назван во фрагменте", item)
        place = PLACE.search(item)
        if cover:
            g = by_step.get(cover.group(1), "")
        elif named:
            g = next((gid for gid in ok if named.group(1) in fragment(folder(key) / "fragments" / (gid + ".md"))["files"]), "")
        elif place:
            try:
                g = at_review.owner(key, text, head, ["", "", place.group(1).replace("\\", "/") + ":" + place.group(2)])
            except (ValueError, TypeError, IndexError):
                g = ""
        (routed.setdefault(g, []) if g in ok else lost).append(item)
    if lost:
        for item in lost:
            print("  - " + item)
        accept(key, lost, "нет G-хозяина места (код собрал скрипт из шапки плана или класс человека)")
        print("ОСТАВЛЕНО ЧЕЛОВЕКУ: строки выше не в коде агента - записаны в " + str(folder(key) / "ACCEPTED.md").replace("\\", "/")
              + ", check их больше не считает. Итог: эти строки - в «Осталось человеку». Шапку плана и код сам не правь")
    if not routed:
        path.write_text(journal(text, "fix -> " + kind + ": оставлено человеку " + str(len(lost))), encoding="utf-8")
        print("ДАЛЬШЕ: check " + key + (" (находок для агента нет)" if kind == "ПРОВЕРКА" else " -> итог запуска: падения - в «Осталось человеку»"))
        return 0
    at_review.drop_fixes(key)
    for g, lines in routed.items():
        fix = at_review.fix_path(key, g)
        fix.parent.mkdir(parents=True, exist_ok=True)
        fix.write_text(fix_head(key, g, "Находки " + kind.lower() + " в коде") + "\n".join("- " + kind + " " + l for l in lines) + "\n",
                       encoding="utf-8")
    path.write_text(journal(text, "fix -> " + kind + ": " + ", ".join(sorted(routed))), encoding="utf-8")
    for g in sorted(routed):
        cmd_mark(key, g, "todo")
    print("ЗАДАНИЯ АГЕНТУ: " + kind + " · " + str(sum(len(v) for v in routed.values())) + " строк · вернул в todo: " + ", ".join(sorted(routed)))
    print("ДАЛЬШЕ: next " + key + " -> задание агенту pvatf-generator дословно -> mark ok (по каждому G), потом assemble и check."
          " Сам код, фрагменты и тест-класс не правь")
    return 0


def main(args):
    reviews = ("review", "review-merge", "review-accept")
    if len(args) < 2 or args[0] not in ("rules", "docs", "next", "mark", "assemble", "check", "fix", "run", "done") + reviews:
        print("Использование: at_tools.py rules|docs|next|assemble|check|fix|run|done|review|review-merge|review-accept <ключ ТК> | mark <ключ ТК> <G-n> <статус>")
        return 2
    if args[0] in reviews:
        import at_review
        return {"review": at_review.cmd_review, "review-merge": at_review.cmd_merge, "review-accept": at_review.cmd_accept}[args[0]](args[1])
    if args[0] == "mark":
        return cmd_mark(args[1], args[2], args[3]) if len(args) >= 4 else fail("mark <ключ ТК> <G-n> <статус>")
    if args[0] == "check":
        return cmd_check(args[1], "--no-compile" not in args)
    if args[0] == "run":
        return cmd_run(args[1], args[2:])
    if args[0] == "docs":
        return cmd_docs(args[1], args[2:])
    return {"rules": cmd_rules, "next": cmd_next, "assemble": cmd_assemble, "fix": cmd_fix, "done": cmd_done}[args[0]](args[1])


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv[1:]))

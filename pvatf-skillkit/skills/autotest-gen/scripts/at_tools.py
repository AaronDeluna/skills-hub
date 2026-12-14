#!/usr/bin/env python3
"""Инструменты генерации автотеста по плану (скилл autotest-gen). Запуск из корня проекта:

  python3 <скилл>/scripts/at_tools.py rules <ключ ТК>              - правила кода и конспект в rules-now.md, docs-now.md
  python3 <скилл>/scripts/at_tools.py docs <ключ ТК> [skip <метка> <причина>] - документация до кода: каждая
      операция шагов G со статусом todo (db.select, rest.post, kafka.send - словарь helpers/doc_ops.py) есть в
      конспекте; нет - задание агенту pvatf-docs только по недостающим операциям, с тем, что уже есть (код 1)
  python3 <скилл>/scripts/at_tools.py next <ключ ТК>               - задание агенту pvatf-generator на следующий G
                                                                    (операция без конспекта - СНАЧАЛА ДОКУМЕНТАЦИЯ, код 1)
  python3 <скилл>/scripts/at_tools.py mark <ключ ТК> <G-n> <статус> - статус G в плане: ok / stub / blocked / config / todo
  python3 <скилл>/scripts/at_tools.py assemble <ключ ТК>           - собрать тест-класс из фрагментов
                                                                    (стиль flow - одна цепочка FlowRunner на тест)
  python3 <скилл>/scripts/at_tools.py check <ключ ТК> [--no-compile] - самопроверка кода, покрытие шагов, компиляция
  python3 <скилл>/scripts/at_tools.py review <ключ ТК>             - задание агенту pvatf-reviewer: ревью всего теста после check
  python3 <скилл>/scripts/at_tools.py review-merge <ключ ТК>       - принять ответ ревью: находки -> G в todo с ИСПРАВЬ
  python3 <скилл>/scripts/at_tools.py review-accept <ключ ТК>      - человек принял код как есть после СТОП ревью
  python3 <скилл>/scripts/at_tools.py layer <ключ ТК>              - задание агенту pvatf-step-reviewer: ревью слоя шагов после ревью теста
  python3 <скилл>/scripts/at_tools.py layer-merge <ключ ТК>        - принять ответ ревью слоя: находки -> G в todo с ИСПРАВЬ
  python3 <скилл>/scripts/at_tools.py run <ключ ТК> [--dry-run | --inspect | --report-only] - запуск тест-класса, разбор отчёта JUnit
  python3 <скилл>/scripts/at_tools.py done <ключ ТК>              - можно ли писать итог: последний запуск - на текущем коде

run: команда - из команды компиляции ENV.json (Maven: test -Dtest=<класс>#<метод>, Gradle: test --tests <класс>.<метод>),
таймаут 540 секунд; падения делит на СТЕНД (сеть, доступ), ПРОВЕРКА (ассерты), КОД (остальное);
--dry-run - только печать команды. --inspect - только показать внешний отчёт, без записи.
--report-only - сохранить результат разбора внешнего отчёта. Внешний отчёт не закрывает тест.
Пишет RUN.md, run.log и run_status в шапку PLAN.md. Запуск - только после ревью (plan_status reviewed).
done: итог «Задача выполнена» - только если последний run прошёл на текущем коде; код менялся после запуска -
ДЕЙСТВИЕ: check, review, снова run; падения КОД - ДЕЙСТВИЕ: починка, не больше 2 кругов (3 запуска).

Файлы - в .gigacode/data/autotest/<ключ>/: PLAN.md (план), fragments/G-<n>.md (фрагменты от
агента), rules-now.md, docs-now.md, CHECK.md (итог проверки), REVIEW.md (находки ревью), review/, fix/. Повторный запуск любой команды
ничего не ломает: assemble переписывает только файл, который сам создал (есть строка-метка).
Python 3.8+, только стандартная библиотека. Код выхода: 0 - выполнено / чисто, 1 - есть
находки или нечего делать, 2 - неверные аргументы или нет файлов.
"""
import json
import re
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent / "helpers"))  # модули скилла
from java_checks import CHECKS, TEST_ONLY, compile_project, duplicates, reuse_candidates, scan  # noqa: E402 - общий модуль набора
import code_source as cs  # noqa: E402
import doc_ops  # noqa: E402 - словарь операций технологий для покрытия конспекта

TEMPLATES_DIR = Path(__file__).resolve().parent / "templates"


def template_text(name):
    """Текст шаблона из scripts/templates/. Нет файла - набор поставлен не целиком: код 2."""
    path = TEMPLATES_DIR / name
    if not path.is_file():
        print("НЕТ ШАБЛОНА: " + str(path) + " - набор поставлен не целиком, скопируй папку набора в .gigacode/ заново")
        sys.exit(2)
    return path.read_text(encoding="utf-8")


DATA = Path(".gigacode") / "data" / "autotest"
SKILL = Path(__file__).resolve().parent.parent
NOTE_DIRS = [Path(".gigacode") / "data" / "doc-notes", Path(".gigacode") / "data" / "migration" / "doc-notes"]
# метки прошлых версий: в код больше не пишутся, done убирает их из старых классов
MARK = "// Сгенерировано autotest-gen по тест-кейсу "
GEN_RULES = ["MR-1", "MR-2", "MR-3", "MR-4", "MR-5", "MR-8", "MR-11", "MR-12", "MR-13", "MR-14", "MR-15", "MR-15а", "MR-19", "MR-20",
             "MR-21", "MR-22", "MR-29", "MR-48", "MR-41", "MR-43", "MR-42", "MR-30", "MR-49", "MR-50", "MR-33", "MR-34",
             "MR-35", "MR-46", "MR-47", "MR-37", "MR-38", "MR-39", "MR-40", "MR-45", "MR-53", "MR-54", "MR-55", "MR-57", "MR-58"]
STATUSES = ("todo", "ok", "stub", "blocked", "config")
DONE_STATUSES = ("ok", "config")  # config: шаг ТК выполняют настройки проекта, кода у шага нет
# config - только для шага ТК про настройку: стенд, профиль, параметр конфигурации, окружение
# действие или проверка в шаге: такой шаг - не config, даже если в нём есть слово «стенд» или «параметр»
ACTION_STEP = re.compile(r"(?i)отправ|провер|выполн|запрос|получ|созда|удал|измен|сравн|вызв|нажа|открыт|ввест|ввод|сохран|загруз|найти|убедит")
CONFIG_STEP = re.compile(r"(?i)конфигурац|настро|стенд|профил|окружени|параметр|переменн")
GLOSSARY = template_text("glossary.md")  # scripts/templates/glossary.md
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
    ids = list(GEN_RULES) + (["MR-44"] if head.get("step_style") == "flow" else ["MR-56"])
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
    return [(rid, status) for rid, status, _ in note_texts(label)]


def note_texts(label):
    """Записи конспекта по метке в обоих каталогах: [(ID, статус, текст записи)]."""
    out = []
    for base in NOTE_DIRS:
        for rec in re.finditer(r"(?ms)^#{2,3} (D-[A-Za-z0-9-]+-\d+)\b(.*?)(?=^#{1,3} |\Z)", read(base / (label + ".md"))):
            status = re.search(r"(?m)^- Статус:\s*(.+?)\s*$", rec.group(2))
            out.append((rec.group(1), status.group(1) if status else "-", rec.group(0)))
    return out


DOC_ASK = re.compile(r"(?m)^\| at_tools \| docs ask (\S+): (.+?) \|$")


def docs_coverage(key, text):
    """Покрытие конспекта по операциям шагов G со статусом todo.

    -> {метка: [(операция, ID записи или "", [действия шагов])]} по порядку G. Метка с пропуском
    в журнале не проверяется. Операцию, которую спрашивали 2 раза и ответа нет, второй раз не
    спрашиваем: ID «спрошено 2 раза» (место без документации -> stub).
    """
    skipped = set(DOC_SKIP.findall(text))
    asked = {}
    for _, ops in DOC_ASK.findall(text):
        for op in ops.split(","):
            asked[op.strip()] = asked.get(op.strip(), 0) + 1
    steps = {r[0]: r for r in section_rows(text, "2. Шаги")}
    out = {}
    for g in section_rows(text, "3. Порядок генерации"):
        if len(g) < 8 or g[7] != "todo" or g[4] in NO_DOCS or g[4] in skipped:
            continue
        label = g[4]
        need = out.setdefault(label, {})
        for sid in [s.strip() for s in g[1].split(",")]:
            if sid not in steps:
                continue
            step_text = steps[sid][1] + " " + steps[sid][2]
            for op in doc_ops.ops_for(label, step_text):
                need.setdefault(op, []).append(steps[sid][1])
        if not need:
            need[label + ".connect"] = []
    result = {}
    for label, need in out.items():
        records = note_texts(label)
        result[label] = []
        for op, acts in need.items():
            rid = doc_ops.covered(op, records) or ("спрошено 2 раза" if asked.get(op, 0) >= 2 else "")
            result[label].append((op, rid, acts))
    return result


def docs_missing(key, text):
    """Метки G со статусом todo, по которым в конспекте нет хотя бы одной нужной операции."""
    return [label for label, ops in docs_coverage(key, text).items() if any(not rid for _, rid, _ in ops)]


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
    coverage = docs_coverage(key, text)
    table = doc_table()
    for label in DOC_SKIP.findall(text):
        print("МЕТКА " + label + ": пропуск в журнале")
    for label, ops in coverage.items():
        print("МЕТКА " + label + ": записей " + str(len(note_texts(label))))
        for op, rid, _ in ops:
            if rid.startswith("спрошено"):
                print("  НЕ НАЙДЕНО " + op + ": спрошено 2 раза, ответа нет - место без документации -> stub")
            else:
                print("  " + ("ЕСТЬ " + op + ": " + rid if rid else "НЕТ " + op))
    missing = [label for label, ops in coverage.items() if any(not rid for _, rid, _ in ops)]
    if not missing:
        missing_ops = [op for ops in coverage.values() for op, rid, _ in ops if rid.startswith("спрошено")]
        if missing_ops or DOC_SKIP.search(text):
            print("ПОИСК ЗАВЕРШЁН С ПРОПУСКАМИ: " + ", ".join(missing_ops) + " - дальше next, без выдуманных API")
        else:
            print("ДОКУМЕНТАЦИЯ ГОТОВА: все операции шагов G есть в конспекте - дальше at_tools.py next " + key)
        return 0
    asked = []
    for label in missing:
        section, anchor = table.get(label, ("нет в списке", "нет"))
        records = note_texts(label)
        have = [(op, rid) for op, rid, _ in coverage[label] if rid]
        todo = [(op, acts) for op, rid, acts in coverage[label] if not rid][:5]
        ops_file = NOTE_DIRS[0] / "inbox" / (label + ".ops")
        ops_file.parent.mkdir(parents=True, exist_ok=True)
        if not ops_file.is_file():  # прошлое задание ещё не слито merge - тот же вопрос, второй раз не считаем
            asked.append(label + ": " + ",".join(op for op, _ in todo))
        ops_file.write_text("\n".join(op for op, _ in todo) + "\n", encoding="utf-8")
        words = doc_ops.known_words(records)
        tried = [re.sub(r"\s+", " ", m).strip() for _, st, txt in records if st != "найден"
                 for m in re.findall(r"«([^»]{3,120})» - пусто", txt)][:8]
        print("")
        print("ЗАДАНИЕ для агента pvatf-docs по метке " + label + " (перед ним notes.py task " + label + " doc-notes, две строки вывода - в конец задания):")
        print("- Технология: " + label)
        print("- Раздел документации: " + section)
        print("- Вопросы (текст вопроса в заголовок записи - дословно, вместе с операцией до «·»):")
        for n, (op, acts) in enumerate(todo, 1):
            print("  " + str(n) + ". " + doc_ops.question(op, acts))
        print("- Якорь технологии: " + anchor)
        print("- Ключевые слова из прошлых ответов документации: " + (", ".join(words) or "нет"))
        print("- Формулировки, которые уже пробовали и они НИЧЕГО не дали: " + ("; ".join("«" + w + "»" for w in tried) or "нет"))
        print("- Уже есть в конспекте: " + (", ".join(rid + " " + op for op, rid in have) or "нет")
              + (" - это не ищи заново, расширяй от этих классов и методов" if have else ""))
        acts = [a for _, a_list in todo for a in a_list]
        print("- Артефакт: ТК: " + " | ".join(dict.fromkeys(acts))[:1500] if acts else "- Артефакт: нет")
    journal_text = text
    for line in asked:
        journal_text = journal(journal_text, "docs ask " + line)
    path.write_text(journal_text, encoding="utf-8")
    print("")
    print("ДАЛЬШЕ: по каждой метке - notes.py task, агент pvatf-docs, notes.py merge (ДАЛЬШЕ из merge - агент pvatf-examples), потом"
          " at_tools.py rules " + key + " и снова docs. Документация недоступна - at_tools.py docs " + key + " skip <метка> <причина>")
    return 1


# ---------- next / mark ----------

def package_root():
    import scaffold
    root, _ = scaffold.project_root()
    return root


def utils_package(head):
    """Пакет утилит: <корень>.utils; корень - пакет тест-класса без .tests, иначе корень проекта."""
    pkg = head.get("package", "-")
    return (pkg[:-len(".tests")] if pkg.endswith(".tests") else package_root()) + ".utils"


def project_utils(head):
    """Публичные статические методы классов <корень>.utils: «Класс.метод(параметры)»."""
    base = Path("src") / "test" / "java" / Path(*utils_package(head).split("."))
    out = []
    for f in sorted(base.glob("*.java")) if base.is_dir() else []:
        for m in re.finditer(r"(?m)^\s*public static [\w<>\[\],.? ]+\s(\w+)\s*\(([^)]*)\)", read(f)):
            out.append(f.stem + "." + m.group(1) + "(" + " ".join(m.group(2).split()) + ")")
    return out


def project_core():
    """Готовое ядро (scaffold.core_decide): (вид, пакеты через запятую, образец)."""
    import scaffold
    kind, packages, sample = scaffold.core_decide()
    return kind, ", ".join(packages), sample


def core_base(key):
    """Снимок файлов готового ядра до генерации этого теста (CORE-BASE.json), один раз на тест (MR-57)."""
    import scaffold
    scaffold.core_decide()
    scaffold.core_snapshot(folder(key) / "CORE-BASE.json")


def core_changes(key):
    import scaffold
    return scaffold.core_changes(folder(key) / "CORE-BASE.json")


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
        print("СНАЧАЛА ДОКУМЕНТАЦИЯ: по меткам " + ", ".join(missing) + " в конспекте нет нужных операций. Код до документации не пишется."
              " Запусти at_tools.py docs " + key)
        return 1
    g = todo[0]
    label = g[4]
    # Для нескольких G одной технологии проверяй операции именно этого G.
    unresolved = [op for op, rid, _ in docs_coverage(key, text).get(label, []) if rid.startswith("спрошено")]
    used = {op for sid in g[1].split(",") if sid.strip() in steps
            for op in doc_ops.ops_for(label, " ".join(steps[sid.strip()][1:3]))}
    if label in DOC_SKIP.findall(text) or set(unresolved).intersection(used or {label + ".connect"}):
        print("НЕТ ДОКУМЕНТАЦИИ ДЛЯ " + g[0] + " - " + label + ". ДАЛЬШЕ: at_tools.py mark " + key + " " + g[0] + " stub")
        return 1
    core_base(key)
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
             *(["- Логика шагов: " + step_logic(head) + " - " + LOGIC_TEXT[step_logic(head)] + " (MR-56)"]
               if head.get("step_style") != "flow" else []),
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
    if head.get("step_style") == "flow":  # план, собранный до правила: константы шагов - в классе-флоу
        consts = [c[:2] + ["FLOW_CLASS_STATIC_FINAL", "FLOW_FIELD_REF"] + c[4:] if c[2] == "TEST_CLASS_STATIC_FINAL" else c for c in consts]
    consts = [c[:2] + ["FRAME_SETTINGS", "FRAME_REF"] + c[4:] if c[0].startswith("TOPIC_") and c[2] == "PROPERTIES_FILE" else c
              for c in consts]  # план до правила: топик читает KafkaService сам, своего чтения настроек нет
    lines += ["  - " + c[0] + " - " + c[1] + " - " + c[2] + " - " + c[3] for c in consts] or ["  - нет"]
    lines.append("- Переменные теста (имя - шаг - откуда):")
    lines += ["  - " + v[0] + " - " + v[1] + " - " + v[2] for v in variables] or ["  - нет"]
    lines.append("- Готовые фрагменты прошлых G (их переменные доступны): " + (", ".join(
        p.stem for p in sorted((folder(key) / "fragments").glob("G-*.md"))) or "нет"))
    lines.append("- Классы шагов проекта для этой технологии (переиспользуй, если подходят):")
    lines += ["  - " + c for c in classes] or ["  - нет"]
    kind, package, sample = project_core()
    if kind in ("проект", "библиотека"):
        lines.append("- Готовое ядро (MR-57): " + kind + " " + package + " · образец " + sample + ". Готовые методы ядра вызывай;"
                     " существующие строки ядра не меняй и не удаляй; нужного метода нет - " + (
                         "новый метод в класс ядра той же технологии по образцу соседей" if kind == "проект" else
                         "библиотеку не трогай, новый метод - в класс шагов проекта в стиле библиотеки")
                     + ". Действие, для которого в ядре есть метод, - вызов этого метода, даже при inline; метода нет и логика inline -"
                     " действие прямо в шаге, ядро не расширяй")
    lines.append("- Утилиты проекта (" + utils_package(head) + "; метод уже есть - вызывай его, свою копию не пиши - MR-55):")
    lines += ["  - " + u for u in project_utils(head)] or ["  - нет"]
    if (folder(key) / "OLD-CONNECTIONS.md").is_file():
        lines.append("- Подключения старого проекта, которые использует тест (ключ · вид · место в старом проекте · где в новом"
                     " проекте). Адрес, учётку и БД бери отсюда; заглушка «нет адреса» при строке вида «адрес» запрещена:")
        lines += ["  - " + " · ".join(c) for c in old_connections_used(key)] or ["  - нет"]
        code_md = folder(key) / "CODE.md"
        if code_md.is_file():
            lines.append("- Разбор старого теста (как он получал адрес и данные): " + root + "/" + str(code_md))
    import at_review
    fixes = at_review.fixes(key, g[0])
    if fixes:
        lines.append("- ИСПРАВЬ (находки проверки, ревью теста, ревью слоя шагов или запуска в коде этого G; место в тест-классе правишь во фрагменте;"
                     " как исправлять - " + str(SKILL / "references" / "generation.md") + ", раздел «Исправление находок check»;"
                     " фрагмент перепиши целиком в тот же файл):")
        lines += ["  - " + f for f in fixes]
    print("\n".join(lines))
    return 0


FIX_KINDS = ("- РЕВЬЮ ", "- СЛОЙ ", "- ПРОВЕРКА ", "- ЗАПУСК ")
FRAG_STAMP = re.compile(r"(?m)^- Фрагмент до исправления: (\S+)$")
PLACE = re.compile(r"([\w./\\:-]+?\.(?:java|kt)):\[?(\d+)")
CHECK_ROUNDS = 3


def frag_sha(key, gid):
    import hashlib
    return hashlib.sha1(read(folder(key) / "fragments" / (gid + ".md")).encode("utf-8")).hexdigest()[:12]


def config_reason(key, gid):
    """Причина статуса config из фрагмента G: какая настройка проекта выполняет шаг."""
    found = re.search(r"(?m)^- Причина:\s*(.+?)\s*$", read(folder(key) / "fragments" / (gid + ".md")))
    return found.group(1) if found and found.group(1) not in ("-", "") else "шаг выполняют настройки подключения проекта"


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
        flow_consts = [c[0] for c in section_rows(text, "4. Константы") if len(c) > 2 and c[2] in ("FLOW_CLASS_STATIC_FINAL", "TEST_CLASS_STATIC_FINAL")]
        used = [n for n in flow_consts if re.search(r"\b" + re.escape(n) + r"\b", fragment_text_block(read(frag), "body"))]
        if used:
            problems.append("в .step передана константа " + ", ".join(used) + " - она поле класса-флоу, метод флоу берёт её сам")
        if problems:
            return fail("ФРАГМЕНТ НЕ ПО СТИЛЮ flow: " + "; ".join(problems) + ". Цепочку FlowRunner собирает скрипт:"
                        " во фрагменте только строки .step(...) и комментарии «// Шаг». Верни " + gid + " агенту"
                        " pvatf-generator: mark " + key + " " + gid + " todo, потом next " + key + ". Сам фрагмент не правь", 1)
    if status == "ok" and head.get("step_style") != "flow":
        problems = steps_fragment_problems(read(frag), step_logic(head) == "inline")
        if problems:
            return fail("ФРАГМЕНТ НЕ ПО СТИЛЮ steps: " + "; ".join(problems) + ". Обёртку step(\"...\", () -> {...}) на каждый"
                        " шаг ставит скрипт assemble; логика шагов " + step_logic(head) + " - " + LOGIC_TEXT[step_logic(head)]
                        + ". Верни " + gid + " агенту pvatf-generator: mark " + key + " " + gid + " todo, потом next "
                        + key + ". Сам фрагмент не правь", 1)
    if status == "stub" and frag.is_file() and STUB_ADDRESS.search(read(frag)):
        addresses = [c[0] for c in old_connections_used(key) if c[1] == "адрес"]
        note = "mark " + gid + " stub отклонён: адрес есть в старом проекте"
        if addresses and note not in text:  # 1 раз на G: второй stub принимается, причина уходит человеку
            path.write_text(journal(text, note), encoding="utf-8")
            return fail("ЗАГЛУШКА ИЗ-ЗА АДРЕСА: адрес есть в подключениях старого проекта (" + ", ".join(addresses) + ")."
                        " Статус не меняю. Снова next " + key + " и задание агенту pvatf-generator дословно. Сам фрагмент не правь", 1)
    if status == "config":
        steps = {r[0]: r for r in section_rows(text, "2. Шаги")}
        row = next((g for g in section_rows(text, "3. Порядок генерации") if g[0] == gid), None)
        sids = row[1].replace(" ", "").split(",") if row else []
        actions = [(sid, steps[sid][1] if sid in steps and len(steps[sid]) > 1 else "-") for sid in sids]
        other = [sid for sid, action in actions if not CONFIG_STEP.search(action) or ACTION_STEP.search(action)]
        if not actions or other:
            note = "mark " + gid + " config отклонён: шаги " + (", ".join(other) or gid) + " про действие или проверку"
            if note in text:  # второй config на тот же G - заглушка, причина уходит человеку
                print("CONFIG ОТКЛОНЁН второй раз: ставлю stub")
                return cmd_mark(key, gid, "stub")
            path.write_text(journal(text, note), encoding="utf-8")
            fix = folder(key) / "fix" / (gid + ".md")
            fix.parent.mkdir(parents=True, exist_ok=True)
            fix.write_text(fix_head(key, gid, "Статус config отклонён") + "- ПРОВЕРКА CONFIG " + gid + ": шаги " + (", ".join(other) or gid)
                           + " про действие или проверку, не про настройку - напиши код шага; нельзя написать - статус stub с причиной\n",
                           encoding="utf-8")
            print("CONFIG ОТКЛОНЁН: шаги " + (", ".join(other) or gid) + " про действие или проверку, не про настройку."
                  " Статус не меняю, причина - в задании G (раздел ИСПРАВЬ)")
            print("ДАЛЬШЕ: python3 .gigacode/skills/autotest-gen/scripts/at_tools.py next " + key + " -> агент pvatf-generator с заданием дословно")
            return 1
        reason = config_reason(key, gid)
        body = ["// Шаг " + sid + ": " + action for sid, action in actions]
        body.append("// НАСТРОЙКИ " + gid + ": " + reason)
        frag.parent.mkdir(parents=True, exist_ok=True)
        frag.write_text("# " + gid + "\n\n- Статус: config\n- Причина: " + reason + "\n- Файлы шагов: -\n\n## imports\n```java\n```\n\n"
                        "## fields\n```java\n```\n\n## body\n```java\n" + "\n".join(body) + "\n```\n", encoding="utf-8")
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


STUB_ADDRESS = re.compile(r"(?im)^\s*//\s*STUB\b.*(адрес|url|host|base)")


def old_connections_used(key):
    """Строки OLD-CONNECTIONS.md (пишет code_read.py merge) с «Используется тестом: да":
    (ключ, вид, место в старом проекте, где ключ в настройках нового проекта)."""
    rows = []
    for line in read(folder(key) / "OLD-CONNECTIONS.md").splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if line.startswith("| ") and len(cells) == 4 and cells[3] == "да":
            rows.append((cells[0], cells[2], "старый проект " + cells[1], new_place(cells[0])))
    return rows


def new_place(conf_key):
    """Где ключ старого проекта в настройках нового: сначала полный ключ, потом его последняя часть."""
    files = [f for f in sorted(Path(".").rglob("*")) if f.suffix in (".properties", ".yml", ".yaml") and "resources" in f.parts
             and not any(part in (".git", ".gigacode", "target", "build", "out", "node_modules") for part in f.parts)]
    leaf = conf_key.split(".")[-1]
    for pattern in (re.escape(conf_key), r"[\w.\-]*\b" + re.escape(leaf)):
        rx = re.compile(r"^\s*(" + pattern + r")\s*[=:]")
        for f in files:
            for number, line in enumerate(read(f).splitlines(), 1):
                m = rx.match(line)
                if m:
                    return "новый проект " + f.as_posix() + ":" + str(number) + " ключ " + m.group(1)
    return "в настройках нового проекта нет"


# ---------- assemble ----------

def fragment(path):
    text = read(path)
    blocks = {}
    for name in ("imports", "fields", "body"):
        m = re.search(r"(?ms)^## " + name + r"\s*\n```(?:java|kotlin)?\n(.*?)```", text)
        blocks[name] = m.group(1).rstrip() if m else ""
    status = re.search(r"(?m)^- Статус:\s*(\w+)", text)
    files = re.search(r"(?m)^- Файлы шагов:[ \t]*(.*)$", text)
    flow = re.search(r"(?m)^- Класс-флоу:\s*(\S+)", text)
    return {"status": status.group(1) if status else "-", "files": files.group(1) if files else "-",
            "flow": flow.group(1) if flow else "-", **blocks}


def fragment_sources(files):
    """Пути исходников из «Файлы шагов». Разделитель - ;, внутри пути допустим пробел."""
    for entry in re.split(r";|(?<=\.java),|(?<=\.kt),", files):
        match = re.match(r"^\s*`?(.+?\.(?:java|kt))`?(?=$|\s+-\s+|\s*$)", entry)
        if match:
            yield match.group(1).replace("\\", "/")


def brace_depths(lines):
    """Глубина фигурных скобок в начале и в конце каждой строки; скобки в строках "..." не считаются."""
    depth, out = 0, []
    for code in cs.blank("\n".join(lines)).split("\n"):
        start = depth
        depth += code.count("{") - code.count("}")
        out.append((start, depth))
    return out


FRAME_CALL = re.compile(r"\bgetForCurrentThread\s*\(|\.(restClient|producerClient|consumerClient|dataBaseClient)\s*\(|"
                        r"\bdataBase\s*\(|\.executeSelect\w*\s*\(|\bgetService\s*\(")


LOGIC_TEXT = {"inline": "действия фрейма (клиент, запрос, SQL) - прямо в теле шага, как в старом тесте; класс шагов не создаёшь",
              "steps": "действия фрейма - в методах класса шагов, в теле шага - их вызов и .should(...) на результате"}


def step_logic(head):
    """Стиль steps: inline - действия в теле теста (так в старом тесте), steps - в классе шагов. Нет поля - steps."""
    return head.get("step_logic") if head.get("step_logic") in LOGIC_TEXT else "steps"


def steps_fragment_problems(text, inline=False):
    """Стиль steps: в body нет своей обёртки step(...); при логике steps - и прямых обращений к фрейму.
    Пусто - фрагмент годен."""
    body = re.sub(r'"(?:[^"\\]|\\.)*"', '""', fragment_text_block(text, "body"))
    body = "\n".join(l.split("//", 1)[0] for l in body.split("\n"))
    problems = []
    if re.search(r"(?<![\w.])step\s*\(|\bAllure\.step\s*\(", body):
        problems.append("в body есть step(...) - обёртку на каждый шаг ставит скрипт")
    calls = [] if inline else sorted({m.group(0).strip(".( ") for m in FRAME_CALL.finditer(body)})
    if calls:
        problems.append("в body обращение к фрейму (" + ", ".join(calls) + ") - вынеси действие в метод класса шагов,"
                        " в тесте - вызов этого метода")
    return problems


def step_blocks(lines):
    """Строки метода -> [(строка «// Шаг», действие, строки шага)]. Строки до первого «// Шаг» - в первый шаг."""
    blocks, head, action, body = [], None, "", []
    for line in lines:
        mark = STEP_MARK.match(line)
        if mark:
            if head is not None or body:
                blocks.append((head, action, body))
            head, action, body = line, line.split(":", 1)[1].strip() if ":" in line else "", []
            continue
        body.append(line)
    if head is not None or body:
        blocks.append((head, action, body))
    return blocks


def wrap_steps(phases):
    """Стиль steps: каждый шаг ТК - step("<действие>", () -> { ... }); в своём методе.
    Переменная, которую объявил один шаг и читает другой, становится полем класса (в лямбде
    локальную переменную не присвоить, а следующий шаг её не видит). -> поля класса."""
    blocks = {(phase, i): b for phase, lines in phases.items() for i, b in enumerate(step_blocks(lines))}
    bodies = {k: [l for l in b[2]] for k, b in blocks.items()}
    fields = lift_shared(bodies)
    for phase in phases:
        out = []
        for (ph, i), (head, action, _) in sorted(blocks.items(), key=lambda kv: kv[0][1]):
            if ph != phase:
                continue
            body = bodies[(ph, i)]
            while body and not body[-1].strip():
                body.pop()
            while body and not body[0].strip():
                body.pop(0)
            if out:
                out.append("")
            if head is None:  # строки без комментария «// Шаг» - как есть
                out += body
                continue
            name = re.sub(r"\s+", " ", action).rstrip(".;").replace("\\", "\\\\").replace('"', '\\"') or "Шаг"
            out += [head.strip(), "step(\"" + name + "\", () -> {"] + [("    " + l if l.strip() else "") for l in body] + ["});"]
        phases[phase] = out
    return fields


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
    if re.search(r"\bstatic\s+final\b", fragment_text_block(text, "fields")):
        problems.append("константа в fields - в стиле flow константы в классе-флоу (MR-15а), fields пустой")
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
    not_ready = [g[0] + " " + g[7] for g in gens if len(g) >= 8 and g[7] not in ("ok", "stub", "blocked", "config")]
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
    if head.get("step_style") != "flow":
        # стиль steps: шаг ТК - Allure step(...); значения между шагами - поля класса
        for line in wrap_steps(phases):
            if line not in fields:
                fields.append(line)
        if any(phases.values()) and "import static io.qameta.allure.Allure.step;" not in imports:
            imports.append("import static io.qameta.allure.Allure.step;")
    for line in lift_shared(phases):
        if line not in fields:
            fields.append(line)
    target = Path(head["test_file"])
    ours = target.is_file() and (MARK + key in [line.strip() for line in read(target).splitlines()] or written_by(text, target))
    appending = (head.get("method", "-") != "-" and target.is_file() and (written_by(text, target) == "append" or not ours)) \
        or shared_class(key, target, method_of(head))  # в классе тесты других ключей - заменяется только свой блок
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
            if full == "" and target.is_file():  # импорт уже дописан в класс (агентом или прошлой сборкой) - берём его
                known = re.search(r"(?m)^import\s+([\w.]+\." + re.escape(name) + r")\s*;", read(target))
                full = known.group(1) if known else full
            if full:
                imports.append("import " + full + ";")
            elif full == "":
                imports.append("// ЗАПОЛНИ: import <пакет>." + name + "; - пакета нет в проекте и в конспекте")
    # после слияния фаз flow: @BeforeEach и @AfterEach остаются только в стиле steps
    for extra, phase in (("import org.junit.jupiter.api.BeforeEach;", "before"), ("import org.junit.jupiter.api.AfterEach;", "after")):
        if phases[phase] and extra not in imports:
            imports.append(extra)
    for extra in ("import io.qameta.allure.TmsLink;", "import org.junit.jupiter.api.DisplayName;", "import org.junit.jupiter.api.Test;"):
        if extra not in imports:
            imports.append(extra)
    base_fqn = head.get("base_fqn", "-")
    if head.get("base_class", "-") in ("", "-") and not (appending and target.is_file()):
        # MR-46: аннотации фрейма - на базовом тест-классе; нет его - скрипт создаёт <корень>.BaseTest, вопроса нет
        import scaffold
        full, created, error = scaffold.base_class()
        if error:
            return fail(error, 1)
        head["base_class"], base_fqn = full.rsplit(".", 1)[-1], full
        text = set_head(set_head(text, "base_class", head["base_class"]), "base_fqn", full)
        print(("СОЗДАН: " if created else "БАЗОВЫЙ КЛАСС: ") + full + " - тест наследуется от него (MR-46)")
    if "." in base_fqn and base_fqn.rsplit(".", 1)[0] != head["package"] and ("import " + base_fqn + ";") not in imports:
        imports.append("import " + base_fqn + ";")  # BaseTest в <корень>, тест - в <корень>.tests
    name = head["class"]
    method = method_of(head)
    tms = [] if key.startswith("NOTC-") else ["    @TmsLink(\"" + key + "\")"]  # ТК нет: служебный ключ в тест не ставится
    shown = (title if key.startswith("NOTC-") else "[" + key + "] " + title).replace("\\", "\\\\").replace("\"", "\\\"")
    if appending:
        if not target.is_file():  # первый тест общего класса: пустой класс, дальше тест дописывается в него блоком
            base = head.get("base_class", "-")
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text("\n".join(["package " + head["package"] + ";", ""] + sorted(set(imports) - {
                "import org.junit.jupiter.api.BeforeEach;", "import org.junit.jupiter.api.AfterEach;"}) + [
                "", "public class " + name + (" extends " + base if base not in ("", "-") else "") + " {", "}", ""]), encoding="utf-8")
        return append_test(path, text, key, target, imports, fields, phases, method, tms, shown, gens, parts)
    base = head.get("base_class", "-")
    out = ["package " + head["package"] + ";", ""] + sorted(imports) + ["",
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
    out = settle_fill_imports(drop_unused_imports(out))
    if target.is_file() and not ours:
        return fail("ФАЙЛ ЕСТЬ: " + str(target) + " создан не autotest-gen - не перезаписываю; поменяй class в плане", 1)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text("\n".join(out), encoding="utf-8")
    stubs = stub_gens(gens, parts)
    text = set_head(text, "plan_status", "assembled")
    path.write_text(journal(text, "assemble -> " + str(target)), encoding="utf-8")
    print("СОБРАНО: " + str(target) + " · фрагментов " + str(len(parts)) + " · импортов " + str(len(imports)) + " · полей " + str(len(fields)))
    print("ЗАГЛУШКИ: " + (", ".join(stubs) or "нет"))
    configs = [g[0] for g in gens if len(g) >= 8 and g[7] == "config"]
    if configs:
        print("НАСТРОЙКИ: " + ", ".join(configs) + " - шаги ТК выполняют настройки проекта, кода у них нет")
    print("МЕТОДЫ: @BeforeEach %s · @Test · @AfterEach %s" % ("есть" if phases["before"] else "нет", "есть" if phases["after"] else "нет"))
    return 0


def stub_gens(gens, parts):
    """G без кода: заглушка, blocked, пустое тело. config - не заглушка: шаг выполняют настройки, кода не нужно."""
    return [g[0] for g, p in zip(gens, parts) if (g[7] if len(g) >= 8 else p["status"]) != "config" and (
        p["status"] != "ok" or not p["body"].strip() or re.search(r"//\s*STUB\b", p["body"]))]


FILL_IMPORT = re.compile(r"^\s*//\s*ЗАПОЛНИ: import <пакет>\.(\w+);")


def settle_fill_imports(lines):
    """Строка «// ЗАПОЛНИ: import <пакет>.X;» уходит, когда в файле есть настоящий import ....X; одинаковые
    строки ЗАПОЛНИ склеиваются в одну. Иначе каждая сборка дописывала бы её заново: комментарий не импорт."""
    real = {m.group(1) for l in lines for m in [re.match(r"^import\s+(?:static\s+)?[\w.]*\.(\w+)\s*;", l)] if m}
    out, seen = [], set()
    for line in lines:
        fill = FILL_IMPORT.match(line)
        if fill and (fill.group(1) in real or fill.group(1) in seen):
            continue
        if fill:
            seen.add(fill.group(1))
        out.append(line)
    return out


def drop_unused_imports(lines):
    """Импорт, имя которого в классе не встречается, скрипт не пишет: неиспользуемый импорт - находка ревью,
    а исправить её агент не может - строку пишет сборщик. Импорт с * и строки ЗАПОЛНИ остаются."""
    code = "\n".join(l for l in lines if not l.startswith("import "))
    code = re.sub(r'"(?:[^"\\]|\\.)*"', '""', re.sub(r"(?m)//.*$", "", code))
    keep = []
    for line in lines:
        m = re.match(r"^import\s+(?:static\s+)?[\w.]*\.(\w+)\s*;", line)
        if m and not re.search(r"\b" + m.group(1) + r"\b", code):
            continue
        keep.append(line)
    return keep


APPEND_END = "// Конец теста autotest-gen "


def test_names(source):
    """Те же методы, что попали в очередь переноса."""
    return [m["name"] for m in cs.methods(source) if m["kind"] == "test"]


def shared_class(key, target, method):
    """В классе будет больше одного теста: в старом классе (Файл источника TC.md) тестов больше одного или
    в новом классе уже есть тест другого ключа. Тогда тест - один метод, подготовка и очистка - в нём
    (try / finally): @BeforeEach класса выполнялся бы для всех его тестов."""
    origin = re.search(r"(?m)^- Файл источника:\s*(.+?)\s*$", read(folder(key) / "TC.md"))
    old = Path(origin.group(1).split("#", 1)[0]) if origin else None
    if old and old.suffix in (".java", ".kt") and old.is_file() and len(test_names(read(old))) > 1:
        return True
    return target.is_file() and any(m != method for m in test_names(read(target)))


def method_of(head):
    """Имя тест-метода: имя метода старого теста один в один; иначе из имени класса (Bnk101Test -> bnk101)."""
    if cs.IDENTIFIER.fullmatch(head.get("method", "-")):
        return head["method"]
    name = head.get("class", "")
    return name[0].lower() + name[1:-4] if name.endswith("Test") and len(name) > 4 else "scenario"


def written_by(text, target):
    """Кто писал класс по журналу плана: new - класс создал assemble, append - тест дописан в класс проекта, "" - не мы.
    Меток в коде нет: признак - только журнал."""
    rows = re.findall(r"(?m)^\| at_tools \| assemble -> (.*) \|$", text or "")
    if "дописан в " + str(target) in rows:
        return "append"
    return "new" if str(target) in rows else ""


def method_block(lines, method):
    """Только однозначный метод верхнего класса, занимающий отдельные строки целиком."""
    source = "\n".join(lines)
    candidates = [m for m in cs.methods(source) if m["name"] == method]
    if len(candidates) != 1:
        return None
    entry = candidates[0]
    start, end = entry["first"] - 1, entry["end"] - 1
    a, b = entry["body"]
    masked = cs.blank(source)
    if a == 0 or b >= len(source) or masked[a-1] != "{" or masked[b] != "}":
        return None
    first = entry["note_at"]
    if source[source.rfind("\n", 0, first)+1:first].strip() or source[b+1:].split("\n", 1)[0].strip():
        return None  # удаление даже одной строки задело бы соседний код или комментарий
    levels = brace_depths(lines)
    if levels[start][0] != 1 or levels[end][1] != 1:
        return None
    return start, end


def own_code(key, text, head):
    """Код теста этого ключа в тест-классе: весь файл; в общем классе или классе человека - только свой метод
    и свои поля (OWN-FIELDS.txt). По нему считают отпечаток кода и проверку: тесты соседей их не меняют."""
    target = Path(head.get("test_file", "-"))
    source = read(target)
    lines = source.split("\n")
    span = test_range(lines, key, text, target, method_of(head))
    if not span:
        return source
    # OWN-FIELDS хранит имена. Значения всегда берём из текущего класса,
    # в том числе для полей, уже объявленных при сборке соседнего метода.
    method_lines = lines[span[0]:span[1] + 1]
    names = {m.group(1) for line in read(folder(key) / "OWN-FIELDS.txt").splitlines()
             for m in [FIELD_NAME.match(line.strip())] if m}
    used = set(re.findall(r"\b\w+\b", "\n".join(method_lines))) | names
    declarations = {}
    masked = cs.blank(source).split("\n")
    depth = 0
    for i, code in enumerate(masked):
        match = FIELD_NAME.match(code.strip()) if depth == 1 else None
        if match:
            name = match.group(1)
            if name in declarations:
                return source
            end = next((j for j in range(i, len(lines)) if masked[j].rstrip().endswith(";")), None)
            if end is None:
                return source
            declarations[name] = "\n".join(lines[i:end + 1])
        depth += code.count("{") - code.count("}")
    if not names.issubset(declarations) or depth:
        return source
    fields = [decl for name, decl in declarations.items() if name in used]
    return "\n".join(fields + method_lines)


def test_range(lines, key, text, target, method):
    """Строки теста этого ключа: между метками, а без меток - метод теста; None - класс целиком наш или блока нет."""
    start = next((i for i, l in enumerate(lines) if l.strip() == MARK + key), None)
    if start is not None:
        end = next((i for i in range(start, len(lines)) if lines[i].strip() == APPEND_END + key), None)
        return (start, end) if end is not None else None
    by = written_by(text, target)
    others = any(m != method for m in test_names("\n".join(lines)))
    if (by == "append" or (by == "new" and others)) and cs.IDENTIFIER.fullmatch(method or ""):
        return method_block(lines, method)  # в классе есть чужой код или тесты других ключей - только свой метод
    return None


def class_bounds(source, name):
    """Смещения тела единственного верхнеуровневого класса с указанным именем."""
    masked = cs.blank(source)
    matches = list(re.finditer(r"\bclass\s+" + re.escape(name) + r"\b[^;{}]*\{", masked))
    if len(matches) != 1:
        return None
    opening = matches[0].end() - 1
    closing = cs.pair(masked, opening, "{", "}")
    prefix, body = masked[:opening], masked[opening:closing+1]
    if prefix.count("{") != prefix.count("}") or not body.endswith("}") or body.count("{") != body.count("}"):
        return None
    return opening + 1, closing


def add_imports(source, imports):
    """Вставить недостающие импорты перед первым классом, включая файл без package."""
    masked = cs.blank(source)
    declarations = list(re.finditer(r"\b(?:package|import)\s+[\w.*\s]+;", masked))
    have = {m.group().strip() for m in declarations}
    new = [i for i in sorted(set(imports) - have) if i not in
           ("import org.junit.jupiter.api.BeforeEach;", "import org.junit.jupiter.api.AfterEach;")]
    if not new:
        return source
    start = declarations[-1].end() if declarations else 0
    if start and not masked[start:].split("\n", 1)[0].strip():
        start += len(source[start:].split("\n", 1)[0])
    return source[:start] + ("\n" if start else "") + "\n".join(new) + "\n" + source[start:]


def remove_owned_fields(lines, previous):
    """Удалять только собственные неизменённые объявления, которые не нужны соседям."""
    for statement in field_statements(previous):
        field = FIELD_NAME.match(statement[0])
        if not field:
            continue
        levels = brace_depths(lines)
        masked = cs.blank("\n".join(lines)).split("\n")
        size = len(statement)
        hits = [i for i, line in enumerate(masked) if levels[i][0] == 1 and FIELD_NAME.match(line.strip())
                and [l.strip() for l in lines[i:i+size]] == statement]
        if len(hits) != 1:
            continue
        index = hits[0]
        if re.search(r"\b" + re.escape(field.group(1)) + r"\b", "\n".join(masked[:index] + masked[index+size:])):
            continue
        del lines[index:index+size]


def append_test(path, text, key, target, imports, fields, phases, method, tms, shown, gens, parts):
    """Класс уже есть (класс человека или общий класс нескольких тестов): тест дописывается в него своим методом,
    остальной код класса не меняется.
    Подготовка и очистка теста - в его методе (try / finally): @BeforeEach класса выполнялся бы для всех его тестов."""
    source = read(target)
    bounds = class_bounds(source, target.stem)
    if not bounds:
        return fail("ГРАНИЦЫ КЛАССА: в " + str(target) + " не найден однозначный класс " + target.stem
                    + " с парными скобками. Файл не изменён", 1)
    start, stop = bounds
    lines = ["{"] + source[start:stop].split("\n") + ["}"]
    old = test_range(lines, key, text, target, method)
    if old:  # повторная сборка: старый блок этого теста убирается (поля прошлой сборки остаются - имена не повторяются)
        first = old[0] - 1 if old[0] > 0 and not lines[old[0] - 1].strip() else old[0]
        del lines[first:old[1] + 1]
        suffix = method[0].upper() + method[1:]
        for extra in ("before" + suffix, "after" + suffix):  # @BeforeEach / @AfterEach прошлой сборки этого теста
            span = method_block(lines, extra) if written_by(text, target) == "new" else None
            if span:
                first = span[0] - 1 if span[0] > 0 and not lines[span[0] - 1].strip() else span[0]
                del lines[first:span[1] + 1]
    if re.search(r"\bvoid\s+" + re.escape(method) + r"\s*\(", cs.blank("\n".join(lines))):
        return fail("МЕТОД ЕСТЬ: в " + str(target) + " уже есть метод " + method + " - тест не дописан."
                    " Человека не спрашивай: итог, в «Осталось человеку» - эта строка дословно (старый метод удаляет человек,"
                    " потом /orchestrator запусти автотест)", 1)
    own_file = folder(key) / "OWN-FIELDS.txt"
    remove_owned_fields(lines, read(own_file))
    taken = {}
    masked = cs.blank("\n".join(lines)).split("\n")
    for i, (depth, _) in enumerate(brace_depths(lines)):
        m = FIELD_NAME.match(masked[i].strip()) if depth == 1 else None
        if m:
            end = next((j for j in range(i, len(lines)) if masked[j].rstrip().endswith(";")), i)
            taken[m.group(1)] = " ".join(l.strip() for l in lines[i:end+1])
    clashes, block = {}, []
    for statement in field_statements("\n".join(fields)):
        m = FIELD_NAME.match(statement[0])
        if m and m.group(1) in taken:
            f = " ".join(statement)
            if " ".join(taken[m.group(1)].split()) != " ".join(f.split()):  # то же имя у другого теста класса, значение другое
                gid = next((g[0] for g, p in zip(gens, parts) if re.search(r"\b" + m.group(1) + r"\b", p.get("fields", ""))), gens[0][0])
                clashes.setdefault(gid, []).append("ПРОВЕРКА поле " + m.group(1) + " уже объявлено в классе другим тестом с другим"
                                                   " значением. Нужно: дай своему полю другое имя (и замени его в теле)")
            continue
        block.extend("    " + line for line in statement)
    if clashes:
        import at_review
        for gid, items in clashes.items():
            fix = at_review.fix_path(key, gid)
            fix.parent.mkdir(parents=True, exist_ok=True)
            fix.write_text(fix_head(key, gid, "Конфликт полей при сборке") + "\n".join("- " + l for l in items) + "\n", encoding="utf-8")
            cmd_mark(key, gid, "todo")
            for l in items:
                print("  - " + gid + ": " + l)
        path.write_text(journal(read(path), "assemble -> конфликт полей: " + ", ".join(sorted(clashes))), encoding="utf-8")
        return fail("КОНФЛИКТ ПОЛЕЙ: тест не дописан, " + ", ".join(sorted(clashes)) + " вернул в todo. ДАЛЬШЕ: next " + key, 1)
    declared = "\n".join(b.strip() for b in block) + "\n"
    block += ([""] if block else []) + ["    @Test"] + tms + ["    @DisplayName(\"" + shown + "\")", "    void " + method + "() {"]
    pad = "            " if phases["after"] else "        "
    body = [(pad + l if l.strip() else "") for l in phases["before"] + phases["test"]]
    if phases["after"]:
        block += ["        try {"] + body + ["        } finally {"] + [("            " + l if l.strip() else "") for l in phases["after"]] + ["        }"]
    else:
        block += body
    block += ["    }"]
    inner = "\n".join(lines[1:-1])
    padding = "" if not inner.strip() or inner.endswith("\n") else "\n"
    updated = source[:start] + inner + padding + "\n" + "\n".join(block) + "\n" + source[stop:]
    target.write_text("\n".join(settle_fill_imports(add_imports(updated, imports).split("\n"))), encoding="utf-8")
    own_file.write_text(declared, encoding="utf-8")
    stubs = stub_gens(gens, parts)
    path.write_text(journal(set_head(text, "plan_status", "assembled"), "assemble -> дописан в " + str(target)), encoding="utf-8")
    print("ДОПИСАНО: " + str(target) + " · метод " + method + " · класс уже был в проекте, его остальной код не менялся")
    print("ЗАГЛУШКИ: " + (", ".join(stubs) or "нет"))
    configs = [g[0] for g in gens if len(g) >= 8 and g[7] == "config"]
    if configs:
        print("НАСТРОЙКИ: " + ", ".join(configs) + " - шаги ТК выполняют настройки проекта, кода у них нет")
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


TECH_KEY = re.compile(r"(?i)topic|bootstrap|broker|kafka|jdbc|datasource|schema\.registry")
TECH_FILE = "настройку технологии"  # метка находки: конспект её не снимает


def tech_settings_reads(touched, project_java):
    """MR-47: свой код читает настройки технологии фрейма (топик, брокеры, алиас БД).

    Ищет в файлах теста loadConfig("<файл>"), @Config.Sources/@Sources("classpath:<файл>"),
    @Key("<ключ>") и ConfigFactory.create(<Класс>.class) - у класса берёт его @Key и @Sources.
    Ключ из кода или из файла настроек с топиком/брокером/алиасом БД -> находка.
    """
    resources = Path("src") / "test" / "resources"
    by_name = {Path(f).stem: f for f in project_java}
    found = []
    for path in touched:
        lines = read(path).splitlines()
        for number, line in enumerate(lines, 1):
            keys, files = [], []
            files += re.findall(r"loadConfig\(\s*(?:\w+\s*:\s*)?\"([^\"]+\.properties)\"", line)
            files += re.findall(r"\"classpath:([^\"]+)\"", line)
            keys += re.findall(r"@Key\(\s*\"([^\"]+)\"", line)
            for cls in re.findall(r"ConfigFactory\.create\(\s*(\w+)\.class", line):
                other = read(by_name.get(cls, ""))
                keys += re.findall(r"@Key\(\s*\"([^\"]+)\"", other)
                files += re.findall(r"\"classpath:([^\"]+)\"", other)
            for name in files:
                text = read(resources / name)
                keys += [k.split("=", 1)[0].strip() for k in text.splitlines() if "=" in k and not k.strip().startswith("#")]
            tech = [k for k in dict.fromkeys(keys) if TECH_KEY.search(k)]
            if tech:
                found.append("MR-47 %s:%d - свой код читает %s фрейма (%s): её читает сервис фрейма сам из своего файла"
                             " (топик - kafka-producers.properties / kafka-consumers.properties), свой класс настроек и"
                             " чтение удали: %s" % (path, number, TECH_FILE, ", ".join(tech[:4]), line.strip()[:140]))
    return found


DOC_RULES = ("MR-47", "MR-48")  # правила про API фрейма: запись конспекта «найден» с этой конструкцией главнее regex


def doc_allows(finding):
    """Находка правила DOC_RULES, конструкцию которой показывает запись конспекта со статусом «найден»
    (поле «Что использовать» или «Пример из документации»). -> «разрешено записью D-...» или "".
    Документация MCP - единственный источник правды о фрейме: правило набора её не перекрывает."""
    rule = finding.split(" ", 1)[0]
    if rule not in DOC_RULES or TECH_FILE in finding:
        return ""
    code = finding.rsplit(": ", 1)[-1]
    hits = [m.group(0) for r, pattern, _ in CHECKS if r == rule for m in [re.search(pattern, code, re.ASCII)] if m]
    tokens = [re.sub(r"[^\w.]+$", "", re.sub(r"^[^\w]+", "", h)) for h in hits]
    tokens = [x for x in tokens if len(x) >= 6]
    if not tokens:
        return ""
    for base in NOTE_DIRS:
        for path in sorted(base.glob("*.md")) if base.is_dir() else []:
            for rec in re.finditer(r"(?ms)^#{2,3} (D-[A-Za-z0-9-]+-\d+)\b(.*?)(?=^#{1,3} |\Z)", read(path)):
                if not re.search(r"(?m)^- Статус:\s*найден\s*$", rec.group(2)):
                    continue
                body = rec.group(2).split("- Условия и ограничения:", 1)[0]
                use = body.split("- Что использовать:", 1)[-1] if "- Что использовать:" in body else ""
                if any(tok in use for tok in tokens):
                    return "разрешено записью " + rec.group(1)
    return ""


def cmd_check(key, compile_on):
    path, text, head = plan(key)
    if text is None:
        return fail("НЕТ PLAN.md")
    target = Path(head.get("test_file", "-"))
    if not target.is_file():
        return fail("НЕТ ТЕСТ-КЛАССА " + str(target) + " - сначала assemble")
    findings = []
    lines = read(target).splitlines()
    block = test_range(lines, key, text, target, method_of(head))
    if block:  # тест дописан в класс человека: проверяется только его блок, чужие строки - пустые
        # шапка файла (package, импорты) остаётся: строку «// ЗАПОЛНИ: import» пишет сборка этого теста
        top = next((i for i, l in enumerate(lines) if re.match(r"\s*(public |final |abstract )*class\s", l)), 0)
        lines = [l if block[0] <= i <= block[1] or (i < top and FILL_IMPORT.match(l)) else "" for i, l in enumerate(lines)]
    findings += scan(str(target), lines, CHECKS + TEST_ONLY)
    if head.get("package", "-") not in read(target).split("\n", 1)[0]:
        findings.append("ПАКЕТ %s - первая строка не package %s" % (target, head.get("package")))
    steps_files = set()
    for frag in sorted((folder(key) / "fragments").glob("G-*.md")):
        steps_files.update(fragment_sources(fragment(frag)["files"]))
    # файл человека, в который G дописал метод («изменён»): проверки слоя шагов не смотрят чужой код,
    # методы этого теста в нём проверяет агент pvatf-step-reviewer
    changed = set()
    for frag in sorted((folder(key) / "fragments").glob("G-*.md")):
        for entry in re.split(r";", fragment(frag)["files"]):
            if re.search(r"(?i)изменён|изменен", entry):
                changed.update(fragment_sources(entry))
    for item in sorted(steps_files):
        if Path(item).is_file():
            findings += scan(item, read(item).splitlines(), CHECKS, item not in changed)
        else:
            findings.append("ФАЙЛ %s - назван во фрагменте, но его нет" % item)
    test_root = Path("src") / "test" / "java"
    project_java = sorted(str(f) for f in test_root.rglob("*.java")) if test_root.is_dir() else []
    touched = [str(target)] + [f for f in sorted(steps_files) if Path(f).is_file() and f.endswith(".java")]
    findings += duplicates(touched, project_java)
    findings += tech_settings_reads(touched, project_java)
    findings += core_changes(key)
    body = "\n".join(lines)
    cleaned = text.rfind(CLEANED) > text.rfind("assemble -> ")  # итог был, комментарии «// Шаг» убрал done
    for row in [] if cleaned else section_rows(text, "2. Шаги"):
        if not re.search(r"//\s*Шаг\s+" + re.escape(row[0]) + r"(?=\s|:|$)", body, re.M):
            findings.append("ПОКРЫТИЕ шаг %s - в тест-методе нет комментария «// Шаг %s: ...»: шаг не сгенерирован" % (row[0], row[0]))
    status, details = ("skipped", ["--no-compile"]) if not compile_on else compile_project(540)
    if status == "failed":
        findings += ["КОМПИЛЯЦИЯ " + d for d in details]
    allowed = [(f, doc_allows(f)) for f in findings]
    by_doc = [(f, rid) for f, rid in allowed if rid]
    findings = [f for f, rid in allowed if not rid]
    left = accepted(key)
    real = [f for f in findings if not f.startswith("STUB ") and norm(f) not in left]  # заглушка и принятое - не находки
    kept = [f for f in findings if not f.startswith("STUB ") and norm(f) in left]
    stubs = [f for f in findings if f.startswith("STUB ")]
    import at_review
    report = ["# Проверка автотеста " + key, "", "- Тест-класс: " + str(target), "- Компиляция: " + status,
              "- Отпечаток: " + at_review.stamp(key, text, head),
              "- Находок: " + str(len(real)), "- Заглушек: " + str(len(stubs)), "", "| Находка |", "|---------|"]
    report += ["| " + f.replace("|", "\\|") + " |" for f in findings] or ["| нет |"]
    report += ["", "## Разрешено документацией", ""] + ["- " + f + " · " + rid for f, rid in by_doc] if by_doc else []
    (folder(key) / "CHECK.md").write_text("\n".join(report) + "\n", encoding="utf-8")
    for f in findings:
        print(f)
    for f, rid in by_doc:
        print("ДОКУМЕНТАЦИЯ РАЗРЕШАЕТ: " + f + " · " + rid + " - не находка, человека не спрашивай")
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
        return 0
    if head.get("plan_status") in ("checked", "reviewed"):
        path.write_text(journal(set_head(text, "plan_status", "assembled"), "check -> есть ошибки"), encoding="utf-8")
    return 1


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


def report_paths(head):
    module = module_of(head.get("test_file", ""))
    fqn = (head.get("package", "-") + "." if head.get("package", "-") != "-" else "") + head.get("class", "")
    root = Path(module) if module else Path(".")
    xml = "TEST-" + fqn + ".xml"
    return module, fqn, root / "target" / "surefire-reports" / xml, root / "build" / "test-results" / "test" / xml


def run_argv(env, head):
    """Команда запуска одного теста по ENV.json. Возвращает (argv, отчёты) или (None, причина)."""
    project = env.get("project") if isinstance(env, dict) else None
    project = project if isinstance(project, dict) else {}
    base = project.get("compile_argv")
    if base is None and isinstance(project.get("compile_command"), str):
        base = project["compile_command"].split()
    if not isinstance(base, list) or not base or base == ["-"] or not all(isinstance(s, str) and s.strip() and "\0" not in s for s in base):
        return None, "нет команды компиляции в ENV.json - запусти env-check"
    base = [shutil.which(base[0]) or base[0]] + list(base[1:])  # Windows: mvn -> полный путь к mvn.cmd
    tool = Path(base[0]).name.lower()
    module, fqn, maven_report, gradle_report = report_paths(head)
    if "mvn" in tool:
        argv = [base[0], "-B"] + (["-pl", module, "-am"] if module else []) + [
            "test", "-Dtest=" + head.get("class", "") + "#" + method_of(head), "-Dsurefire.failIfNoSpecifiedTests=false",
            "-DfailIfNoTests=false"]
        return argv, [maven_report]
    if "gradle" in tool:
        task = (":" + module.replace("/", ":") + ":test") if module else "test"
        return [base[0], task, "--tests", fqn + "." + method_of(head)], [gradle_report]
    return None, "сборка не Maven и не Gradle (" + base[0] + ") - команду запуска даст человек"


def kind_of(text):
    if STAND.search(text):
        return "СТЕНД"
    if ENVIRONMENT.search(text):
        return "ОКРУЖЕНИЕ"
    if CHECK_FAIL.search(text):
        return "ПРОВЕРКА"
    return "КОД"


def report_method(method):
    """Имя, опциональная сигнатура и номера параметризованных запусков JUnit."""
    return re.compile(re.escape(method) + r"(?:\([^()\n]*\))?(?:[ \t]*\[[^\]\n]*\])*")


def report_names(head):
    """Однозначный @DisplayName текущего теста и имена соседей, с которыми возможно совпадение."""
    source = cs.blank(read(Path(head.get("test_file", "-"))), strings=False)
    tests = [m for m in cs.methods(source) if m["kind"] == "test" and m["class_name"] == head.get("class")]
    method = method_of(head)
    own, other = [], set()
    for entry in tests:
        literals = re.findall(r'@(?:\w+\.)*DisplayName\s*\(\s*(?:value\s*=\s*)?("(?:[^"\\]|\\.)*")\s*\)', entry["notes"])
        for literal in literals:
            try:
                label = json.loads(literal)
            except ValueError:
                continue
            if entry["name"] == method:
                own.append(label)
            else:
                other.add(label)
    if len(own) != 1 or not own[0] or own[0] in other or sum(m["name"] == method for m in tests) != 1:
        return None, other
    if any(report_method(m["name"]).fullmatch(own[0]) for m in tests):
        return None, other
    return own[0], other


def display_name(head):
    return report_names(head)[0]


def parse_report(path, names=None, method=None, fqn=None, display=None, excluded=()):
    """JUnit XML -> (счётчики, падения [(метод, вид, сообщение, место)]). Место - первая строка стека в файле
    кода теста (names: имя файла -> путь), «<путь>:<строка>»; нет такой - «-»."""
    names = names or {}
    import xml.etree.ElementTree as ET
    try:
        root = ET.parse(str(path)).getroot()
    except (OSError, ET.ParseError):
        return None, []
    suites = [root] if root.tag == "testsuite" else root.findall("testsuite")
    own = report_method(method or "")
    counts = {"tests": 0, "failures": 0, "errors": 0, "skipped": 0}
    falls = []
    for suite in suites:
        if method is None:
            for name in counts:
                try:
                    counts[name] += int(suite.get(name, "0"))
                except ValueError:
                    pass
        for case in suite.iter("testcase"):
            if method is not None:  # в классе несколько тестов: итог - только этого метода (и его параметров)
                if fqn and case.get("classname", fqn) != fqn:
                    continue
                name = case.get("name", "")
                if name in excluded or not (own.fullmatch(name) or (display and name == display)):
                    continue
                counts["tests"] += 1
                counts["failures"] += len(case.findall("failure"))
                counts["errors"] += len(case.findall("error"))
                counts["skipped"] += len(case.findall("skipped"))
            for bad in list(case.findall("failure")) + list(case.findall("error")):
                body = (bad.get("type", "") + ": " + (bad.get("message") or "") + "\n" + (bad.text or "")).strip()
                first = next((l.strip() for l in body.splitlines() if l.strip()), "-")
                place = next((names[f] + ":" + n for f, n in re.findall(r"\((\w+\.(?:java|kt)):(\d+)\)", body) if f in names), "-")
                falls.append((case.get("name", "-"), kind_of(body), first[:300], place))
    return counts, falls


def report_result(key, path, text, head, reports, since, run_status, command, tail, inspect=False):
    found = [r for r in reports if r.is_file() and r.stat().st_mtime >= since]
    counts, falls = (None, [])
    import at_review
    if inspect and len(found) > 1:
        return fail("НЕЛЬЗЯ ВЫБРАТЬ: несколько отчётов для класса - " + ", ".join(str(r) for r in found), 1)
    if found:
        counts, falls = parse_report(found[0], {Path(c).name: c.replace("\\", "/") for c in at_review.code(key, text, head)},
                                     method_of(head), found[0].stem[5:], *report_names(head))
    if counts is None:
        status = run_status if run_status in ("error", "timeout") else "no-report"
    else:
        if falls:
            status = "failed"
        elif run_status in ("error", "timeout"):
            status = run_status  # сборка упала или не уложилась: XML мог остаться от прошлого запуска
        else:
            status = "passed" if counts["tests"] and not counts["skipped"] else "no-tests"
            if status == "passed" and run_status == "manual":
                status = "unverified"  # у внешнего отчёта нет связи с отпечатком текущего кода
    lines = ["# Запуск автотеста " + key, "", "- Тест-класс: " + head.get("test_file", "-"),
             "- Команда: " + command, "- Результат: " + status, "- Отпечаток кода: " + at_review.stamp(key, text, head)]
    if status == "passed":
        lines.append("- Проверен метод: " + head.get("class", "") + "#" + method_of(head))
    if counts:
        lines.append("- Тестов: %d · упало: %d · пропущено: %d" % (counts["tests"], counts["failures"] + counts["errors"], counts["skipped"]))
    lines += ["", "| Тест-метод | Вид | Сообщение | Место |", "|------------|-----|-----------|-------|"]
    lines += ["| %s | %s | %s | %s |" % (m, k, s.replace("|", "\\|"), w) for m, k, s, w in falls] or ["| нет | - | - | - |"]
    if status in ("no-report", "timeout", "error") and tail:
        lines += ["", "Последние строки вывода:", "", "```"] + tail + ["```"]
    if inspect:
        print("\n".join(lines))
        return 0 if counts and counts["tests"] else 1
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
    if args != ["--inspect"] and (head.get("plan_status") != "reviewed" or not at_review.reviewed_ok(key, text, head)):
        return fail("СНАЧАЛА check, review и layer: plan_status " + head.get("plan_status", "-") + " - запуск только после чистой"
                    " проверки, ревью теста и ревью слоя шагов (код меняли после ревью - снова check, review и layer)", 1)
    if not Path(head.get("test_file", "-")).is_file():
        return fail("НЕТ ТЕСТ-КЛАССА " + head.get("test_file", "-"))
    try:
        env = json.loads(read(DATA / "ENV.json") or "{}")
    except ValueError:
        env = {}
    argv, reports = run_argv(env, head)
    if args == ["--inspect"]:
        if argv is None:
            reports = report_paths(head)[2:]
        since = max(Path(p).stat().st_mtime for p in at_review.code(key, text, head))
        return report_result(key, path, text, head, reports, since, "manual", "внешний отчёт", [], inspect=True)
    if argv is None:
        return fail("НЕЛЬЗЯ ЗАПУСТИТЬ: " + reports, 1)
    command = " ".join(argv)
    if "--dry-run" in args:
        print("КОМАНДА: " + command)
        print("ОТЧЁТ СБОРКИ: " + str(reports[0]).replace("\\", "/"))
        return 0
    fingerprint = at_review.stamp(key, text, head)
    if args == ["--report-only"]:
        since = max(Path(p).stat().st_mtime for p in at_review.code(key, text, head))
        return report_result(key, path, text, head, reports, since, "manual", command + " (запускал человек)", [])
    previous = {p: p.stat().st_mtime_ns for p in reports if p.is_file()}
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
    if any(p.is_file() and previous.get(p) == p.stat().st_mtime_ns for p in reports):
        since = float("inf")  # сборка не обновила XML
    if fingerprint != at_review.stamp(key, text, head):
        since, run_status = float("inf"), "error"
        tail.append("Во время запуска изменился код")
    return report_result(key, path, text, head, reports, since, run_status, command, tail)


RUNS = 3  # первый запуск и 2 круга починки кода
FIX_RUN_ROUNDS = RUNS - 1  # круги считаются только по fix -> ЗАПУСК: падения окружения и стенда их не тратят
ENV_ROUNDS = 2  # круги правки окружения после падений ОКРУЖЕНИЕ (агент pvatf-env-fixer)


def run_rounds(text):
    return len(re.findall(r"fix -> ЗАПУСК", text))


def code_items(run):
    """Строки RUN.md с падением КОД: (метод, сообщение, место)."""
    return re.findall(r"(?m)^\| (.+?) \| КОД \| (.*?) \| (.+?) \|$", run)


STEP_COMMENT = re.compile(r"^\s*//\s*Шаг\s+[\w.]+\s*:")
CLEANED = "done -> комментарии «// Шаг» убраны"


def strip_step_comments(key, head, text):
    """Итог есть: из теста убираются строки «// Шаг <n>: ...» - имя шага уже в step("..."). Только в методах этого
    теста (тест-метод, before<Метод>, after<Метод>). Метки autotest-gen прошлых версий убираются тоже.
    Строки // STUB остаются, пока шаг не написан. Число убранных строк «// Шаг»."""
    target = Path(head.get("test_file", "-"))
    if not target.is_file():
        return 0
    lines = read(target).split("\n")
    marks = (MARK + key, APPEND_END + key)  # метки прошлых версий
    method = method_of(head)
    suffix = method[0].upper() + method[1:]
    # только методы этого теста: в класс могли дописать тесты других ключей, их «// Шаг» ещё нужны
    spans = [b for b in (method_block(lines, m) for m in (method, "before" + suffix, "after" + suffix)) if b]
    if not written_by(text, target) and not any(l.strip() in marks for l in lines):
        return 0
    inside = lambda i: any(a <= i <= b for a, b in spans)
    keep = [l for i, l in enumerate(lines) if not ((inside(i) and STEP_COMMENT.match(l)) or l.strip() in marks)]
    removed = sum(1 for i, l in enumerate(lines) if inside(i) and STEP_COMMENT.match(l))
    if len(keep) != len(lines):
        target.write_text("\n".join(keep), encoding="utf-8")
    return removed


def cmd_done(key):
    """Итог запуска; когда итог есть - чистка комментариев «// Шаг» в тесте."""
    code = done_verdict(key)
    if code == 0:
        path, text, head = plan(key)
        removed = strip_step_comments(key, head, text)
        if removed:
            path.write_text(journal(text, CLEANED + ": " + str(removed)), encoding="utf-8")
        print("ЧИСТКА: комментариев «// Шаг» убрано " + str(removed) + "; метки autotest-gen убраны;"
              " строки // STUB остаются до написания шага")
    return code


def env_rounds(text):
    # Решение по текущему запуску ещё не означает, что исправление было применено.
    return text.rpartition("run -> ")[0].count("done -> ОКРУЖЕНИЕ")


def readiness(key):
    """Единый ответ для done, очереди и оркестратора. Файлы не меняет."""
    import at_review
    _, text, head = plan(key)
    if not text or head.get("plan_status") != "reviewed" or not Path(head.get("test_file", "-")).is_file():
        return "check", "нет проверенного теста"
    run = read(folder(key) / "RUN.md")
    if (head.get("run_status") == "passed" and "- Результат: passed" in run.splitlines()
            and "- Проверен метод:" not in run):
        return "blocked", "старый отчёт без имени метода. Для подтверждения: /orchestrator запусти автотест " + key
    if not at_review.reviewed_ok(key, text, head):
        return "check", "код изменился после ревью или ревью слоя шагов (layer) не пройдено"
    result = re.search(r"(?m)^- Результат: (\S+)", run)
    mark = re.search(r"(?m)^- Отпечаток кода: (\S+)", run)
    status = head.get("run_status", "-")
    if status in ("", "-") or not result or result.group(1) != status:
        return "run", "нет согласованного результата запуска"
    if not mark or mark.group(1) != at_review.stamp(key, text, head):
        return "run", "код менялся после запуска"
    if status != "passed":
        if status == "failed":
            if " | ОКРУЖЕНИЕ |" in run:
                try:
                    fix = json.loads(read(folder(key) / "ENV-FIX.json") or "{}")
                except ValueError:
                    fix = {}
                if isinstance(fix, dict) and fix.get("run_mtime_ns") == (folder(key) / "RUN.md").stat().st_mtime_ns:
                    if fix.get("cancelled"):
                        return "blocked", "задание по окружению отменено, правки не подтверждены. Проверь изменения перед повторным запуском"
                    if not fix.get("changed"):
                        return "blocked", "агент не смог исправить окружение, см. ENV-SETUP.md"
                    return "run", "окружение исправлено после последнего запуска"
                if env_rounds(text) >= ENV_ROUNDS:
                    return "blocked", "исчерпаны попытки исправления окружения"
                return "repair", "проверить окружение"
            if run_rounds(text) < FIX_RUN_ROUNDS and any(
                    norm(m + " КОД: " + msg + " · место " + w) not in accepted(key)
                    for m, msg, w in code_items(run)):
                return "repair", "проверить падение кода"
        return "blocked", status
    incomplete = [g[0] for g in at_review.gens(text) if g[7] not in DONE_STATUSES]
    if incomplete or re.search(r"//\s*STUB\b", own_code(key, text, head)):
        return "blocked", "не реализованы шаги: " + (", ".join(incomplete) or "STUB")
    expected = "- Проверен метод: " + head.get("class", "") + "#" + method_of(head)
    if expected not in run.splitlines():
        return "run", "нет подтверждения запуска нужного метода"
    if "(запускал человек)" in run:
        return "blocked", "ручной отчёт без подтверждения версии кода"
    return "done", "passed"


def done_verdict(key):
    """Можно ли писать итог «Задача выполнена»: последний запуск прошёл на том коде, который сейчас в файлах."""
    path, text, head = plan(key)
    if text is None:
        return fail("НЕТ PLAN.md")
    state, reason = readiness(key)
    if state == "check":
        return fail("ДЕЙСТВИЕ: check, review и layer - " + reason + " (шаги 5-6а), потом run", 1)
    if state == "run":
        action = "снова run" if reason.startswith("окружение") else "run"
        return fail("ДЕЙСТВИЕ: " + action + " - " + reason + " (шаг 8)", 1)
    if state == "done":
        print("ИТОГ: тест прошёл на текущем коде - итог «Задача выполнена»")
        return 0
    if state == "blocked" and (head.get("run_status") != "failed" or reason.startswith("агент не смог")):
        print("ИТОГ: выполнение не подтверждено - " + reason + ". Осталось человеку")
        return 0
    run = read(folder(key) / "RUN.md")
    rounds = run_rounds(text)
    env_falls = re.findall(r"(?m)^\| (.+?) \| ОКРУЖЕНИЕ \|", run)
    if env_falls and env_rounds(text) >= ENV_ROUNDS:
        print("ИТОГ: тест не прошёл (окружение) - " + str(ENV_ROUNDS) + " круга правки окружения не помогли."
              " Итог запуска, падения ОКРУЖЕНИЕ - в «Осталось человеку». Конфиги сам не правь")
        return 0
    if env_falls:
        if text.rfind("run -> ") > text.rfind("done -> ОКРУЖЕНИЕ"):  # повторный done на том же запуске круг не считает
            path.write_text(journal(text, "done -> ОКРУЖЕНИЕ: " + ", ".join(env_falls)), encoding="utf-8")
        print("ДЕЙСТВИЕ: env_fix.py task " + key + " --run - падения ОКРУЖЕНИЕ (" + ", ".join(env_falls) + "): сервис, настройки"
              " или драйвер. Скрипт env-check выдаст задание агенту pvatf-env-fixer, потом env_fix.py merge и снова done."
              " Конфиги и код сам не правь. Круги починки кода это не тратит")
        return 1
    left = accepted(key)
    code_falls = [m for m, msg, w in code_items(run) if norm(m + " КОД: " + msg + " · место " + w) not in left]
    if code_falls and rounds < FIX_RUN_ROUNDS:
        print("ДЕЙСТВИЕ: fix " + key + " - падения КОД (" + ", ".join(code_falls) + ") уйдут агенту pvatf-generator;"
              " потом next -> агент -> mark ok, assemble, check, review и снова run. Сам код не правь."
              " Кругов починки " + str(rounds) + " из " + str(FIX_RUN_ROUNDS))
        return 1
    print("ИТОГ: тест не прошёл (" + head["run_status"] + ") - итог запуска, падения - в «Осталось человеку»"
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
    core_hit = [item for item in lost if item.startswith("MR-57 ")]
    if core_hit and ok:  # изменённое ядро человеку не оставляется: вернуть строку должен последний генератор
        routed.setdefault(sorted(ok)[-1], []).extend(core_hit)
        lost = [item for item in lost if item not in core_hit]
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
    reviews = ("review", "review-merge", "review-accept", "layer", "layer-merge")
    if len(args) < 2 or args[0] not in ("rules", "docs", "next", "mark", "assemble", "check", "fix", "run", "done") + reviews:
        print("Использование: at_tools.py rules|docs|next|assemble|check|fix|run|done|review|review-merge|review-accept|layer|layer-merge <ключ ТК> | mark <ключ ТК> <G-n> <статус>")
        return 2
    mode = args[0]
    if mode == "run" and args[2:] not in ([], ["--dry-run"], ["--report-only"], ["--inspect"]):
        return fail("Использование: at_tools.py run <ключ ТК> [--dry-run | --inspect | --report-only]")
    if mode == "check" and args[2:] not in ([], ["--no-compile"]):
        return fail("Использование: at_tools.py check <ключ ТК> [--no-compile]")
    if mode == "mark" and len(args) != 4:
        return fail("Использование: at_tools.py mark <ключ ТК> <G-n> <статус>")
    if mode not in ("run", "check", "mark", "docs") and len(args) != 2:
        return fail("Использование: at_tools.py " + mode + " <ключ ТК>")
    if args[0] in reviews:
        import at_review
        return {"review": at_review.cmd_review, "review-merge": at_review.cmd_merge, "review-accept": at_review.cmd_accept,
                "layer": at_review.cmd_layer, "layer-merge": at_review.cmd_layer_merge}[args[0]](args[1])
    if args[0] == "mark":
        return cmd_mark(args[1], args[2], args[3])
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

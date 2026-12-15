#!/usr/bin/env python3
"""Ревью кода агентом pvatf-reviewer. Команды - at_tools.py review, review-merge, review-accept.

Код G пишет pvatf-generator, проверяет другой агент. Ревью - после компиляции каждого G (код одного G) и после check
(весь тест). Задание: outputs/tasks/REVIEW-<G-n|ALL>.md. Ответ: outputs/review/<G-n|ALL>-answer.md. Итог ревью:
outputs/review/<G-n|ALL>.md (отпечаток кода, итог, круг). Все находки - в outputs/REVIEW.md со статусом.
Находка уходит в fix/<G-n>-review.md: её исправляет pvatf-generator в задании своего G (раздел ИСПРАВЬ), без вопроса человеку.
Круги считает скрипт: третье ревью с находками подряд - СТОП и вопрос человеку (генератор исправляет 2 раза). Находка «ПЛАН» - СТОП и вопрос человеку сразу.

Ревью слоя шагов (вид layer, агент pvatf-step-reviewer) - после ревью теста: классы шагов, флоу и утилит этого теста,
без тест-класса. Ищет повтор логики (MR-55, MR-15а) и код, который трудно прочитать (MR-37, MR-40, MR-58 и другие).
Похожие методы проекта находит скрипт (java_checks.reuse_candidates). Находка уходит в fix/<G-n>-review.md строкой «- СЛОЙ».
Не больше 10 находок за круг. 2 круга с находками - код принят, находки в REVIEW.md «решить человеку», без вопроса.
"""
import hashlib
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from at_common import READY, SKILL, fail, fix_files, folder, fragment, fragment_files, plan, read, section_rows  # noqa: E402
from at_tasks import cmd_mark, file_groups, place_owners, project_utils, step_groups, sync_tasks, task_file  # noqa: E402
from java_checks import reuse_candidates  # noqa: E402 - копия shared/scripts

ROUNDS = 3
ALL = "all"
LAYER = "layer"
LAYER_ROUNDS = 2      # кругов «находки слоя -> исправление»; после - код принят, находки «решить человеку»
LAYER_MAX = 10        # находок за круг: больше - агент пишет вкус, а не нарушения
LAYER_RULE = re.compile(r"^(MR-(11|13|15а?|30|37|38|39|40|48|53|55|58)|ПЛАН)$")
STEPS = ["Шаг", "Источник", "Код", "Итог"]
FINDS = ["№", "Правило", "Где", "Что сейчас", "Как должно быть", "Основание"]
RULE = re.compile(r"^(MR-\d+а?|ИСТОЧНИК|ДОГОВОР|ПЛАН)$")
VERDICTS = ("ok", "находка", "заглушка")
WHERE = re.compile(r"^`?([^`\s:]+):(\d+)(?:-(\d+))?`?$")
REVIEW_HEAD = ["№", "Ревью", "Круг", "Правило", "Где", "Что сейчас", "Как должно быть", "Основание", "Статус"]
METHOD_DECL = re.compile(r"^\s*(?:@\w+(?:\([^)]*\))?\s+)*(?:(?:public|protected|private|static|final|default)\s+)*"
                         r"[\w<>\[\], ?.]+\s+(\w+)\s*\(")
TOOL = "python3 .gigacode/skills/pvatf-kit-autotest-gen/scripts/at_tools.py"


def name_of(scope):
    return {ALL: "ALL", LAYER: "LAYER"}.get(scope, scope)


def state_path(key, scope):
    return folder(key) / "review" / (name_of(scope) + ".md")


def answer_path(key, scope):
    return folder(key) / "review" / (name_of(scope) + "-answer.md")


def task_path(key, scope):
    return folder(key) / "tasks" / ("REVIEW-" + name_of(scope) + ".md")


def bad_path(key, scope):
    return folder(key) / "review" / (name_of(scope) + "-bad.txt")


def log_path(key):
    return folder(key) / "REVIEW.md"


def review_fix(key, gid):
    return folder(key) / "fix" / (gid + "-review.md")


def sha(text):
    return hashlib.sha1(text.replace("\r\n", "\n").encode("utf-8")).hexdigest()[:12]


def show(path):
    return str(path).replace("\\", "/")


# ---------- какой код смотрит ревью ----------

def method_source(text, name):
    """Текст метода name: объявление и тело до парной скобки. Нет метода - ''."""
    lines = text.splitlines()
    for i, line in enumerate(lines):
        m = METHOD_DECL.match(line)
        if not m or m.group(1) != name or line.rstrip().endswith(";"):
            continue
        depth, seen, out = 0, False, []
        for l in lines[i:]:
            out.append(l)
            depth += l.count("{") - l.count("}")
            seen = seen or "{" in l
            if seen and depth <= 0:
                return "\n".join(out)
        return "\n".join(out)
    return ""


def own_methods(text, path, gid=None):
    """Методы файла из раздела 12 плана (только G gid, если она названа)."""
    return [m[2] for m in section_rows(text, "12. Методы шагов")
            if len(m) >= 6 and m[1] == Path(path).stem and (gid is None or m[0] == gid)]


def g_code(key, text, head, gid):
    """Код G на ревью: [(файл, методы)]; [] - весь файл. Фрагмент тест-метода - первым. Файл с методами из раздела 12 -
    только эти методы: файл бывает общим с другими G и тестами."""
    files = [(show(folder(key) / "fragments" / (gid + ".md")), [])]
    for path, gs in file_groups(text, head.get("test_file", "-")).items():
        if gid in gs and Path(path).is_file():
            files.append((path, own_methods(text, path, gid)))
    return files


def all_code(text, head):
    """Код теста на ревью: тест-класс (свой блок, если класс общий) и файлы раздела 11 (методы этого плана)."""
    target = head.get("test_file", "-")
    files = [(target, ["#блок"])] if Path(target).is_file() else []
    return files + [(r[0], own_methods(text, r[0])) for r in section_rows(text, "11. Файлы")
                    if len(r) >= 2 and r[0] not in ("-", target) and Path(r[0]).is_file()]


PRIVATE_METHOD = re.compile(r"^\s*private\s+(?:static\s+)?(?:final\s+)?[\w<>\[\],.? ]+\s([a-z]\w*)\s*\(", re.M)


def with_private(path, methods):
    """Методы плана и закрытые методы файла, которые они вызывают (и те, что вызывают эти закрытые методы)."""
    if not methods:
        return methods
    source = read(path)
    hidden = [n for n in PRIVATE_METHOD.findall(source) if n not in methods]
    result = list(methods)
    for name in result:  # список растёт: закрытый метод, который вызвал закрытый метод, тоже на ревью
        body = method_source(source, name) or ""
        result += [h for h in hidden if h not in result and re.search(r"(?<![\w.])" + re.escape(h) + r"\s*\(", body)]
    return result


def layer_code(text, head, key=None):
    """Код на ревью слоя шагов: файлы раздела 11 кроме тест-класса - только .java и .kt, которые писали G со статусом ok
    (файл настроек без G и файл заглушки не смотрит), с методами этого плана и закрытыми методами, которые они вызывают.
    Файл человека (G только дописала метод): закрытые методы - его код, на ревью только методы плана."""
    ok = set(generated(text))
    owned = {p for p, gs in file_groups(text, head.get("test_file", "-")).items() if ok & set(gs)}
    _, created, changed = fragment_files(key) if key else (set(), set(), set())
    human = changed - created
    return [(p, m if p in human else with_private(p, m)) for p, m in all_code(text, head)[1 if Path(head.get("test_file", "-")).is_file() else 0:]
            if p.endswith((".java", ".kt")) and p in owned]


def scope_code(key, text, head, scope):
    if scope == ALL:
        return all_code(text, head)
    if scope == LAYER:
        return layer_code(text, head, key)
    return g_code(key, text, head, scope)


def code_text(key, path, methods):
    source = read(path)
    if methods == ["#блок"]:
        from at_assemble import own_text
        return own_text(path, key)
    return "\n".join(method_source(source, n) or source for n in methods) if methods else source


def shown_code(key, path, methods):
    """Строка списка «Код на ревью» задания."""
    if methods == ["#блок"]:
        from at_assemble import own_range
        r = own_range(read(path).splitlines(), key)
        return path + (" - строки " + str(r[0] + 1) + "-" + str(r[1] + 1) + " (блок этого теста; остальной класс не смотри)" if r else " - весь файл")
    return path + (" - методы " + ", ".join(methods) if methods else " - весь файл")


def stamp(key, text, head, scope):
    """Отпечаток кода на ревью: фрагмент и методы G (или блок теста и методы плана). Код других тестов его не меняет."""
    return sha("\n".join(path + "\n" + code_text(key, path, methods) for path, methods in scope_code(key, text, head, scope)))


def scope_steps(text, scope):
    """Шаги ТК на ревью: шаги G по разделу 3 плана или все шаги раздела 2."""
    if scope == ALL:
        return [r[0] for r in section_rows(text, "2. Шаги")]
    if scope == LAYER:
        return []
    row = next((g for g in section_rows(text, "3. Порядок генерации") if g[0] == scope), None)
    return [s.strip() for s in row[1].split(",")] if row else []


def status_of(text, gid):
    row = next((g for g in section_rows(text, "3. Порядок генерации") if g[0] == gid), None)
    return row[7] if row and len(row) >= 8 else ""


def generated(text):
    """G, код которых писал агент (статус ok): только их смотрит ревью."""
    return [g[0] for g in section_rows(text, "3. Порядок генерации") if len(g) >= 8 and g[7] == "ok"]


# ---------- состояние ревью ----------

def load_state(key, scope):
    return dict(re.findall(r"(?m)^- (Отпечаток|Итог|Круг):\s*(.*)$", read(state_path(key, scope))))


def save_state(key, scope, fp, verdict, number):
    path = state_path(key, scope)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("# Ревью " + name_of(scope) + "\n\nПишет скрипт, руками не правится.\n\n- Отпечаток: " + fp + "\n- Итог: " + verdict
                    + "\n- Круг: " + str(number) + "\n", encoding="utf-8")


def reviewed_ok(key, scope, text=None, head=None):
    """Ревью этого кода прошло: итог ok или «принято человеком», отпечаток совпадает с кодом сейчас."""
    if text is None:
        _, text, head = plan(key)
        if text is None:
            return False
    state = load_state(key, scope)
    passed = ("ok", "принято человеком") + (("решить человеку",) if scope == LAYER else ())
    return state.get("Итог") in passed and state.get("Отпечаток") == stamp(key, text, head, scope)


def layer_needed(text, head):
    """Ревью слоя шагов нужно: у теста есть G со статусом ok и файлы шагов, которые писал агент."""
    return bool(generated(text)) and bool(layer_code(text, head))


def unreviewed(key, text, head, before=None):
    """G со статусом ok без пройденного ревью (раньше G before по порядку раздела 3)."""
    order = [g[0] for g in section_rows(text, "3. Порядок генерации")]
    stop = order.index(before) if before in order else len(order)
    return [g for g in generated(text) if order.index(g) < stop and not reviewed_ok(key, g, text, head)]


def gate(key, text, head, whole=False):
    """Код без ревью дальше не идёт. Сообщение для fail или ''."""
    left = unreviewed(key, text, head)
    if left:
        return ("РЕВЬЮ НЕ ПРОЙДЕНО: " + ", ".join(left) + " - сначала " + TOOL + " review " + key + " " + left[0]
                + " -> агент pvatf-reviewer -> review-merge (задача ревью этого G в tasks.md)")
    if whole and generated(text) and not reviewed_ok(key, ALL, text, head):
        return ("РЕВЬЮ ТЕСТА НЕ ПРОЙДЕНО - сначала " + TOOL + " review " + key + " all -> агент pvatf-reviewer -> review-merge "
                + key + " all (задача «ревью теста» в tasks.md)")
    if whole and layer_needed(text, head) and not reviewed_ok(key, LAYER, text, head):
        return ("РЕВЬЮ СЛОЯ ШАГОВ НЕ ПРОЙДЕНО - сначала " + TOOL + " review " + key + " layer -> агент pvatf-step-reviewer ->"
                " review-merge " + key + " layer (задача «ревью слоя шагов» в tasks.md)")
    return ""


# ---------- журнал находок REVIEW.md ----------

def log_rows(key):
    rows = []
    for line in read(log_path(key)).splitlines():
        cells = [c.strip() for c in re.split(r"(?<!\\)\|", line.strip())[1:-1]]
        if len(cells) == len(REVIEW_HEAD) and cells != REVIEW_HEAD and not set("".join(cells)) <= set("-: "):
            rows.append(cells)
    return rows


def save_log(key, rows):
    text = ("# Ревью кода " + key + "\n\nПишет скрипт, руками не правится. Статус: открыта -> исправлена (следующее ревью"
            " того же кода без находок) или принята человеком.\n\n| " + " | ".join(REVIEW_HEAD) + " |\n|"
            + "|".join("---" for _ in REVIEW_HEAD) + "|\n")
    text += "".join("| " + " | ".join(r) + " |\n" for r in rows)
    log_path(key).parent.mkdir(parents=True, exist_ok=True)
    log_path(key).write_text(text, encoding="utf-8")


def close_found(key, scope, status):
    rows = log_rows(key)
    for r in rows:
        if r[1] == name_of(scope) and r[8] == "открыта":
            r[8] = status
    if rows:
        save_log(key, rows)


def history(key, last=30):
    return ["- " + " · ".join([r[1], "круг " + r[2]] + r[3:]) for r in log_rows(key)[-last:]]


# ---------- задание ----------

def decisions(key):
    try:
        sys.path.insert(0, str(SKILL.parent / "pvatf-kit-autotest-plan" / "scripts"))
        import asked
        return asked.decisions(key)
    except ImportError:
        return []


def cmd_review(key, scope):
    path, text, head = plan(key)
    if text is None:
        return fail("НЕТ ПЛАНА (design.md изменения)")
    if scope == LAYER:
        return cmd_layer(key, path, text, head)
    if scope != ALL:
        status = status_of(text, scope)
        if not status:
            return fail("в разделе 3 плана нет строки " + scope, 1)
        if status != "ok":
            return fail(scope + " - статус " + status + ": ревью только у G со статусом ok (код заглушек и человека не смотрит)", 1)
        result = read(folder(key) / "compile" / (scope + ".md"))
        if not re.search(r"(?m)^- Компиляция: (ok|заглушки)\b", result):
            return fail("НЕТ КОМПИЛЯЦИИ " + scope + ": сначала " + TOOL + " compile " + key + " " + scope + " -> КОМПИЛЯЦИЯ: ok, потом review", 1)
    else:
        if head.get("plan_status") != "checked":
            return fail("ТЕСТ НЕ ПРОВЕРЕН: plan_status " + head.get("plan_status", "-") + " - сначала assemble и check " + key
                        + " (ИТОГ: находок 0), потом review " + key + " all", 1)
        if not generated(text):
            return fail("РЕВЬЮ НЕ НУЖНО: G со статусом ok нет - код писал человек", 1)
        left = unreviewed(key, text, head)
        if left:
            return fail("РЕВЬЮ НЕ ПРОЙДЕНО: " + ", ".join(left) + " - сначала review " + key + " " + left[0], 1)
    if reviewed_ok(key, scope, text, head):
        print("РЕВЬЮ: ok · " + name_of(scope) + " · этот код уже прошёл ревью - агента не запускай, дальше задача из tasks.md")
        return 0
    state = load_state(key, scope)
    number = int(state.get("Круг", "0") or 0) + 1
    fp = stamp(key, text, head, scope)
    root = str(Path(".").resolve())
    code = all_code(text, head) if scope == ALL else g_code(key, text, head, scope)
    steps = {r[0]: r for r in section_rows(text, "2. Шаги")}
    lines = ["ЗАДАНИЕ для агента pvatf-reviewer (файл пишет at_tools.py review; руками не правится):", "",
             "- Проект: " + root,
             "- Тест: " + key + " · " + ("ревью всего теста после check" if scope == ALL else "ревью кода " + scope + " после компиляции"),
             "- Круг: " + str(number) + " из " + str(ROUNDS),
             "- Отпечаток: " + fp,
             "- Тест-кейс: " + root + "/" + show(folder(key) / "TC.md")]
    if (folder(key) / "CODE.md").is_file():
        lines.append("- Разбор кода старого теста (источник шагов, места «файл:строка»): " + root + "/" + show(folder(key) / "CODE.md"))
    lines += ["- План (договор кода, подтверждён человеком): " + root + "/" + show(path),
              "- Правила кода: " + root + "/" + show(folder(key) / "rules-now.md"),
              "- Конспект документации: " + root + "/" + show(folder(key) / "docs-now.md")]
    if scope != ALL:
        lines.append("- Задание генератора этого G (шаги, методы, проверки, реализация): " + root + "/" + show(task_file(key, scope)))
    lines.append("- Код на ревью (только он; находка - только в нём):")
    lines += ["  - " + shown_code(key, p, m) for p, m in code]
    lines.append("- Шаги на ревью (одна строка «Сверки шагов» на каждый):")
    lines += ["  - Шаг " + s + (" · " + steps[s][3] + ": " + steps[s][1] + " · ожидается: " + steps[s][2] if s in steps and len(steps[s]) > 3 else "")
              for s in scope_steps(text, scope)]
    if scope == ALL:
        humans = [g[0] + " " + g[7] for g in section_rows(text, "3. Порядок генерации") if len(g) >= 8 and g[7] in ("stub", "manual")]
        lines.append("- Код человека и заглушки (находки в нём не пиши, итог шага - «заглушка»): " + (", ".join(humans) or "нет"))
    lines.append("- Решения по тесту (человек и чат; находку против решения человека не пиши):")
    lines += ["  - " + d for d in decisions(key)] or ["  - нет"]
    lines.append("- Прошлые находки ревью этого теста (не пиши находку, которая им противоречит; исправленную находку пиши снова,"
                 " только если код снова нарушает то же правило):")
    lines += ["  " + h for h in history(key)] or ["  - нет"]
    lines.append("- Ответ записать в: " + root + "/" + show(answer_path(key, scope)))
    task = task_path(key, scope)
    task.parent.mkdir(parents=True, exist_ok=True)
    task.write_text("\n".join(lines) + "\n", encoding="utf-8")
    for old in (answer_path(key, scope), bad_path(key, scope)):
        if old.is_file():
            old.unlink()  # ответ прошлого круга не принимается за новый
    print("ЗАДАНИЕ: " + show(task) + " · ревью " + name_of(scope) + " · круг " + str(number) + " из " + str(ROUNDS))
    print("ПРОМПТ агенту pvatf-reviewer (передай дословно, одной строкой, ничего не добавляя): Выполни задание из файла "
          + root + "/" + show(task) + " - прочитай его целиком и следуй ему дословно")
    print("Дальше: " + TOOL + " review-merge " + key + " " + scope + "; файл задания руками не правишь")
    return 0


# ---------- приём ответа ----------

def table_rows(text, title, head):
    sect = re.search(r"(?ms)^## " + re.escape(title) + r"\s*\n(.*?)(?=^## |\Z)", text)
    found = []
    for line in (sect.group(1) if sect else "").splitlines():
        cells = [c.strip() for c in re.split(r"(?<!\\)\|", line.strip())[1:-1]]
        if cells and cells[0] != "нет" and not set("".join(cells)) <= set("-: ") and cells != head:
            found.append(cells)
    return found if sect else None


def locate(name, known):
    """Файл места: путь из списка кода на ревью или его уникальный конец («ProductSteps.java»). Нет - None."""
    name = name.replace("\\", "/")
    exact = [k for k in known if k == name]
    if exact:
        return exact[0]
    ends = [k for k in known if k.endswith("/" + name) or name.endswith("/" + k) or name.endswith(k)]
    return ends[0] if len(ends) == 1 else None


def place_of(cell, known):
    """(файл, первая строка) или строка ошибки."""
    m = WHERE.match(cell.strip())
    if not m:
        return "«" + cell + "» - нужно место «<файл>:<строка>» или «<файл>:<первая>-<последняя>»"
    path = locate(m.group(1), known)
    if not path:
        return "«" + cell + "» - файла нет в списке «Код на ревью» задания"
    size = len(read(path).splitlines())
    last = int(m.group(3) or m.group(2))
    if not 1 <= int(m.group(2)) <= last <= size:
        return "«" + cell + "» - в файле " + path + " строк " + str(size)
    return path, int(m.group(2))


def problems(key, text, head, scope, answer):
    found = []
    if not re.search(r"(?m)^- Отпечаток:\s*" + stamp(key, text, head, scope) + r"\s*$", answer):
        found.append("отпечаток не равен отпечатку кода сейчас (код меняли после задания - снова review)")
    steps, finds = table_rows(answer, "Сверка шагов", STEPS), table_rows(answer, "Находки", FINDS)
    if steps is None or finds is None:
        return found + ["нужны разделы «## Сверка шагов» и «## Находки»"]
    found += ["колонок должно быть " + str(len(h)) + ": " + " | ".join(r)[:80] for rr, h in ((steps, STEPS), (finds, FINDS))
              for r in rr if len(r) != len(h)]
    if found:
        return found
    need = scope_steps(text, scope)
    if sorted(r[0] for r in steps) != sorted(need):
        found.append("в «Сверке шагов» нужна 1 строка на каждый шаг: " + ", ".join(need))
    found += ["шаг " + r[0] + ": итог «" + r[3] + "» - нужно " + " / ".join(VERDICTS) for r in steps if r[3] not in VERDICTS]
    if any(r[3] == "находка" for r in steps) and not finds:
        found.append("у шага итог «находка», а таблица «Находки» пустая")
    known = [p for p, _ in (all_code(text, head) if scope == ALL else g_code(key, text, head, scope))]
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


def owners_of(key, text, head, scope, finds):
    """Находка -> G, которая её исправит: ревью G - сама G; ревью теста - G места по плану. Нет хозяина - ''."""
    known = [p for p, _ in scope_code(key, text, head, scope)]
    ok = set(generated(text))
    result = []
    for n in finds:
        if scope not in (ALL, LAYER):
            result.append((n, scope))
            continue
        path, number = place_of(n[2], known)
        gs = [g for g in place_owners(text, head.get("test_file", "-"), path, number) if g in ok]
        result.append((n, gs[0] if gs else ""))
    return result


def finding_line(n):
    return n[1] + " " + n[2] + ": " + n[3] + ". Нужно: " + n[4] + " [" + n[5] + "]"


def cmd_merge(key, scope):
    path, text, head = plan(key)
    if text is None:
        return fail("НЕТ ПЛАНА (design.md изменения)")
    if scope == LAYER:
        return layer_merge(key, text, head)
    answer = read(answer_path(key, scope))
    if not answer:
        return fail("НЕТ ОТВЕТА АГЕНТА: " + show(answer_path(key, scope)) + " - агента pvatf-reviewer ещё раз с промптом из review "
                    + key + " " + scope, 1)
    bad = problems(key, text, head, scope, answer)
    if bad:
        for b in bad:
            print("ОТВЕТ НЕ ПРИНЯТ: " + b)
        tries = bad_path(key, scope)
        count = int(read(tries).strip() or "0") + 1
        tries.write_text(str(count) + "\n", encoding="utf-8")
        if count >= 2:
            save_state(key, scope, stamp(key, text, head, scope), "вопрос", int(load_state(key, scope).get("Круг", "0") or 0))
            print("СТОП: агент pvatf-reviewer 2 раза ответил не по шаблону. Покажи человеку строки ОТВЕТ НЕ ПРИНЯТ и спроси одной"
                  " строкой «Ревью " + key + " " + name_of(scope) + ": агент не дал ответ по шаблону. Повторить ревью или принять код"
                  " без ревью?»; «повторить» -> " + TOOL + " review " + key + " " + scope + "; «принять» -> " + TOOL + " review-accept "
                  + key + " " + scope + ". Свой ответ за агента не пиши")
            return 1
        print("НУЖНО: агента pvatf-reviewer ещё раз с тем же промптом (ответ - строго по шаблону агента); код меняли -"
              " снова review " + key + " " + scope)
        return 1
    fp = stamp(key, text, head, scope)
    state = load_state(key, scope)
    number = int(state.get("Круг", "0") or 0) + 1
    finds = table_rows(answer, "Находки", FINDS)
    if not finds:
        save_state(key, scope, fp, "ok", 0)
        close_found(key, scope, "исправлена")
        print("РЕВЬЮ: ok · " + name_of(scope) + " · находок 0")
        sync_tasks(key)
        print("Дальше: " + ("os_work.py next <имя изменения> (запуск теста)" if scope == ALL else
                            "следующая задача tasks.md (next " + key + " - следующий G или assemble)"))
        return 0
    rows = log_rows(key)
    for n in finds:
        rows.append([str(len(rows) + 1), name_of(scope), str(number), n[1], n[2], n[3], n[4], n[5], "открыта"])
    save_log(key, rows)
    plan_finds = [n for n in finds if n[1] == "ПЛАН"]
    routed = owners_of(key, text, head, scope, [n for n in finds if n[1] != "ПЛАН"])
    orphans = [n for n, g in routed if not g]
    for n in finds:
        print("НАХОДКА РЕВЬЮ " + finding_line(n))
    if plan_finds or orphans:
        save_state(key, scope, fp, "вопрос", number - 1)
        what = [finding_line(n) for n in plan_finds + orphans]
        print("СТОП: ревью нашло то, что агент сам не исправит (план расходится с источником или место не в коде агента):")
        for w in what:
            print("  - " + w)
        print("Покажи человеку эти строки и спроси одной строкой «Ревью " + key + ": <находка>. Исправить план? да / как иначе / принять"
              " как есть»; «да» или «как иначе» -> " + "python3 .gigacode/skills/pvatf-kit-autotest-plan/scripts/tc_plan.py task " + key
              + " --add \"<ответ дословно>\" -> агент pvatf-planner, потом os_work.py next <имя изменения>; «принять как есть» -> "
              + TOOL + " review-accept " + key + " " + scope + ". Свой ответ не придумывай")
        return 1
    if number >= ROUNDS:
        save_state(key, scope, fp, "вопрос", number - 1)
        print("СТОП: ревью " + name_of(scope) + " не сошлось за " + str(ROUNDS) + " круга - находки выше остались после исправлений."
              " Покажи человеку строки НАХОДКА РЕВЬЮ и спроси одной строкой «Ревью " + key + " " + name_of(scope) + ": находки"
              " остались после " + str(ROUNDS) + " кругов. Принять код как есть или исправите сами?»; «принять» -> " + TOOL
              + " review-accept " + key + " " + scope + "; «исправил» -> " + TOOL + " review " + key + " " + scope
              + ". Агента и свои правки не запускай")
        return 1
    save_state(key, scope, fp, "находки", number)
    groups = {}
    for n, g in routed:
        groups.setdefault(g, []).append(n)
    for g, items in groups.items():
        fix = review_fix(key, g)
        fix.parent.mkdir(parents=True, exist_ok=True)
        fix.write_text("# Находки ревью " + name_of(scope) + " в коде " + g + "\n\n" + "\n".join("- РЕВЬЮ " + finding_line(n) for n in items)
                       + "\n", encoding="utf-8")
    for g in groups:
        cmd_mark(key, g, "todo")
    print("НАХОДКИ РЕВЬЮ: " + str(len(finds)) + " · круг " + str(number) + " из " + str(ROUNDS) + " · вернул в todo: " + ", ".join(groups))
    print("НУЖНО: " + TOOL + " next " + key + " (находки уже в задании, раздел ИСПРАВЬ) -> агент pvatf-generator -> mark ok ->"
          " compile -> review этого G" + ("; потом assemble, check и снова review " + key + " all" if scope == ALL else "")
          + ". Человека не спрашиваешь, находки сам не правишь")
    return 1


# ---------- ревью слоя шагов (pvatf-step-reviewer) ----------

def cmd_layer(key, path, text, head):
    if not reviewed_ok(key, ALL, text, head):
        return fail("СНАЧАЛА ревью теста: " + TOOL + " review " + key + " all -> review-merge " + key + " all (РЕВЬЮ: ok);"
                    " ревью слоя шагов идёт после ревью теста на том же коде", 1)
    if not layer_needed(text, head):
        print("СЛОЙ НЕ НУЖЕН: у теста нет файлов шагов, которые писал агент - агента не запускай, дальше задача из tasks.md")
        return 0
    if reviewed_ok(key, LAYER, text, head):
        print("СЛОЙ: ok · этот код уже прошёл ревью слоя шагов - агента не запускай, дальше задача из tasks.md")
        return 0
    number = int(load_state(key, LAYER).get("Круг", "0") or 0) + 1
    fp = stamp(key, text, head, LAYER)
    root = str(Path(".").resolve())
    code = layer_code(text, head, key)
    lines = ["ЗАДАНИЕ для агента pvatf-step-reviewer (файл пишет at_tools.py review " + key + " layer; руками не правится):", "",
             "- Проект: " + root,
             "- Тест: " + key + " · ревью слоя шагов: классы шагов, флоу и утилит этого теста",
             "- Круг: " + str(number) + " из " + str(LAYER_ROUNDS),
             "- Отпечаток: " + fp,
             "- Тест-кейс: " + root + "/" + show(folder(key) / "TC.md"),
             "- План (договор кода, подтверждён человеком; раздел 12 - методы и их сигнатуры): " + root + "/" + show(path),
             "- Правила кода: " + root + "/" + show(folder(key) / "rules-now.md"),
             "- Код на ревью (только он; находка - только в нём; тест-класс не проверяй, его проверил pvatf-reviewer):"]
    lines += ["  - " + shown_code(key, p, m) for p, m in code]
    lines.append("- Утилиты проекта (готовые методы; повтор их логики - находка MR-55):")
    lines += ["  - " + u for u in project_utils()] or ["  - нет"]
    test_root = Path("src") / "test" / "java"
    project_java = sorted(str(f) for f in test_root.rglob("*.java")) if test_root.is_dir() else []
    lines.append("- Похожие методы (нашёл скрипт; открой оба места и реши: та же логика - находка MR-55, другая - не находка;"
                 " другие классы проекта не читай):")
    lines += ["  - " + c for c in reuse_candidates([p for p, _ in code], project_java)] or ["  - нет"]
    lines.append("- Решения по тесту (человек и чат; находку против решения человека не пиши):")
    lines += ["  - " + d for d in decisions(key)] or ["  - нет"]
    lines.append("- Прошлые находки ревью этого теста (исправленную находку пиши снова, только если код снова нарушает то же правило):")
    lines += ["  " + h for h in history(key)] or ["  - нет"]
    lines.append("- Ответ записать в: " + root + "/" + show(answer_path(key, LAYER)))
    task = task_path(key, LAYER)
    task.parent.mkdir(parents=True, exist_ok=True)
    task.write_text("\n".join(lines) + "\n", encoding="utf-8")
    for old in (answer_path(key, LAYER), bad_path(key, LAYER)):
        if old.is_file():
            old.unlink()  # ответ прошлого круга не принимается за новый
    print("ЗАДАНИЕ: " + show(task) + " · ревью слоя шагов · круг " + str(number) + " из " + str(LAYER_ROUNDS))
    print("ПРОМПТ агенту pvatf-step-reviewer (передай дословно, одной строкой, ничего не добавляя): Выполни задание из файла "
          + root + "/" + show(task) + " - прочитай его целиком и следуй ему дословно")
    print("Дальше: " + TOOL + " review-merge " + key + " layer; файл задания руками не правишь")
    return 0


def layer_problems(key, text, head, answer):
    found = []
    if not re.search(r"(?m)^- Отпечаток:\s*" + stamp(key, text, head, LAYER) + r"\s*$", answer):
        found.append("отпечаток не равен отпечатку кода сейчас (код меняли после задания - снова review layer)")
    finds = table_rows(answer, "Находки", FINDS)
    if finds is None:
        return found + ["нужна таблица по шаблону в «## Находки», без находок - строка | нет |"]
    found += ["колонок должно быть " + str(len(FINDS)) + ": " + " | ".join(r)[:80] for r in finds if len(r) != len(FINDS)]
    if found:
        return found
    if len(finds) > LAYER_MAX:
        found.append("находок " + str(len(finds)) + " - не больше " + str(LAYER_MAX) + ": оставь самые важные")
    known = [p for p, _ in layer_code(text, head)]
    for n in finds:
        if not LAYER_RULE.match(n[1]):
            found.append("находка " + n[0] + ": правило «" + n[1] + "» - ревью слоя шагов пишет только MR-11, 13, 15а, 30, 37, 38, 39, 40,"
                         " 48, 53, 55, 58 или ПЛАН")
        place = place_of(n[2], known)
        if isinstance(place, str):
            found.append("находка " + n[0] + ": " + place + " (место - в файле шагов из задания, не в тест-классе)")
        if not n[5] or n[5] == "-":
            found.append("находка " + n[0] + ": нет основания - цитата кода или путь к готовому методу")
        if not n[3] or not n[4] or n[3] == "-" or n[4] == "-":
            found.append("находка " + n[0] + ": заполни «Что сейчас» и «Как должно быть»")
    return found


def layer_merge(key, text, head):
    answer = read(answer_path(key, LAYER))
    if not answer:
        return fail("НЕТ ОТВЕТА АГЕНТА: " + show(answer_path(key, LAYER)) + " - агента pvatf-step-reviewer ещё раз с промптом из review "
                    + key + " layer", 1)
    bad = layer_problems(key, text, head, answer)
    if bad:
        for b in bad:
            print("ОТВЕТ НЕ ПРИНЯТ: " + b)
        tries = bad_path(key, LAYER)
        count = int(read(tries).strip() or "0") + 1
        tries.write_text(str(count) + "\n", encoding="utf-8")
        if count >= 2:
            save_state(key, LAYER, stamp(key, text, head, LAYER), "вопрос", int(load_state(key, LAYER).get("Круг", "0") or 0))
            print("СТОП: агент pvatf-step-reviewer 2 раза ответил не по шаблону. Покажи человеку строки ОТВЕТ НЕ ПРИНЯТ и спроси"
                  " одной строкой «Ревью слоя шагов " + key + ": агент не дал ответ по шаблону. Повторить ревью или принять код"
                  " без ревью?»; «повторить» -> " + TOOL + " review " + key + " layer; «принять» -> " + TOOL + " review-accept "
                  + key + " layer. Свой ответ за агента не пиши")
            return 1
        print("НУЖНО: агента pvatf-step-reviewer ещё раз с тем же промптом (ответ - строго по шаблону агента); код меняли -"
              " снова review " + key + " layer")
        return 1
    fp = stamp(key, text, head, LAYER)
    number = int(load_state(key, LAYER).get("Круг", "0") or 0) + 1
    taken = {tuple(r[3:8]) for r in log_rows(key) if r[8] in ("принята человеком", "решить человеку")}
    finds = [n for n in table_rows(answer, "Находки", FINDS) if tuple(n[1:]) not in taken]
    if not finds:
        save_state(key, LAYER, fp, "ok", 0)
        close_found(key, LAYER, "исправлена")
        print("СЛОЙ: ok · находок 0")
        sync_tasks(key)
        print("Дальше: os_work.py next <имя изменения> (запуск теста)")
        return 0
    # находки прошлого круга: исправлена - если агент её не повторил; повторённая - «повторена», новая строка этого круга
    again = {tuple(n[1:4]) for n in finds}
    rows = log_rows(key)
    for r in rows:
        if r[1] == "LAYER" and r[8] == "открыта":
            r[8] = "повторена" if tuple(r[3:6]) in again else "исправлена"
    for n in finds:
        rows.append([str(len(rows) + 1), "LAYER", str(number), n[1], n[2], n[3], n[4], n[5], "открыта"])
    save_log(key, rows)
    for n in finds:
        print("НАХОДКА СЛОЯ " + finding_line(n))
    plan_finds = [n for n in finds if n[1] == "ПЛАН"]
    routed = owners_of(key, text, head, LAYER, [n for n in finds if n[1] != "ПЛАН"])
    orphans = [n for n, g in routed if not g]
    if plan_finds or orphans:
        save_state(key, LAYER, fp, "вопрос", number - 1)
        print("СТОП: ревью слоя шагов нашло то, что агент сам не исправит (меняется сигнатура метода из договора плана"
              " или место не в коде агента):")
        for n in plan_finds + orphans:
            print("  - " + finding_line(n))
        print("Покажи человеку эти строки и спроси одной строкой «Ревью слоя шагов " + key + ": <находка>. Исправить план? да / как иначе /"
              " принять как есть»; «да» или «как иначе» -> python3 .gigacode/skills/pvatf-kit-autotest-plan/scripts/tc_plan.py task "
              + key + " --add \"<ответ дословно>\" -> агент pvatf-planner, потом os_work.py next <имя изменения>; «принять как есть» -> "
              + TOOL + " review-accept " + key + " layer. Свой ответ не придумывай")
        return 1
    if number >= LAYER_ROUNDS:
        save_state(key, LAYER, fp, "решить человеку", 0)
        close_found(key, LAYER, "решить человеку")
        print("СЛОЙ: решить человеку · находки остались после " + str(LAYER_ROUNDS) + " кругов: код принят как есть, находки - в"
              " REVIEW.md со статусом «решить человеку» и в итоге. Человека не спрашивай: дальше запуск")
        sync_tasks(key)
        return 0
    save_state(key, LAYER, fp, "находки", number)
    groups = {}
    for n, g in routed:
        groups.setdefault(g, []).append(n)
    for g, items in groups.items():
        fix = review_fix(key, g)
        fix.parent.mkdir(parents=True, exist_ok=True)
        fix.write_text("# Находки ревью слоя шагов в коде " + g + "\n\n" + "\n".join("- СЛОЙ " + finding_line(n) for n in items) + "\n",
                       encoding="utf-8")
    for g in groups:
        cmd_mark(key, g, "todo")
    print("НАХОДКИ СЛОЯ: " + str(len(finds)) + " · круг " + str(number) + " из " + str(LAYER_ROUNDS) + " · вернул в todo: " + ", ".join(groups))
    print("НУЖНО: " + TOOL + " next " + key + " (находки уже в задании, раздел ИСПРАВЬ) -> агент pvatf-generator -> mark ok ->"
          " compile -> review этого G; потом assemble, check, review " + key + " all и review " + key + " layer."
          " Человека не спрашиваешь, находки сам не правишь")
    return 1


def cmd_accept(key, scope):
    """Человек принял код как есть после СТОП ревью."""
    path, text, head = plan(key)
    if text is None:
        return fail("НЕТ ПЛАНА (design.md изменения)")
    if load_state(key, scope).get("Итог") not in ("вопрос", "находки"):
        return fail("ПРИНИМАТЬ НЕЧЕГО: у ревью " + name_of(scope) + " нет СТОП - review-accept только по ответу человека на СТОП", 1)
    save_state(key, scope, stamp(key, text, head, scope), "принято человеком", 0)
    close_found(key, scope, "принята человеком")
    for g in ([scope] if scope not in (ALL, LAYER) else generated(text)):
        if review_fix(key, g).is_file():
            review_fix(key, g).unlink()
    print("РЕВЬЮ: принято человеком · " + name_of(scope) + " · находки в REVIEW.md - «принята человеком»")
    sync_tasks(key)
    return 0


__all__ = ["cmd_review", "cmd_merge", "cmd_accept", "reviewed_ok", "gate", "unreviewed", "review_fix", "layer_needed", "ALL", "LAYER"]

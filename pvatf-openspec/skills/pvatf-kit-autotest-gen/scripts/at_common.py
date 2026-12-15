#!/usr/bin/env python3
"""Общее для генерации автотеста: план, фрагменты, тест-класс и его блоки. Команды - at_tools.py."""
import re
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pvatf_paths as pp  # noqa: E402 - копия shared/scripts


DATA = Path(".gigacode") / "data" / "autotest"
SKILL = Path(__file__).resolve().parent.parent
NOTE_DIRS = [pp.root() / "doc-notes"]
MARK = "// Сгенерировано pvatf-kit-autotest-gen по тест-кейсу "
LEGACY_TOOL = "de-pvatf-autotest-gen"  # имя скилла до 0.5.0: его метки в тест-классах plan() переписывает на новое
BLOCK = "// pvatf-kit-autotest-gen: "  # строки-метки блока теста в тест-классе: «<BLOCK><ключ> начало» ... «<BLOCK><ключ> конец»
GEN_RULES = ["MR-1", "MR-2", "MR-3", "MR-4", "MR-5", "MR-8", "MR-11", "MR-12", "MR-13", "MR-14", "MR-15", "MR-15а", "MR-19", "MR-20",
             "MR-21", "MR-22", "MR-29", "MR-48", "MR-41", "MR-43", "MR-42", "MR-30", "MR-49", "MR-50", "MR-33", "MR-34",
             "MR-35", "MR-46", "MR-47", "MR-37", "MR-38", "MR-39", "MR-40", "MR-45", "MR-53", "MR-54", "MR-55", "MR-58"]
STATUSES = ("todo", "ok", "stub", "blocked")  # manual ставит только accept: код G дописал человек
READY = ("ok", "stub", "manual")
GLOSSARY = """Правила общие с миграцией. При генерации автотеста слова в них значат:
- «карточка», «юнит», «подшаг» - задание агенту на один G и план design.md;
- «Файлы юнита», «файлы подшага» - файлы, которые ты создаёшь или меняешь в этом G (классы шагов,
  страниц, файлы данных); методы, которые были в проекте до этого изменения, не меняешь; методы
  своей G из договора плана - твои: на повторном круге (раздел ИСПРАВЬ) правишь их тело;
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
    return pp.autotest_dir(key, create=False)


def plan_path(key):
    return pp.plan_file(key, create=False)

VIEW = {}  # check общего тест-класса: {"file": путь, "key": ключ} - чужие блоки читаются пустыми строками


def read(path):
    try:
        text = Path(path).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return ""
    if VIEW and Path(path).resolve() == Path(VIEW["file"]).resolve():
        return masked(text, VIEW["key"])
    return text


def masked(text, key):
    """Общий тест-класс глазами check одного ТК: шапка (package, import, объявление класса) и свой блок, остальные строки
    пустые - номера строк не сдвигаются, находки в чужих тестах не появляются."""
    lines = text.replace("\r\n", "\n").split("\n")
    start, end = BLOCK + key + " начало", BLOCK + key + " конец"
    i = next((n for n, l in enumerate(lines) if l.strip() == start), None)
    j = next((n for n, l in enumerate(lines) if l.strip() == end), None)
    if i is None or j is None or j < i:
        return text
    head = next((n for n, l in enumerate(lines) if re.match(r"^public\s+(?:final\s+)?class\s", l)), 0)
    return "\n".join(l if n <= head or i <= n <= j or n == len(lines) - 1 else "" for n, l in enumerate(lines))


def head_of(text):
    return dict(re.findall(r"(?m)^(\w+):[ \t]*(.*)$", text.split("\n---", 1)[0]))


def set_head(text, name, value):
    return re.sub(r"(?m)^" + name + r":[ \t]*.*$", name + ": " + value, text, count=1)


def section_rows(text, title):
    sect = re.search(r"(?ms)^## " + re.escape(title) + r"\s*\n(.*?)(?=^## |\Z)", text)
    rows = []
    for line in (sect.group(1) if sect else "").split("\n"):
        cells = [c.strip() for c in re.split(r"(?<!\\)\|", line.strip())[1:-1]]
        if cells and not set(cells[0]) <= set("-:") and cells[0] not in ("Шаг", "G", "Имя", "Значение", "Файл", "Ключ"):
            rows.append(cells)
    return rows


def journal(text, what):
    return text.rstrip("\n") + "\n| at_tools | " + what + " |\n"


def approved_ok(text):
    """План подтверждён и не менялся после «да» (отпечаток - tc_plan.py). Нет скилла pvatf-kit-autotest-plan - по строке approved."""
    try:
        sys.path.insert(0, str(SKILL.parent / "pvatf-kit-autotest-plan" / "scripts"))
        import tc_plan
        return tc_plan.approved_ok(text)
    except ImportError:
        return head_of(text).get("approved", "no").startswith("yes")


def drop_run(text):
    """Код изменился - прошлый запуск не в счёт."""
    return re.sub(r"(?m)^run_status:.*\n", "", text, count=1)


def fix_files(key, gid):
    """Ошибки прошлого круга G: компиляция, находки check, находки ревью (at_review.py). Уходят в задание G, раздел ИСПРАВЬ."""
    return [folder(key) / "fix" / (gid + "-compile.md"), folder(key) / "fix" / (gid + "-check.md"),
            folder(key) / "fix" / (gid + "-review.md")]


def plan(key):
    path = plan_path(key)
    text = read(path)
    if not text:
        return None, None, None
    head = head_of(text)
    unpark(key, head)
    if upgrade_marks(key, head):
        text = read(path)
        head = head_of(text)
    NAMES.clear()
    if head.get("step_style") == "flow":
        NAMES.update(step_names(key, text))
    return path, text, head


def upgrade_marks(key, head):
    """Метки тест-класса от набора до 0.5.0 («// Сгенерировано de-pvatf-autotest-gen ...», «// de-pvatf-autotest-gen: ...») ->
    метки pvatf-kit-autotest-gen. Отпечаток сборки assembled пересчитывается у каждого плана с этим тест-классом
    (общий тест-класс - у всех его ТК), если код теста после сборки не правили. Возвращает True, если файл переписан."""
    target = Path(head.get("test_file", "-"))
    source = read(target) if target.is_file() else ""
    if LEGACY_TOOL not in source:
        return False
    import hashlib
    from at_assemble import own_hash, own_text
    mark = lambda name: re.compile(r"(?m)^([ \t]*//[ \t]*(?:Сгенерировано )?)" + re.escape(name) + r"\b")
    target.write_text(mark(LEGACY_TOOL).sub(r"\1pvatf-kit-autotest-gen", source), encoding="utf-8")
    for other_key, other_path in pp.plan_files():
        other_head = head_of(read(other_path))
        if other_head.get("assembled", "-") == "-" or Path(other_head.get("test_file", "-")).resolve() != target.resolve():
            continue
        # старый набор считал отпечаток по блоку теста со старыми метками
        before = mark("pvatf-kit-autotest-gen").sub(r"\1" + LEGACY_TOOL, own_text(target, other_key)).replace("\r\n", "\n")
        if other_head["assembled"] == hashlib.sha1(before.encode("utf-8")).hexdigest()[:12]:
            other_path.write_text(set_head(read(other_path), "assembled", own_hash(target, other_key)), encoding="utf-8")
    print("МЕТКИ ОБНОВЛЕНЫ: " + str(target) + " - метки de-pvatf-autotest-gen заменены на pvatf-kit-autotest-gen")
    return True


def fragment_files(key):
    """Файлы шагов из строк «Файлы шагов» фрагментов G: (все, созданные G, изменённые G). Файл человека - изменён G
    и не создан ни одной G этого теста: G только дописала в него метод."""
    every, created, changed = set(), set(), set()
    for frag in sorted((folder(key) / "fragments").glob("G-*.md")):
        if frag.name.endswith(".rejected.md"):
            continue
        for entry in fragment(frag)["files"].split(";"):
            items = re.findall(r"`?([\w./\\-]+\.(?:java|kt))`?", entry)
            every.update(items)
            (created if re.search(r"(?i)создан", entry) else changed if re.search(r"(?i)изменён|изменен", entry) else set()).update(items)
    return every, created, changed


def tc_plan_command():
    """python3 <путь к tc_plan.py скилла pvatf-kit-autotest-plan> - от корня проекта: модель не угадывает каталог скрипта."""
    script = SKILL.parent / "pvatf-kit-autotest-plan" / "scripts" / "tc_plan.py"
    try:
        shown = script.resolve().relative_to(Path(".").resolve())
    except ValueError:
        shown = script.resolve()
    return "python3 " + str(shown).replace("\\", "/")


def unapproved(text, key):
    """План изменён после «да» (validate снял подтверждение): фрагменты могут быть по старому плану - сборка,
    проверка и запуск ждут нового «да» человека (tc_plan.py approve сбросит задетые G)."""
    if approved_ok(text):
        return None
    if pp.on():
        return fail("ПЛАН НЕ ПОДТВЕРЖДЁН: план изменён после «да» - сначала os_work.py next <имя изменения>"
                    " (проверка плана, задачи и вопрос человеку)", 1)
    return fail("ПЛАН НЕ ПОДТВЕРЖДЁН: план изменён после «да» - код мог остаться по старому плану. Сначала вопрос человеку"
                " из строки ПОДТВЕРЖДЕНИЕ (" + tc_plan_command() + " validate " + key + "), «да» -> " + tc_plan_command()
                + " approve " + key + ", потом next", 1)


def parked_file(key, head):
    return folder(key) / "compile" / "parked" / (Path(head.get("test_file", "-")).name + ".off")


def unpark(key, head):
    """Тест-класс, убранный на время compile, - снова на место (compile прервали до возврата)."""
    target, parked = Path(head.get("test_file", "-")), parked_file(key, head)
    if parked.is_file() and not target.is_file():
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(parked), str(target))


def park_stale(key, head):
    """Генерация идёт (G todo, plan_status planned/generating): собранный раньше тест-класс вызывает классы шагов
    по старому коду и ломает компиляцию G, а пересоберёт его только assemble после всех G. На время compile
    он убирается из проекта. Не трогает файл не от pvatf-kit-autotest-gen и тест-класс, который ведёт человек."""
    target = Path(head.get("test_file", "-"))
    if head.get("plan_status") not in ("planned", "generating") or head.get("test_owner") == "human" or not target.is_file():
        return None
    if MARK + key not in [line.strip() for line in read(target).splitlines()] or shared_class(target, key):
        return None  # чужой класс или общий (там тесты других ТК) - не убирается
    parked = parked_file(key, head)
    parked.parent.mkdir(parents=True, exist_ok=True)
    shutil.move(str(target), str(parked))
    return parked


def fragment(path):
    text = read(path)
    blocks = {}
    for name in ("imports", "fields", "body"):
        m = re.search(r"(?ms)^## " + name + r"\s*\n```(?:java|kotlin)?\n(.*?)```", text)
        blocks[name] = m.group(1).rstrip() if m else ""
    status = re.search(r"(?m)^- Статус:\s*(\w+)", text)
    files = re.search(r"(?m)^- Файлы шагов:\s*(.*)$", text)
    reason = re.search(r"(?m)^- Причина:\s*(.*)$", text)
    return {"status": status.group(1) if status else "-", "files": files.group(1) if files else "-",
            "reason": reason.group(1).strip() if reason else "-", **blocks}

# flow: во фрагменте «.step("Шаг 6, 7: <описание>"», в тест-классе - «.step("<описание>"» (номер шага в отчёте не нужен)
STEP_TITLE = re.compile(r'^(\s*\.step\(\s*")Шаг\s+([0-9.]+(?:\s*,\s*[0-9.]+)*)\s*:\s*')
STEP_NAME = re.compile(r'^\s*\.step\(\s*"((?:[^"\\]|\\.)*)"')
NAMES = {}  # flow: название шага в тест-классе -> номера шагов ТК (из фрагментов; заполняет plan())


def step_names(key, text):
    """flow: {описание шага без «Шаг N:»: [номера шагов ТК]} по фрагментам G - так тест-класс без номеров шагов
    связан с шагами ТК (покрытие, G находки, приём кода человека)."""
    names = {}
    actions = {r[0]: r[1] for r in section_rows(text, "2. Шаги") if len(r) > 1}
    base = folder(key) / "fragments"
    for f in sorted(base.glob("G-*.md")) if base.is_dir() else []:
        if f.name.endswith(".rejected.md"):
            continue
        for line in fragment(f)["body"].split("\n"):
            m = STEP_TITLE.match(line)
            if m:
                name = STEP_NAME.match(flow_title(line, actions))
                ids = [n.strip() for n in m.group(2).split(",") if n.strip()]
                if name:
                    names.setdefault(name.group(1), [])
                    names[name.group(1)] += [i for i in ids if i not in names[name.group(1)]]
    return names


def flow_title(line, actions):
    """Строка цепочки фрагмента -> строка тест-класса: «Шаг N[, M]:» из названия .step убирается. Описания нет -
    действие первого шага из плана."""
    m = STEP_TITLE.match(line)
    if not m:
        return line
    rest = line[m.end():]
    if rest.startswith('"'):
        first = m.group(2).split(",")[0].strip()
        desc = actions.get(first, "Шаг " + first).replace("\\", "\\\\").replace('"', '\\"')
        rest = desc + rest
    return m.group(1) + rest


def shared_class(target, key):
    """Тест-класс есть и в нём есть чужой код: блоки других ТК или класс написан не pvatf-kit-autotest-gen по этому ТК."""
    if not target.is_file():
        return False
    lines = read(target).splitlines()
    others = [l for l in lines if l.strip().startswith(BLOCK) and not l.strip().startswith(BLOCK + key + " ")]
    return bool(others) or MARK + key not in [l.strip() for l in lines]

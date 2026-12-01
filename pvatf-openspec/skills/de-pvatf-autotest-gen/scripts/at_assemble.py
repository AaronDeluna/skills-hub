#!/usr/bin/env python3
"""Сборка тест-класса из фрагментов, дописывание в общий класс, приём кода человека. Команды - at_tools.py."""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from at_common import (BLOCK, MARK, READY, drop_run, fail, fix_files, flow_title, folder, fragment, journal, plan,
    read, section_rows, set_head, shared_class, unapproved)  # noqa: E402
from at_tasks import (STEP_MARK, file_groups, flow_class, line_steps, step_groups, sync_tasks)  # noqa: E402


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


def java_package_of(path):
    """Пакет Java по пути файла: часть после src/test/java/ (или java/) без имени файла."""
    p = str(path).replace("\\", "/")
    tail = p.split("/java/", 1)[1] if "/java/" in p else p
    return ".".join(tail.split("/")[:-1])


def known_import(parts, word, skip=""):
    """Строка import класса word: из фрагментов, иначе из Java-файлов проекта (так её уже пишут в проекте), кроме
    файлов, собранных de-pvatf-autotest-gen (skip - тест-класс этой сборки): своя прошлая сборка - не источник. Нет - ""."""
    pattern = re.compile(r"^import\s+[\w.]+\." + re.escape(word) + r"\s*;\s*$")
    for p in parts:
        for line in p["imports"].split("\n"):
            if pattern.match(line.strip()):
                return line.strip()
    for f in sorted(Path(".").glob("**/src/test/java/**/*.java"))[:400]:
        lines = read(f).splitlines()
        if str(f).replace("\\", "/").endswith(skip.replace("\\", "/") or "\0") or any(l.strip().startswith(MARK) for l in lines[:60]):
            continue
        for line in lines[:60]:
            if pattern.match(line.strip()):
                return line.strip()
    return ""

TC_TAG = re.compile(r"@([A-Z][\w]*)(\([^)]*\))?")
OWN_TAGS = ("Test", "DisplayName", "TmsLink", "Step", "ParameterizedTest")
ALWAYS = ("io.qameta.allure.", "org.junit.jupiter.api.")  # allure и JUnit 5 есть в любом проекте на фрейме
ANN_SKIPPED = []  # аннотации ТК без import в проекте (печатает assemble)
STANDARD = {"Tag": "org.junit.jupiter.api.Tag", "Epic": "io.qameta.allure.Epic", "Feature": "io.qameta.allure.Feature",
            "Story": "io.qameta.allure.Story", "Link": "io.qameta.allure.Link", "Owner": "io.qameta.allure.Owner",
            "Severity": "io.qameta.allure.Severity", "Description": "io.qameta.allure.Description"}


def tc_annotations(key, parts, skip=""):
    """Аннотации из строки «Тэги» TC.md (@Epic, @Feature, @Tag, @Link, @System...) -> (строки аннотаций, импорты).
    import - из фрагментов или файлов проекта; нет - из файла источника ТК, если пакет allure или JUnit 5.
    Без import аннотация не ставится (иначе тест не соберётся) и попадает в ANN_SKIPPED."""
    tc = read(folder(key) / "TC.md")
    tags = re.search(r"(?m)^- Тэги:\s*(.+?)\s*$", tc)
    origin = re.search(r"(?m)^- Файл источника:\s*(.+?)\s*$", tc)
    origin_file = origin.group(1).split("#", 1)[0] if origin else ""
    source = read(origin_file) if origin_file.endswith(".java") else ""
    lines, imports = [], []
    ANN_SKIPPED.clear()
    for m in TC_TAG.finditer(tags.group(1) if tags else ""):
        name = m.group(1)
        if name in OWN_TAGS or any(l.startswith("@" + name + "(") or l == "@" + name for l in lines):
            continue
        line = known_import(parts, name, skip)
        if not line:
            src = re.search(r"(?m)^import\s+([\w.]+\." + re.escape(name) + r")\s*;", source)
            line = "import " + src.group(1) + ";" if src and src.group(1).startswith(ALWAYS) else ""
        if not line and name in STANDARD:
            line = "import " + STANDARD[name] + ";"
        if not line:
            ANN_SKIPPED.append("@" + name)
            continue
        lines.append(m.group(0))
        imports.append(line)
    return lines, imports


def env_config(text):
    """Класс конфигурации окружения фрейма: раздел 11 плана (*EnvironmentConfiguration.java), иначе класс проекта
    с extends DefaultEnvironmentConfiguration. Возвращает (имя, пакет) или ("", "")."""
    paths = [r[0] for r in section_rows(text, "11. Файлы") if r and r[0].endswith("EnvironmentConfiguration.java")]
    if not paths:
        paths = [str(f) for f in sorted(Path(".").glob("**/src/test/java/**/*.java"))[:400]
                 if re.search(r"extends\s+DefaultEnvironmentConfiguration\b", read(f))]
    return (Path(paths[0]).stem, java_package_of(paths[0])) if paths else ("", "")


def used_fields(fields, used):
    """flow: объявления полей (константа может занимать несколько строк, SQL в \"\"\"), имя которых есть в цепочке."""
    blocks, cur = [], []
    for line in fields:
        cur.append(line)
        if line.rstrip().endswith(";") and "\n".join(cur).count('"""') % 2 == 0:
            blocks.append(cur)
            cur = []
    if cur:
        blocks.append(cur)
    kept = []
    for block in blocks:
        name = re.search(r"\b([A-Za-z_]\w*)\s*(?:=|;)", block[0])
        if not name or re.search(r"\b" + re.escape(name.group(1)) + r"\b", used):
            kept += block
    return kept


def render_class(key, text, head, parts, inline=None):
    """Текст тест-класса из фрагментов (parts - по порядку раздела 3). Возвращает (текст, импорты, поля, фазы,
    чего нет, блок). Блок - строки теста между метками BLOCK (поля и методы этого ТК): в общий тест-класс
    вставляется только он. inline - подготовка и очистка внутри тест-метода (try/finally), а не @BeforeEach/@AfterEach:
    так в классе, где несколько тестов (перенос старого класса - строка method плана), они не задевают чужие тесты."""
    if inline is None:
        inline = head.get("method", "-") != "-"
    imports, fields, field_names = [], [], set()
    for p in parts:
        for line in p["imports"].split("\n"):
            line = line.strip()
            if line.startswith("import ") and line not in imports:
                imports.append(line)
        for line in p["fields"].split("\n"):
            name = re.search(r"\b([A-Za-z_][A-Za-z0-9_]*)\s*=", line)
            if line.strip() and (not name or name.group(1) not in field_names):
                fields.append(line.strip())
                if name:
                    field_names.add(name.group(1))
    tc_head = read(folder(key) / "TC.md").split("\n", 1)[0].lstrip("# ")
    title = tc_head.split("·", 1)[1].strip() if "·" in tc_head else tc_head
    types = {r[0]: r[3] for r in section_rows(text, "2. Шаги") if len(r) > 3}
    flow = head.get("step_style") == "flow"
    if flow:  # цепочка FlowRunner: все шаги по порядку плана в одном тест-методе, состояние - в полях флоу
        actions = {r[0]: r[1] for r in section_rows(text, "2. Шаги") if len(r) > 1}
        chain = [flow_title(l, actions) for p in parts for l in p["body"].split("\n") if l.strip()]
        phases = {"before": [], "test": chain, "after": []}
        # поле тест-класса, которого нет в цепочке, не нужно: константы шагов живут в классе-флоу
        fields = used_fields(fields, "\n".join(chain))
    else:
        phases = split_phases(parts, types)
    for line in lift_shared(phases):
        if line not in fields:
            fields.append(line)
    for extra, phase in (("import org.junit.jupiter.api.BeforeEach;", "before"), ("import org.junit.jupiter.api.AfterEach;", "after")):
        if phases[phase] and extra not in imports and not inline:
            imports.append(extra)
    no_tc = re.fullmatch(r"NOTC-[0-9]+", key) is not None  # ТК ещё не заведён: ключ не выдумываем
    old_link = re.search(r"(?m)^- Ссылка ТК:\s*(.+?)\s*$", read(folder(key) / "TC.md"))
    link = old_link.group(1) if old_link else "" if no_tc else key  # @TmsLink старого теста - дословно
    for extra in ("import io.qameta.allure.TmsLink;", "import org.junit.jupiter.api.DisplayName;", "import org.junit.jupiter.api.Test;"):
        if extra not in imports and (link or "TmsLink" not in extra):
            imports.append(extra)
    missing = []
    base = head.get("base_class", "-")
    annotations = []
    if base in ("", "-"):  # базового тест-класса нет (MR-46): аннотации фрейма - на тест-класс
        env_name, env_pkg = env_config(text)
        for word in ("PerfeccionistaExtension", "SetEnvironmentConfiguration"):
            line = known_import(parts, word, head.get("test_file", ""))
            if line:
                if line not in imports:
                    imports.append(line)
            else:
                missing.append("import " + word)
        if "import org.junit.jupiter.api.extension.ExtendWith;" not in imports:
            imports.append("import org.junit.jupiter.api.extension.ExtendWith;")
        if not env_name:
            missing.append("класс конфигурации окружения (*EnvironmentConfiguration)")
        elif env_pkg and env_pkg != head["package"] and ("import " + env_pkg + "." + env_name + ";") not in imports:
            imports.append("import " + env_pkg + "." + env_name + ";")
        annotations = ["@ExtendWith(PerfeccionistaExtension.class)", "@SetEnvironmentConfiguration(" + (env_name or "?") + ".class)"]
    if flow:
        name_f, path_f = flow_class(text)
        if not name_f:
            missing.append("один класс-флоу в разделе 12 (сейчас: " + path_f + ")")
        else:
            line = known_import(parts, "FlowRunner", head.get("test_file", ""))
            if line:
                if line not in imports:
                    imports.append(line)
            else:
                missing.append("import FlowRunner")
            pkg = java_package_of(path_f) if path_f != "-" else ""
            if pkg and pkg != head["package"] and ("import " + pkg + "." + name_f + ";") not in imports:
                imports.append("import " + pkg + "." + name_f + ";")
            phases["test"] = ["FlowRunner.flowRunnerFor(" + name_f + ".class)"] + ["        " + l.strip() for l in phases["test"]] \
                + ["        .run();"]
    tags, tag_imports = tc_annotations(key, parts, head.get("test_file", ""))
    for line in tag_imports:
        if line not in imports:
            imports.append(line)
    base_fqn = head.get("base_fqn", "-")
    if "." in base_fqn and base_fqn.rsplit(".", 1)[0] != head["package"] and ("import " + base_fqn + ";") not in imports:
        imports.append("import " + base_fqn + ";")  # BaseTest в <корень>, тест - в <корень>.tests
    name = head["class"]
    method = test_method_name(head)
    out = ["package " + head["package"] + ";", ""] + sorted(imports) + ["", MARK + key] + annotations + [
           "public class " + name + (" extends " + base if base not in ("", "-") else "") + " {", ""]
    start, end = block_marks(key)
    block = ["    " + start] + ["    " + f for f in fields] + ([""] if fields else [])
    suffix = method[0].upper() + method[1:]
    pad = lambda lines, n: [(" " * n + l if l.strip() else "") for l in lines]
    if phases["before"] and not inline:
        block += ["    @BeforeEach", "    void before" + suffix + "() {"] + pad(phases["before"], 8) + ["    }", ""]
    block += ["    @Test"] + (["    @TmsLink(\"" + link + "\")"] if link else []) + [
              "    @DisplayName(\"" + ("" if no_tc else "[" + key + "] ") + title.replace("\\", "\\\\").replace("\"", "\\\"") + "\")"]
    block += ["    " + a for a in tags] + ["    void " + method + "() {"]
    if inline and phases["before"]:
        block += pad(phases["before"], 8)
    if inline and phases["after"]:
        block += ["        try {"] + pad(phases["test"], 12) + ["        } finally {"] + pad(phases["after"], 12) + ["        }"]
    else:
        block += pad(phases["test"], 8)
    block += ["    }"]
    if phases["after"] and not inline:
        block += ["", "    @AfterEach", "    void after" + suffix + "() {"] + pad(phases["after"], 8) + ["    }"]
    block += ["    " + end]
    out += block + ["}", ""]
    return "\n".join(out), imports, fields, phases, missing, block


def test_method_name(head):
    """Имя тест-метода: строка method плана (имя из старого теста, один в один), иначе из имени класса."""
    given = head.get("method", "-")
    if re.fullmatch(r"[a-z][A-Za-z0-9_]*", given):
        return given
    name = head["class"]
    return name[0].lower() + name[1:-4] if name.endswith("Test") and len(name) > 4 else "scenario"


def block_marks(key):
    return BLOCK + key + " начало", BLOCK + key + " конец"


def own_range(lines, key):
    """Индексы (с 0) строк-меток блока ТК в тест-классе: (начало, конец) или None."""
    start, end = block_marks(key)
    i = next((n for n, l in enumerate(lines) if l.strip() == start), None)
    j = next((n for n, l in enumerate(lines) if l.strip() == end), None)
    return (i, j) if i is not None and j is not None and i < j else None


def own_text(target, key):
    """Код теста этого ТК: строки блока (общий тест-класс), иначе весь файл."""
    lines = read(target).splitlines()
    r = own_range(lines, key)
    return "\n".join(lines[r[0]:r[1] + 1]) if r else "\n".join(lines)


def without_others(target, key):
    """Тест-класс без блоков других ТК: их заглушки к этому тесту не относятся."""
    text = read(target)
    return re.sub(r"(?ms)^[ \t]*" + re.escape(BLOCK) + r"(?!" + re.escape(key) + r" )(\S+) начало$.*?"
                  + re.escape(BLOCK) + r"\1 конец$\n?", "", text)


def own_hash(target, key):
    """Отпечаток кода этого ТК (блок в общем тест-классе, иначе весь файл): правка чужих тестов класса его не меняет."""
    import hashlib
    return hashlib.sha1(own_text(target, key).replace("\r\n", "\n").encode("utf-8")).hexdigest()[:12]


def merge_class(key, target, block, imports):
    """Общий тест-класс: блок ТК встаёт на своё место (или перед последней «}» класса), недостающие import - после
    последнего import. Чужие методы и поля не трогает. Возвращает (текст, ошибки)."""
    lines = read(target).replace("\r\n", "\n").split("\n")
    r = own_range(lines, key)
    outside = lines[:r[0]] + lines[r[1] + 1:] if r else lines
    errors, keep = [], []
    declared = {}
    for l in outside:
        m = re.search(r"^\s*(?:private|protected|public)?\s*(?:static\s+)?(?:final\s+)?[\w<>\[\], ?]+\s+([A-Za-z_]\w*)\s*=", l)
        if m:
            declared[m.group(1)] = l.strip()
    for l in block:
        m = re.search(r"^\s*(?:private|protected|public)?\s*(?:static\s+)?(?:final\s+)?[\w<>\[\], ?]+\s+([A-Za-z_]\w*)\s*=", l)
        if m and m.group(1) in declared and not l.strip().startswith("//"):
            if declared[m.group(1)] != l.strip():
                errors.append("КОНСТАНТА КОНФЛИКТ " + m.group(1) + " - в классе уже есть с другим значением: " + declared[m.group(1)][:100])
            continue  # то же поле уже есть в классе - не дублируем
        keep.append(l)
    method = re.search(r"void\s+(\w+)\s*\(", "\n".join(l for l in block if "@Test" not in l and re.match(r"\s*void ", l)))
    if method and any(re.match(r"\s*(?:public\s+|protected\s+|private\s+)?void\s+" + re.escape(method.group(1)) + r"\s*\(", l) for l in outside):
        errors.append("МЕТОД ЕСТЬ " + method.group(1) + "() - в классе уже есть метод с таким именем вне блока " + key)
    if errors:
        return "", errors
    if r:
        lines = lines[:r[0]] + keep + lines[r[1] + 1:]
    else:
        close = max((n for n, l in enumerate(lines) if l.strip() == "}"), default=None)
        if close is None:
            return "", ["НЕТ КОНЦА КЛАССА - в " + str(target) + " нет строки «}»"]
        lines = lines[:close] + ([""] if lines[close - 1].strip() else []) + keep + lines[close:]
    have = {l.strip() for l in lines if l.strip().startswith("import ")}
    missing = sorted(i for i in imports if i not in have)
    if missing:
        last = max((n for n, l in enumerate(lines) if l.strip().startswith("import ")), default=None)
        if last is None:
            last = next((n for n, l in enumerate(lines) if l.strip().startswith("package ")), -1)
            missing = [""] + missing
        lines = lines[:last + 1] + missing + lines[last + 1:]
    return "\n".join(lines), []


def build_text(key, text, head, parts, target):
    """Текст тест-класса после сборки: свой класс - целиком из фрагментов; общий класс - старый файл с блоком этого ТК.
    Возвращает (текст, импорты, поля, фазы, чего нет / ошибки слияния)."""
    shared = shared_class(target, key)
    content, imports, fields, phases, missing, block = render_class(key, text, head, parts, inline=True if shared else None)
    if shared and not missing:
        content, errors = merge_class(key, target, block, imports)
        missing = errors
    return content, imports, fields, phases, missing


def code_hash(path):
    """Отпечаток файла кода: ручная правка тест-класса после assemble меняет его."""
    import hashlib
    return hashlib.sha1(read(path).replace("\r\n", "\n").encode("utf-8")).hexdigest()[:12]


def cmd_assemble(key, force=False):
    path, text, head = plan(key)
    if text is None:
        return fail("НЕТ ПЛАНА (design.md изменения)")
    if unapproved(text, key) is not None:
        return 1
    gens = section_rows(text, "3. Порядок генерации")
    not_ready = [g[0] + " " + g[7] for g in gens if len(g) >= 8 and g[7] not in READY]
    if not_ready:
        return fail("НЕ ГОТОВЫ: " + ", ".join(not_ready) + " - todo: next и агент; blocked: вопросы документации и снова"
                    " задание, после 2 кругов mark <G-n> stub", 1)
    target = Path(head["test_file"])
    if head.get("test_owner") == "human":
        return fail("ТЕСТ-КЛАСС ВЕДЁТ ЧЕЛОВЕК: " + str(target) + " - код человека не перенёсся во фрагменты (accept), assemble"
                    " его не перезаписывает. Находки тест-класса - человеку; дальше check " + key, 1)
    if target.is_file() and head.get("assembled", "-") != "-" and own_hash(target, key) != head["assembled"] and not force:
        return fail("ИЗМЕНЁН ВРУЧНУЮ: " + str(target) + " правили после assemble - не перезаписываю. Код дописал человек"
                    " (заглушка) -> at_tools.py accept " + key + ". Правку делала модель -> это нарушение: тест-класс правит"
                    " только assemble. Правку - во фрагмент через агента (mark " + key + " <G-n> todo, next), потом спроси"
                    " человека одной строкой: «Тест-класс правили после сборки, правка перенесена во фрагмент <G-n> -"
                    " пересобрать тест-класс? Правка в самом файле пропадёт. да / нет». --force - только после «да»", 1)
    if "run_status:" in text.split("\n---", 1)[0]:
        text = drop_run(text)
        path.write_text(text, encoding="utf-8")
    parts = [fragment(folder(key) / "fragments" / (g[0] + ".md")) for g in gens]
    shared = shared_class(target, key)
    content, imports, fields, phases, missing = build_text(key, text, head, parts, target)
    if missing and shared and re.match(r"(КОНСТАНТА КОНФЛИКТ|МЕТОД ЕСТЬ|НЕТ КОНЦА КЛАССА)", missing[0]):
        return fail("НЕ ДОПИСАТЬ В " + str(target) + ": " + "; ".join(missing) + " - тест-класс не изменён. Константа -"
                    " другое имя во фрагменте G (mark " + key + " <G-n> todo, next); метод - такой тест уже есть: спроси"
                    " человека одной строкой «В " + target.name + " уже есть метод с этим именем - заменить его? да / нет»", 1)
    if missing:
        return fail("НЕ СОБРАТЬ: " + "; ".join(missing) + " - тест-класс не записан. import - строкой во фрагмент первой G"
                    " (имя пакета - из конспекта документации, вопрос pvatf-docs, или из файлов проекта), класс-флоу и"
                    " конфигурация окружения - строкой раздела 11-12 плана (правка плана и «да» человека)", 1)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8")
    if (folder(key) / "SUMMARY.md").is_file():
        (folder(key) / "SUMMARY.md").unlink()  # код пересобран - прошлый итог не в счёт
    stubs = [g[0] for g, p in zip(gens, parts) if g[7] == "stub" or not p["body"].strip() or re.search(r"//\s*STUB\b", p["body"])]
    text = set_or_add_head(set_head(text, "plan_status", "assembled"), "assembled", own_hash(target, key))
    path.write_text(journal(text, "assemble -> " + str(target)), encoding="utf-8")
    sync_tasks(key)
    if shared:
        print("ДОПИСАНО: тест " + test_method_name(head) + "() - в существующий класс " + str(target)
              + " (блок " + key + "), остальные тесты класса не тронуты")
    print("СОБРАНО: " + str(target) + " · фрагментов " + str(len(parts)) + " · импортов " + str(len(imports)) + " · полей " + str(len(fields)))
    print("ЗАГЛУШКИ: " + (", ".join(stubs) or "нет"))
    print("МЕТОДЫ: @BeforeEach %s · @Test · @AfterEach %s" % ("есть" if phases["before"] else "нет", "есть" if phases["after"] else "нет"))
    if ANN_SKIPPED:
        print("АННОТАЦИИ ТК НЕ ПЕРЕНЕСЕНЫ: " + ", ".join(ANN_SKIPPED) + " - их класса нет в проекте (нет import ни в одном"
              " файле проекта). Нужны - человек добавляет зависимость, потом assemble " + key)
    return 0


def squeeze(text):
    """Строки кода без пустых и концевых пробелов - для сравнения тест-класса с собранным из фрагментов."""
    return [l.rstrip() for l in text.replace("\r\n", "\n").split("\n") if l.strip()]


def cmd_accept(key):
    """Человек дописал заглушки и убрал строки // STUB G-n: код G из тест-класса -> фрагмент, статус manual.
    Собранный из фрагментов класс совпал с файлом - фрагменты снова единственный источник кода (assemble ничего не
    сотрёт). Не совпал - test_owner: human: тест-класс ведёт человек, assemble его не трогает."""
    path, text, head = plan(key)
    if text is None:
        return fail("НЕТ ПЛАНА (design.md изменения)")
    target = Path(head.get("test_file", "-"))
    if not target.is_file():
        return fail("НЕТ ТЕСТ-КЛАССА " + str(target) + " - сначала assemble")
    gens = section_rows(text, "3. Порядок генерации")
    code = read(target)
    stubs = [g[0] for g in gens if len(g) >= 8 and g[7] == "stub"]
    left = [g for g in stubs if re.search(r"//\s*STUB\s+" + re.escape(g) + r"\b", code)]
    done = [g for g in stubs if g not in left]
    if not stubs:
        return fail("ЗАГЛУШЕК НЕТ: G со статусом stub нет - дальше check " + key, 1)
    if not done:
        return fail("ЗАГЛУШКИ НЕ ДОПИСАНЫ: в тест-классе строки // STUB " + ", ".join(left) + " - человек убирает строку"
                    " STUB, когда дописал код этой G", 1)
    steps_g, lines = step_groups(text), code.replace("\r\n", "\n").split("\n")
    own = own_range(lines, key)
    header = lines[:next((i for i, l in enumerate(lines) if re.match(r"^public class ", l)), len(lines))]
    if own and shared_class(target, key):  # общий тест-класс: код этого ТК - только его блок
        lines = header + ["public class X {"] + lines[own[0]:own[1] + 1] + ["}"]
    bodies, current = {}, None
    for line in lines:  # код шага - от «// Шаг <n>:» (flow - от .step шага) до следующего шага или конца метода
        ids = line_steps(line)
        if ids:
            current = steps_g.get(ids[0])
        elif re.match(r"^ {0,4}\S", line):
            current = None
        if current in done:
            bodies.setdefault(current, []).append(line[8:] if line.startswith(" " * 8) else line.strip())
    parts = {g[0]: fragment(folder(key) / "fragments" / (g[0] + ".md")) for g in gens}
    known_imports = {l.strip() for g, p in parts.items() if g not in done for l in p["imports"].split("\n")}
    known_fields = {l.strip() for g, p in parts.items() if g not in done for l in p["fields"].split("\n")}
    cls = next((i for i, l in enumerate(lines) if re.match(r"^public class ", l)), len(lines))
    first = next((i for i in range(cls + 1, len(lines)) if re.match(r"^    (@|\w[^=;]*\()", lines[i])), len(lines))
    extra_imports = [l.strip() for l in lines[:cls] if l.startswith("import ") and l.strip() not in known_imports]
    extra_fields = [l.strip() for l in lines[cls + 1:first] if l.strip() and l.strip() not in known_fields
                    and "=" in l]  # поле без «=» assemble делает сам из общей переменной фаз
    file_g = file_groups(text, target)
    new_parts = dict(parts)
    for i, gid in enumerate(done):
        files = [f for f, gs in file_g.items() if gid in gs and Path(f).is_file()]
        new_parts[gid] = {"status": "manual", "files": "; ".join(files) or "-", "reason": "код дописал человек",
                          "imports": "\n".join(extra_imports) if i == 0 else "",
                          "fields": "\n".join(extra_fields) if i == 0 else "",
                          "body": "\n".join(bodies.get(gid, [])).strip("\n")}
    rebuilt = build_text(key, text, head, [new_parts[g[0]] for g in gens], target)[0]
    same = squeeze(rebuilt) == squeeze(code)
    if same:
        for gid in done:
            p = new_parts[gid]
            frag = folder(key) / "fragments" / (gid + ".md")
            frag.write_text("# " + gid + " · код человека\n\n- Статус: manual\n- Причина: код дописал человек (accept)\n"
                            "- Файлы шагов: " + p["files"] + "\n\n## imports\n```java\n" + p["imports"] + "\n```\n\n"
                            "## fields\n```java\n" + p["fields"] + "\n```\n\n## body\n```java\n" + p["body"] + "\n```\n",
                            encoding="utf-8")
        text = set_or_add_head(text, "assembled", own_hash(target, key))
    else:
        text = set_or_add_head(text, "test_owner", "human")
    for gid in done:
        text = re.sub(r"(?m)^(\| " + re.escape(gid) + r" \|(?:[^|\n]*\|){6}) *\w+ *\|$", lambda m: m.group(1) + " manual |", text, count=1)
        for f in fix_files(key, gid) + [folder(key) / "compile" / (gid + ".md")]:
            if f.is_file():
                f.unlink()
    if head.get("plan_status") == "checked":  # код изменился - запуск только после нового check
        text = set_head(text, "plan_status", "assembled")
    path.write_text(journal(drop_run(text), "accept -> " + ", ".join(done) + " manual"), encoding="utf-8")
    sync_tasks(key)
    print("ПРИНЯТО: " + ", ".join(done) + " -> manual (код дописал человек)")
    print("ФРАГМЕНТЫ: " + ("код человека перенесён во fragments/, assemble его сохранит" if same else
                           "тест-класс не совпал со сборкой из фрагментов - его ведёт человек (test_owner: human), assemble"
                           " его не перезаписывает"))
    if left:
        print("ОСТАЛИСЬ ЗАГЛУШКИ: " + ", ".join(left))
    print("НУЖНО: at_tools.py check " + key + " (находки в коде человека - строки ЧЕЛОВЕК), потом os_work.py next")
    return 0


def set_or_add_head(text, name, value):
    if re.search(r"(?m)^" + name + r":", text.split("\n---", 1)[0] if text.startswith("---") else ""):
        return set_head(text, name, value)
    return re.sub(r"(?m)^(plan_status:[^\n]*)$", r"\1\n" + name + ": " + value, text, count=1)

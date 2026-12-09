#!/usr/bin/env python3
"""Каркас файлов по шаблону: тест-класс FlowRunner, класс-флоу, файл настроек. Модель не пишет
каркас с нуля - вызывает этот скрипт и дописывает только места с меткой ЗАПОЛНИ. Запуск из корня проекта:

  scaffold.py test <путь к .java> [--flow <класс-флоу>] [--method <имя метода>] [--env <класс конфигурации окружения>]
                   [--steps "<шаг 1>" "<шаг 2>" ...] [--plan <ключ ТК>]
      - тест-класс: package по пути, импорты, аннотации фрейма, метод @Test, цепочка
        FlowRunner.flowRunnerFor(<флоу>.class) с .step("<шаг>", ...) на каждый шаг и .run().
        --plan <ключ> - шаги и имя метода из .gigacode/data/autotest/<ключ>/PLAN.md.
        Нет --flow - <имя класса без Test>Flow. Нет --env - единственный *EnvironmentConfiguration проекта.
  scaffold.py flow <путь к .java> [--implements <Интерфейс1>,<Интерфейс2>]
      - класс-флоу: package, импорты, implements, места для полей и методов шагов.
        Нет --implements - интерфейсы самого частого класса-флоу проекта.
  scaffold.py properties <путь к файлу> [--keys <ключ1> <ключ2> ...] [--from-old <ключ ТК>]
      - файл настроек: шаблон + ключи (значение ЗАПОЛНИ). Файл есть - дописывает только ключи,
        которых в нём нет. perfeccionista.properties - по эталону проекта-примера фрейма (scanPackages
        сервисов и источников данных, attachment.dir, session.*): недостающие ключи эталона дописываются. --from-old - ключи из OLD-CONNECTIONS.md (колонка «Используется тестом» = да).
  scaffold.py check <файл> [<файл> ...]
      - осталась ли метка ЗАПОЛНИ; код 1 - осталась (строки печатает).
  scaffold.py packages [--root <корень пакетов>] [--style <steps | flow>]
      - стандартные пакеты проекта под корнем (autotest-rules.md, правило 13): только каталоги, без файлов.
        Оба стиля: config, data, tests, utils. flow: + flow (классы-флоу), steps
        (базовый слой технологий). steps: + steps (классы шагов), steps.base (базовый слой технологий).
        Корень: --root -> ru.sber.<artifactId из pom.xml / settings.gradle> -> «Корень пакетов» ENV-INIT.md ->
        ru.sber.<имя каталога проекта>. Стиль: --style -> «Стиль шагов» PROJECT.md; нет - код 1 (НУЖЕН СТИЛЬ).
        Есть пакет - не трогает. Убирает следы прошлых версий: package-info.java скрипта, пустые пакеты под другим корнем.

Шаблоны: встроены в скрипт; файл .gigacode/data/templates/<test|flow|properties|perfeccionista>.tmpl главнее
встроенного (свой шаблон проекта). Подстановки: {{имя}}; повтор: {{#steps}}...{{/steps}}.
Импорт имени фрейма скрипт берёт: из класса проекта с таким именем -> из строк import проекта ->
из конспекта doc-notes -> не нашёл: строка «// ЗАПОЛНИ: import ...» (по памяти не пишет).
Существующий .java не перезаписывает (код 1, ФАЙЛ ЕСТЬ). Последняя строка вывода - JSON.
Код выхода: 0 - создано, 1 - файл есть / осталась метка / нет значения, 2 - неверный запуск.
Python 3.8+, только стандартная библиотека.
"""
import collections
import json
import re
import sys
from pathlib import Path

FILL = "ЗАПОЛНИ"
DATA = Path(".gigacode") / "data"
OWN_TEMPLATES = DATA / "templates"
NOTE_DIRS = [DATA / "doc-notes", DATA / "migration" / "doc-notes"]
SKIP = {".git", ".gigacode", ".idea", "target", "build", "out", "node_modules", ".gradle", ".mvn"}
JAVA_ROOT = ("src", "test", "java")
STANDARD = {"Test": "org.junit.jupiter.api.Test", "ExtendWith": "org.junit.jupiter.api.extension.ExtendWith"}

TEMPLATES = {
    "test": """package {{package}};

{{imports}}

@ExtendWith(PerfeccionistaExtension.class)
@SetEnvironmentConfiguration({{env}}.class)
public class {{class}} {

    @Test
    void {{method}}() {
        FlowRunner.flowRunnerFor({{flow}}.class)
{{#steps}}                .step("{{name}}", f -> {
                    // ЗАПОЛНИ: вызов метода {{flow}} для шага {{number}}
                })
{{/steps}}                .run();
    }
}
""",
    "flow": """package {{package}};

{{imports}}

public class {{class}}{{implements}} {

    // ЗАПОЛНИ: поля - клиенты фрейма и состояние между шагами (ответ, id), имена из конспекта

    // ЗАПОЛНИ: методы шагов - один публичный метод на шаг теста; проверки - методы validate<Что>()
}
""",
    "properties": """# Создано scaffold.py. Ключи - из конспекта doc-notes и старого проекта, значения пишет агент окружения
""",
    # эталон проекта-примера фрейма (тот же, что env_props.py набора pvatf-openspec)
    "perfeccionista": """# Packages for Service scanning
perfeccionista.services.scanPackages=io.perfeccionista.framework.value,\\
  io.perfeccionista.framework.datasource,\\
  io.perfeccionista.framework.fixture,\\
  io.perfeccionista.framework.invocation

# Packages for datasource scanning
perfeccionista.datasources.scanPackages=io.perfeccionista.framework,\\
  ru.sber.qa.services.datasource

# Path for test attachments
perfeccionista.attachment.dir=target/attachment

# Parameter for disable logging to console in session module
session.showConsoleLog=true
session.consoleLogLevel=INFO
""",
}


def key_blocks(text):
    """Текст настроек -> [(ключ, строки блока с комментарием над ним и строками продолжения «\\»)]."""
    blocks, comment, lines = [], [], text.splitlines()
    i = 0
    while i < len(lines):
        line = lines[i]
        m = re.match(r"^\s*([\w.\-]+)\s*[=:]", line)
        if line.strip().startswith(("#", "!")):
            comment.append(line)
        elif m:
            body = [line]
            while body[-1].rstrip().endswith("\\") and i + 1 < len(lines):
                i += 1
                body.append(lines[i])
            blocks.append((m.group(1), comment + body))
            comment = []
        else:
            comment = []
        i += 1
    return blocks


PACKAGES = {
    "config": "Классы конфигурации фрейма: *EnvironmentConfiguration, *ServiceConfiguration.",
    "data": "Данные тестов: эндпоинты, тела запросов, SQL, объекты входных данных с билдером.",
    "tests": "Тест-классы. Тест - только шаги сценария, логика - в классах флоу или шагов.",
    "utils": "Утилиты без логики сценария: форматы дат, генераторы значений. Классы фрейма не оборачивать.",
}
STYLE_PACKAGES = {
    "flow": {"flow": "Классы-флоу FlowRunner: состояние между шагами, действия и проверки шагов теста.",
             "steps": "Базовый слой технологий (RestSteps, DbSteps): вызовы клиентов фрейма, которые используют классы-флоу."},
    "steps": {"steps": "Классы шагов предметной области: действия и проверки шагов теста.",
              "steps.base": "Базовый слой технологий (RestSteps, DbSteps): вызовы клиентов фрейма."},
}
PROJECT = DATA / "PROJECT.md"


def artifact_id():
    """artifactId проекта: pom.xml (не из <parent>) -> rootProject.name в settings.gradle(.kts). Нет - ""."""
    pom = re.sub(r"(?s)<parent>.*?</parent>|<!--.*?-->", "", read("pom.xml"))
    m = re.search(r"<artifactId>\s*([^<\s]+)\s*</artifactId>", pom)
    if m:
        return m.group(1)
    for name in ("settings.gradle", "settings.gradle.kts"):
        m = re.search(r"rootProject\.name\s*=\s*[\"']([^\"']+)[\"']", read(name))
        if m:
            return m.group(1)
    return ""


def root_from(name):
    """ru.sber.<имя без дефисов, точек и пробелов, маленькими буквами>."""
    name = re.sub(r"[^a-z0-9]", "", name.lower()) or "autotests"
    return "ru.sber." + (name if name[0].isalpha() else "at" + name)


def project_root():
    """Корень пакетов: ru.sber.<artifactId> -> «Корень пакетов» ENV-INIT.md (файла сборки нет) -> ru.sber.<имя каталога>.
    Возвращает (корень, откуда). Человека не спрашивает."""
    artifact = artifact_id()
    if artifact:
        return root_from(artifact), "artifactId"
    m = re.search(r"(?m)^- Корень пакетов:\s*([a-z][\w.]*)\s*$", read(DATA / "autotest" / "ENV-INIT.md"))
    if m:
        return m.group(1), "ENV-INIT.md"
    return root_from(Path(".").resolve().name), "имя каталога проекта"


def project_style():
    m = re.search(r"(?m)^- Стиль шагов:\s*(steps|flow)\s*$", read(PROJECT))
    return m.group(1) if m else ""


def java_root():
    """Каталог src/test/java: в корне проекта; нет - каталог BaseTest; нет - src/test/java в корне."""
    if Path(*JAVA_ROOT).is_dir():
        return Path(*JAVA_ROOT)
    for p in java_files():
        parts = p.parts
        for i in range(len(parts) - 2):
            if parts[i:i + 3] == JAVA_ROOT and re.search(r"BaseTest|Test$", p.stem):
                return Path(*parts[:i + 3])
    return Path(*JAVA_ROOT)


def package_dir(package):
    return java_root() / Path(*package.split("."))


ALL_SUBS = list(PACKAGES) + [sub for d in STYLE_PACKAGES.values() for sub in d]
PURPOSES = set(PACKAGES.values()) | {v for d in STYLE_PACKAGES.values() for v in d.values()}


def tidy_old(root):
    """Следы прошлых версий скрипта: package-info.java с текстом скрипта, строка «Корень пакетов» в PROJECT.md,
    пустые стандартные пакеты под другим корнем. Свои файлы и непустые каталоги человека не трогает."""
    removed = []
    for info in java_root().rglob("package-info.java") if java_root().is_dir() else []:
        text = read(info)
        if any(text.startswith("/** " + p + " */\npackage ") for p in PURPOSES) and text.count("\n") == 2:
            info.unlink()
            removed.append(info.as_posix())
    text = read(PROJECT)
    old = re.search(r"(?m)^- Корень пакетов:\s*([a-z][\w.]*)\s*\n?", text)
    if old:
        PROJECT.write_text(text[:old.start()] + text[old.end():], encoding="utf-8")
    # прошлые версии брали корень из PROJECT.md или из имени каталога проекта
    for other in {old.group(1) if old else root, root_from(Path(".").resolve().name)} - {root}:
        base = package_dir(other)
        for sub in sorted(ALL_SUBS, key=len, reverse=True):  # steps.base раньше steps
            folder = package_dir(other + "." + sub)
            if folder.is_dir() and not any(folder.iterdir()):
                folder.rmdir()
                removed.append(folder.as_posix() + "/")
        if base.is_dir() and not any(base.iterdir()):
            base.rmdir()
            removed.append(base.as_posix() + "/")
    return removed


def make_packages(root, style):
    """Создаёт недостающие пакеты стиля - только каталоги. Возвращает список созданных каталогов."""
    for item in tidy_old(root):
        print("УБРАН: " + item)
    created = []
    for sub in list(PACKAGES) + list(STYLE_PACKAGES[style]):
        folder = package_dir(root + "." + sub)
        if folder.is_dir():
            continue
        folder.mkdir(parents=True)
        created.append(folder.as_posix() + "/")
    return created


def cmd_packages(args):
    root = option(args, "--root")
    where = "--root"
    if not root:
        root, where = project_root()
    style = option(args, "--style") or project_style()
    if style not in STYLE_PACKAGES:
        print("НУЖЕН СТИЛЬ: строки «- Стиль шагов» в .gigacode/data/PROJECT.md нет - сначала tc_plan.py style <steps | flow>"
              " или --style <steps | flow>")
        return say({"created": [], "error": "style"}, 1)
    if not re.fullmatch(r"[a-z][a-z0-9_]*(\.[a-z][a-z0-9_]*)+", root):
        print("НЕВЕРНЫЙ КОРЕНЬ: «" + root + "» - нужен пакет Java вида ru.sber.demo")
        return say({"created": [], "error": "root"}, 1)
    created = make_packages(root, style)
    for item in created:
        print("СОЗДАН: " + item)
    subs = list(PACKAGES) + list(STYLE_PACKAGES[style])
    print("ПАКЕТЫ: " + root + " (" + where + ") · стиль " + style + " · " + ", ".join(subs)
          + (" · создано " + str(len(created)) if created else " · всё уже есть"))
    return say({"root": root, "style": style, "created": created}, 0)


def flow_package(test_pkg):
    """Пакет нового класса-флоу: <корень>.flow, если такой пакет есть; иначе - пакет теста."""
    root, _ = project_root()
    return root + ".flow" if package_dir(root + ".flow").is_dir() else test_pkg


def say(result, code):
    print(json.dumps(result, ensure_ascii=False))
    return code


def read(path):
    try:
        return Path(path).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return ""


def template(name):
    own = OWN_TEMPLATES / (name + ".tmpl")
    return read(own) if own.is_file() else TEMPLATES[name]


def render(text, values):
    """{{#список}}...{{/список}} - повтор блока по элементам (словарям); {{имя}} - подстановка."""
    def section(m):
        return "".join(render(m.group(2), dict(values, **item)) for item in values.get(m.group(1), []))
    text = re.sub(r"(?s)\{\{#(\w+)\}\}(.*?)\{\{/\1\}\}", section, text)
    return re.sub(r"\{\{(\w+)\}\}", lambda m: str(values.get(m.group(1), "{{" + m.group(1) + "}}")), text)


def java_files():
    for path in Path(".").rglob("*.java"):
        if not any(part in SKIP for part in path.parts):
            yield path


def package_of(path):
    parts = Path(path).parts
    for i in range(len(parts) - 2):
        if parts[i:i + 3] == JAVA_ROOT:
            return ".".join(parts[i + 3:-1])
    return None


def resolve(name, own_package):
    """Полное имя класса: стандарт JUnit -> класс проекта -> import проекта -> конспект. Нет - None."""
    if name in STANDARD:
        return STANDARD[name]
    for path in java_files():
        if path.stem == name:
            pkg = package_of(path) or (re.search(r"(?m)^package ([\w.]+);", read(path)) or [None, None])[1]
            if pkg:
                return None if pkg == own_package else pkg + "." + name
    seen = collections.Counter()
    for path in java_files():
        seen.update(re.findall(r"(?m)^import ([\w.]+\." + re.escape(name) + r");", read(path)))
    if seen:
        return seen.most_common(1)[0][0]
    for base in NOTE_DIRS:
        for note in sorted(base.glob("*.md")) if base.is_dir() else []:
            m = re.search(r"\b((?:[a-z_][\w]*\.)+" + re.escape(name) + r")\b", read(note))
            if m:
                return m.group(1)
    return ""


def imports_for(names, own_package):
    lines, missing = [], []
    for name in dict.fromkeys(names):
        full = resolve(name, own_package)
        if full is None:
            continue  # тот же пакет - импорт не нужен
        if full:
            lines.append("import " + full + ";")
        else:
            missing.append(name)
    lines = sorted(lines) + ["// " + FILL + ": import <пакет>." + n + "; - пакета нет в проекте и в конспекте:"
                             " notes.py find common " + n + "; нет записи - вопрос pvatf-docs" for n in missing]
    return "\n".join(lines), missing


def plan_values(key):
    """Шапка и шаги PLAN.md: (метод, шаги [действие])."""
    text = read(DATA / "autotest" / key / "PLAN.md")
    if not text:
        return None, []
    head = dict(re.findall(r"(?m)^(\w+):[ \t]*(.*)$", text.split("\n---", 1)[0]))
    sect = re.search(r"(?ms)^## 2\. Шаги\s*\n(.*?)(?=^## |\Z)", text)
    steps = []
    for line in (sect.group(1) if sect else "").split("\n"):
        cells = [c.strip() for c in re.split(r"(?<!\\)\|", line.strip())[1:-1]]
        if len(cells) > 1 and cells[0] not in ("Шаг",) and not set(cells[0]) <= set("-: "):
            steps.append(cells[1])
    method = head.get("method", "-")
    return (method if method not in ("", "-") else None), steps


def option(args, name, many=False):
    if name not in args:
        return [] if many else None
    i = args.index(name) + 1
    values = []
    while i < len(args) and not args[i].startswith("--"):
        values.append(args[i])
        i += 1
    return values if many else (values[0] if values else None)


def java_target(path):
    target = Path(path)
    if target.suffix != ".java" or package_of(target) is None:
        return None, "путь должен быть .java внутри src/test/java/: " + path
    if target.is_file():
        return None, "ФАЙЛ ЕСТЬ: " + path + " - не перезаписываю; дописывай в существующий файл"
    return target, ""


def write(target, text):
    if target.suffix == ".java":
        text = re.sub(r"\n{3,}", "\n\n", text)  # пустые импорты не оставляют дыр
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8")


def cmd_test(path, args):
    target, error = java_target(path)
    if target is None:
        print(error)
        return say({"created": [], "error": error}, 1)
    name, pkg = target.stem, package_of(target)
    method, steps = None, option(args, "--steps", many=True)
    key = option(args, "--plan")
    if key:
        method, plan_steps = plan_values(key)
        steps = steps or plan_steps
        if not plan_steps and not steps:
            print("НЕТ ШАГОВ: в .gigacode/data/autotest/" + key + "/PLAN.md нет раздела «2. Шаги»")
            return say({"created": [], "error": "no steps"}, 1)
    method = option(args, "--method") or method
    if not method:
        print("НЕТ ИМЕНИ МЕТОДА: передай --method <имяМетода> (camelCase, начинается с глагола или when)")
        return say({"created": [], "error": "no method"}, 1)
    if not steps:
        print("НЕТ ШАГОВ: передай --steps \"<шаг 1>\" \"<шаг 2>\" или --plan <ключ ТК>")
        return say({"created": [], "error": "no steps"}, 1)
    flow = option(args, "--flow") or re.sub(r"Tests?$", "", name) + "Flow"
    env = option(args, "--env")
    if not env:
        configs = sorted({p.stem for p in java_files() if p.stem.endswith("EnvironmentConfiguration")})
        if len(configs) != 1:
            print("НУЖЕН --env: классов *EnvironmentConfiguration в проекте " + str(len(configs))
                  + (" (" + ", ".join(configs) + ")" if configs else "") + " - передай --env <имя класса>")
            return say({"created": [], "error": "env"}, 1)
        env = configs[0]
    flow_new = resolve(flow, pkg) == ""  # класса-флоу ещё нет - создаётся в <корень>.flow (нет пакета - рядом с тестом)
    flow_pkg = flow_package(pkg) if flow_new else pkg
    imports, missing = imports_for(["ExtendWith", "Test", "PerfeccionistaExtension", "SetEnvironmentConfiguration",
                                    "FlowRunner", env] + ([] if flow_new else [flow]), pkg)
    if flow_new and flow_pkg != pkg:
        imports = "\n".join(sorted(imports.split("\n") + ["import " + flow_pkg + "." + flow + ";"])).strip("\n")
    rows = [{"name": s.replace("\\", "\\\\").replace('"', '\\"'), "number": str(i)} for i, s in enumerate(steps, 1)]
    write(target, render(template("test"), {"package": pkg, "imports": imports, "class": name, "method": method,
                                            "env": env, "flow": flow, "steps": rows}))
    print("СОЗДАН: " + target.as_posix() + " · шагов " + str(len(rows)) + " · флоу " + flow + " · окружение " + env)
    if flow_new:
        print("ДАЛЬШЕ: класса " + flow + " в проекте нет - scaffold.py flow " + (package_dir(flow_pkg) / (flow + ".java")).as_posix())
    if missing:
        print("ИМПОРТ НЕ НАЙДЕН: " + ", ".join(missing) + " - строки ЗАПОЛНИ в начале файла")
    print("ЗАПОЛНИ: в каждом .step(...) - вызов метода флоу; остальное в файле не меняй. Проверка: scaffold.py check " + target.as_posix())
    return say({"created": [target.as_posix()], "flow": flow, "env": env, "steps": len(rows), "missing_imports": missing}, 0)


def cmd_flow(path, args):
    target, error = java_target(path)
    if target is None:
        print(error)
        return say({"created": [], "error": error}, 1)
    pkg = package_of(target)
    names = [n.strip() for n in (option(args, "--implements") or "").split(",") if n.strip()]
    if not names:
        seen = collections.Counter()
        for p in java_files():
            m = re.search(r"\bclass \w+Flow\s+implements\s+([\w\s,]+?)\s*\{", read(p))
            if m:
                seen[m.group(1).replace(" ", "")] += 1
        names = seen.most_common(1)[0][0].split(",") if seen else []
    imports, missing = imports_for(names, pkg)
    implements = " implements " + ", ".join(names) if names else " /* " + FILL + ": implements - интерфейсы флоу из конспекта (D-common-7) */"
    write(target, render(template("flow"), {"package": pkg, "imports": imports, "class": target.stem, "implements": implements}))
    print("СОЗДАН: " + target.as_posix() + " · implements " + (", ".join(names) or FILL))
    if missing:
        print("ИМПОРТ НЕ НАЙДЕН: " + ", ".join(missing) + " - строки ЗАПОЛНИ в начале файла")
    print("ЗАПОЛНИ: поля и методы шагов; package, импорты и implements не меняй. Проверка: scaffold.py check " + target.as_posix())
    return say({"created": [target.as_posix()], "implements": names, "missing_imports": missing}, 0)


def old_keys(key):
    rows = []
    for line in read(DATA / "autotest" / key / "OLD-CONNECTIONS.md").splitlines():
        cells = [c.strip().strip("`") for c in line.strip().strip("|").split("|")] if line.strip().startswith("|") else []
        if len(cells) == 4 and cells[3] == "да":
            rows.append(cells[0])
    return rows


def cmd_properties(path, args):
    target = Path(path)
    keys = option(args, "--keys", many=True)
    key = option(args, "--from-old")
    if key:
        keys += old_keys(key)
    name = "perfeccionista" if target.name == "perfeccionista.properties" else "properties"
    text = read(target) if target.is_file() else render(template(name), {"file": target.name})
    have = set(re.findall(r"(?m)^\s*([\w.\-]+)\s*[=:]", text))
    added = []
    if name == "perfeccionista":  # ключей эталона нет в файле - дописать блок эталона целиком
        for key_name, block in key_blocks(template(name)):
            if key_name not in have:
                gap = "\n\n" if block[0].lstrip().startswith("#") else "\n"
                text = text.rstrip("\n") + gap + "\n".join(block) + "\n"
                have.add(key_name)
                added.append(key_name)
    new = [k for k in dict.fromkeys(keys) if k not in have]
    added += new
    if new:
        text = text.rstrip("\n") + "\n" + "".join(k + "=" + FILL + "\n" for k in new)
    existed = target.is_file()
    write(target, text if text.endswith("\n") else text + "\n")
    print(("ДОПОЛНЕН: " if existed else "СОЗДАН: ") + target.as_posix() + " · новых ключей " + str(len(added))
          + (" (" + ", ".join(added) + ")" if added else ""))
    if new:
        print("ЗАПОЛНИ: значения ключей - из старого проекта (OLD-CONNECTIONS.md) или конспекта; пароли в чат не пиши")
    return say({"created" if not existed else "updated": [target.as_posix()], "added_keys": added}, 0)


def cmd_check(paths):
    left = []
    for path in paths:
        for n, line in enumerate(read(path).splitlines(), 1):
            if FILL in line:
                left.append(path + ":" + str(n) + ": " + line.strip())
    for line in left:
        print("  " + line)
    print("ИТОГ: меток " + FILL + " " + str(len(left)) + ("" if left else " - каркас заполнен"))
    return say({"left": len(left)}, 1 if left else 0)


def main(args):
    if len(args) >= 2 and args[0] == "test":
        return cmd_test(args[1], args[2:])
    if len(args) >= 2 and args[0] == "flow":
        return cmd_flow(args[1], args[2:])
    if len(args) >= 2 and args[0] == "properties":
        return cmd_properties(args[1], args[2:])
    if len(args) >= 2 and args[0] == "check":
        return cmd_check(args[1:])
    if args and args[0] == "packages":
        return cmd_packages(args[1:])
    print("Использование: scaffold.py test <путь .java> [--flow X] [--method m] [--env E] [--steps ... | --plan <ключ>]"
          " | flow <путь .java> [--implements A,B] | properties <путь> [--keys ...] [--from-old <ключ>] | check <файлы...>"
          " | packages [--root <пакет>] [--style steps|flow]")
    return 2


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv[1:]))

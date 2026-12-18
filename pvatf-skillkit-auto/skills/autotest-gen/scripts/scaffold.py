#!/usr/bin/env python3
"""Каркас файлов по шаблону: тест-класс FlowRunner, класс-флоу, файл настроек. Модель не пишет
каркас с нуля - вызывает этот скрипт и дописывает только места с меткой ЗАПОЛНИ. Запуск из корня проекта:

  scaffold.py test <путь к .java> [--flow <класс-флоу>] [--method <имя метода>] [--env <класс конфигурации окружения>]
                   [--steps "<шаг 1>" "<шаг 2>" ...] [--plan <ключ ТК>]
      - тест-класс: package по пути, импорты, аннотации фрейма, метод @Test, цепочка
        FlowRunner.flowRunnerFor(<флоу>.class) с .step("<шаг>", ...) на каждый шаг и .run().
        --plan <ключ> - шаги и имя метода из .gigacode/data/autotest/<ключ>/PLAN.md.
        Нет --flow - <имя класса без Test>Flow. Нет --env - единственный *EnvironmentConfiguration проекта.
      Стиль steps (--style steps или «Стиль шагов: steps» в PROJECT.md) - шаблон test-steps: класс extends BaseTest
        (нет - создаёт), @Test @TmsLink @DisplayName, на каждый шаг ТК «// Шаг N» и step("<шаг>", () -> { ЗАПОЛНИ }).
        --logic inline|steps (по умолчанию step_logic из PLAN.md, потом «Логика шагов» PROJECT.md, иначе steps): inline - действия прямо в step,
        как в старом тесте; steps - вызов метода класса шагов.
  scaffold.py flow <путь к .java> [--implements <Интерфейс1>,<Интерфейс2>]
      - класс-флоу: package, импорты, implements, места для полей и методов шагов.
        Нет --implements - интерфейсы самого частого класса-флоу проекта.
  scaffold.py properties <путь к файлу> [--keys <ключ1> <ключ2> ...] [--from-old <ключ ТК>]
      - файл настроек: шаблон + ключи (значение ЗАПОЛНИ). Файл есть - дописывает только ключи,
        которых в нём нет. perfeccionista.properties - всегда ровно эталон (файл пишет только скрипт):
        свой ключ (openshift.login) идёт в <тот же каталог>/<первая часть ключа>.properties (openshift.properties);
        свои ключи, которые уже стоят в perfeccionista.properties, скрипт переносит туда же со значением,
        прочие строки не из эталона убирает. Ключ perfeccionista.* или session.* в --keys - код 1 (НЕ ПИШЕТСЯ).
        --from-old - ключи из OLD-CONNECTIONS.md (колонка «Используется тестом» = да).
  scaffold.py base
      - базовый тест-класс (MR-46): есть класс *BaseTest* / *TestBase* с PerfeccionistaExtension - печатает его.
        Нет - создаёт <корень>.BaseTest: @ExtendWith(PerfeccionistaExtension.class) и
        @SetEnvironmentConfiguration(<единственный *EnvironmentConfiguration>.class). Классов конфигурации
        окружения не 1 - код 1 (НЕТ БАЗОВОГО ТЕСТ-КЛАССА), человека не спрашивает.
  scaffold.py env-config [--tech <метка> ...]
      - класс конфигурации окружения. Нет *EnvironmentConfiguration - создаёт <корень>.config.ApiEnvironmentConfiguration
        extends DefaultEnvironmentConfiguration по шаблону env-config: всегда ConfigurationService, ValueService,
        DataSourceService, DataConverterService, TimeoutsService, InvocationService; плюс сервисы меток технологий
        (--tech и раздел 3 всех PLAN.md): rest - RestService, db - DatabaseService, kafka - KafkaService и так далее.
        Метка rest и нет класса extends DefaultRestServiceConfiguration - создаёт <корень>.config.services.
        Allure2RestServiceConfiguration по шаблону rest-config (AllureRestAssured + логирование WARN).
        Нет класса extends DefaultDataSourceServiceConfiguration - создаёт рядом AllureDataSourceServiceConfiguration
        по шаблону datasource-config (Stash со StashWithAllure, JsonTemplates, XmlTemplates).
        Класс есть - дописывает в getServiceConfigurations() только недостающие строки, остальное не трогает.
  scaffold.py java
      - версия Java в сборке: в проекте должна стоять ровно 17. Любое другое значение (1.8, 11, 21) скрипт сам меняет на 17
        во всех pom.xml, build.gradle и build.gradle.kts проекта: java.version, maven.compiler.source/target/release,
        <source>/<target>/<release> плагина компилятора, sourceCompatibility/targetCompatibility, JavaLanguageVersion.of,
        jvmTarget, jvmToolchain, options.release, <jdk><version> в toolchains. Значение 17 не трогает. Версии нет нигде -
        дописывает 17 в корневой файл сборки (pom.xml - maven.compiler.source/target, Gradle - блок java {}).
        Плагин java ищется только на верхнем уровне файла (не в subprojects / allprojects).
        Человека не спрашивает. Печатает ПОСТАВЛЕНА / ДОБАВЛЕНА / JAVA OK, код 0; дописать нельзя - JAVA НЕ ЗАДАНА, код 1.
        --dry-run - ничего не меняет: строка ВЕРСИЯ на каждую запись версии, НУЖНО 17 на каждый файл не с 17 и одна
        строка ИТОГ: «все записи версии Java - 17» / «версия Java не 17 в файлах: <n> -> нужно 17» / «версия Java в сборке
        не задана -> нужно 17».
  scaffold.py rest-config
      - класс настройки REST с Allure (REST_ALLURE_MISSING, НУЖНО allure-rest): нет класса extends
        DefaultRestServiceConfiguration - создаёт <пакет класса конфигурации окружения>.services (нет класса -
        <корень>.config.services).Allure2RestServiceConfiguration дословно по шаблону.
  scaffold.py check <файл> [<файл> ...]
      - осталась ли метка ЗАПОЛНИ; код 1 - осталась (строки печатает).
  scaffold.py packages [--root <корень пакетов>] [--style <steps | flow>]
      - стандартные пакеты проекта под корнем (autotest-rules.md, правило 13): только каталоги, без файлов.
        Оба стиля: config, data, tests, utils. flow: + flow (классы-флоу), steps
        (базовый слой технологий). steps: + steps (классы шагов), steps.base (базовый слой технологий).
        Корень: --root -> ru.sber.<artifactId из pom.xml / settings.gradle> -> «Корень пакетов» ENV-INIT.md ->
        ru.sber.<имя каталога проекта>. Стиль: --style -> «Стиль шагов» PROJECT.md; нет - код 1 (НУЖЕН СТИЛЬ).
        Есть пакет - не трогает. Убирает следы прошлых версий: package-info.java скрипта, пустые пакеты под другим корнем.

Шаблоны: scripts/templates/ скилла; файл .gigacode/data/templates/<test|flow|properties|perfeccionista>.tmpl главнее
шаблона набора (свой шаблон проекта). Подстановки: {{имя}}; повтор: {{#steps}}...{{/steps}}.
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

TEMPLATES_DIR = Path(__file__).resolve().parent / "templates"


def template_text(name):
    """Текст шаблона из scripts/templates/. Нет файла - набор поставлен не целиком: код 2."""
    path = TEMPLATES_DIR / name
    if not path.is_file():
        print("НЕТ ШАБЛОНА: " + str(path) + " - набор поставлен не целиком, скопируй папку набора в .gigacode/ заново")
        sys.exit(2)
    return path.read_text(encoding="utf-8")


FILL = "ЗАПОЛНИ"
DATA = Path(".gigacode") / "data"
OWN_TEMPLATES = DATA / "templates"
NOTE_DIRS = [DATA / "doc-notes", DATA / "migration" / "doc-notes"]
SKIP = {".git", ".gigacode", ".idea", "target", "build", "out", "node_modules", ".gradle", ".mvn"}
JAVA_ROOT = ("src", "test", "java")
STANDARD = {"Test": "org.junit.jupiter.api.Test", "ExtendWith": "org.junit.jupiter.api.extension.ExtendWith",
            "DisplayName": "org.junit.jupiter.api.DisplayName", "TmsLink": "io.qameta.allure.TmsLink",
            "Stream": "java.util.stream.Stream"}

TEMPLATE_FILES = {
    "test": "test.java.tmpl",
    "flow": "flow.java.tmpl",
    "properties": "properties.tmpl",
    "perfeccionista": "perfeccionista.properties.tmpl",
    "base": "base.java.tmpl",
    "env-config": "env-config.java.tmpl",
    "rest-config": "rest-config.java.tmpl",
    "datasource-config": "datasource-config.java.tmpl",
    "test-steps": "test-steps.java.tmpl"
}  # шаблоны лежат в scripts/templates/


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
    return read(own) if own.is_file() else template_text(TEMPLATE_FILES[name])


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
    style = option(args, "--style") or project_style()
    if style == "steps":
        found = re.search(r"(?m)^- Логика шагов: (inline|steps)\b", read(PROJECT))
        logic = option(args, "--logic") or (plan_head(key).get("step_logic") if key else "") or (found.group(1) if found else "steps")
        if logic not in STEP_FILL:
            print("НЕВЕРНЫЙ --logic: " + logic + " - inline или steps")
            return say({"created": [], "error": "logic"}, 1)
        return test_steps(target, name, pkg, method, steps, key, logic)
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


STEP_FILL = {"inline": "действие фрейма (клиент, запрос, SQL) и .should(...) прямо здесь, как в старом тесте",
             "steps": "вызов метода класса шагов и .should(...) на его результате"}


def plan_head(key):
    text = read(DATA / "autotest" / key / "PLAN.md")
    return dict(re.findall(r"(?m)^(\w+):[ \t]*(.*)$", text.split("\n---", 1)[0])) if text else {}


def test_steps(target, name, pkg, method, steps, key, logic="steps"):
    """Стиль steps: тест-класс extends BaseTest, @Test @TmsLink @DisplayName, шаг ТК - step("<шаг>", () -> {...})."""
    full, created, error = base_class()
    if error:
        print(error)
        return say({"created": [], "error": error}, 1)
    base = full.rsplit(".", 1)[-1]
    imports, missing = imports_for(["Test", "TmsLink", "DisplayName"], pkg)
    extra = ["import static io.qameta.allure.Allure.step;"]
    if full.rsplit(".", 1)[0] != pkg:
        extra.append("import " + full + ";")
    imports = "\n".join(sorted(l for l in imports.split("\n") + extra if l.strip()))
    title = read(DATA / "autotest" / (key or "-") / "TC.md").split("\n", 1)[0].lstrip("# ")
    title = title.split("·", 1)[1].strip() if "·" in title else (title or name)
    shown = ("[" + key + "] " + title if key else title).replace("\\", "\\\\").replace('"', '\\"')
    rows = [{"name": s.replace("\\", "\\\\").replace('"', '\\"'), "number": str(i)} for i, s in enumerate(steps, 1)]
    write(target, render(template("test-steps"), {"package": pkg, "imports": imports, "class": name, "base": base,
                                                  "method": method, "key": key or "ЗАПОЛНИ", "title": shown, "steps": rows,
                                                  "fill": STEP_FILL[logic]}))
    if created:
        print("СОЗДАН: " + full + " - базовый тест-класс (MR-46)")
    print("СОЗДАН: " + target.as_posix() + " · шагов " + str(len(rows)) + " · стиль steps · логика " + logic + " · extends " + base)
    print("ЗАПОЛНИ: в каждом step(...) - " + STEP_FILL[logic] + "; остальное в файле не меняй."
          " Проверка: scaffold.py check " + target.as_posix())
    return say({"created": [target.as_posix()], "style": "steps", "base": full, "steps": len(rows), "missing_imports": missing}, 0)


BASE_NAME = re.compile(r"(Base|Abstract)\w*Test\w*$|\w*(TestBase|BaseTest)$")


def base_class():
    """Базовый тест-класс (MR-46) -> (полное имя, создан ли, ошибка). Есть класс с базовым именем и
    PerfeccionistaExtension - он. Нет - <корень>.BaseTest по шаблону base. Человека не спрашивает."""
    for p in sorted(java_files()):
        if BASE_NAME.match(p.stem) and "PerfeccionistaExtension" in read(p):
            pkg = package_of(p)
            return (pkg + "." + p.stem if pkg else p.stem), False, ""
    root = project_root()[0]
    target = package_dir(root) / "BaseTest.java"
    if target.is_file():
        return None, False, ("БАЗОВЫЙ КЛАСС БЕЗ АННОТАЦИЙ: " + target.as_posix() + " есть, но в нём нет"
                             " @ExtendWith(PerfeccionistaExtension.class) - рецепт env-check setup.md, раздел «Новый проект»")
    configs = sorted({p.stem for p in java_files() if p.stem.endswith("EnvironmentConfiguration")})
    if len(configs) != 1:
        return None, False, ("НЕТ БАЗОВОГО ТЕСТ-КЛАССА: классов *EnvironmentConfiguration в проекте " + str(len(configs))
                             + (" (" + ", ".join(configs) + ")" if configs else "") + " - нужен ровно 1. Окружение: env-check setup")
    env = configs[0]
    imports, missing = imports_for(["ExtendWith", "PerfeccionistaExtension", "SetEnvironmentConfiguration", env], root)
    if missing:
        return None, False, "НЕТ БАЗОВОГО ТЕСТ-КЛАССА: не найден импорт " + ", ".join(missing) + " - окружение: env-check setup"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(render(template("base"), {"package": root, "imports": imports, "env": env}), encoding="utf-8")
    return root + ".BaseTest", True, ""


def cmd_base():
    full, created, error = base_class()
    if error:
        print(error)
        return say({"base": None, "error": error}, 1)
    print(("СОЗДАН: " if created else "ЕСТЬ: ") + full + " - базовый тест-класс с аннотациями фрейма (MR-46)")
    return say({"base": full, "created": created}, 0)


# Класс конфигурации окружения ApiEnvironmentConfiguration: базовые сервисы - всегда, сервисы технологий -
# по меткам планов ТК. (метка, сервис, класс настройки или None, хвост строки). Имена - эталон проекта-примера.
ENV_BASE = [
    (None, "ConfigurationService", "DefaultConfigurationServiceConfiguration", ""),
    (None, "ValueService", None, ""),
    (None, "DataSourceService", "{datasource}", ""),
    (None, "DataConverterService", "DefaultDataConverterServiceConfiguration", ""),
    (None, "TimeoutsService", "DefaultTimeoutsServiceConfiguration", ""),
    (None, "InvocationService", "AllureInvocationServiceConfiguration", "JUnit5InvocationService"),
]
ENV_TECH = [
    ("rest", "RestService", "{rest}", ".setOrder(-10)"),
    ("db", "DatabaseService", "DefaultDatabaseServiceConfiguration", ""),
    ("kafka", "KafkaService", "DefaultKafkaServiceConfiguration", ""),
    ("sbermock", "SberMockService", "DefaultSberMockServiceConfiguration", ""),
    ("pacman", "PacmanService", "DefaultPacmanServiceConfiguration", ""),
    ("grpc", "GrpcService", "DefaultGrpcServiceConfiguration", ""),
    ("testcontainers", "ContainerService", "DefaultContainerServiceConfiguration", ""),
    ("audit", "AuditService", "DefaultAuditServiceConfiguration", ""),
    ("opensearch", "OpenSearchService", "DefaultOpenSearchServiceConfiguration", ""),
    ("metrics", "MetricService", "DefaultMetricServiceConfiguration", ""),
    ("journals", "JournalService", "DefaultJournalServiceConfiguration", ""),
    ("toggler", "TogglerService", "DefaultTogglerServiceConfiguration", ""),
    ("websocket", "WebSocketService", "DefaultWebSocketServiceConfiguration", ""),
]
ENV_NAME = "ApiEnvironmentConfiguration"
HOLDER_RE = re.compile(r"ConfiguredServiceHolder\s*\.\s*of\s*\(\s*(?:[\w.]+\.)?(\w+)\s*\.\s*class")


def plan_labels():
    """Метки технологий из раздела 3 всех планов .gigacode/data/autotest/*/PLAN.md."""
    labels = set()
    for plan in sorted((DATA / "autotest").glob("*/PLAN.md")):
        sect = re.search(r"(?ms)^## 3\. Порядок генерации\s*\n(.*?)(?=^## |\Z)", read(plan))
        for line in (sect.group(1) if sect else "").split("\n"):
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if len(cells) >= 5 and cells[0].startswith("G-"):
                labels.add(cells[4])
    return labels


def own_config(parent, fallback, marker=""):
    """Свой класс настройки проекта (extends <parent>, в тексте есть marker) или имя по умолчанию."""
    for p in sorted(java_files()):
        text = read(p)
        if re.search(r"\bextends\s+" + parent + r"\b", text) and marker in text:
            return p.stem
    return fallback


def rest_config():
    """Класс настройки REST с Allure (шаблон rest-config, дословно эталон проекта-примера).
    -> (имя класса, строка вывода). Есть класс extends DefaultRestServiceConfiguration - не создаёт."""
    for p in sorted(java_files()):
        text = read(p)
        if re.search(r"\bextends\s+DefaultRestServiceConfiguration\b", text) and "AllureRestAssured" in text:
            return p.stem, "ЕСТЬ: " + p.as_posix() + " - класс настройки REST с AllureRestAssured"
    configs = sorted(p for p in java_files() if p.stem.endswith("EnvironmentConfiguration") and package_of(p))
    package = (package_of(configs[0]) if configs else project_root()[0] + ".config") + ".services"  # рядом с конфигурацией
    target = package_dir(package) / "Allure2RestServiceConfiguration.java"
    if target.is_file():
        return "Allure2RestServiceConfiguration", ("ФАЙЛ ЕСТЬ: " + target.as_posix() + " без AllureRestAssured - замени его"
                                                   " текстом шаблона rest-config.java.tmpl дословно")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(render(template("rest-config"), {"package": package}), encoding="utf-8")
    return "Allure2RestServiceConfiguration", "СОЗДАН: " + target.as_posix() + " - класс настройки REST с AllureRestAssured"


def datasource_config():
    """Класс настройки DataSourceService с Allure (шаблон datasource-config: Stash со StashWithAllure,
    JsonTemplates, XmlTemplates). -> строка вывода. Есть класс extends DefaultDataSourceServiceConfiguration - не создаёт."""
    for p in sorted(java_files()):
        if re.search(r"\bextends\s+DefaultDataSourceServiceConfiguration\b", read(p)):
            return "ЕСТЬ: " + p.as_posix() + " - класс настройки DataSourceService"
    configs = sorted(p for p in java_files() if p.stem.endswith("EnvironmentConfiguration") and package_of(p))
    package = (package_of(configs[0]) if configs else project_root()[0] + ".config") + ".services"
    target = package_dir(package) / "AllureDataSourceServiceConfiguration.java"
    imports, missing = imports_for(["DefaultDataSourceServiceConfiguration", "DataSourceHolder", "Stash", "StashWithAllure",
                                    "JsonTemplates", "XmlTemplates", "Stream"], package)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(render(template("datasource-config"), {"package": package, "imports": imports}), encoding="utf-8")
    return "СОЗДАН: " + target.as_posix() + " - класс настройки DataSourceService (Stash с Allure, JSON и XML шаблоны)" + (
        "; ИМПОРТ: " + ", ".join(missing) + " - строки «// ЗАПОЛНИ: import», пакет - notes.py find common <имя>" if missing else "")


def holder_lines(labels):
    """[(сервис, строка .put(...), имена для импорта)] по порядку эталона."""
    subst = {"{datasource}": own_config("DefaultDataSourceServiceConfiguration", "DefaultDataSourceServiceConfiguration"),
             "{rest}": own_config("DefaultRestServiceConfiguration", "Allure2RestServiceConfiguration", "AllureRestAssured")}
    out = []
    for label, service, config, tail in ENV_BASE + [r for r in ENV_TECH if r[0] in labels]:
        config = subst.get(config, config)
        if service == "InvocationService":
            args, names = service + ".class, " + tail + ".class, new " + config + "()", [service, tail, config]
            tail = ""
        elif config:
            args, names = service + ".class, new " + config + "()", [service, config]
        else:
            args, names = service + ".class", [service]
        out.append((service, "                .put(ConfiguredServiceHolder.of(" + args + ")" + tail + ")", names))
    return out


def env_config(labels):
    """Класс конфигурации окружения по шаблону. -> (строки вывода, код).

    Нет *EnvironmentConfiguration - создаёт <корень>.config.ApiEnvironmentConfiguration: базовые сервисы
    (Configuration, Value, DataSource, DataConverter, Timeouts, Invocation) и сервисы меток labels.
    Класс есть (один, или среди нескольких ApiEnvironmentConfiguration) - дописывает в цепочку
    getServiceConfigurations() только строки сервисов, которых там нет. Остальное в классе не трогает.
    """
    pre = [rest_config()[1]] if "rest" in labels else []  # до строк: импорт класса настройки REST найдётся в проекте
    configs = sorted(p for p in java_files() if p.stem.endswith("EnvironmentConfiguration"))
    named = [p for p in configs if p.stem == ENV_NAME]
    if len(configs) > 1 and not named:
        return pre + ["НЕСКОЛЬКО КЛАССОВ КОНФИГУРАЦИИ: " + ", ".join(p.stem for p in configs)
                + " - сервисы не добавлены, нужен ровно 1 или " + ENV_NAME], 1
    if not configs:
        pre.append(datasource_config())  # новый класс конфигурации: DataSourceService - с этим классом
        lines = holder_lines(labels)
        root = project_root()[0]
        package = root + ".config"
        names = ["DefaultEnvironmentConfiguration", "ServiceConfigurationManager", "ConfiguredServiceHolder"]
        names += [n for _, _, ns in lines for n in ns]
        imports, missing = imports_for(names, package)
        target = package_dir(package) / (ENV_NAME + ".java")
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(render(template("env-config"), {"package": package, "imports": imports,
                                                          "holders": "\n".join(l for _, l, _ in lines)}), encoding="utf-8")
        out = pre + ["СОЗДАН: " + target.as_posix() + " - сервисы: " + ", ".join(s for s, _, _ in lines)]
        if missing:
            out.append("ИМПОРТ: " + ", ".join(missing) + " - в файле строки «// ЗАПОЛНИ: import», пакет - notes.py find common <имя>")
        return out, 0
    target = named[0] if named else configs[0]
    text = read(target)
    decl = re.search(r"getServiceConfigurations\s*\(\s*\)\s*\{", text)
    if not decl:
        return pre + ["НЕТ getServiceConfigurations() в " + target.as_posix() + " - допиши метод по шаблону env-config.java.tmpl"], 1
    depth, end = 0, None
    for i in range(decl.end() - 1, len(text)):
        depth += {"{": 1, "}": -1}.get(text[i], 0)
        if depth == 0:
            end = i
            break
    body = text[decl.end():end]
    have = {n.lower() for n in HOLDER_RE.findall(re.sub(r"//[^\n]*", "", body))}
    if "datasourceservice" not in have:  # уже зарегистрирован со своим классом - новый класс не нужен
        pre.append(datasource_config())
    lines = holder_lines(labels)
    add = [(s, l, ns) for s, l, ns in lines if s.lower() not in have]
    if not add:
        return pre + ["ЕСТЬ: " + target.as_posix() + " - все нужные сервисы зарегистрированы"], 0
    code = re.sub(r'"(?:[^"\\]|\\.)*"', '""', re.sub(r"//[^\n]*", "", body))
    if code.count(";") != 1 or "return" not in code:  # не одна цепочка return super...put(...); - вставка сломает код
        return pre + ["НЕ ОДНА ЦЕПОЧКА в getServiceConfigurations() " + target.as_posix() + " - допиши в неё строки как есть:"]\
            + [l.strip() for _, l, _ in add], 1
    semi = body.rfind(";")
    new_body = body[:semi].rstrip() + "\n" + "\n".join(l for _, l, _ in add) + body[semi:]
    text = text[:decl.end()] + new_body + text[end:]
    pkg = package_of(target) or ""
    names = [n for _, _, ns in add for n in ns]
    imports, missing = imports_for([n for n in names if not re.search(r"(?m)^import [\w.]+\." + n + ";", text)], pkg)
    if imports.strip():
        last = list(re.finditer(r"(?m)^import [^\n]+;\n", text))
        at = last[-1].end() if last else re.search(r"(?m)^package [^\n]+;\n", text).end()
        text = text[:at] + imports + "\n" + text[at:]
    target.write_text(text, encoding="utf-8")
    out = pre + ["ДОБАВЛЕНО в " + target.as_posix() + ": " + ", ".join(s for s, _, _ in add)]
    if missing:
        out.append("ИМПОРТ: " + ", ".join(missing) + " - в файле строки «// ЗАПОЛНИ: import», пакет - notes.py find common <имя>")
    return out, 0


def cmd_env_config(args):
    labels = set(option(args, "--tech", many=True)) | plan_labels()
    out, code = env_config(labels)
    for line in out:
        print(line)
    return say({"env_config": out, "labels": sorted(labels)}, code)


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


FRAME_KEY = re.compile(r"^(perfeccionista|session)\.")


def own_file(perf, key):
    """Файл для своего ключа (не фрейма): <каталог perfeccionista.properties>/<первая часть ключа>.properties."""
    return perf.parent / (re.split(r"[.\-]", key, maxsplit=1)[0] + ".properties")


def add_keys(target, pairs):
    """Дописывает в файл ключи, которых в нём нет. pairs - [(ключ, строки блока)]. Возвращает (добавленные, был ли файл)."""
    existed = target.is_file()
    text = read(target) if existed else render(template("properties"), {"file": target.name})
    have = set(re.findall(r"(?m)^\s*([\w.\-]+)\s*[=:]", text))
    added = []
    for key_name, block in pairs:
        if key_name in have:
            continue
        gap = "\n\n" if block[0].lstrip().startswith("#") else "\n"
        text = text.rstrip("\n") + gap + "\n".join(block) + "\n"
        have.add(key_name)
        added.append(key_name)
    if added or not existed:
        write(target, text if text.endswith("\n") else text + "\n")
    return added, existed


def move_foreign(perf):
    """Свои ключи (не perfeccionista.* и не session.*) из perfeccionista.properties -> <префикс>.properties рядом,
    вместе со значением. Возвращает {файл: [ключи]}."""
    moved = {}
    blocks = key_blocks(read(perf))
    foreign = [(k, b) for k, b in blocks if not FRAME_KEY.match(k)]
    if not foreign:
        return moved
    lines = read(perf).splitlines()
    for key_name, block in foreign:  # блок - комментарий прямо над ключом, ключ и строки продолжения «\»
        comment = len([l for l in block if l.strip().startswith(("#", "!"))])
        start = next(i for i, l in enumerate(lines) if re.match(r"^\s*" + re.escape(key_name) + r"\s*[=:]", l))
        del lines[start - comment:start - comment + len(block)]
        add_keys(own_file(perf, key_name), [(key_name, block)])
        moved.setdefault(own_file(perf, key_name).as_posix(), []).append(key_name)
    write(perf, re.sub(r"\n{3,}", "\n\n", "\n".join(lines).rstrip("\n") + "\n"))
    return moved


def cmd_properties(path, args):
    target = Path(path)
    keys = option(args, "--keys", many=True)
    key = option(args, "--from-old")
    if key:
        keys += old_keys(key)
    keys = list(dict.fromkeys(keys))
    perf = target.name == "perfeccionista.properties"
    result = {}
    if perf:
        # perfeccionista.properties - всегда ровно эталон, его пишет только скрипт. Свои ключи - в <префикс>.properties рядом
        refused = [k for k in keys if FRAME_KEY.match(k)]
        if refused:
            print("НЕ ПИШЕТСЯ: " + ", ".join(refused) + " - perfeccionista.properties всегда ровно эталон скрипта, других ключей в нём нет")
            return say({"files": {}, "error": "frame keys", "refused": refused}, 1)
        existed = target.is_file()
        if existed:
            for file, moved in move_foreign(target).items():
                print("ПЕРЕНЕСЕНО: " + ", ".join(moved) + " -> " + file + " (свой ключ - не в perfeccionista.properties)")
            extra = [k for k, _ in key_blocks(read(target)) if k not in {r for r, _ in key_blocks(template("perfeccionista"))}]
            if extra:
                print("УБРАН из perfeccionista.properties: " + ", ".join(extra) + " (не ключ эталона)")
        reference = template("perfeccionista")
        changed = read(target) != reference
        if changed:
            write(target, reference)
        result[target.as_posix()] = ([] if not changed else ["эталон"], existed)
        for k in keys:
            own = own_file(target, k)
            got, was = add_keys(own, [(k, [k + "=" + FILL])])
            prev = result.get(own.as_posix(), ([], was))
            result[own.as_posix()] = (prev[0] + got, prev[1])
    else:
        result[target.as_posix()] = add_keys(target, [(k, [k + "=" + FILL]) for k in keys])
    new = [k for added, _ in result.values() for k in added if k in keys]
    for file, (added, existed) in result.items():
        if perf and file == target.as_posix():
            print(("ПРИВЕДЁН К ЭТАЛОНУ: " if added and existed else "СОЗДАН: " if added else "ЭТАЛОН: ") + file
                  + ("" if added else " · без изменений"))
            continue
        print(("ДОПОЛНЕН: " if existed else "СОЗДАН: ") + file + " · новых ключей " + str(len(added))
              + (" (" + ", ".join(added) + ")" if added else ""))
    if new:
        print("ЗАПОЛНИ: значения ключей - из старого проекта (OLD-CONNECTIONS.md) или конспекта; пароли в чат не пиши")
    return say({"files": {f: a for f, (a, _) in result.items()}, "added_keys": new}, 0)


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


JAVA_LEVEL_NEED = 17
JAVA_FILES = {"pom.xml", "build.gradle", "build.gradle.kts"}
# pre - текст до версии; one - старая запись «1.» или «1_» (1.8, VERSION_1_8); v - номер версии
JAVA_LEVEL = [
    # Maven: свойства, теги плагина компилятора, toolchains (<jdk><version>11</version>)
    re.compile(r"(?P<pre><(?P<tag>java\.version|maven\.compiler\.(?:source|target|release)|source|target|release)>\s*)"
               r"(?P<one>1\.)?(?P<v>\d+)(?=\s*</(?P=tag)>)"),
    re.compile(r"(?P<pre><jdk>\s*<version>\s*)(?P<one>1\.)?(?P<v>\d+)(?=\s*</version>)"),
    # Gradle: sourceCompatibility/targetCompatibility во всех записях
    re.compile(r"(?P<pre>\b(?:source|target)Compatibility\s*=\s*JavaVersion\.VERSION_)(?P<one>1_)?(?P<v>\d+)(?!\d)"),
    re.compile(r"(?P<pre>\b(?:source|target)Compatibility\s*=\s*JavaVersion\.toVersion\(\s*['\"]?)(?P<one>1\.)?(?P<v>\d+)(?![\d.])"),
    re.compile(r"(?P<pre>\b(?:source|target)Compatibility\s*=\s*['\"])(?P<one>1\.)?(?P<v>\d+)(?=['\"])"),
    re.compile(r"(?P<pre>\b(?:source|target)Compatibility\s*=\s*)(?P<one>1\.)?(?P<v>\d+)(?![\d.])"),
    # Gradle: toolchain, release компилятора, Kotlin
    re.compile(r"(?P<pre>JavaLanguageVersion\.of\(\s*)(?P<one>)(?P<v>\d+)(?=\s*\))"),
    re.compile(r"(?P<pre>\bjvmToolchain\(\s*)(?P<one>)(?P<v>\d+)(?=\s*\))"),
    re.compile(r"(?P<pre>\boptions\.release(?:\.set\(\s*|\s*=\s*))(?P<one>)(?P<v>\d+)(?!\d)"),
    re.compile(r"(?P<pre>\bjvmTarget\s*=\s*['\"])(?P<one>1\.)?(?P<v>\d+)(?=['\"])"),
    re.compile(r"(?P<pre>JvmTarget\.JVM_)(?P<one>1_)?(?P<v>\d+)(?!\d)"),
]
JAVA_PLUGIN = re.compile(r"""id\s*\(?\s*['"](?:java|java-library|application|org\.jetbrains\.kotlin\.jvm)['"]|apply\s+plugin:\s*['"]java|\bkotlin\(\s*["']jvm["']\s*\)|^\s*(?:java|`java-library`|application)\s*$""", re.M)


def top_level(text):
    """Текст Gradle без блоков subprojects { }, allprojects { }, configure(...) { }: плагин внутри них
    подключён модулям, а не корневому проекту - блок java { } в корне Gradle не примет."""
    out, i = [], 0
    for m in re.finditer(r"\b(?:subprojects|allprojects|configure\s*\([^)]*\))\s*\{", text):
        if m.start() < i:
            continue
        depth, j = 0, m.end() - 1
        while j < len(text):
            depth += {"{": 1, "}": -1}.get(text[j], 0)
            if depth == 0:
                break
            j += 1
        out.append(text[i:m.start()])
        i = j + 1
    out.append(text[i:])
    return "".join(out)


def java_add(path):
    """Версии Java в сборке нет нигде -> 17 в корневой файл сборки. Строка итога или "" (дописать нельзя)."""
    text = read(path)
    if path.name == "pom.xml":
        props = "<maven.compiler.source>17</maven.compiler.source>\n        <maven.compiler.target>17</maven.compiler.target>"
        if "</properties>" in text:  # в конец блока: строки свойств выше не сдвигаются
            text = text.replace("</properties>", "    " + props + "\n    </properties>", 1)
        elif "</project>" in text:
            text = text.replace("</project>", "    <properties>\n        " + props + "\n    </properties>\n</project>", 1)
        else:
            return ""
    else:
        if not JAVA_PLUGIN.search(top_level(text)):
            return ""
        text = text.rstrip("\n") + ("\n\njava {\n    sourceCompatibility = JavaVersion.VERSION_17\n"
                                    "    targetCompatibility = JavaVersion.VERSION_17\n}\n")
    path.write_text(text, encoding="utf-8")
    return path.as_posix()


def java_level(dry=False):
    """В проекте ровно Java 17. Версия в файлах сборки не 17 -> 17; версии нет нигде -> 17 в корневой файл сборки.
    -> (строки «<файл>: <было> -> 17», добавлено в <файл> или "", ошибка или "").
    dry - файлы не меняются: печатает каждую запись версии строкой «ВЕРСИЯ: <файл>:<строка> · <значение>»."""
    changed, seen = [], [0]
    for path in sorted(Path(".").rglob("*")):
        if path.name not in JAVA_FILES or any(part in SKIP for part in path.parts) or not path.is_file():
            continue
        text = read(path)
        found = []

        def up(m):
            v = int(m.group("v"))
            if v < 5 or (m.group("one") and m.group("v") not in ("5", "6", "7", "8")):
                return m.group(0)
            seen[0] += 1
            if dry:
                line = text.count("\n", 0, m.start()) + 1
                print("ВЕРСИЯ: %s:%d · %s%s" % (path.as_posix(), line, m.group("one") or "", m.group("v")))
            if v == JAVA_LEVEL_NEED and not m.group("one"):
                return m.group(0)
            found.append((m.group("one") or "").replace("_", ".") + m.group("v"))
            return m.group("pre") + str(JAVA_LEVEL_NEED)
        new = text
        for pattern in JAVA_LEVEL:
            new = pattern.sub(up, new)
        if new != text:
            if not dry:
                path.write_text(new, encoding="utf-8")
            changed.append(path.as_posix() + ": " + ", ".join(sorted(set(found))) + " -> " + str(JAVA_LEVEL_NEED)
                           + " (мест " + str(len(found)) + ")")
    if dry:
        return changed, "есть" if seen[0] else "", ""  # dry: второе значение - найдена ли хоть одна запись версии
    if seen[0]:
        return changed, "", ""
    root = next((Path(n) for n in ("pom.xml", "build.gradle.kts", "build.gradle") if Path(n).is_file()), None)
    if root is None:
        return changed, "", "НЕТ ФАЙЛА СБОРКИ: в корне нет pom.xml, build.gradle или build.gradle.kts - запусти из корня проекта"
    added = java_add(root)
    if not added:
        return changed, "", ("JAVA НЕ ЗАДАНА: в " + root.as_posix() + " нет версии Java и нет плагина java на верхнем уровне файла"
                             " (в subprojects / allprojects не считается) - блок java { sourceCompatibility ="
                             " JavaVersion.VERSION_17 } не дописан. Версию 17 в сборку дописывает человек")
    return changed, added, ""


def cmd_java(args=()):
    if "--dry-run" in args:  # проверка без правки: паспорт карты и ревью P7
        changed, found, _ = java_level(dry=True)
        for line in changed:
            print("НУЖНО 17: " + line)
        if not found:
            print("ИТОГ: версия Java в сборке не задана -> нужно 17")
        elif changed:
            print("ИТОГ: версия Java не 17 в файлах: " + str(len(changed)) + " -> нужно 17")
        else:
            print("ИТОГ: все записи версии Java - 17")
        return say({"java_not_17": changed, "java_found": bool(found)}, 0)
    changed, added, error = java_level()
    for line in changed:
        print("ПОСТАВЛЕНА: Java " + line)
    if added:
        print("ДОБАВЛЕНА: Java 17 в " + added + " - версии Java в сборке не было")
    if error:
        print(error)
        return say({"java_set": changed, "java_added": added, "error": error}, 1)
    if not changed and not added:
        print("JAVA OK: все записи версии Java в сборке - 17")
    return say({"java_set": changed, "java_added": added}, 0)


# ---------- готовое ядро на фрейме (MR-57) ----------
# Ядро перевели люди - набор его не меняет. Решение «где ядро» принимает только core_decide, одно для всех скиллов.
FRAME_CLASS = re.compile(r"RestService|WebSocketService|GrpcService|GraphQl|restClient\(|DatabaseService|OpenSearchService"
                         r"|dataBaseClient\(|KafkaService|producerClient\(|consumerClient\(|@Page\b|PlaywrightPage|SelenidePage"
                         r"|@PageElement|AndroidPage|IosPage|AuditFlow|JournalFlow|MetricsFlow|FixtureService|SberMockService"
                         r"|TogglerService")
CONFIG_CLASS = re.compile(r"(?:Configuration|Config|Settings|Properties)$")  # классы настройки фрейма - не ядро
TEST_MARK = re.compile(r"@(?:Test|ParameterizedTest|RepeatedTest|TestFactory|TestTemplate)\b")
PACKAGE_LINE = re.compile(r"(?m)^\s*package\s+([\w.]+)\s*;?")
IMPORT_LINE = re.compile(r"(?m)^\s*import\s+(?:static\s+)?([a-z]\w*(?:\.[a-z]\w*)*)\.([A-Z]\w*)")
CORE_CLASS_NAME = re.compile(r"(?:Steps|Step|Flow|Page|Client|Actions|Api)$")
STANDARD_IMPORT = re.compile(r"^(?:java|javax|jakarta|kotlin|org\.junit|org\.assertj|org\.hamcrest|org\.slf4j|org\.apache|io\.qameta"
                             r"|lombok|com\.fasterxml|org\.springframework|io\.restassured|org\.testng|org\.mockito"
                             r"|ru\.sber\.qa|ru\.perfeccionista|ru\.sbt\.qa)\b")  # последние - пакеты фрейма: фрейм - не ядро
FRAME_OWN = re.compile(r"^(?:AuditFlow|JournalFlow|MetricsFlow|FlowRunner)$")  # классы самого фрейма
PROJECT_FILE = Path(".gigacode") / "data" / "PROJECT.md"


def source_files():
    for path in sorted(Path(".").rglob("*")):
        if path.suffix in (".java", ".kt") and not any(part in SKIP for part in path.parts):
            yield path


def core_facts():
    """Факты: классы проекта (не тесты, не настройки фрейма) с вызовами фрейма - пакет -> файлы; классы шагов из
    внешних пакетов, которые импортируют тесты проекта (библиотека ядра) - пакет -> тест-классы."""
    own, classes, tests = set(), {}, []
    for path in source_files():
        text = read(path)
        pkg = PACKAGE_LINE.search(text)
        pkg = pkg.group(1) if pkg else ""
        own.add(pkg)
        if TEST_MARK.search(text):
            tests.append((path, text))
        elif FRAME_CLASS.search(text) and not CONFIG_CLASS.search(path.stem) and not (pkg.endswith(".config") or ".config." in pkg):
            classes.setdefault(pkg, []).append(path.as_posix())
    external = {}
    for path, text in tests:
        for pkg, name in set(IMPORT_LINE.findall(text)):
            if pkg in own or STANDARD_IMPORT.match(pkg) or FRAME_OWN.match(name) or not CORE_CLASS_NAME.search(name):
                continue
            external.setdefault(pkg, []).append(path.as_posix())
    return classes, external


def project_core():
    """Решение из PROJECT.md: (вид, [пакеты], образец). Не принято - ("", [], "-")."""
    text = read(PROJECT_FILE) if PROJECT_FILE.is_file() else ""
    m = re.search(r"(?m)^- Ядро: (проект|библиотека|нет)\b([^(\n]*)", text)
    sample = re.search(r"(?m)^- Образец ядра: (\S+)", text)
    if not m:
        return "", [], "-"
    return m.group(1), [p for p in re.split(r"[,\s]+", m.group(2).strip()) if p], sample.group(1) if sample else "-"


def core_decide(write=True):
    """Где готовое ядро. Классы фрейма в проекте -> «проект <их пакеты>»; иначе классы шагов внешнего пакета в тестах ->
    «библиотека <пакет>»; иначе «нет». Решение пишется в PROJECT.md один раз: потом меняется только «нет» ->
    «библиотека» (тесты проекта начали импортировать библиотеку). Классы, которые набор создаст после «нет», ядром не
    становятся. Возвращает (вид, [пакеты], образец)."""
    kind, packages, sample = project_core()
    if kind in ("проект", "библиотека"):
        return kind, packages, sample
    classes, external = core_facts()
    if classes and not kind:
        packages = sorted(classes)
        biggest = max(packages, key=lambda p: len(classes[p]))
        new = ("проект", packages, classes[biggest][0])
    elif external:
        best = max(sorted(external), key=lambda p: len(external[p]))
        new = ("библиотека", [best], external[best][0])
    else:
        new = ("нет", [], "-")
    if write and new[0] != kind:
        text = read(PROJECT_FILE) if PROJECT_FILE.is_file() else "# Проект автотестов\n"
        for name, value in (("Ядро", new[0] + (" " + ", ".join(new[1]) if new[1] else "") + " (определил scaffold.py core)"),
                            ("Образец ядра", new[2])):
            line = "- " + name + ": " + value
            text = re.sub(r"(?m)^- " + name + r":.*$", lambda m: line, text) if re.search(r"(?m)^- " + name + r":", text) \
                else text.rstrip("\n") + "\n" + line + "\n"
        PROJECT_FILE.parent.mkdir(parents=True, exist_ok=True)
        PROJECT_FILE.write_text(text, encoding="utf-8")
    return new


def core_files(packages):
    """Файлы ядра в проекте: исходники (не тесты) в пакетах packages и их подпакетах."""
    found = []
    for path in source_files():
        text = read(path)
        pkg = PACKAGE_LINE.search(text)
        if pkg and any(pkg.group(1) == p or pkg.group(1).startswith(p + ".") for p in packages) and not TEST_MARK.search(text):
            found.append(path.as_posix())
    return found


def core_snapshot(base):
    """Снимок файлов ядра проекта (ядро «проект») в base; есть снимок - ничего не делает."""
    kind, packages, _ = project_core()
    if kind != "проект" or Path(base).is_file():
        return
    Path(base).parent.mkdir(parents=True, exist_ok=True)
    Path(base).write_text(json.dumps({f: read(f).split("\n") for f in core_files(packages)}, ensure_ascii=False), encoding="utf-8")


def allowed_core_insert(old, start, extra):
    """Вставки допустимы только между членами класса и в разделе импортов."""
    def clean(lines):
        return re.sub(r'"""[\s\S]*?"""|"(?:\\.|[^"\\])*"|\'[^\']*\'|//[^\n]*|/\*[\s\S]*?\*/', '', "\n".join(lines))

    code = clean(extra).strip()
    if not code:
        return not any(x in "\n".join(extra) for x in ("/*", "*/", '"""'))
    prefix = clean(old[:start]).rstrip()
    depth = prefix.count("{") - prefix.count("}")
    if depth == 0:
        return all(re.fullmatch(r"import\s+(?:static\s+)?[\w.*]+\s*;?", line.strip())
                   for line in code.splitlines() if line.strip())
    if depth != 1 or not prefix.endswith(("{", "}", ";")):
        return False
    # Целые новые методы, без начатого тела, закрытия класса или аннотации старого метода.
    level = 0
    begin = 0
    for pos, char in enumerate(code):
        if char == "{":
            if level == 0 and not re.search(r"\w+\s*\([^;{}]*\)\s*(?:throws\s+[\w.,\s]+)?$", code[begin:pos].strip()):
                return False
            level += 1
        elif char == "}":
            level -= 1
            if level < 0:
                return False
            if level == 0:
                begin = pos + 1
    return level == 0 and not code[begin:].strip()


def core_changes(base):
    """MR-57 по снимку base. Изменения старых строк и вставки внутрь методов запрещены.
    Отдельный метод между членами класса и импорты проверяет allowed_core_insert."""
    if project_core()[0] != "проект" or not Path(base).is_file():
        return []
    found = []
    for file, old in sorted(json.loads(read(base) or "{}").items()):
        if not Path(file).is_file():
            found.append("MR-57 %s:1 - файл готового ядра удалён. Нужно: верни файл, ядро не меняется" % file)
            continue
        new, at = read(file).split("\n"), 0
        for number, line in enumerate(old, 1):
            hit = next((i for i in range(at, len(new)) if new[i] == line), None)
            if hit is None:
                found.append("MR-57 %s:%d - строка готового ядра изменена или удалена: «%s». Нужно: верни строку как была;"
                             " новое - отдельным методом рядом по образцу" % (file, number, line.strip()[:80]))
                break  # одна находка на файл: после возврата строки check покажет следующую
            if hit > at and not allowed_core_insert(old, number - 1, new[at:hit]):
                found.append("MR-57 %s:%d - вставка меняет готовый код. Добавь отдельный метод рядом" % (file, at + 1))
                break
            at = hit + 1
        else:
            if at < len(new) and not allowed_core_insert(old, len(old), new[at:]):
                found.append("MR-57 %s:%d - лишний код после класса" % (file, at + 1))
    return found


def core_set(kind, packages):
    """Ответ человека «где готовое ядро» -> PROJECT.md. Пакет проекта проверяется по исходникам. Ошибка - текст, иначе ""."""
    if kind not in ("проект", "библиотека", "нет") or (kind != "нет" and not packages):
        return "нужно: core --set проект|библиотека <пакет>[,<пакет>] или core --set нет"
    if kind == "проект" and not core_files(packages):
        return "в проекте нет исходников в пакете " + ", ".join(packages) + " - проверь имя пакета"
    sample = core_files(packages)[0] if kind == "проект" else "-"
    text = read(PROJECT_FILE) if PROJECT_FILE.is_file() else "# Проект автотестов\n"
    for name, value in (("Ядро", kind + (" " + ", ".join(packages) if packages else "") + " (сказал человек)"), ("Образец ядра", sample)):
        line = "- " + name + ": " + value
        text = re.sub(r"(?m)^- " + name + r":.*$", lambda m: line, text) if re.search(r"(?m)^- " + name + r":", text) \
            else text.rstrip("\n") + "\n" + line + "\n"
    PROJECT_FILE.parent.mkdir(parents=True, exist_ok=True)
    PROJECT_FILE.write_text(text, encoding="utf-8")
    return ""


def cmd_core(args=()):
    if "--set" in args:
        rest = list(args[args.index("--set") + 1:])
        error = core_set(rest[0] if rest else "", [p for p in ",".join(rest[1:]).split(",") if p.strip()])
        if error:
            print("ОШИБКА: " + error)
            return say({"core": "-"}, 1)
        args = [a for a in args if a != "--write"]
    classes, external = core_facts()
    for pkg in sorted(classes):
        print("КЛАССЫ ФРЕЙМА: " + pkg + " · " + str(len(classes[pkg])) + " · " + ", ".join(classes[pkg][:5]))
    for pkg in sorted(external, key=lambda p: -len(external[p]))[:15]:
        print("БИБЛИОТЕКА: " + pkg + " · тестов " + str(len(external[pkg])) + " · например " + external[pkg][0])
    kind, packages, sample = core_decide(write="--write" in args)
    print("ЯДРО: " + kind + (" " + ", ".join(packages) if packages else "") + " · образец " + sample)
    print("ЗАПИСАНО: " + (PROJECT_FILE.as_posix() if "--write" in args or "--set" in args else "нет (--write - записать в PROJECT.md)"))
    return say({"core": kind, "packages": packages, "sample": sample}, 0)


def valid_args(command, args):
    """Отсеять лишние флаги и неполные пары до создания файлов или правки сборки."""
    if command == "java":
        return args in ([], ["--dry-run"])
    if command in ("rest-config", "base"):
        return not args
    if command == "core":
        return (args in ([], ["--write"]) or len(args) >= 2 and args[0] == "--set"
                and all(a.strip() and not a.startswith("--") for a in args[1:]))
    if command == "check":
        return bool(args) and not any(a.startswith("--") for a in args)
    options = {
        "test": {"--flow", "--method", "--env", "--style", "--logic", "--steps", "--plan"},
        "flow": {"--implements"},
        "properties": {"--keys", "--from-old"},
        "env-config": {"--tech"},
        "packages": {"--root", "--style"},
    }
    if command not in options:
        return False
    if command in ("test", "flow", "properties"):
        if not args or not args[0].strip() or args[0].startswith("--"):
            return False
        args = args[1:]
    seen = set()
    while args:
        flag = args[0]
        if flag in seen or flag not in options[command]:
            return False
        seen.add(flag)
        values = option(args, flag, many=True)
        if not values or any(not v.strip() for v in values):
            return False
        if flag not in ("--steps", "--keys", "--tech") and len(values) != 1:
            return False
        args = args[len(values)+1:]
    return True


def main(args):
    if not args or not valid_args(args[0], args[1:]):
        print("Использование: scaffold.py test|flow|properties|check|packages|base|env-config|java|rest-config|core"
              " (аргументы команд - в начале файла). Для просмотра версии Java используй java --dry-run")
        return 2
    if args and args[0] == "core":
        return cmd_core(args[1:])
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
    if args and args[0] == "base":
        return cmd_base()
    if args and args[0] == "env-config":
        return cmd_env_config(args[1:])
    if args and args[0] == "java":
        return cmd_java(args[1:])
    if args and args[0] == "rest-config":
        name, line = rest_config()
        print(line)
        return say({"rest_config": name}, 0)
    return 2


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv[1:]))

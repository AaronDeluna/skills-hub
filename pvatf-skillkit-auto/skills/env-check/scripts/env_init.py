#!/usr/bin/env python3
"""
Каркас нового проекта автотестов (скилл env-check, режим init). Запуск из пустого корня проекта:

  python3 <каталог скилла>/scripts/env_init.py defaults
      - значения по умолчанию: groupId, artifactId, пакет (из имени каталога)
  python3 <каталог скилла>/scripts/env_init.py create --group <groupId> --artifact <artifactId> --package <пакет>
      - pom.xml (координаты, Java 17, UTF-8), пакеты src/test/java/<пакет>/{config,data,tests,utils} + flow и steps
        (стиль flow) или steps и steps/base (стиль steps) - scaffold.make_packages, src/test/resources,
        .gigacode/data/autotest/ENV-INIT.md - список созданного

Зависимости фрейма, плагины, класс конфигурации окружения, perfeccionista.properties и базовый
тест-класс скрипт НЕ пишет: их имена берутся только из документации (дальше - режим setup).
Код выхода: 0 - создано, 1 - проект уже есть (файл сборки найден) или значения неверные, 2 - неверный запуск.
Python 3.8+, только стандартная библиотека.
"""
import re
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent / "helpers"))  # модули скилла
import scaffold  # noqa: E402 - копия shared/scripts: стандартные пакеты проекта

TEMPLATES_DIR = Path(__file__).resolve().parent / "templates"


def template_text(name):
    """Текст шаблона из scripts/templates/. Нет файла - набор поставлен не целиком: код 2."""
    path = TEMPLATES_DIR / name
    if not path.is_file():
        print("НЕТ ШАБЛОНА: " + str(path) + " - набор поставлен не целиком, скопируй папку набора в .gigacode/ заново")
        sys.exit(2)
    return path.read_text(encoding="utf-8")


OUT = Path(".gigacode") / "data" / "autotest" / "ENV-INIT.md"
BUILD = ["pom.xml", "build.gradle", "build.gradle.kts"]
GROUP = re.compile(r"[a-z][a-z0-9_]*(\.[a-z][a-z0-9_]*)+")
ARTIFACT = re.compile(r"[a-z][a-z0-9\-]*")
PACKAGE = re.compile(r"[a-z][a-z0-9_]*(\.[a-z][a-z0-9_]*)*")

POM = template_text("pom.xml.tmpl")  # scripts/templates/pom.xml.tmpl


def defaults():
    name = re.sub(r"[^a-z0-9]+", "-", Path(".").resolve().name.lower()).strip("-") or "autotests"
    if not name[0].isalpha():
        name = "at-" + name
    group = "ru.sber." + (re.sub(r"[^a-z0-9]", "", name) or "autotests")
    package = scaffold.root_from(name)  # корень пакетов = ru.sber.<artifactId>; пакеты создаёт scaffold.make_packages (правило 13)
    return group, name, package


def option(args, name):
    return args[args.index(name) + 1] if name in args and args.index(name) + 1 < len(args) else ""


def main(args):
    flags, values = args[1::2], args[2::2]
    if args != ["defaults"] and (args[:1] != ["create"] or len(flags) != len(values)
            or len(flags) != len(set(flags)) or set(flags) - {"--group", "--artifact", "--style", "--package"}
            or any(not v.strip() or v.startswith("--") for v in values)):
        print("Использование: env_init.py defaults | create --group <groupId> --artifact <artifactId> --style <steps | flow>")
        return 2
    existing = [b for b in BUILD if Path(b).is_file()]
    if existing:
        print("ПРОЕКТ УЖЕ ЕСТЬ: " + ", ".join(existing) + " - каркас не создаю, нужен режим setup")
        return 1
    group, artifact, package = defaults()
    if args[0] == "defaults":
        print("ПО УМОЛЧАНИЮ: groupId " + group + " · artifactId " + artifact + " · корень пакетов " + package + " · стиль шагов steps")
        return 0
    group = option(args, "--group") or group
    artifact = option(args, "--artifact") or artifact
    package = scaffold.root_from(artifact)  # корень пакетов всегда ru.sber.<artifactId> (правило 13), не спрашивается
    style = option(args, "--style") or "steps"
    bad = [n + " «" + v + "»" for n, v, rx in (("groupId", group, GROUP), ("artifactId", artifact, ARTIFACT),
                                                ("пакет", package, PACKAGE)) if not rx.fullmatch(v)]
    if option(args, "--package") and option(args, "--package") != package:
        bad.append("--package «" + option(args, "--package") + "» (корень пакетов - всегда " + package + " из artifactId, флаг не нужен)")
    if style not in ("steps", "flow"):
        bad.append("стиль шагов «" + style + "» (steps или flow)")
    if bad:
        print("НЕВЕРНО: " + ", ".join(bad) + " - groupId вида ru.sber.demo, artifactId вида demo-tests, пакет вида ru.sber.demo.tests")
        return 1
    created = []
    Path("pom.xml").write_text(POM.format(group=group, artifact=artifact), encoding="utf-8")
    created.append("pom.xml")
    if not Path("src/test/resources").is_dir():
        Path("src/test/resources").mkdir(parents=True)
        created.append("src/test/resources/")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("# Каркас проекта\n\n- Дата: " + datetime.now().strftime("%Y-%m-%d %H:%M")
                   + "\n- groupId: " + group + "\n- artifactId: " + artifact + "\n- Корень пакетов: " + package
                   + "\n- Пакет тестов: " + package + ".tests" + "\n- Стиль шагов: " + style
                   + "\n\n## Создано\n\n" + "\n".join("- " + c for c in created) + "\n", encoding="utf-8")
    project = Path(".gigacode") / "data" / "PROJECT.md"  # общее решение для всех тестов проекта (читает tc_plan.py)
    if not project.is_file():
        project.write_text("# Проект автотестов\n\nОбщие решения для всех тестов этого проекта. Их читают скрипты набора при каждом тесте.\n"
                           "Файл не удалять. Каталоги .gigacode/data/autotest/<ключ>/ - рабочие файлы одного теста, их можно удалить.\n\n"
                           "- Стиль шагов: " + style + "\n", encoding="utf-8")
    created += scaffold.make_packages(package, style)  # config, data, tests, utils + flow/steps по стилю (правило 13)
    env_out, _ = scaffold.env_config(set())  # ApiEnvironmentConfiguration с базовыми сервисами
    created += [line[len("СОЗДАН: "):].split(" - ")[0] for line in env_out if line.startswith("СОЗДАН: ")]
    base, made, error = scaffold.base_class()  # BaseTest с аннотациями фрейма (MR-46)
    if made:
        created.append(base)
    elif error:
        print("БАЗОВЫЙ КЛАСС: " + error + " - после строк ЗАПОЛНИ: import запусти scaffold.py base")
    for item in created:
        print("СОЗДАНО: " + item)
    print("КОРЕНЬ ПАКЕТОВ: " + package + " · тесты " + package + ".tests · стиль шагов " + style)
    print("ДАЛЬШЕ: режим setup - зависимости фрейма, строки ЗАПОЛНИ: import - по конспекту."
          + (" После заполнения импортов повтори scaffold.py base." if error else " Базовый класс: " + base))
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv[1:]))

#!/usr/bin/env python3
"""Общее для плана автотеста: ENV.json, окружение под технологии ТК, таблицы. Команды - tc_plan.py."""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tc_common as tcc  # noqa: E402
import frame_versions  # noqa: E402 - копия shared/scripts


SKILLS = Path(__file__).resolve().parent.parent.parent


def command(path):
    """Команда запуска скрипта с путём от корня проекта (иначе абсолютным): модель не угадывает каталог скрипта."""
    try:
        shown = Path(path).resolve().relative_to(Path(".").resolve())
    except ValueError:
        shown = Path(path).resolve()
    return "python3 " + str(shown).replace("\\", "/")

SELF = command(Path(__file__).with_name("tc_plan.py"))
GROUP_REF = {"integration": "tech-integration.md", "db": "tech-db.md", "kafka": "tech-kafka.md", "ui": "tech-ui.md",
             "mobile": "tech-mobile.md", "logs_metrics": "tech-logs-metrics.md", "tools": "tech-tools.md", "other": "tech-other.md"}
CLASS_HINTS = [("integration", r"RestService|WebSocketService|GrpcService|GraphQl|restClient\("),
               ("db", r"DatabaseService|OpenSearchService|dataBaseClient\("),
               ("kafka", r"KafkaService|producerClient\(|consumerClient\("),
               ("ui", r"@Page\b|PlaywrightPage|SelenidePage|extends \w*Page\b|@PageElement"),
               ("mobile", r"AndroidPage|IosPage|AndroidElement|IosElement"),
               ("logs_metrics", r"AuditFlow|JournalFlow|MetricsFlow|PvmAbyss|AuditService|JournalService"),
               ("tools", r"FixtureService|ContainerService|SberMockService|TogglerService|LauncherService|DataConverterService|OpenShift"),
               ("other", r"ValueService|SessionOpen|runInvocation")]
TRANSLIT = dict(zip("абвгдеёжзийклмнопрстуфхцчшщъыьэюя",
                    ["a", "b", "v", "g", "d", "e", "e", "zh", "z", "i", "y", "k", "l", "m", "n", "o", "p", "r", "s", "t", "u", "f",
                     "h", "ts", "ch", "sh", "sch", "", "y", "", "e", "yu", "ya"]))
JAVA_NAME = re.compile(r"[A-Z][A-Za-z0-9]*")
JAVA_PACKAGE = re.compile(r"[a-z][a-z0-9_]*(\.[a-z][a-z0-9_]*)*")
FILL = "ЗАПОЛНИТЬ"  # клетка, которую дописывает модель по references/design-rules.md
IMPL = "14а. Реализация по G"  # текст плана: что делает G, как на фрейме, почему так - генератор пишет по нему
IMPL_FIELDS = ("Что делает", "Где", "Как на фрейме", "Почему так", "Чего не делать")
FILE_ACTIONS = ("создать", "дополнить", "не трогать", "скрипт", "pvatf-kit-env-check")
CHECK_KINDS = ("равно", "не равно", "содержит", "ключ есть", "ключа нет", "не пусто", "пусто", "статус", "больше", "меньше",
               "в диапазоне", "по шаблону", "ожидание", "проверено в шаге")
# Окружение под ТК (раздел 8 плана): метка -> слова, которые ищутся в файлах сборки (подсказка, не имя артефакта:
# имя модуля берётся только из документации, его ставит pvatf-kit-env-check в режиме setup). Пустой список - модуль не ищется.
# слова ищутся в artifactId зависимостей фрейма (frame_versions.framework_artifacts); модуль REST фрейма - api
BUILD_WORDS = {"rest": ["rest", "api"], "grpc": ["grpc"], "graphql": ["graphql"], "websocket": ["websocket"],
               "db": ["database", "datasource", "jdbc"], "opensearch": ["opensearch", "elastic"], "kafka": ["kafka"],
               "ui": ["playwright", "selenide"], "mobile": ["appium", "mobile"], "audit": ["audit"], "journals": ["journal"],
               "abyss": ["abyss"], "metrics": ["metric"], "sup": ["sup-", "-sup"], "fixtures": ["fixture"], "timeouts": [],
               "testcontainers": ["testcontainers"], "sbermock": ["sbermock"], "openshift": ["openshift", "kubernetes"],
               "dataconverter": ["converter"], "toggler": ["toggler"], "launcher": ["launcher"], "sessions": ["session"],
               "value": [], "invocation": ["invocation"]}
# маркер, который прямо называет технологию (EXPLICIT); остальные маркеры - по смыслу шага (IMPLIED)
EXPLICIT = {"kafka", "кафк", "grpc", "graphql", "websocket", "opensearch", "elastic", "datasource", "sql", "select", "insert",
            "update", "delete from", "postgres", "oracle", "appium", "android", "ios", "selenide", "playwright", "fixture",
            "testcontainers", "sbermock", "openshift", "kubernetes", "toggler", "launcher", "thanos", "victoria",
            "pvm-abyss", "abyss", "valueservice", "invocation", "rest", "http", "post", "get", "put", "patch", "delete",
            "/api/", "аудит", "ефс", "ппрб", "суп", "dataconverter"}
LABEL_TECH = {label: tech for _, techs in tcc.GROUPS for tech, label, _ in techs}
ASYNC_GROUPS = {"kafka", "logs_metrics", "ui", "mobile"}


def env_needs(tc, rows, env):
    """-> строки раздела 8: (технология, метка, статус, шаги, слова, в сборке)."""
    needs = {}
    for r in rows:
        if r["label"] in ("-", ""):
            continue
        markers = {m.strip() for m in r["why"].split(",")}
        status = "EXPLICIT" if markers & EXPLICIT and not r["why"].startswith("унаследовано") else "IMPLIED"
        item = needs.setdefault(r["label"], {"tech": r["tech"], "status": status, "steps": []})
        item["steps"].append(r["id"])
        if status == "EXPLICIT":
            item["status"] = "EXPLICIT"
    for label in [l.strip() for l in tc["fields"].get("Технологии источника", "").split(",") if l.strip() not in ("", "-")]:
        item = needs.setdefault(label, {"tech": LABEL_TECH.get(label, label), "status": "EXPLICIT", "steps": []})
        item["status"] = "EXPLICIT"
        item["steps"].append("импорт")
    groups = {r["group"] for r in rows}
    if groups & ASYNC_GROUPS and "timeouts" not in needs:
        needs["timeouts"] = {"tech": "Сервис для работы с Таймаутами", "status": "RECOMMENDED", "steps": ["ожидание асинхронного результата"]}
    if (any(r["type"] == "SETUP" for r in rows) or tc["fields"].get("Предусловия", "-") not in ("", "-")) and "fixtures" not in needs:
        needs["fixtures"] = {"tech": "Сервис для работы с Fixtures", "status": "RECOMMENDED", "steps": ["предусловия"]}
    build = ""
    for name in env.get("project", {}).get("build_files", []):
        try:
            build += Path(name).read_text(encoding="utf-8", errors="replace") + "\n"
        except OSError:
            pass
    has_build = bool(build.strip())  # нет файлов сборки -> «-»; сборка без модулей фрейма -> «нет»
    build = frame_versions.framework_artifacts(build)
    out = []
    for label, item in needs.items():
        words = BUILD_WORDS.get(label, [])
        if not words or not has_build:
            present = "-"
        else:
            hit = [w for w in words if w in build]
            present = "да (" + hit[0] + ")" if hit else "нет"
        out.append((item["tech"], label, item["status"], ", ".join(item["steps"]), ", ".join(words) or "-", present))
    order = {"EXPLICIT": 0, "IMPLIED": 1, "RECOMMENDED": 2}
    return sorted(out, key=lambda o: (order[o[2]], o[1]))


def esc(value):
    return str(value).replace("|", "\\|").replace("\n", "<br>") or "-"


def load_env():
    try:
        return json.loads((tcc.pp.env_dir() / "ENV.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}

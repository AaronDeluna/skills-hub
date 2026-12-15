#!/usr/bin/env python3
"""
Где лежат рабочие файлы набора PVATF. Общий модуль (копия из shared/scripts).

Два режима, выбираются по файлу openspec/config.yaml в корне проекта:
- OpenSpec: всё по работе - в каталоге изменения openspec/changes/<имя>/:
  артефакты (proposal.md, design.md, tasks.md, tc/) и рабочие файлы скиллов (outputs/).
  План автотеста - это design.md своего изменения.
  Общее для проекта (конспект документации, паспорт окружения ENV.json, очередь ТК) -
  в openspec/pvatf/.
- Обычный (файла нет): всё в .gigacode/data/, как в pvatf-skillkit.

Изменение ищется по ключам .openspec.yaml: x-pvatf-kind (вид) и x-pvatf-tc / x-pvatf-object
(объект). Нет нужного изменения - создаётся (каталог и .openspec.yaml; CLI не нужен).
Python 3.8+, только стандартная библиотека.
"""
import re
from datetime import date
from pathlib import Path

OPENSPEC = Path("openspec")
LEGACY = Path(".gigacode") / "data"
SCHEMA = "pvatf-autotests"  # одна схема на все виды работ
CLASS = "autotest-class"  # изменение на весь старый тест-класс; тест класса - каталог tests/<ключ>/ внутри него
TESTS_HEAD = "| № | Метод | Ключ | Вид | Состояние |"


def on():
    """Режим OpenSpec: в корне проекта есть openspec/config.yaml."""
    return (OPENSPEC / "config.yaml").is_file()


def root():
    """Общий каталог проекта: конспект документации doc-notes/."""
    return OPENSPEC / "pvatf" if on() else LEGACY


def env_dir():
    """ENV.json, ENV-INIT.md, ENV-SETUP.md, release-notes.md, QUEUE.md, pvatf-kit-env-update/."""
    return OPENSPEC / "pvatf" / "env" if on() else LEGACY / "autotest"


OLD_KINDS = {"de-pvatf-autotest-review": "pvatf-kit-autotest-review"}  # вид работы до 0.5.0 -> вид сейчас


def meta(folder):
    """Ключи .openspec.yaml изменения. Вид работы из версии набора до 0.5.0 переписывает в файле на новый."""
    result = {}
    meta_file = Path(folder) / ".openspec.yaml"
    try:
        text = meta_file.read_text(encoding="utf-8")
    except OSError:
        return result
    for old, new in OLD_KINDS.items():
        if re.search(r'(?m)^x-pvatf-kind:\s*"?' + re.escape(old) + r'"?\s*$', text):
            text = re.sub(r'(?m)^x-pvatf-kind:.*$', 'x-pvatf-kind: "' + new + '"', text)
            meta_file.write_text(text, encoding="utf-8")
    for line in text.splitlines():
        m = re.match(r"^([\w-]+):\s*(.*?)\s*$", line)
        if m:
            result[m.group(1)] = m.group(2).strip("\"'")
    return result


def changes(kind=None):
    """Активные изменения набора (не архив): [(каталог, meta)], по имени. Вид autotest - вместе с тестами классов."""
    if kind == "autotest":
        return with_tests(changes())
    base = OPENSPEC / "changes"
    result = []
    for folder in sorted(base.iterdir()) if base.is_dir() else []:
        if folder.name == "archive" or not folder.is_dir():
            continue
        m = meta(folder)
        if m.get("x-pvatf-kind") and (kind is None or m["x-pvatf-kind"] == kind):
            result.append((folder, m))
    return result


def archived(kind=None):
    """Изменения набора в openspec/changes/archive/: [(каталог, meta)], по имени (новые - последними).
    Вид autotest - вместе с тестами классов."""
    if kind == "autotest":
        return with_tests(archived())
    base = OPENSPEC / "changes" / "archive"
    result = []
    for folder in sorted(base.iterdir()) if base.is_dir() else []:
        m = meta(folder) if folder.is_dir() else {}
        if m.get("x-pvatf-kind") and (kind is None or m["x-pvatf-kind"] == kind):
            result.append((folder, m))
    return result


def with_tests(found):
    """К изменениям «автотест» - тесты внутри изменений «весь класс» (tests/<ключ>/)."""
    result = [x for x in found if x[1].get("x-pvatf-kind") == "autotest"]
    for folder, m in found:
        if m.get("x-pvatf-kind") == CLASS:
            base = folder / "tests"
            units = sorted(p for p in base.iterdir() if p.is_dir()) if base.is_dir() else []
            result += [(u, meta(u)) for u in units if meta(u).get("x-pvatf-kind") == "autotest"]
    return result


def same(a, b):
    return str(a).replace("\\", "/").strip("./").lower() == str(b).replace("\\", "/").strip("./").lower()


def find_change(kind, obj=None):
    for folder, m in changes(kind):
        if obj is None or same(m.get("x-pvatf-tc") or m.get("x-pvatf-object", "-"), obj):
            return folder
    return None


def change_name(kind, obj, task=""):
    if kind in ("pvatf-kit-autotest-review", CLASS):
        obj = Path(obj).stem
    slug = re.sub(r"[^a-z0-9]+", "-", str(obj).lower()).strip("-")
    if not slug and str(obj).strip() not in ("", "-"):
        # объект без латиницы и цифр («тест один») - короткий хэш, иначе разные объекты получат одно имя
        slug = __import__("hashlib").sha256(str(obj).encode("utf-8")).hexdigest()[:8]
    return "-".join(p for p in (task.lower(), kind, "" if slug in ("", "-") else slug) if p)


def ensure_change(kind, obj="-", task=""):
    """Каталог изменения вида kind для объекта obj; нет - создаётся."""
    found = find_change(kind, None if obj in ("-", None) and kind != "autotest" else obj)
    if found:
        return found
    folder = OPENSPEC / "changes" / change_name(kind, obj, task)
    if meta(folder):  # имя занято другой работой: классы с одним именем из разных пакетов
        folder = folder.with_name(folder.name + "-" + __import__("hashlib").sha256(str(obj).encode("utf-8")).hexdigest()[:6])
    return new_folder(folder, kind, obj)


def new_folder(folder, kind, obj):
    folder.mkdir(parents=True, exist_ok=True)
    lines = ["schema: " + SCHEMA, "created: " + date.today().isoformat(),
             "skip_specs: true", 'x-pvatf-kind: "' + kind + '"']
    lines.append(('x-pvatf-tc: "' if kind == "autotest" else 'x-pvatf-object: "') + str(obj).replace('"', "") + '"')
    (folder / ".openspec.yaml").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return folder


# ---------- весь старый тест-класс ----------

def work_name(folder):
    """Имя работы для команд: имя изменения или «<изменение>/tests/<ключ>» у теста класса."""
    folder = Path(folder)
    return folder.parent.parent.name + "/tests/" + folder.name if in_class(folder) else folder.name


def in_class(folder):
    """Каталог - тест внутри изменения «весь класс»."""
    folder = Path(folder)
    return folder.parent.name == "tests" and meta(folder.parent.parent).get("x-pvatf-kind") == CLASS


def class_of(key):
    """Изменение «весь класс», в котором лежит тест этого ключа, или None."""
    folder = find_change("autotest", key) if on() else None
    return folder.parent.parent if folder and in_class(folder) else None


def class_tests(root):
    """Тесты изменения «весь класс» по порядку старого файла (outputs/TESTS.md): [dict(n, method, key, mark, state)]."""
    rows = []
    try:
        text = (Path(root) / "outputs" / "TESTS.md").read_text(encoding="utf-8")
    except OSError:
        return rows
    for line in text.splitlines():
        cells = [c.strip() for c in line.strip().split("|")[1:-1]]
        if len(cells) == 5 and cells[0].isdigit():
            rows.append(dict(zip(("n", "method", "key", "mark", "state"), cells)))
    return rows


def peers(key, earlier=False):
    """Ключи других тестов того же класса (без исключённых). earlier - только те, что стоят раньше."""
    root = class_of(key)
    rows = class_tests(root) if root else []
    place = next((i for i, r in enumerate(rows) if r["key"] == key), len(rows))
    return [r["key"] for i, r in enumerate(rows) if r["key"] not in ("-", key) and not r["state"].startswith("исключён")
            and (i < place or not earlier)]


# ---------- автотест по ТК ----------

def autotest_dir(key, create=True):
    """Рабочие файлы автотеста по ТК: TC.md, TC-CHECK.md, ENV-TC.md, fragments/, CHECK.md."""
    if not on():
        return LEGACY / "autotest" / key
    folder = ensure_change("autotest", key) if create else find_change("autotest", key)
    return (folder or OPENSPEC / "changes" / change_name("autotest", key)) / "outputs"


def plan_file(key, create=True):
    """План автотеста: design.md изменения (OpenSpec) или PLAN.md (обычный режим)."""
    if not on():
        return LEGACY / "autotest" / key / "PLAN.md"
    return autotest_dir(key, create).parent / "design.md"


def autotest_keys():
    """Ключи ТК, у которых есть TC.md."""
    if not on():
        base = LEGACY / "autotest"
        return sorted(p.parent.name for p in base.glob("*/TC.md")) if base.is_dir() else []
    return sorted(m.get("x-pvatf-tc", "") for f, m in changes("autotest") if (f / "outputs" / "TC.md").is_file())


def next_no_tc_key():
    """Следующий свободный служебный ключ работы без ТК: NOTC-<n> (среди активных, архивных и обычных работ)."""
    used = list(autotest_keys())
    if on():
        used += [m.get("x-pvatf-tc", "") for f, m in changes("autotest")]
        used += [m.get("x-pvatf-tc", "") for f, m in archived("autotest")]
    numbers = [int(k.split("-")[1]) for k in used if re.fullmatch(r"NOTC-[0-9]+", k or "")]
    return "NOTC-" + str(max(numbers, default=0) + 1)


def plan_files():
    """Все планы автотестов: [(ключ, путь)]."""
    if not on():
        base = LEGACY / "autotest"
        return [(p.parent.name, p) for p in sorted(base.glob("*/PLAN.md"))] if base.is_dir() else []
    return [(m.get("x-pvatf-tc", ""), f / "design.md") for f, m in changes("autotest") if (f / "design.md").is_file()]


# ---------- другие виды ----------

def _change(kind, create, obj="-"):
    found = ensure_change(kind, obj) if create else find_change(kind, None if obj == "-" else obj)
    return found or OPENSPEC / "changes" / change_name(kind, obj)


def legacy_review_base():
    """Папка ревью автотестов без OpenSpec. Папку из версии набора до 0.5.0 переименовывает."""
    base = LEGACY / "pvatf-kit-autotest-review"
    for old in OLD_KINDS:
        if (LEGACY / old).is_dir() and not base.exists():
            (LEGACY / old).rename(base)
    return base


def review_dir(test_file, create=True):
    """Рабочие файлы ревью автотеста: REVIEW-PLAN.md, REVIEW.md, копии."""
    if not on():
        legacy_review_base()
        return LEGACY / "pvatf-kit-autotest-review" / Path(test_file).stem
    return _change("pvatf-kit-autotest-review", create, str(test_file).replace("\\", "/")) / "outputs"


def kind_dir(kind, legacy, create=True):
    """Рабочие файлы вида без объекта (deps-review, markup)."""
    return _change(kind, create) / "outputs" if on() else LEGACY / legacy


def review_plans():
    """Все планы ревью автотестов (REVIEW-PLAN.md)."""
    if not on():
        base = legacy_review_base()
        return sorted(base.glob("*/REVIEW-PLAN.md")) if base.is_dir() else []
    return [f / "outputs" / "REVIEW-PLAN.md" for f, m in changes("pvatf-kit-autotest-review") if (f / "outputs" / "REVIEW-PLAN.md").is_file()]

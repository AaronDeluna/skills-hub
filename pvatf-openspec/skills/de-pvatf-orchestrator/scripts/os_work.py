#!/usr/bin/env python3
"""
Изменения OpenSpec для работ набора PVATF (пакет pvatf-openspec). Запуск из корня проекта
(в нём есть openspec/config.yaml):

  python3 <скилл>/scripts/os_work.py new <вид> [<объект>] [--task <код задачи>]  - создать изменение
  python3 <скилл>/scripts/os_work.py proposal <имя изменения>                     - proposal.md
  python3 <скилл>/scripts/os_work.py design <имя изменения>                       - design.md
  python3 <скилл>/scripts/os_work.py tasks <имя изменения>                        - tasks.md
  python3 <скилл>/scripts/os_work.py sync <имя изменения>                         - чекбоксы tasks.md по статусам
  python3 <скилл>/scripts/os_work.py next [<имя изменения>]                      - что делать дальше
  python3 <скилл>/scripts/os_work.py steps-ok <имя изменения>                     - человек подтвердил шаги из лога или кода
  python3 <скилл>/scripts/os_work.py approve <имя изменения>                      - человек подтвердил план и задачи
  python3 <скилл>/scripts/os_work.py skip <имя изменения> <метод> "<слова>"       - весь класс: человек исключил тест
  python3 <скилл>/scripts/os_work.py archive <имя изменения>                      - убрать служебные файлы и openspec archive

Виды (x-pvatf-kind) и объект:
  autotest <файл> --all    - все тесты старого класса (.java .kt) одним изменением: вид autotest-class, os_class.py
  autotest <ключ ТК>       - автотест по ТК: схема pvatf-autotests, артефакты пишет os_artifacts.py
  tc-check <ключ ТК>       - только проверка ТК: то же изменение autotest, остановка после артефакта tc
  env-setup [-]            - проверка и настройка окружения проекта
  frame-update [<версия>]  - обновление версии фрейма (по умолчанию - самая новая из release notes)
  migration [-]            - миграция на фрейм: design.md изменения - это карта миграции
  de-pvatf-autotest-review <файл>   - ревью и оптимизация автотеста
  markup [<каталог>]       - разметка тестов (аннотации Allure, TmsLink и т.п.)
  deps-review [-]          - ревью управления зависимостями

Раскладка: openspec/changes/<имя>/ - proposal.md, design.md, tasks.md, outputs/ (рабочие
файлы скиллов). Общее для проекта - openspec/pvatf/ (конспект документации, ENV.json).
Модель артефакты руками не пишет. Код выхода: 0 - выполнено, 1 - нужно действие (строки
НУЖНО), 2 - неверный запуск или нет изменения. Python 3.8+, только стандартная библиотека.
"""
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pvatf_paths as pp  # noqa: E402 - копия shared/scripts
import code_source as cs  # noqa: E402 - копия shared/scripts

SKILLS = Path(__file__).resolve().parent.parent.parent
TIMEOUT = 600
KEY = re.compile(r"^[A-Z][A-Z0-9_]*-T?\d+$")
OA = "de-pvatf-autotest-plan", "os_artifacts.py"
KINDS = {
    "autotest": "Автотест по тест-кейсу",
    "autotest-class": "Весь старый тест-класс",  # создаёт new autotest <файл> --all
    "tc-check": "Проверка тест-кейса по правилам TC-n",
    "env-setup": "Проверка и настройка окружения проекта автотестов",
    "frame-update": "Обновление версии фрейма до самой новой из release notes",
    "migration": "Миграция проекта автотестов на фрейм PVATF",
    "de-pvatf-autotest-review": "Ревью и оптимизация автотеста",
    "markup": "Разметка тестов по правилам markup-rules",
    "deps-review": "Ревью управления зависимостями проекта",
}


AUTOTESTS = ("autotest", pp.CLASS)


def out(*lines):
    sys.stdout.buffer.write(("\n".join(str(l) for l in lines) + "\n").encode("utf-8"))


def read(path):
    try:
        return Path(path).read_text(encoding="utf-8")
    except OSError:
        return ""


def rel(path):
    try:
        return str(Path(path).resolve().relative_to(Path.cwd().resolve())).replace("\\", "/")
    except ValueError:
        return str(path).replace("\\", "/")


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return rel(path)


def openspec(args):
    exe = shutil.which("openspec")
    if not exe:
        return None
    try:
        r = subprocess.run([exe] + args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=120)
    except (OSError, subprocess.TimeoutExpired) as error:
        return 1, str(error)
    return r.returncode, r.stdout.decode("utf-8", "replace")


def as_json(res):
    if not res or res[0] != 0 or "{" not in res[1]:
        return None
    try:
        return json.loads(res[1][res[1].index("{"):])
    except ValueError:
        return None


def run(skill, script, args):
    try:
        r = subprocess.run([sys.executable, str(SKILLS / skill / "scripts" / script)] + args,
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=TIMEOUT)
    except (OSError, subprocess.TimeoutExpired) as error:
        return 2, str(error)
    return r.returncode, r.stdout.decode("utf-8", "replace")


def relay(skill_script, args):
    code, text = run(skill_script[0], skill_script[1], args)
    if text.strip():
        out(text.rstrip())
    return code


def kit(module):
    """Модуль скилла de-pvatf-autotest-plan."""
    sys.path.insert(0, str(SKILLS / "de-pvatf-autotest-plan" / "scripts"))
    return __import__(module)


def table(text, title):
    sect = re.search(r"(?ms)^## " + re.escape(title) + r"[^\n]*\n(.*?)(?=^## |\Z)", text)
    rows = []
    for line in (sect.group(1) if sect else "").splitlines():
        if line.startswith("|"):
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if not set("".join(cells)) <= set("-: "):
                rows.append(cells)
    return rows[1:] if rows else []


def front(text):
    head = re.search(r"(?s)^---\n(.*?)\n---", text)
    return dict((k.strip(), v.strip()) for k, v in
                (l.split(":", 1) for l in (head.group(1) if head else "").splitlines() if ":" in l))


# ---------- new / proposal ----------

def cmd_new(args):
    task = ""
    if "--task" in args:
        i = args.index("--task")
        task = args[i + 1] if i + 1 < len(args) else ""
        args = args[:i] + args[i + 2:]
    kind = args[0] if args else ""
    obj = args[1] if len(args) > 1 else "-"
    if kind not in KINDS or kind == pp.CLASS:
        out("Использование: os_work.py new <вид> [<объект>] [--task <код>]; виды: " + ", ".join(KINDS))
        return 2
    if not pp.on():
        out("НЕТ OPENSPEC: в корне нет openspec/config.yaml - установите по INSTALL.md пакета")
        return 2
    stop = no_agents()
    if stop:
        out(*stop)
        return 1
    if kind == "autotest":
        stop = foreign_project()
        if stop:
            out(*stop)
            return 1
    if kind in ("autotest", "tc-check"):
        key = option(args, "--key")
        if kind == "autotest" and obj == "--no-tc":
            obj = pp.next_no_tc_key()  # ТК ещё не заведён: служебный ключ, @TmsLink в тест не ставится
            root = pp.ensure_change("autotest", obj, task)
            out("ИЗМЕНЕНИЕ: " + root.name, "ВИД: autotest", "ТК НЕТ: служебный ключ " + obj,
                "ДАЛЬШЕ: " + NO_TC_FILE.replace("<ключ>", obj), "ФАЙЛ: " + rel(root / ".openspec.yaml"))
            return 0
        base, _, method = obj.partition("#")
        if kind == "autotest" and cs.is_code(base) and Path(base).is_file():  # «файл#метод» - один тест класса
            whole = pp.find_change(pp.CLASS, Path(base).as_posix())
            mine = whole and (not method or any(r["method"] == method and r["key"] != "-" for r in pp.class_tests(whole)))
            if mine or (not method and "--all" in args and len(cs.tests(base)) != 1):
                root = kit("os_class").create(base, task)
                if root is None:
                    return 1
                out("ИЗМЕНЕНИЕ: " + root.name, "ВИД: " + pp.CLASS)
                return 0
        if Path(base).exists():
            obj, code = from_source(kind, obj, key, "--no-tc" in args, option(args, "--class"), option(args, "--name"))
            if code:
                return code
        if not KEY.match(obj):
            out("НУЖНО: ключ ТК вида ABC-T123 - спроси человека одной строкой: «Ключ ТК? Дайте ключ вида CODE-T123 или"
                " ответьте «ТК нет»»; ответ «ТК нет» -> os_work.py new autotest <файл источника> --no-tc")
            return 2
        root = pp.find_change("autotest", obj) or pp.ensure_change("autotest", obj, task)
        if kind == "tc-check" and "x-pvatf-stop" not in pp.meta(root) and not (root / "design.md").is_file():
            (root / ".openspec.yaml").write_text(read(root / ".openspec.yaml") + 'x-pvatf-stop: "tc"\n', encoding="utf-8")
        if kind == "autotest" and "x-pvatf-stop" in pp.meta(root):  # после «проверь ТК» человек просит автотест
            (root / ".openspec.yaml").write_text(re.sub(r"(?m)^x-pvatf-stop:.*\n?", "", read(root / ".openspec.yaml")),
                                                 encoding="utf-8")
        top = root.parent.parent if pp.in_class(root) else root  # тест из класса - продолжается всё изменение
        out("ИЗМЕНЕНИЕ: " + top.name, "ВИД: " + kind, "ФАЙЛ: " + rel(top / ".openspec.yaml"))
        return 0
    if kind == "de-pvatf-autotest-review" and not Path(obj).is_file():
        out("НУЖНО: путь к тест-классу (.java) от корня проекта")
        return 2
    obj = obj.replace("\\", "/")
    root = pp.find_change(kind, None if obj == "-" else obj) or pp.ensure_change(kind, obj, task)
    out("ИЗМЕНЕНИЕ: " + root.name, "ВИД: " + kind, "ФАЙЛ: " + rel(root / ".openspec.yaml"))
    return 0


NO_TC_FILE = ("спроси файл источника, если его нет в просьбе (лог, Allure). Старый тест (.java .kt) ->"
              " tc_convert.py <файл>#<метод> --key <ключ>: имя класса и метода - из файла, человека не спрашивай."
              " Лог или Allure -> спроси имя тест-класса, потом tc_convert.py <файл> --key <ключ> --class <Имя>Test")


def option(args, name):
    return args[args.index(name) + 1] if name in args and args.index(name) + 1 < len(args) else ""


def foreign_project():
    """Проект с тестами не на фрейме PVATF - строки вывода, иначе None."""
    import next_action  # тот же каталог scripts/
    found = next_action.foreign_tests()
    return ("ДЕЙСТВИЕ: нужна миграция", "ПОЧЕМУ: " + next_action.foreign_why(found)) if found else None


def source_hash(source):
    """Отпечаток файла источника без «#метод»; каталог (Allure) - пусто."""
    path = Path(source.split("#", 1)[0])
    return file_hash(path) if path.is_file() else ""


def from_source(kind, source, key, no_tc, cls, name):
    """Источник ТК (файл, «файл#метод», каталог Allure) -> (ключ, 0) или (источник, код ошибки).
    Изменение по этому источнику уже есть и файл не менялся - TC.md не переписывается: в нём могут быть
    правки шагов, которые подтвердил человек. Файл изменился - разбор заново с тем же ключом."""
    import autotest_queue as queue  # тот же каталог scripts/
    if "#" in source and kind == "autotest":
        queued(source)
    known = queue.active_origins().get(queue.norm(source), "")
    if known and not key:
        key = known
    root = pp.find_change("autotest", known) if known and key == known else None
    stamp = source_hash(source)
    if root and not name and stamp and (pp.meta(root).get("x-pvatf-source") or stamp) == stamp:
        out("УЖЕ РАЗОБРАНО: " + source + " -> " + known + " - TC.md не меняется")
        return known, 0
    extra = (["--key", key] if key else ["--no-tc"] if no_tc else []) + (["--class", cls] if cls else [])
    code, text = run("de-pvatf-autotest-plan", "tc_convert.py", [source] + extra + (["--name", name] if name else []))
    found = re.search(r"(?m)^ТК:\s*(\S+)", text)
    if code != 0 or not found:
        out(text.rstrip())
        again = "os_work.py new " + kind + " " + source
        many = re.search(r"ТЕСТОВ НЕСКОЛЬКО:\s*([^-\n]+?)\s+-", text)
        if many and Path(source).is_file() and Path(source).suffix.lower() in (".java", ".kt"):
            names = [n.strip() for n in many.group(1).split(",") if n.strip()]
            out("НУЖНО: если человек просил весь класс, не спрашивай: " + again + " --all. Иначе спроси одной строкой «В классе "
                + str(len(names)) + " тестов: " + ", ".join(names) + ". Какой взять - имя теста или «все»?»; имя -> "
                + again + "#<имя>; «все» -> " + again + " --all")
        elif "КЛЮЧА НЕТ" in text:
            out("НУЖНО: спроси человека одной строкой «Ключ ТК? Дайте ключ вида CODE-T123 или ответьте «ТК нет»»;"
                " ключ -> " + again + " --key <ключ>; «ТК нет» -> " + again + " --no-tc")
        elif "НУЖЕН --class" in text:
            out("НУЖНО: спроси человека одной строкой «Имя тест-класса? Латиницей, окончание Test»;"
                " ответ -> " + again + " --no-tc --class <Имя>Test")
        return source, code or 1
    root = pp.find_change("autotest", found.group(1))
    if root and stamp:
        meta = re.sub(r"(?m)^x-pvatf-source:.*\n?", "", read(root / ".openspec.yaml"))
        (root / ".openspec.yaml").write_text(meta.rstrip("\n") + '\nx-pvatf-source: "' + stamp + '"\n', encoding="utf-8")
    return found.group(1), 0


def queued(source):
    """Один тест класса («файл#метод») - напоминание: просьба о всём классе - это --all, иначе остальные тесты потеряются."""
    base = Path(source.split("#", 1)[0]).as_posix()
    import autotest_queue as queue  # тот же каталог scripts/
    if len(cs.tests(base)) < 2 or any(queue.norm(r["source"]) == queue.norm(source) for r in queue.load()):
        return
    out("ПРОВЕРЬ: человек просил весь класс или ответил «все» -> не продолжай этот тест: os_work.py new autotest "
        + base + " --all. Человек назвал этот тест -> продолжай")


def target(args):
    if not args:
        out("НЕТ ИЗМЕНЕНИЯ: укажите имя изменения")
        return None
    root = pp.OPENSPEC / "changes" / args[0].split("/tests/")[0]  # тест из класса - работа ведётся по всему изменению
    m = pp.meta(root)
    if not root.is_dir() or m.get("x-pvatf-kind") not in KINDS:
        out("НЕТ ИЗМЕНЕНИЯ: " + args[0] + " - создайте его: os_work.py new <вид> [<объект>]")
        return None
    return root.name, root, m["x-pvatf-kind"], m.get("x-pvatf-object", m.get("x-pvatf-tc", "-"))


def cmd_proposal(args):
    t = target(args)
    if not t:
        return 2
    name, root, kind, obj = t
    if kind in AUTOTESTS:
        return relay(OA, ["proposal", name])
    text = "\n".join(["# Proposal: " + name, "", "## Зачем", KINDS[kind] + ".", "",
                      "## Объект", obj if obj != "-" else "весь проект", "",
                      "## Что меняется", "- По design.md: состояние и план работ по данным скиллов набора.", "",
                      "## Вне scope", "- Работы других видов - отдельными изменениями.", ""])
    out("ИТОГ: proposal записан · вид " + kind, "ФАЙЛ: " + write(root / "proposal.md", text))
    return 0


# ---------- design по видам: (состояние, план работ) или (None, строки НУЖНО) ----------

def plan_env(_root, _obj):
    run("de-pvatf-env-check", "env_check.py", ["--no-compile"])
    try:
        data = json.loads(read(pp.env_dir() / "ENV.json"))
    except ValueError:
        data = {}
    problems = data.get("problems", [])
    state = ["- Паспорт: " + rel(pp.env_dir() / "ENV.json") + " · статус " + data.get("status", "?") + " · проблем " + str(len(problems))]
    state += ["- " + p.get("severity", "?") + " · " + p.get("code", "?") + " · " + p.get("message", "") for p in problems]
    work = [(p.get("code", "?"), "de-pvatf-env-check", "режим setup: исправить проблему " + p.get("code", "?"))
            for p in problems if p.get("severity") in ("critical", "warning")]
    work.append(("Проверка", "de-pvatf-env-check", "режим check: env_check.py с компиляцией, СТАТУС ok"))
    return state, work


def plan_frame(_root, obj):
    code, text = run("de-pvatf-env-update", "env_update.py", ["versions"])
    state = ["- Версия фрейма сейчас:"] + ["  " + l for l in text.strip().splitlines()[:12]]
    state.append("- Целевая версия: " + (obj if obj != "-" else "самая новая из release notes (MCP, агент pvatf-docs)"))
    return state, [("Версия", "de-pvatf-env-update", "поднять версию фрейма" + ("" if obj == "-" else " до " + obj) + " по шагам скилла"),
                   ("Компиляция", "de-pvatf-env-update", "ошибки компиляции после обновления: env_update.py errors, правки по changelog"),
                   ("Проверка", "de-pvatf-env-check", "режим check: env_check.py с компиляцией, СТАТУС ok")]


def plan_review(_root, obj):
    plan_file = pp.review_dir(obj) / "REVIEW-PLAN.md"
    if not read(plan_file):
        run("de-pvatf-autotest-review", "review.py", ["find", obj])
    rows = [r for r in table(read(plan_file), "Правки") if len(r) >= 7]
    state = ["- План ревью: " + rel(plan_file) + " · правок " + str(len(rows))]
    state += ["- " + r[0] + " · " + r[1] + " · " + r[2] + " · " + r[3] for r in rows]
    work = [("Согласование", "de-pvatf-autotest-review", "показать план правок человеку и записать выбор (review.py approve)")]
    work += [(r[0] + " · " + r[3][:60], "de-pvatf-autotest-review", "правка " + r[0] + " (review.py next / mark)") for r in rows]
    work.append(("Проверка", "de-pvatf-autotest-review", "review.py check: компиляция и REVIEW.md"))
    return state, work


def plan_markup(root, obj):
    scope = obj if obj != "-" else "все тест-классы проекта"
    return ["- Объект разметки: " + scope, "- Рабочие файлы: " + rel(root / "outputs"),
            "- Правила: references/markup-rules.md скилла de-pvatf-migration-step"], \
        [("Разметка", "de-pvatf-migration-step", "юнит типа markup для " + scope + " (агент pvatf-marker, references/markup.md)")]


def plan_deps(_root, _obj):
    folder = pp.kind_dir("deps-review", "dependency")
    if not read(folder / "DEPS.json"):
        run("de-pvatf-dependency-review", "deps.py", ["scan"])
    state = ["- Скан: " + rel(folder / "DEPS.json") + " · находки: " + rel(folder / "FINDINGS.md")]
    state += [l for l in read(folder / "FINDINGS.md").splitlines() if l.startswith("|")][:20]
    return state, [("Проверка правил", "de-pvatf-dependency-review", "цикл deps.py next / mark до конца списка"),
                   ("Отчёт", "de-pvatf-dependency-review", "deps.py report -> DEPENDENCY-ANALYSIS.md")]


PLANS = {"env-setup": plan_env, "frame-update": plan_frame, "de-pvatf-autotest-review": plan_review,
         "markup": plan_markup, "deps-review": plan_deps}


def cmd_design(args):
    t = target(args)
    if not t:
        return 2
    name, root, kind, obj = t
    if kind in AUTOTESTS:
        return relay(OA, ["design", name])
    if kind == "migration":
        head = front(read(root / "design.md"))
        if head.get("map_status") != "approved":
            out("НУЖНО: карта миграции (design.md этого изменения) не утверждена (map_status: "
                + head.get("map_status", "нет карты") + ") - скилл de-pvatf-migration-map по этапам, затем одобрение карты человеком")
            return 1
        out("ИТОГ: design (карта миграции) утверждён · " + rel(root / "design.md"))
        return 0
    state, work = PLANS[kind](root, obj)
    lines = ["# Design: " + name, "", "## Контекст", "- Вид: " + kind + " · объект: " + obj, "",
             "## Состояние"] + state + ["", "## План работ", "| № | Группа | Скилл | Что |", "|---|--------|-------|-----|"]
    lines += ["| " + str(i) + " | " + g.replace("|", "/") + " | " + s + " | " + w.replace("|", "/") + " |"
              for i, (g, s, w) in enumerate(work, 1)]
    lines += ["", "## Риски", "- Скилл остановился (вопрос, блокер) - apply ждёт человека, задача не отмечается.", ""]
    out("ИТОГ: design записан · вид " + kind + " · работ " + str(len(work)), "ФАЙЛ: " + write(root / "design.md", "\n".join(lines)))
    return 0


def cmd_tasks(args):
    t = target(args)
    if not t:
        return 2
    name, root, kind, obj = t
    if kind in AUTOTESTS:
        return relay(OA, ["tasks", name])
    design = read(root / "design.md")
    if not design:
        out("НУЖНО: нет design.md - сначала артефакт design")
        return 1
    lines = ["apply-mode: single", "", "## Цель", KINDS[kind] + " · " + obj, ""]
    n = 0
    if kind == "migration":
        if front(design).get("map_status") != "approved":
            out("НУЖНО: карта миграции не утверждена - сначала артефакт design")
            return 1
        in_units = False
        for no, line in enumerate(design.splitlines(), 1):
            if line.startswith("## "):
                in_units = line.startswith("## 4.")
                continue
            m = re.match(r"^\| (M-\d+) \| [^|]* \| ([^|]*) \| ([^|]*) \| ([^|]*) \|", line) if in_units else None
            if m:
                n += 1
                lines += ["## " + str(n) + ". " + m.group(1) + " · " + m.group(2).strip() + " · " + m.group(4).strip(),
                          "- [ ] " + str(n) + ".1 " + m.group(1) + ": скилл de-pvatf-migration-step, юнит " + m.group(1)
                          + " (один юнит на чат) (design.md:" + str(no) + ")", ""]
        n += 1
        lines += ["## " + str(n) + ". Проверка миграции", "- [ ] " + str(n) + ".1 Скилл de-pvatf-migration-review: ревью миграции", ""]
    else:
        for no, line in enumerate(design.splitlines(), 1):
            m = re.match(r"^\| (\d+) \| (.*?) \| ([\w-]+) \| (.*) \|$", line)
            if m:
                n += 1
                lines += ["## " + str(n) + ". " + m.group(2),
                          "- [ ] " + str(n) + ".1 Скилл " + m.group(3) + ": " + m.group(4) + " (design.md:" + str(no) + ")", ""]
    if not n:
        out("НУЖНО: в design.md нет строк плана работ")
        return 1
    out("ИТОГ: tasks записан · групп " + str(n), "ФАЙЛ: " + write(root / "tasks.md", "\n".join(lines)))
    return sync(root, kind)


def sync(root, kind):
    """Чекбоксы tasks.md по статусам скиллов (миграция - статус юнита done в карте)."""
    if kind in AUTOTESTS:
        return relay(OA, ["sync", root.name])
    tasks = root / "tasks.md"
    text = read(tasks)
    if not text or kind != "migration":
        return 0
    done = {u[0] for u in table(read(root / "design.md"), "4. Юниты работ") if len(u) >= 8 and u[7] == "done"}
    lines, marked = [], 0
    for line in text.splitlines():
        m = re.match(r"^- \[ \] \S+ (M-\d+):", line)
        if m and m.group(1) in done:
            line = "- [x]" + line[5:]
            marked += 1
        lines.append(line)
    tasks.write_text("\n".join(lines) + "\n", encoding="utf-8")
    out("СИНХРОНИЗАЦИЯ: tasks.md · отмечено сейчас " + str(marked))
    return 0


def cmd_sync(args):
    t = target(args)
    return sync(t[1], t[2]) if t else 2


def artifact_status(root):
    """[(id, done)] по схеме изменения: из openspec status, без CLI - по файлам."""
    st = as_json(openspec(["status", "--change", root.name, "--json"]))
    if st and st.get("artifacts"):
        return [(a.get("id"), a.get("status") == "done") for a in st["artifacts"]]
    files = [("proposal", "proposal.md"), ("tc", "tc"), ("design", "design.md"), ("tasks", "tasks.md")]
    schema = pp.meta(root).get("schema")
    return [(i, (root / f).exists() and (not (root / f).is_dir() or any((root / f).iterdir())))
            for i, f in files if i != "tc" or schema == "pvatf-autotests"]


def approved_ok(text):
    sys.path.insert(0, str(SKILLS / "de-pvatf-autotest-plan" / "scripts"))
    import tc_plan
    return tc_plan.approved_ok(text)


def plan_hash(text):
    sys.path.insert(0, str(SKILLS / "de-pvatf-autotest-plan" / "scripts"))
    import tc_plan
    return tc_plan.plan_hash(text)


def own_code(test_file, key):
    """Код теста этого ТК: общий тест-класс - без блоков других ТК (чужие заглушки не в счёт)."""
    sys.path.insert(0, str(SKILLS / "de-pvatf-autotest-gen" / "scripts"))
    import at_tools
    return at_tools.without_others(test_file, key) if test_file.is_file() else ""


def file_hash(path):
    import hashlib
    return hashlib.sha1(read(path).replace("\r\n", "\n").encode("utf-8")).hexdigest()[:12]


def steps_unconfirmed(root):
    """Шаги TC.md восстановлены скриптом из лога или кода (Источник: log / code), а человек их не подтвердил для этой
    версии TC.md (x-pvatf-steps-ok в .openspec.yaml - отпечаток TC.md на момент «да»)."""
    tc_md = root / "outputs" / "TC.md"
    source = re.search(r"(?m)^- Источник:\s*(\w+)", read(tc_md))
    if re.search(r"(?m)^- Разбор кода:", read(tc_md)):
        return False  # код разобрал агент, ответ проверил скрипт, план сверит с кодом другой агент
    return bool(source) and source.group(1) in ("log", "code") and pp.meta(root).get("x-pvatf-steps-ok") != file_hash(tc_md)


def cmd_steps_ok(args):
    t = target(args)
    if not t:
        return 2
    root = t[1]
    tc_md = root / "outputs" / "TC.md"
    if not tc_md.is_file():
        out("НЕТ TC.md: " + rel(tc_md))
        return 2
    meta = re.sub(r"(?m)^x-pvatf-steps-ok:.*\n?", "", read(root / ".openspec.yaml"))
    (root / ".openspec.yaml").write_text(meta.rstrip("\n") + '\nx-pvatf-steps-ok: "' + file_hash(tc_md) + '"\n', encoding="utf-8")
    out("ИТОГ: шаги TC.md подтверждены человеком", "ДАЛЬШЕ: os_work.py next " + t[0])
    return 0


def check_rows(root):
    """Находки последнего check (outputs/CHECK.md), если он новее тест-класса; старый итог - None."""
    check_md = root / "outputs" / "CHECK.md"
    test = Path(front(read(root / "design.md")).get("test_file", "-"))
    if not check_md.is_file() or (test.is_file() and test.stat().st_mtime > check_md.stat().st_mtime):
        return None
    return [l.strip()[2:-2].strip() for l in read(check_md).splitlines()
            if l.startswith("| ") and l.strip() not in ("| Находка |", "| нет |")]


# ---------- следующий шаг ----------
# Единственное место, где решается, что делать дальше по изменению. Очередь и next_action.py спрашивают его
# (в режиме OpenSpec своих правил у них нет). Правило - функция (c) -> (действие, команда) или None.
# Список правил идёт сверху вниз, срабатывает первое. Новое правило - новая функция и строка в списке.

class Ctx:
    """Состояние изменения, по которому решают правила. Файлы читаются один раз, правила ничего не пишут."""

    def __init__(self, name, root, kind, obj):
        self.name, self.root, self.kind, self.obj = name, root, kind, obj
        self.design = read(root / "design.md")
        self.head = front(self.design)
        self.run = self.head.get("run_status", "")
        todo = [l for l in read(root / "tasks.md").splitlines() if l.startswith("- [ ]")]
        self.left = len(todo)
        self.summary_left = any("at_tools.py summary" in l for l in todo)
        # задачи запуска и итога идут последними, у них свои ДЕЙСТВИЯ
        self.other = len([l for l in todo if "at_tools.py run" not in l and "at_tools.py summary" not in l])
        self.next = "os_work.py next " + name
        # «как есть»: одиночный автотест - архив, тест класса - решение человека записывается, класс идёт дальше
        self.asis = ("архивировать как есть", "«архивировать»", archive_command(name))
        if pp.in_class(root):
            self.asis = ("оставить этот тест как есть и перейти к следующему", "«оставить»",
                         "python3 .gigacode/skills/de-pvatf-orchestrator/scripts/os_work.py skip " + name + " " + obj
                         + " \"<слова человека>\"")
        self.gens = [g for g in table(self.design, "3. Порядок генерации") if len(g) >= 8]
        self.test_file = Path(self.head.get("test_file", "-"))
        self.test_code = own_code(self.test_file, obj) if kind == "autotest" else ""
        self.built = self.test_file.is_file() and self.head.get("plan_status") in ("assembled", "checked")
        # заглушка - пока строка STUB этой G в тест-классе; человек дописал код и убрал её -> accept
        self.stubs = [g[0] for g in self.gens if g[7] == "stub"
                      and re.search(r"//\s*STUB\s+" + re.escape(g[0]) + r"\b", self.test_code)]


def instruction(name, artifact):
    return "openspec instructions " + artifact + " --change \"" + name + "\" --json - выполни поле instruction"


def rule_steps(c):
    if steps_unconfirmed(c.root):
        return ("подтверждение шагов",
                "шаги TC.md восстановлены скриптом из лога или кода - покажи человеку таблицу шагов из "
                + rel(c.root / "outputs" / "TC.md")
                + " и спроси «Шаги восстановлены верно? Да / номер шага и как исправить»; правки -> исправь в TC.md только"
                " названные строки и спроси снова; «да» -> python3 .gigacode/skills/de-pvatf-orchestrator/scripts/os_work.py steps-ok "
                + c.name + ", потом " + c.next)
    return None


def code_step(key, name, title=""):
    """Код старого теста ещё не разобран - шаг «разбор кода»."""
    command = "python3 .gigacode/skills/de-pvatf-autotest-plan/scripts/code_read.py "
    return ("разбор кода · " + (title or key), command + "task " + key + " -> агент pvatf-code-analyst -> " + command
            + "merge " + key + ", потом os_work.py next " + name)


def rule_code(c):
    return code_step(c.obj, c.name) if kit("code_read").waiting(c.obj) else None


def artifact_done(c, aid, done):
    """Артефакт готов: файл есть и не устарел (ТК не заменили, план подтверждён, tasks.md - по этой версии плана)."""
    if not done:
        return False
    if c.kind == "migration":
        return aid != "design" or c.head.get("map_status") == "approved"  # карта ещё строится - design не готов
    if c.kind != "autotest":
        return True
    tc_md = c.root / "outputs" / "TC.md"
    newer = lambda f: tc_md.is_file() and f.is_file() and tc_md.stat().st_mtime > f.stat().st_mtime
    if aid == "proposal":
        return not newer(c.root / "proposal.md")  # ТК заменили (исправленный после FAIL) - proposal заново
    if aid == "tc":
        return not newer(c.root / "tc" / (c.obj + ".md"))  # новый TC.md - проверка ТК заново
    if aid == "design":  # план сошёлся, и эту версию проверил другой агент; «да» человека - после задач (rule_approve)
        plan = kit("tc_plan")
        return c.head.get("plan_status", "draft") != "draft" and not plan.tc_changed(c.design) and plan.plan_review.reviewed_ok(c.design)
    if aid == "tasks":  # tasks.md построен по другой версии плана - заново
        return bool(re.search(r"(?m)^plan: " + plan_hash(c.design) + r"\s*$", read(c.root / "tasks.md")))
    return True


def rule_artifacts(c):
    tc_file = "tc/" + c.obj + ".md"
    for aid, exists in artifact_status(c.root):
        done = artifact_done(c, aid, exists)
        if aid == "tc" and done and re.search(r"\*\*Проверка ТК:\*\*\s*FAIL\b", read(c.root / tc_file)):
            return ("итог проверки ТК", "покажи человеку " + tc_file + " - тест-кейс FAIL, автотест не пишется; автор исправляет ТК в TMS."
                    " Человек дал исправленный ТК -> python3 .gigacode/skills/de-pvatf-autotest-plan/scripts/tc_convert.py <файл> --key "
                    + c.obj + " (ключ без файла - ТК из TMS по ключу), потом " + c.next)
        if not done and aid == "proposal" and c.kind not in AUTOTESTS:  # у этих работ нет «подтверждения плана»
            return ("артефакт proposal · вопрос", instruction(c.name, aid))
        if not done:
            return "артефакт " + aid, instruction(c.name, aid)
        if aid == "tc" and pp.meta(c.root).get("x-pvatf-stop") == "tc":
            return ("итог проверки ТК", "покажи человеку " + tc_file + "; автотест по этому ТК - os_work.py new autotest "
                    + c.obj + " (снимает стоп), потом " + c.next)
    return None


def rule_approve(c):
    """Всё продумано: план проверен, задачи записаны. Код - только после «да» человека."""
    if approved_ok(c.design):
        return None
    plan = kit("tc_plan")
    impact = plan.impact_of(c.obj, c.design)
    ask = ("покажи человеку изменённые строки design.md и спроси «План изменён: <что изменено>. Код G " + impact
           + ". План верен? да / номер строки и как исправить»" if impact else
           "покажи человеку разделы 11-16 design.md и число задач из tasks.md, спроси «План верен? да / номер строки и как исправить»")
    return ("подтверждение плана", ask + "; «да» -> python3 .gigacode/skills/de-pvatf-orchestrator/scripts/os_work.py approve "
            + c.name + "; правки -> " + plan.SELF + " task " + c.obj + " --add \"<правка дословно>\" -> агент pvatf-planner, потом "
            + c.next + ". Согласие на правку до этого вопроса - не «да»")


def rule_plan_gap(c):
    gap = [g[0] for g in c.gens if g[7] == "blocked"
           and re.search(r"(?mi)^- Причина:\s*план\s*[-:]", read(c.root / "outputs" / "fragments" / (g[0] + ".md")))]
    if gap:
        return ("правка плана · " + ", ".join(gap),
                "агент ответил, что в плане не хватает файла, метода или проверки (fragments/" + gap[0] + ".md, строка"
                " «Причина: план - ...»). Документация это не решит, stub не ставь: покажи человеку причину и спроси «В плане"
                " не хватает: <причина>. Добавить в design.md? да / как иначе»; ответ ->"
                " python3 .gigacode/skills/de-pvatf-autotest-plan/scripts/tc_plan.py task " + c.obj + " --add \"<ответ дословно>\""
                " -> агент pvatf-planner, потом " + c.next
                + " (проверка плана, задачи и новое «да»)")
    return None


def rule_human_code(c):
    written = [g[0] for g in c.gens if g[7] == "stub" and g[0] not in c.stubs] if c.built else []
    if written:
        return ("приём кода человека · " + ", ".join(written),
                "человек дописал заглушки и убрал строки // STUB - python3 .gigacode/skills/de-pvatf-autotest-gen/scripts/"
                "at_tools.py accept " + c.obj + " (код G -> фрагменты, статус manual), потом at_tools.py check " + c.obj
                + ", потом " + c.next)
    return None


def rule_human_findings(c):
    rows = check_rows(c.root) if c.built else None
    person = [r for r in rows or [] if r.startswith("ЧЕЛОВЕК ")]
    if person and not [r for r in rows if not r.startswith(("STUB ", "ЧЕЛОВЕК "))]:
        return ("итог · находки в коде человека",
                "check нашёл ошибки в коде, который дописал человек (строки ЧЕЛОВЕК в outputs/CHECK.md) - сам их не"
                " исправляешь. Покажи человеку эти строки и спроси «Находки в вашем коде: исправите сами или " + c.asis[0]
                + "?»; «исправил» -> python3 .gigacode/skills/de-pvatf-autotest-gen/scripts/at_tools.py check " + c.obj
                + " (assemble не запускай), потом " + c.next + "; " + c.asis[1] + " -> " + c.asis[2])
    return None


def apply_step(c):
    return "apply · задач осталось " + str(c.left), instruction(c.name, "apply")


def rule_tasks(c):
    return apply_step(c) if c.other else None


def rule_stubs(c):
    if c.stubs:
        return ("итог · заглушки " + ", ".join(c.stubs),
                "тест не запускается - в нём заглушки (строки STUB). Покажи человеку итог скилла de-pvatf-autotest-gen и спроси"
                " «Заглушки " + ", ".join(c.stubs) + ": допишете код сами (в тест-классе и классах шагов, строки // STUB убрать)"
                " или " + c.asis[0] + "?»; «дописал» -> " + c.next + " (даст приём кода: at_tools.py"
                " accept; assemble не запускай); " + c.asis[1] + " -> " + c.asis[2])
    return None


def rule_run_env(c):
    if c.run == "env":
        return ("env-setup " + c.obj,
                "окружение под ТК не готово, тест не запускался - скилл de-pvatf-env-check, режим setup " + c.obj
                + ", потом python3 .gigacode/skills/de-pvatf-autotest-gen/scripts/at_tools.py run " + c.obj)
    return None


def rule_run_failed(c):
    if c.run and c.run != "passed":
        return ("тест не прошёл · " + c.run + " · отчёт " + rel(c.root / "outputs" / "RUN.md"),
                "скилл de-pvatf-autotest-gen, шаг 8: падения КОД - исправление по шагу 8 (тест-класс - через фрагмент, класс шагов -"
                " агент), check, снова at_tools.py run " + c.obj
                + " (не больше 2 кругов); СТЕНД, ПРОВЕРКА, окружение - покажи человеку RUN.md и спроси «Тест не прошёл: <причина>."
                " Исправить и запустить снова или " + c.asis[0] + "?»; " + c.asis[1] + " -> " + c.asis[2])
    return None


def rule_summary(c):
    if c.run == "passed" and c.summary_left:
        return ("итог", "тест прошёл - python3 .gigacode/skills/de-pvatf-autotest-gen/scripts/at_tools.py summary " + c.obj
                + ", строки под ИТОГ - в ответ дословно (заполни только поля в <...>), потом " + c.next)
    return None


def rule_run(c):
    if not c.run or c.left:
        return ("apply · запуск теста",
                "скилл de-pvatf-autotest-gen, шаги 7-9: python3 .gigacode/skills/de-pvatf-autotest-gen/scripts/at_tools.py run " + c.obj
                + " - тест не запускался, архив только после запуска")
    return None


def rule_work_tasks(c):
    return apply_step(c) if c.left else None


def rule_archive(c):
    return "архив", archive_command(c.name) + " (убирает служебные файлы и выполняет openspec archive)"


# код одного теста: те же правила у одиночного автотеста и у каждого теста класса
CODE_RULES = (rule_plan_gap, rule_human_code, rule_human_findings, rule_tasks, rule_stubs, rule_run_env, rule_run_failed,
              rule_summary, rule_run)
AUTOTEST_RULES = (rule_steps, rule_code, rule_artifacts, rule_approve) + CODE_RULES + (rule_archive,)
WORK_RULES = (rule_artifacts, rule_work_tasks, rule_archive)


def first_rule(rules, c):
    return next((found for found in (rule(c) for rule in rules) if found), None)


def class_test_step(name, root):
    """Первый тест класса, код которого не закончен: (тест, (действие, команда)) или None."""
    whole = kit("os_class")
    for row in whole.included(root):
        if row["state"] == "-":
            found = first_rule(CODE_RULES, Ctx(name, whole.unit(root, row), "autotest", row["key"]))
            if found:
                return row, found
    return None


def class_step(name, root):
    """Весь класс: разбор кода всех тестов -> артефакты по всем тестам -> «да» человека -> код по одному тесту -> архив."""
    whole = kit("os_class")
    row = whole.need_code(root)
    if row:
        return code_step(row["key"], name, whole.title(root, row)[len("ТЕСТ: "):])
    for aid in whole.NAMES:
        if not whole.artifact_done(root, aid):
            return "артефакт " + aid, instruction(name, aid)
    ask = whole.question(root)
    if ask:
        return "подтверждение плана", ask
    found = class_test_step(name, root)
    if found:
        return found[1][0], found[1][1], whole.title(root, found[0])
    lost = whole.all_there(root)
    if lost:
        return ("тестов нет в классе", "в новом тест-классе нет тестов: " + ", ".join(lost)
                + " - покажи человеку эту строку и остановись, изменение не архивируется")
    return "архив", archive_command(name) + " (убирает служебные файлы и выполняет openspec archive)"


def next_step(name, root, kind, obj):
    """(действие, команда) для изменения, у кода теста из класса - ещё строка «ТЕСТ: ...». Файлы не меняет."""
    if kind == pp.CLASS:
        return class_step(name, root)
    c = Ctx(name, root, kind, obj)
    return first_rule(AUTOTEST_RULES if kind == "autotest" else WORK_RULES, c) or rule_archive(c)


def no_agents():
    """Агентов набора нет в проекте - строки вывода, иначе None."""
    import next_action  # тот же каталог scripts/
    missing = next_action.missing_agents()
    return ("ДЕЙСТВИЕ: нет агентов", "ПОЧЕМУ: в .gigacode/agents/ нет: " + ", ".join(missing)) if missing else None


def cmd_next(args):
    if not pp.on():
        out("НЕТ OPENSPEC: в корне нет openspec/config.yaml - установите по INSTALL.md пакета")
        return 2
    stop = no_agents()
    if stop:
        out(*stop)
        return 0
    if not args:
        active = [f.name for f, m in pp.changes()]
        if len(active) != 1:
            out("ИЗМЕНЕНИЯ: " + (", ".join(active) or "нет"),
                "ДЕЙСТВИЕ: " + ("спроси человека, какое изменение продолжить" if active
                                else "создай изменение: os_work.py new <вид> <объект>"))
            return 0
        args = active
    t = target(args)
    if not t:
        return 2
    sync(t[1], t[2])
    action, command, *test = next_step(*t)
    out("ИЗМЕНЕНИЕ: " + t[0], *test, "ДЕЙСТВИЕ: " + action, "КОМАНДА: " + command)
    return 0


def archive_command(name):
    return "python3 .gigacode/skills/de-pvatf-orchestrator/scripts/os_work.py archive " + name


def tidy(root):
    """Служебные файлы генерации перед архивом: compile/ (кроме непустого parked/), fix/, tasks/*.sum.
    Отчёты, задания и фрагменты остаются. Возвращает список убранного."""
    outputs, gone = root / "outputs", []
    compile_dir, parked = root / "outputs" / "compile", root / "outputs" / "compile" / "parked"
    keep_parked = parked.is_dir() and any(parked.iterdir())
    if compile_dir.is_dir():
        if keep_parked:
            for item in compile_dir.iterdir():
                if item != parked:
                    shutil.rmtree(item) if item.is_dir() else item.unlink()
            gone.append(rel(compile_dir) + "/ (кроме parked/ - там файл)")
        else:
            shutil.rmtree(compile_dir)
            gone.append(rel(compile_dir) + "/")
    if (outputs / "fix").is_dir():
        shutil.rmtree(outputs / "fix")
        gone.append(rel(outputs / "fix") + "/")
    sums = sorted((outputs / "tasks").glob("*.sum")) if (outputs / "tasks").is_dir() else []
    for f in sums:
        f.unlink()
    if sums:
        gone.append(rel(outputs / "tasks") + "/*.sum (" + str(len(sums)) + ")")
    return gone


def cmd_archive(args):
    t = target(args)
    if t is None:
        return 2
    name, root = t[0], t[1]
    if t[2] == pp.CLASS:  # «как есть» у класса - это skip по каждому тесту, а не архив половины класса
        action = class_step(name, root)[0]
        if action != "архив":
            out("АРХИВ: рано - готовы не все тесты класса, следующий шаг: " + action, "ДАЛЬШЕ: os_work.py next " + name)
            return 1
    gone = tidy(root)
    for folder in sorted((root / "tests").glob("*")) if t[2] == pp.CLASS else []:
        gone += tidy(folder)
    out("УБРАНО: " + (", ".join(gone) or "нечего"))
    res = openspec(["archive", name, "--yes"])
    if res is None:
        out("НЕТ openspec: CLI не найден - openspec archive " + name + " --yes не выполнен")
        return 2
    if res[1].strip():
        out(res[1].rstrip())
    out("АРХИВ: " + ("готово - openspec/changes/archive/" if res[0] == 0 else "не выполнен (код " + str(res[0]) + ")"))
    if res[0] == 0:
        queue_after_archive()
    return 0 if res[0] == 0 else 1


def queue_after_archive():
    """Есть очередь автотестов - итог очереди и следующий пункт: человек узнаёт, что делать дальше, в конце работы."""
    import autotest_queue as queue  # тот же каталог scripts/
    rows = queue.load()
    if not rows:
        return
    rows = queue.sync(rows)
    queue.save(rows)
    nxt = queue.current(rows)
    out("ОЧЕРЕДЬ: " + queue.summary(rows))
    if nxt is None:
        out("СЛЕДУЮЩИЙ: нет - очередь пройдена")
        return
    out("СЛЕДУЮЩИЙ: пункт " + nxt["n"] + " · " + nxt["source"],
        "ДАЛЬШЕ: в этом же чате, человека не спрашивай - скажи одной строкой «Готово " + str(sum(r["status"] == "done" for r in rows))
        + " из " + str(len(rows)) + ". Беру следующий: " + nxt["source"] + "», перечитай SKILL.md de-pvatf-orchestrator, потом"
        " next_action.py autotest queue")


def cmd_approve(args):
    """«Да» человека: план проверен другим агентом, задачи записаны - можно писать код."""
    t = target(args)
    if not t or t[2] not in AUTOTESTS:
        return 2
    if t[2] == pp.CLASS:
        return kit("os_class").approve(t[1])
    c = Ctx(*t)
    late = first_rule((rule_steps, rule_code, rule_artifacts), c)
    if late:
        out("НЕЛЬЗЯ: сначала " + late[0] + " - os_work.py next " + t[0])
        return 1
    return relay(("de-pvatf-autotest-plan", "tc_plan.py"), ["approve", t[3]])


def cmd_skip(args):
    t = target(args)
    if not t or t[2] != pp.CLASS or len(args) < 3:
        out("Использование: os_work.py skip <изменение на весь класс> <метод или ключ> \"<слова человека>\"")
        return 2
    return kit("os_class").skip(t[1], args[1], " ".join(args[2:]))


COMMANDS = {"archive": cmd_archive, "new": cmd_new, "proposal": cmd_proposal, "design": cmd_design, "tasks": cmd_tasks,
            "sync": cmd_sync, "next": cmd_next, "steps-ok": cmd_steps_ok,
            "approve": cmd_approve, "skip": cmd_skip}


def main(argv):
    if not argv or argv[0] not in COMMANDS:
        out("Использование: os_work.py new <вид> [<объект>] | proposal | design | tasks | sync | next | steps-ok | approve | skip | archive <имя изменения>")
        return 2
    return COMMANDS[argv[0]](argv[1:])


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

#!/usr/bin/env python3
"""Черновик плана design.md. Команды - tc_plan.py."""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tc_common as tcc  # noqa: E402
import artifacts as art  # noqa: E402
from plan_common import (FILL, GROUP_REF, IMPL, JAVA_PACKAGE, env_needs, esc, load_env)  # noqa: E402
import plan_peers  # noqa: E402
from plan_steps import (body_file, camel, class_index, class_name, classify_rows, constants, gen_steps, split_step,
    test_method, variables)  # noqa: E402


def style_choice(env):
    """Архитектура тестов: ответ человека (STYLE.md, ENV-INIT.md) или код проекта (ENV.json). Иначе «-»."""
    for name in ("STYLE.md", "ENV-INIT.md"):
        try:
            text = (tcc.pp.env_dir() / name).read_text(encoding="utf-8")
        except OSError:
            continue
        m = re.search(r"(?m)^- Стиль шагов: (steps|flow)\s*$", text)
        if m:
            return m.group(1)
    style = env.get("project", {}).get("step_style", "-")
    return style if style in ("steps", "flow") else "-"


def project_layout(env, package):
    """Корень пакетов, каталоги кода и ресурсов тестов (правило 13 autotest-rules.md)."""
    roots = env.get("project", {}).get("test_roots") or ["src/test/java"]
    java = roots[0].rstrip("/")
    root = package[:-len(".tests")] if package.endswith(".tests") else package
    resources = java[:-len("java")] + "resources" if java.endswith("java") else "src/test/resources"
    return {"java": java, "resources": resources, "root": root,
            "dir": lambda pkg: java + "/" + pkg.replace(".", "/") if pkg not in ("", "-") else java}


def find_files(pattern, text_re=None):
    found = []
    for path in sorted(Path(".").glob(pattern)):
        if any(part in ("target", "build", ".gigacode", "openspec", "node_modules") for part in path.parts):
            continue
        if text_re:
            try:
                if not re.search(text_re, path.read_text(encoding="utf-8", errors="replace")):
                    continue
            except OSError:
                continue
        found.append(str(path).replace("\\", "/"))
    return found


def config_class(path):
    """Класс конфигурации окружения или сервиса - не класс шагов: методы шагов в него не пишутся."""
    return "/config/" in path.replace("\\", "/") or Path(path).stem.endswith("Configuration")


def detail_sections(key, test_file, package, env, rows, groups, consts, index, arts):
    """Черновик разделов 11-14: файлы, методы шагов, проверки, настройки. Клетки, которые скрипт не решает, - ЗАПОЛНИТЬ."""
    lay = project_layout(env, package)
    steps_dir = lay["dir"](lay["root"] + ".steps" if lay["root"] not in ("", "-") else "-")
    files, methods, checks, settings = [], [], [], []
    flow_style = style_choice(env) == "flow"
    flows = index.get("flow", []) if flow_style else []
    planned = lambda path: Path(path).is_file() or bool(plan_peers.planned_file(key, path))
    files.append((test_file, "дополнить" if planned(test_file) else "создать", "цепочка FlowRunner; ожидаемые значения ТК (EXPECTED_*), PATH_/QUERY_/JSON_PATH_ - в классе-флоу"
                  if style_choice(env) == "flow" else "тест-метод; ожидаемые значения ТК (константы раздела 4 TEST_CLASS_STATIC_FINAL)", "все"))
    g_class = {}
    for g in groups:
        work = [r for r in g["rows"] if r["type"] != "SERVICE"]
        if not work:
            continue
        found = [c for c in index.get(g["group"], []) if not config_class(c[0])]
        if flow_style and len(flows) > 1:  # флоу в проекте несколько - какой дополнить, решает модель по операции ТК
            stem = FILL
            if not any(f[0] == FILL + ".java" for f in files):
                files.append((FILL + ".java", "дополнить", "класс-флоу: один из существующих - " + ", ".join(c[1] for c in flows)
                              + " (та же операция); подходящего нет - новый в пакете steps", "все"))
        elif flow_style and flows:
            path, stem = flows[0][0], flows[0][1]
            if not any(f[0] == path for f in files):
                files.append((path, "дополнить", "класс-флоу проекта: методы шагов (раздел 12), есть - вызывать, не дублировать", "все"))
        elif found:
            path, stem = found[0][0], found[0][1]
            files.append((path, "дополнить", "методы шагов " + g["id"] + " (раздел 12) - или " + FILL + ": путь нового класса", g["id"]))
        else:
            stem = FILL
            files.append((steps_dir + "/" + FILL + ".java", "создать", "методы шагов " + g["id"] + " (раздел 12)", g["id"]))
        g_class[g["id"]] = stem
        reqs = sorted({l[1] for l in arts.get("links", []) if l[0] in {str(r["n"]) for r in work} and l[1].startswith(("A-", "N-"))})
        methods.append((g["id"], stem, FILL, ", ".join(r["id"] for r in work), ", ".join(reqs) or "-", FILL, FILL, FILL))
    bodies = {c["value"]: c["step"] for c in consts if c["source"] == "TESTDATA_FILE_REF"}
    for l in arts.get("links", []):
        inv = {r[0]: r for r in arts.get("inventory", [])}.get(l[1])
        if inv and len(inv) > 5 and inv[5] not in ("-", "") and inv[2].upper() in ("POST", "PUT", "PATCH"):
            bodies.setdefault(body_file(key, l[0]), l[0])
    for value, step in bodies.items():
        files.append((lay["resources"] + "/" + value, "создать", "тело запроса шага " + step + " (из описи артефактов)", "-"))
    own = [f for f in find_files(lay["resources"] + "/*.properties")
           if not f.endswith(("perfeccionista.properties", "simplelogger.properties", "allure.properties"))]
    props_file = own[0] if own else lay["resources"] + "/test.properties"
    prop_consts = [c for c in consts if c["source"] == "PROPERTIES_FILE"]
    if prop_consts:
        files.append((props_file, "дополнить" if planned(props_file) else "создать", "ключи раздела 14", "-"))
    perf = find_files("**/src/test/resources/perfeccionista.properties")
    files.append(((perf or [lay["resources"] + "/perfeccionista.properties"])[0], "скрипт",
                  "ключи фрейма по эталону: env_props.py ensure (руками не пишется)", "-"))
    env_cfg = [f for f in env.get("project", {}).get("environment_configurations", []) if f.endswith(".java")] \
        or find_files("**/src/test/java/**/*.java", r"extends\s+DefaultEnvironmentConfiguration")
    files.append(((env_cfg or [lay["dir"](lay["root"] + ".config") + "/" + FILL + "EnvironmentConfiguration.java"])[0],
                  "pvatf-kit-env-check", "регистрация сервисов технологий раздела 8 (настраивает pvatf-kit-env-check, генерация не трогает)", "-"))
    for c in prop_consts:
        settings.append((FILL, props_file, c["value"], FILL, FILL))
    expected = {}
    for c in consts:
        if c["name"].startswith("EXPECTED_"):
            for sid in c["used"]:
                expected.setdefault(sid, []).append(c["name"])
    for r in rows:
        if r["type"] == "SERVICE" or not r["expected"].strip():
            continue
        names = expected.get(r["id"], [])
        for name in names or [FILL]:
            checks.append((r["id"], FILL, FILL, FILL, name))
    return files, methods, checks, settings


def render_detail(files, methods, checks, settings):
    out = ["", "## 11. Файлы", "",
           "| Файл | Действие | Что в нём | G |", "|------|----------|-----------|---|"]
    out += ["| %s | %s | %s | %s |" % f for f in files]
    out += ["", "## 12. Методы шагов", "",
            "| G | Класс | Метод | Шаги ТК | Запрос | Параметры | Как на фрейме | Основание |",
            "|---|-------|-------|---------|--------|-----------|---------------|-----------|"]
    out += ["| %s | %s | %s | %s | %s | %s | %s | %s |" % m for m in methods] or ["| - | - | - | - | - | - | - | - |"]
    out += ["", "## 13. Проверки", "",
            "| Шаг | Объект | Поле | Как | Ожидаемое |", "|-----|--------|------|-----|-----------|"]
    out += ["| %s | %s | %s | %s | %s |" % c for c in checks] or ["| - | - | - | - | - |"]
    out += ["", "## 14. Настройки", "",
            "| Ключ | Файл | Значение | Кто читает | Основание |", "|------|------|----------|------------|-----------|"]
    out += ["| %s | %s | %s | %s | %s |" % tuple(esc(x) for x in st) for st in settings] or ["| - | - | - | - | - |"]
    out += impl_section([(m[0], m[3]) for m in methods])
    return out


def impl_section(gens):
    """Раздел 14а: блок на G - шаблон, который модель заполняет текстом (references/design-rules.md)."""
    out = ["", "## " + IMPL, "",
           "Пишет модель по references/design-rules.md: по каждой G текстом - что делает, где, как на фрейме по порядку"
           " (каждая строка с [основанием]), почему так, чего не делать. Генератор пишет код по этому тексту."]
    seen = []
    for gid, steps in gens:
        if gid in seen:
            continue
        seen.append(gid)
        out += ["", "### " + gid + " · шаги " + steps,
                "- Что делает: " + FILL,
                "- Где: " + FILL,
                "- Как на фрейме:",
                "  1. " + FILL + " [" + FILL + "]",
                "- Почему так: " + FILL,
                "- Чего не делать: " + FILL]
    return out


def render(tc, check, env, rows, groups, consts, vars_, index, needs, arts=None, keep_package="-"):
    project = env.get("project", {})
    package = project.get("test_package") or project.get("base_package") or "-"
    if package == "-" and JAVA_PACKAGE.fullmatch(keep_package or ""):
        package = keep_package  # build --force: пакет, который уже вписан в шапку, не теряется
    roots = project.get("test_roots") or ["src/test/java"]
    name = class_name(tc)
    test_file = roots[0].rstrip("/") + "/" + (package.replace(".", "/") + "/" if package != "-" else "") + name + ".java"
    bases = project.get("base_test_classes") or []
    base = bases[0].split("/")[-1].replace(".java", "").replace(".kt", "") if bases else "-"
    base_fqn = "-"
    for test_root in roots:
        prefix = test_root.rstrip("/") + "/"
        if bases and bases[0].startswith(prefix):
            base_fqn = bases[0][len(prefix):].rsplit(".", 1)[0].replace("/", ".")
    out = ["---", "tc: " + tc["key"], "plan_status: draft", "approved: no", "tc_status: " + check["status"], "class: " + name,
           "package: " + package, "test_file: " + test_file, "base_class: " + base, "base_fqn: " + base_fqn,
           "method: " + test_method(tc), "ui_lib: " + project.get("ui_lib", "-"), "step_style: " + style_choice(env), "---", "",
           "# План автотеста " + tc["key"] + " · " + tc["title"], "",
           "## 1. Проверка тест-кейса", "",
           "- Статус: " + check["status"] + " · средняя оценка " + check["avg"] + " · подробно: TC-CHECK.md",
           "- Блокирующие находки: " + (", ".join(check["blocking"]) or "нет"), "",
           "## 2. Шаги", "",
           "| Шаг | Действие | Ожидаемый результат | Тип | Группа | Технология | Метка | Уверенность | Основание | Связь данных | G |",
           "|-----|----------|---------------------|-----|--------|------------|-------|-------------|-----------|--------------|---|"]
    for r in rows:
        out.append("| %s | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s |" % (
            r["id"], esc(r["action"]), esc(r["expected"]), r["type"], r["group"], r["tech"], r["label"], r["conf"],
            esc(r["why"]), r["bind"], r["g"]))
    out += ["", "## 3. Порядок генерации", "",
            "| G | Шаги | Группа | Технология | Метка | Справка | Классы проекта | Статус |",
            "|---|------|--------|------------|-------|---------|----------------|--------|"]
    for g in groups:
        classes = ", ".join(c[1] for c in index.get(g["group"], [])[:5]) or "-"
        out.append("| %s | %s | %s | %s | %s | %s | %s | todo |" % (
            g["id"], ", ".join(r["id"] for r in g["rows"]), g["group"], g["tech"], g["label"],
            GROUP_REF.get(g["group"], "-"), classes))
    out += ["", "## 4. Константы", "",
            "| Имя | Значение | Источник | Форма | Шаг | Где используется |",
            "|-----|----------|----------|-------|-----|------------------|"]
    for c in consts:
        out.append("| %s | %s | %s | %s | %s | %s |" % (c["name"], esc(c["value"])[:200], c["source"], c["shape"], c["step"], ", ".join(c["used"])))
    if not consts:
        out.append("| - | - | - | - | - | - |")
    out += ["", "## 5. Переменные", "", "| Имя | Шаг | Откуда |", "|-----|-----|--------|"]
    for v in vars_:
        out.append("| %s | %s | %s |" % v)
    if not vars_:
        out.append("| - | - | - |")
    out += ["", "## 6. Классы проекта по технологиям", ""]
    for group, classes in index.items():
        for path, stem, methods in classes[:8]:
            out.append("- " + group + " · `" + path + "` · методы: " + (", ".join(methods) or "-"))
    if not index:
        out.append("- нет: в проекте не найдено классов шагов для технологий этого ТК")
    out += ["", "## 7. Решения и блокеры", "", "- нет", "", "## 8. Окружение под ТК", "",
            "| Технология | Метка | Статус | Шаги | Слова в сборке | В сборке |",
            "|------------|-------|--------|------|----------------|----------|"]
    for n in needs:
        out.append("| %s | %s | %s | %s | %s | %s |" % n)
    if not needs:
        out.append("| - | - | - | - | - | - |")
    arts = arts or {"links": [], "inventory": [], "values": [], "folder": ""}
    inventory = {r[0]: r for r in arts["inventory"]}
    out += ["", "## 9. Запросы из артефактов", "",
            "| Шаг | ID | Метод | Адрес | Заголовки | Тело запроса | Код | Тело ответа |",
            "|-----|----|-------|-------|-----------|--------------|-----|-------------|"]
    for step_no, aid, why in arts["links"]:
        r = inventory.get(aid)
        if r:
            path = lambda v: (arts["folder"] + "/" + v) if v not in ("-", "") and not v.startswith("/") else v
            out.append("| %s | %s | %s | %s | %s | %s | %s | %s |" % (step_no, aid, r[2], esc(r[3]), esc(r[4]), path(r[5]), r[6], path(r[7])))
        else:
            out.append("| %s | - | - | %s | - | - | - | - |" % (step_no, esc(why)))
    if not arts["links"]:
        out.append("| - | - | - | - | - | - | - | - |")
    out += ["", "## 10. Значения из выборки", "",
            "| Значение | Шаг-источник | Поле | Шаги | Переменная |",
            "|----------|--------------|------|------|------------|"]
    for v in arts["values"]:
        out.append("| %s | %s | %s | %s | %s |" % (esc(v[0]), v[1], esc(v[2]), esc(v[3]), camel(v[2])))
    if not arts["values"]:
        out.append("| - | - | - | - | - |")
    out += render_detail(*detail_sections(tc["key"], test_file, package, env, rows, groups, consts, index, arts))
    out += ["", "## 17. Журнал", "", "| Когда | Что |", "|-------|-----|",
            "| build | черновик плана: шагов %d, G %d, констант %d |" % (len(rows), len(groups), len(consts))]
    return "\n".join(out) + "\n"


def load_artifacts(folder):
    """ARTIFACTS.md (artifacts.py) -> опись, связи, служебные шаги, значения из выборки, статус разбора."""
    path = folder / "ARTIFACTS.md"
    text = path.read_text(encoding="utf-8") if path.is_file() else ""
    try:
        where = str(path.parent.resolve().relative_to(Path.cwd().resolve())).replace("\\", "/")
    except ValueError:
        where = str(path.parent).replace("\\", "/")
    return {"inventory": art.rows_of(text, "Опись"), "links": [r[:3] for r in art.rows_of(text, "Связь шагов") if len(r) >= 3],
            "service": [r[:2] for r in art.rows_of(text, "Служебные шаги") if len(r) >= 2],
            "values": [r[:4] for r in art.rows_of(text, "Значения из выборки") if len(r) >= 4],
            "status": art.meta_line(text, "Разбор агентом") or "-", "folder": where}


def read_check(folder):
    text = (folder / "TC-CHECK.md").read_text(encoding="utf-8") if (folder / "TC-CHECK.md").is_file() else ""
    status = re.search(r"- Статус: (\w+)", text)
    avg = re.search(r"- Средняя оценка: (\d+)", text)
    blocking = re.findall(r"^\| (TC-\d+) \| ([^|]+) \|[^|]+\| да \|", text, re.M)
    return {"status": status.group(1) if status else "-", "avg": avg.group(1) if avg else "-",
            "blocking": [b[0] + " " + b[1].strip() for b in blocking]}


def build(key, force):
    folder = tcc.pp.autotest_dir(key)
    if not (folder / "TC.md").is_file():
        print("НЕТ TC.md: " + str(folder / "TC.md") + " - сначала tc_convert.py")
        return 2
    plan = tcc.pp.plan_file(key)
    old_package = re.search(r"(?m)^package:\s*(\S+)", plan.read_text(encoding="utf-8")) if plan.is_file() else None
    if plan.is_file() and not force:
        status = re.search(r"(?m)^plan_status:\s*(\S+)", plan.read_text(encoding="utf-8"))
        if status and status.group(1) != "draft":
            print("ПЛАН УЖЕ ЕСТЬ: plan_status " + status.group(1) + " - не перезаписываю (перестроить: --force)")
            return 1
    check = read_check(folder)
    if check["status"] == "-":
        print("НЕТ TC-CHECK.md: сначала tc_check.py " + key)
        return 2
    tc = tcc.parse_tc(folder / "TC.md")
    env = load_env()
    rows = []
    for s in tc["steps"]:
        rows.extend(split_step(s))
    rows = classify_rows(rows, env.get("project", {}).get("ui_lib", "-"))
    arts = load_artifacts(folder)
    service = {r[0]: r[1] for r in arts["service"]}
    for r in rows:
        reason = service.get(str(r["n"])) or tcc.service_reason(r["action"] + " " + r["expected"])
        if reason:
            r.update(type="SERVICE", conf="HIGH", bind="-", why="служебный: " + reason.replace("скрипт: ", "").replace("агент: ", ""))
    by_n = {}
    for r in rows:
        by_n.setdefault(str(r["n"]), []).append(r)
    for v in arts["values"]:
        for r in by_n.get(v[1], [])[:1]:
            r["bind"] = "produces"
        for n in re.findall(r"\d+", v[3]):
            for r in by_n.get(n, []):
                if r["bind"] in ("-", "produces") and n != v[1]:
                    r["bind"] = "uses " + v[1]
    groups = gen_steps(rows)
    consts = constants(rows, {v[0] for v in arts["values"]}, key)
    vars_ = variables(rows, arts["values"])
    needed = {g["group"] for g in groups}
    index = plan_peers.add_to_index(key, class_index(env, needed), needed)
    needs = env_needs(tc, rows, env)
    text = render(tc, check, env, rows, groups, consts, vars_, index, needs, arts, old_package.group(1) if old_package else "-")
    plan.write_text(re.sub(r"(?m)^(tc_status:[^\n]*)$", r"\1\ntc_hash: " + tc_hash(key), text, count=1), encoding="utf-8")
    if force and reset_generation(key):
        print("СБРОС: план перестроен - прошлые фрагменты, компиляция и находки удалены, все G todo, генерация заново")
    low = [r["id"] for r in rows if r["conf"] == "LOW" or r["group"] == "UNKNOWN_GROUP" or r["type"] == "UNKNOWN_TYPE"]
    print("ФАЙЛ: " + str(plan).replace("\\", "/"))
    print("ШАГОВ: %d · G: %d · КОНСТАНТ: %d · ПЕРЕМЕННЫХ: %d" % (len(rows), len(groups), len(consts), len(vars_)))
    print("ПРОВЕРИТЬ: " + (", ".join(low) if low else "нет - все шаги с уверенностью HIGH или MEDIUM"))
    missing = [n[1] + " (" + n[0] + ")" for n in needs if n[5] == "нет" and n[2] != "RECOMMENDED"]
    print("ОКРУЖЕНИЕ: " + ("нет в сборке: " + ", ".join(missing) if missing else "все технологии ТК найдены в сборке или не проверяются"))
    if style_choice(env) == "-":
        print("АРХИТЕКТУРА: не выбрана - спроси человека «steps или flow», ответ: tc_plan.py style " + key + " <steps|flow>")
    if arts["status"] == "нужен":
        print("АРТЕФАКТЫ: разбор агентом не закончен - artifacts.py task " + key + " -> pvatf-artifacts -> artifacts.py merge " + key)
    if env == {}:
        print("ЗАМЕТКА: нет ENV.json - пакет, базовый класс и библиотека UI не определены (pvatf-kit-env-check не запускался)")
    return 0


def table(text, title):
    sect = re.search(r"(?ms)^## " + re.escape(title) + r"\s*\n(.*?)(?=^## |\Z)", text)
    rows = []
    for line in (sect.group(1) if sect else "").split("\n"):
        cells = [c.strip() for c in re.split(r"(?<!\\)\|", line.strip())[1:-1]]
        if cells and not set(cells[0]) <= set("-:") and cells[0] not in ("Шаг", "G", "Имя", "Значение", "Файл", "Ключ"):
            rows.append(cells)
    return rows


def tc_hash(key):
    """Отпечаток TC.md изменения: новый ТК (исправленный после FAIL, другой файл) меняет его."""
    import hashlib
    path = tcc.pp.autotest_dir(key, create=False) / "TC.md"
    try:
        data = path.read_text(encoding="utf-8").replace("\r\n", "\n")
    except OSError:
        return "-"
    return hashlib.sha1(data.encode("utf-8")).hexdigest()[:12]


def reset_generation(key, only=None):
    """План изменён после генерации: G -> todo, их фрагменты, компиляция и находки удаляются; CHECK.md и запуск -
    тоже (код изменится). only=None - все G; список - только эти G, остальные G остаются как есть.
    Было что сбрасывать - True."""
    plan = tcc.pp.plan_file(key, create=False)
    text = plan.read_text(encoding="utf-8") if plan.is_file() else ""
    gens = table(text, "3. Порядок генерации")
    chosen = [g[0] for g in gens] if only is None else list(only)
    busy = [g[0] for g in gens if len(g) >= 8 and g[7] != "todo" and g[0] in chosen]
    folder = tcc.pp.autotest_dir(key, create=False)
    old = [f for d in ("fragments", "compile", "fix") if (folder / d).is_dir() for f in (folder / d).glob("G-*.md")
           if re.match(r"(G-\d+)", f.name).group(1) in chosen]
    extra = [folder / n for n in ("CHECK.md", "RUN.md", "SUMMARY.md") if (folder / n).is_file()]
    if not busy and not old and (only is not None or not extra):
        return False
    old += extra
    for f in old:
        f.unlink()
    for g in busy:
        text = re.sub(r"(?m)^(\| " + re.escape(g) + r" \|(?:[^|\n]*\|){6}) *\w+ *\|$", lambda m: m.group(1) + " todo |", text, count=1)
    text = re.sub(r"(?m)^(run_status|assembled|test_owner):.*\n", "", text)
    if re.search(r"(?m)^plan_status:\s*(generating|assembled|checked)\s*$", text):
        left = [g for g in table(text, "3. Порядок генерации") if len(g) >= 8 and g[7] != "todo"]
        text = re.sub(r"(?m)^plan_status:\s*\S+", "plan_status: " + ("generating" if left else "planned"), text, count=1)
    plan.write_text(text.rstrip("\n") + "\n| reset | план изменён после генерации: G " + (", ".join(busy) or "-") + " -> todo |\n",
                    encoding="utf-8")
    return True

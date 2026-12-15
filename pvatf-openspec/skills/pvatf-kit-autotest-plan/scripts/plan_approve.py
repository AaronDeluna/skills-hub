#!/usr/bin/env python3
"""Подтверждение плана, очередь, validate. Команды - tc_plan.py."""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tc_common as tcc  # noqa: E402
from plan_common import (GROUP_REF, IMPL, JAVA_NAME, JAVA_PACKAGE, SELF, SKILLS)  # noqa: E402
from plan_build import (load_artifacts, reset_generation, table)  # noqa: E402
from plan_state import (changed_gens, contract_hash, contracts_line, generation_started, plan_hash, tc_changed)  # noqa: E402
import plan_review  # noqa: E402
from plan_task import forget  # noqa: E402
from plan_checks import (detail_problems, put_derived, upgrade_tables)  # noqa: E402


def not_thought_through(key, text):
    """Почему код ещё рано: план не проверен другим агентом или задачи не записаны. Обычный режим - пусто."""
    if not tcc.pp.on():
        return ""
    if not plan_review.reviewed_ok(text):
        return "эту версию плана не проверил агент pvatf-plan-checker"
    tasks = tcc.pp.plan_file(key, create=False).parent / "tasks.md"
    written = tasks.read_text(encoding="utf-8") if tasks.is_file() else ""
    return "" if re.search(r"(?m)^plan: " + plan_hash(text) + r"\s*$", written) else "по этой версии плана не записаны задачи (tasks.md)"


def impact_of(key, text):
    """План изменён после начала кода: что придётся написать заново. Код не начат или договор тот же - пусто."""
    head = dict(re.findall(r"(?m)^(\w+):\s*(.*)$", text.split("\n---", 1)[0]))
    if head.get("contract", "-") == contract_hash(text) or not generation_started(key, text):
        return ""
    every, hit = changed_gens(text)
    rest = [g[0] for g in table(text, "3. Порядок генерации") if g[0] not in hit]
    return "заново - " + (", ".join(hit) or "нет") + ("" if every else "; остаются - " + (", ".join(rest) or "нет"))


def approve(key, whole=False):
    """Человек подтвердил план (разделы 11-16) -> approved: yes <отпечаток>. План изменится - подтверждение снимается.
    Тест из изменения «весь класс» подтверждается только вместе с классом (whole): os_work.py approve."""
    plan = tcc.pp.plan_file(key, create=False)
    text = plan.read_text(encoding="utf-8") if plan.is_file() else ""
    early = not_thought_through(key, text)
    if not early and not whole and tcc.pp.class_of(key):
        early = "тест входит в изменение на весь класс, план подтверждает os_work.py approve"
    if text and early:
        print("НЕЛЬЗЯ: " + early + " - os_work.py next <имя изменения>")
        return 1
    head = dict(re.findall(r"(?m)^(\w+):\s*(.*)$", text.split("\n---", 1)[0]))
    if head.get("plan_status") not in ("planned", "generating", "assembled", "checked"):
        print("НЕЛЬЗЯ: plan_status " + head.get("plan_status", "-") + " - сначала tc_plan.py validate " + key + " (план должен сойтись)")
        return 1
    if head.get("contract", "-") not in ("-", "") and head["contract"] != contract_hash(text) and generation_started(key, text):
        # человек подтвердил изменённый план: код G по старому договору больше не годится - только задетых G
        every, hit = changed_gens(text)
        names = [g[0] for g in table(text, "3. Порядок генерации")]
        if reset_generation(key, None if every else hit):
            print("СБРОС: заново - " + (", ".join(names if every else hit) or "нет") + ("" if every else "; остаются - "
                  + (", ".join(g for g in names if g not in hit) or "нет")) + " · фрагменты, компиляция и находки задетых G удалены")
        text = plan.read_text(encoding="utf-8")
    if re.search(r"(?m)^plan_status:\s*planned\s*$", text) and any(
            len(g) >= 8 and g[7] != "todo" for g in table(text, "3. Порядок генерации")):
        text = re.sub(r"(?m)^plan_status:\s*\S+", "plan_status: generating", text, count=1)  # часть G уже готова
    mark = "approved: yes " + plan_hash(text)
    text = re.sub(r"(?m)^approved:.*$", mark, text, count=1) if re.search(r"(?m)^approved:", text) \
        else re.sub(r"(?m)^(plan_status:[^\n]*)$", r"\1\n" + mark, text, count=1)
    contract = "contract: " + contract_hash(text)  # по нему validate решает, сбрасывать ли G после правки плана
    text = re.sub(r"(?m)^contract:.*$", contract, text, count=1) if re.search(r"(?m)^contract:", text) \
        else re.sub(r"(?m)^(approved:[^\n]*)$", r"\1\n" + contract, text, count=1)
    contracts = contracts_line(text)  # по нему validate и approve находят, какие G задела следующая правка
    text = re.sub(r"(?m)^contracts:.*$", contracts, text, count=1) if re.search(r"(?m)^contracts:", text) \
        else re.sub(r"(?m)^(contract:[^\n]*)$", r"\1\n" + contracts, text, count=1)
    plan.write_text(text.rstrip("\n") + "\n| approve | план подтверждён человеком |\n", encoding="utf-8")
    print("ПОДТВЕРЖДЕНО: " + mark)
    if queue_first(key):
        print("ОЧЕРЕДЬ: план первого теста подтверждён человеком - планы следующих тестов очереди, которые сошлись"
              " (validate), подтверждаются сами")
    print("ДАЛЬШЕ: генерация в этом же чате - перечитай SKILL.md pvatf-kit-autotest-gen, потом его шаги (режим OpenSpec -"
          " os_work.py next <имя изменения>). Состояние - в файлах, после сжатия контекста продолжай по ним")
    return 0

QUEUE_HEAD = "approved_first"  # строка шапки QUEUE.md: ключ ТК, план которого подтвердил человек (первый в очереди)


def queue_rows(key):
    """(путь QUEUE.md, текст, пункт очереди этого ТК или None). Пункт - по ключу или по «Файл источника» TC.md."""
    path = tcc.pp.env_dir() / "QUEUE.md"
    try:
        text = path.read_text(encoding="utf-8")
    except OSError:
        return path, "", None
    tc = (tcc.pp.autotest_dir(key, create=False) / "TC.md")
    origin = re.search(r"(?m)^- Файл источника:\s*(.+?)\s*$", tc.read_text(encoding="utf-8") if tc.is_file() else "")
    norm = lambda v: v.replace("\\", "/").strip().strip("./").rstrip("/")
    for line in text.splitlines():
        cells = [c.strip() for c in line.strip().split("|")[1:-1]]
        if len(cells) == 5 and cells[0].isdigit() and (cells[2] == key or (origin and norm(cells[1]) == norm(origin.group(1)))):
            return path, text, cells
    return path, text, None


def queue_first(key):
    """Человек подтвердил план теста из очереди: первый такой ключ - в шапку QUEUE.md. True - записан сейчас."""
    path, text, row = queue_rows(key)
    if row is None or re.search(r"(?m)^" + QUEUE_HEAD + r":", text):
        return False
    path.write_text(re.sub(r"(?m)^(created:[^\n]*)$", r"\1\n" + QUEUE_HEAD + ": " + key, text, count=1), encoding="utf-8")
    return True


def queue_approved(key):
    """План этого ТК подтверждается без человека: ТК - пункт очереди, а план первого теста очереди человек уже подтвердил."""
    path, text, row = queue_rows(key)
    first = re.search(r"(?m)^" + QUEUE_HEAD + r":\s*(\S+)", text)
    return row is not None and bool(first) and first.group(1) != key


def validate(key):
    plan = tcc.pp.plan_file(key, create=False)
    if not plan.is_file():
        print("НЕТ ПЛАНА " + str(plan).replace("\\", "/") + ": сначала tc_plan.py build " + key)
        return 2
    text = plan.read_text(encoding="utf-8")
    upgraded = upgrade_tables(text)
    if upgraded != text:
        text = upgraded
        plan.write_text(text, encoding="utf-8")
        print("ДОПИСАНО: колонки «Как на фрейме» и «Основание» (разделы 12, 14) и раздел «" + IMPL + "» - заполни по"
              " references/design-rules.md")
    head = dict(re.findall(r"(?m)^(\w+):\s*(.*)$", text.split("\n---", 1)[0]))
    problems = []
    if tc_changed(text):
        problems.append("ТК изменён после построения плана (tc_hash) - план по старому ТК: tc_plan.py build " + key
                        + " --force (os_artifacts.py design делает это сам), потом validate и новое «да» человека")
    if head.get("tc_status") == "FAIL":
        problems.append("tc_status FAIL - тест-кейс не прошёл проверку, нужен исправленный ТК")
    from_code = head.get("method", "-") != "-"  # тест перенесён из старого класса: имя класса - как было, окончание любое
    if not JAVA_NAME.fullmatch(head.get("class", "")) or not (head.get("class", "").endswith("Test") or from_code):
        problems.append("class «" + head.get("class", "") + "» - нужно имя Java с большой буквы и окончанием Test")
    if not JAVA_PACKAGE.fullmatch(head.get("package", "")):
        problems.append("package «" + head.get("package", "") + "» - нужен пакет Java: tc_plan.py package " + key
                        + " (покажет кандидатов и команду)")
    if not head.get("test_file", "").endswith("/" + head.get("class", "") + ".java"):
        problems.append("test_file не оканчивается на /<class>.java")
    pkg_path = head.get("package", "").replace(".", "/")
    if JAVA_PACKAGE.fullmatch(head.get("package", "")) and ("/" + pkg_path + "/") not in head.get("test_file", ""):
        problems.append("test_file не лежит в каталоге пакета " + pkg_path)
    if head.get("step_style") not in ("steps", "flow"):
        problems.append("архитектура тестов не выбрана (step_style «" + head.get("step_style", "-") + "») - спроси человека"
                        " «Как писать тесты: steps - классы шагов, или flow - FlowRunner и классы-флоу?», ответ:"
                        " tc_plan.py style " + key + " <steps|flow>")
    arts = load_artifacts(tcc.pp.autotest_dir(key, create=False))
    if arts["status"] == "нужен":
        problems.append("разбор артефактов не закончен - artifacts.py task " + key + " -> агент pvatf-artifacts -> artifacts.py merge " + key)
    steps = table(text, "2. Шаги")
    gens = {r[0]: r for r in table(text, "3. Порядок генерации")}
    linked = {r[0] for r in table(text, "9. Запросы из артефактов")}
    if arts["inventory"]:
        for r in steps:
            if len(r) >= 11 and r[3] == "OPERATION" and r[4] in ("integration", "db", "kafka") and r[0].split(".")[0] not in linked:
                problems.append("шаг " + r[0] + ": запрос без связи с описью артефактов (раздел 9) - разбор агентом pvatf-artifacts"
                                " должен назвать A-n или «нет в артефактах»")
    if not steps:
        problems.append("раздел 2 пуст")
    for r in steps:
        if len(r) < 11:
            problems.append("шаг " + r[0] + ": в строке не 11 колонок")
            continue
        if r[3] == "UNKNOWN_TYPE" or r[4] == "UNKNOWN_GROUP" or r[5] == "UNKNOWN_TECHNOLOGY":
            problems.append("шаг " + r[0] + ": тип или группа UNKNOWN - выбери по references/classify.md")
        elif r[7] == "LOW" and "выбрано по" not in r[8]:
            problems.append("шаг " + r[0] + ": уверенность LOW - проверь тип, группу, технологию и G по references/classify.md"
                            " и допиши в колонку «Основание» «выбрано по <маркер>»")
        if r[4] not in GROUP_REF:
            problems.append("шаг " + r[0] + ": группа «" + r[4] + "» не из списка " + ", ".join(GROUP_REF))
        if r[10] not in gens:
            problems.append("шаг " + r[0] + ": G «" + r[10] + "» нет в разделе 3")
    covered = {s.strip() for g in gens.values() for s in g[1].split(",")}
    for r in steps:
        if r[0] not in covered:
            problems.append("шаг " + r[0] + " не входит ни в одну G раздела 3")
    for g, r in gens.items():
        if len(r) < 8:
            problems.append(g + ": в строке не 8 колонок")
            continue
        ref = SKILLS / "pvatf-kit-autotest-gen" / "references" / r[5]
        if r[2] not in GROUP_REF or r[5] != GROUP_REF.get(r[2]):
            problems.append(g + ": справка «" + r[5] + "» не соответствует группе " + r[2])
        elif not ref.is_file():
            problems.append(g + ": нет файла справки " + str(ref) + " (скилл pvatf-kit-autotest-gen не установлен?)")
    for c in table(text, "4. Константы"):
        if re.fullmatch(r"EXPECTED_[0-9_]+", c[0]):
            problems.append("константа " + c[0] + ": имя по значению - назови по полю, которое проверяет шаг (EXPECTED_ACC_STATE)")
        if c[0] != "-" and (len(c) < 6 or c[2] not in ("GLOBAL_CONSTANTS_CLASS", "TEST_CLASS_STATIC_FINAL", "CONFIG_OWNER",
                                                     "PROPERTIES_FILE", "TESTDATA_FILE_REF", "ENUM", "REUSE_FRAGMENT")):
            problems.append("константа " + c[0] + ": источник «" + (c[2] if len(c) > 2 else "-") + "» - выбери по references/classify.md, раздел «Константы»")
    if head.get("step_style") == "flow":  # тест - одна цепочка FlowRunner по одному классу-флоу (MR-44)
        flows = sorted({m[1] for m in table(text, "12. Методы шагов") if len(m) >= 2 and re.fullmatch(r"[A-Z]\w*", m[1])})
        if len(flows) > 1:
            problems.append("стиль flow: в разделе 12 нужен один класс-флоу на тест (цепочка FlowRunner идёт по одному"
                            " флоу), сейчас: " + ", ".join(flows) + " - оставь один, методы остальных перенеси в него")
    problems += detail_problems(text, head, steps)
    if problems:
        for p in problems:
            print("ПРОБЛЕМА: " + p)
        print("ИТОГ: план не сошёлся, проблем " + str(len(problems)))
        if not head.get("approved", "no").startswith("no"):  # сломанный план не может оставаться подтверждённым
            plan.write_text(re.sub(r"(?m)^approved:.*$", "approved: no", text, count=1), encoding="utf-8")
            print("ПОДТВЕРЖДЕНИЕ: снято - план изменён и не сошёлся")
        return 1
    if not plan_review.remarks(key, "план"):
        forget(key)  # план сошёлся, замечаний проверки нет - счёт кругов планировщика заново
        import asked
        asked.clear(key, "plan")
    approved = head.get("approved", "no").split()
    still = len(approved) == 2 and approved[0] == "yes" and approved[1] == plan_hash(text)
    impact = "" if still else impact_of(key, text)
    if impact:
        # договор изменился: код задетых G - по старому договору. Удаляет его approve - после «да» человека
        every = changed_gens(text)[0]
        print("ПРАВКА ПЛАНА ПОСЛЕ ГЕНЕРАЦИИ: " + impact + ("" if not every else " (правка общей части плана - заново все G)")
              + ". Код задетых G (фрагменты, компиляция, находки) удалит approve после «да» человека; тест-класс пересоберёт assemble")
    mark = "approved: " + ("yes " + approved[1] if still else "no")
    text = re.sub(r"(?m)^approved:.*$", mark, text, count=1) if re.search(r"(?m)^approved:", text) \
        else re.sub(r"(?m)^(plan_status:[^\n]*)$", r"\1\n" + mark, text, count=1)
    if not (still and head.get("plan_status") in ("generating", "assembled", "checked")):
        # план тот же, что подтвердил человек, - генерация продолжается с того же места, иначе снова planned
        text = re.sub(r"(?m)^plan_status:\s*\S+", "plan_status: planned", text, count=1)
    text = put_derived(text)
    text = text.rstrip("\n") + "\n| validate | план сошёлся: шагов %d, G %d |\n" % (len(steps), len(gens))
    plan.write_text(text, encoding="utf-8")
    now = re.search(r"(?m)^plan_status:\s*(\S+)", text)
    print("ИТОГ: план сошёлся, plan_status: %s · шагов %d · G %d" % (now.group(1) if now else "planned", len(steps), len(gens)))
    if tcc.pp.on():
        if not still:
            print("ДАЛЬШЕ: os_work.py next <имя изменения> - проверка плана, задачи и вопрос человеку")
        return 0
    if not still and impact:
        print("ПОДТВЕРЖДЕНИЕ: нужно - план изменён после генерации. Покажи человеку изменённые строки плана и спроси одной строкой"
              " «План изменён: <что изменено>. Код G " + impact + ". План верен? да / номер строки и как исправить»;"
              " «да» -> " + SELF + " approve " + key + ". Согласие человека на правку до этой строки - не «да»: спроси")
    elif not still:
        print("ПОДТВЕРЖДЕНИЕ: нужно - покажи человеку разделы 11-16 design.md (файлы, методы шагов, проверки, настройки, реализация по G - раздел 14а, привязка шагов, планируемые изменения) и"
              " спроси «План верен? да / номер строки и как исправить»; «да» -> " + SELF + " approve " + key)
    return 0

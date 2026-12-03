#!/usr/bin/env python3
"""Разбор шагов ТК: тип, группа, G, константы, классы проекта. Команды - tc_plan.py."""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tc_common as tcc  # noqa: E402
from plan_common import (CLASS_HINTS, JAVA_NAME)  # noqa: E402


def split_step(s):
    """Шаг с несколькими действиями -> подшаги n.1, n.2 (по «;», «, затем», « и » перед глаголом)."""
    parts = [p.strip(" ,.") for p in re.split(r";|,\s*затем\s+|,\s*после этого\s+|\s+и\s+(?=[а-яё]+(?:ть|ти|сь)\b)", s["action"]) if p.strip(" ,.")]
    acting = [p for p in parts if tcc.actions_in(p)]
    if len(parts) < 2 or len(acting) < 2:
        return [dict(s, id=str(s["n"]))]
    rows = []
    for index, part in enumerate(parts, 1):
        last = index == len(parts)
        rows.append({"n": s["n"], "id": "%d.%d" % (s["n"], index), "action": part,
                     "data": s["data"] if index == 1 or last else "", "expected": s["expected"] if last else ""})
    return rows


def classify_rows(rows, ui_lib):
    for r in rows:
        r["type"] = tcc.step_type(r["action"])
        if r["type"] == "UNKNOWN_TYPE":
            r["type"] = tcc.step_type(r["action"] + " " + r["expected"])
        group, tech, label, conf, found = tcc.classify(r["action"] + " " + r["data"])
        if group == "UNKNOWN_GROUP":
            group, tech, label, conf, found = tcc.classify(r["expected"])
            conf = "MEDIUM" if conf == "HIGH" else conf
        r.update(group=group, tech=tech, label=label, conf=conf, why=", ".join(found[:3]) or "-")
    for index, r in enumerate(rows):
        if r["group"] != "UNKNOWN_GROUP":
            continue
        near = [rows[i] for i in (index - 1, index + 1) if 0 <= i < len(rows) and rows[i]["group"] != "UNKNOWN_GROUP"]
        if near:
            r.update(group=near[0]["group"], tech=near[0]["tech"], label=near[0]["label"], conf="LOW",
                     why="унаследовано от шага " + near[0]["id"])
    for r in rows:
        if r["group"] == "ui":
            r["tech"] = "Работа с UI Selenide" if "selenide" in ui_lib else "Работа с UI Playwright"
    last_op = {}
    for r in rows:
        refs = re.findall(r"(?:из|на|в)\s+шаг[аеу]?\s*(?:№\s*)?(\d+)", tcc.lower(r["action"] + " " + r["data"]))
        low = tcc.lower(r["action"] + " " + r["expected"])
        if refs:
            r["bind"] = "uses " + refs[0]
        elif r["type"] == "ASSERT" and r["group"] in last_op and re.search(r"ответ|результат|код|пол[еяю]|jsonpath|запис|сообщени|значени", low):
            r["bind"] = "uses " + last_op[r["group"]]
        elif r["type"] in ("OPERATION", "AUTH_SESSION") and r["group"] in ("integration", "db", "kafka", "other"):
            r["bind"] = "produces"
        else:
            r["bind"] = "-"
        if r["type"] in ("OPERATION", "AUTH_SESSION"):
            last_op[r["group"]] = r["id"]
    return rows


def gen_steps(rows):
    """Шаги генерации: новая G при смене группы или технологии, при переходе на новый экран UI,
    после 4 шагов в одной G. Проверка своего запроса остаётся в G запроса. Служебный шаг (SERVICE) -
    в текущую G, новую не открывает."""
    groups, current = [], None
    for r in rows:
        if r["type"] == "SERVICE" and current is not None:
            current["rows"].append(r)
            r["g"] = current["id"]
            continue
        fresh = (current is None or r["group"] != current["group"] or r["tech"] != current["tech"]
                 or (r["group"] in ("ui", "mobile") and r["type"] == "NAVIGATION")
                 or (len(current["rows"]) >= 4 and not r["bind"].startswith("uses")))
        if fresh:
            current = {"id": "G-%d" % (len(groups) + 1), "group": r["group"], "tech": r["tech"], "label": r["label"], "rows": []}
            groups.append(current)
        current["rows"].append(r)
        r["g"] = current["id"]
    return groups


def field_name(row):
    """Поле, которое проверяет шаг: последний латинский идентификатор действия (result.accInfo.accState ->
    ACC_STATE, acc_state -> ACC_STATE). Нет -> STEP_<id>. Имя константы - по смыслу, не по значению."""
    names = re.findall(r"[A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z_][A-Za-z0-9_]*)*", row["action"])
    names = [n for n in names if not re.fullmatch(r"(?i)get|post|put|patch|delete|http|https|json|jsonpath|sql|select|null|true|false|v\d+", n)]
    if not names:
        return "STEP_" + row["id"].replace(".", "_")
    last = names[-1].split(".")[-1]
    return re.sub(r"(?<=[a-z0-9])(?=[A-Z])", "_", last).upper().strip("_") or "STEP_" + row["id"].replace(".", "_")


def body_file(key, step):
    """Файл тела запроса: ключ в имени, чтобы тесты не затирали данные друг друга."""
    return "testdata/" + (key.lower() + "-" if key else "") + step.replace(".", "-") + "-body.json"


def constants(rows, skip_values=(), key=""):
    """Константы плана. Одно значение у разных полей - разные константы (имя по полю). Значения из выборки
    (skip_values) константами не становятся: в тесте это переменная шага-источника."""
    found, names = [], set()

    def add(name, value, source, shape, row):
        if value in skip_values:
            return
        for c in found:
            if c["value"] == value and re.sub(r"_\d+$", "", c["name"]) == name:
                if row["id"] not in c["used"]:
                    c["used"].append(row["id"])
                return
        base, k = name, 2
        while name in names:
            name = base + "_" + str(k)
            k += 1
        names.add(name)
        found.append({"name": name, "value": value, "source": source, "shape": shape, "step": row["id"], "used": [row["id"]]})

    for r in rows:
        data, expected = r["data"].replace("<br>", "\n"), r["expected"].replace("<br>", "\n")
        both = r["action"] + "\n" + data + "\n" + expected
        for m in re.finditer(r"https?://[^\s<>\"']+", both):
            add(r["label"].upper().replace("-", "_") + "_URL", m.group(), "PROPERTIES_FILE", "PROPERTIES_REF", r)
        for m in re.finditer(r"(?<![\w:/])(/[A-Za-z0-9_\-{}.]+(?:/[A-Za-z0-9_\-{}.]+)+)", both):
            if "http" in both[max(0, m.start() - 60):m.start()]:
                continue
            tail = re.sub(r"[^A-Za-z0-9]+", "_", m.group(1).rstrip("/").split("/")[-1]).strip("_")
            add("PATH_" + re.sub(r"(?<=[a-z])(?=[A-Z])", "_", tail).upper(), m.group(1), "TEST_CLASS_STATIC_FINAL", "LOCAL_FIELD_REF", r)
        for m in re.finditer(r"(?i)\b(код\w*(?:\s+ответа)?|статус\w*|status\s*code)\D{0,12}\b([1-5]\d\d)\b", both):
            add("EXPECTED_STATUS_CODE", m.group(2), "TEST_CLASS_STATIC_FINAL", "LOCAL_FIELD_REF", r)
        for m in re.finditer(r"(?is)\b(SELECT|INSERT|UPDATE|DELETE)\b.+?(?:;|$)", data + "\n" + r["action"]):
            add("QUERY_" + m.group(1).upper(), m.group().strip().rstrip(";"), "TEST_CLASS_STATIC_FINAL", "LOCAL_FIELD_REF", r)
        for m in re.finditer(r"(?i)(?:топик\w*|topic)\s*[:=]?\s*[«\"`']?([A-Za-z0-9_.\-]{3,})", both):
            add("TOPIC_" + re.sub(r"[^A-Za-z0-9]+", "_", m.group(1)).upper(), m.group(1), "PROPERTIES_FILE", "PROPERTIES_REF", r)
        for m in re.finditer(r"(?i)pattern\s*:\s*(\^\S+\$)", both):
            add("PATTERN", m.group(1), "TEST_CLASS_STATIC_FINAL", "LOCAL_FIELD_REF", r)
        for m in re.finditer(r"(?i)jsonpath\s*:\s*(\$[\w.\[\]]+)", both):
            add("JSON_PATH_" + re.sub(r"[^A-Za-z0-9]+", "_", m.group(1).strip("$.")).upper(), m.group(1), "TEST_CLASS_STATIC_FINAL", "LOCAL_FIELD_REF", r)
        body = re.search(r"\{[\s\S]*\}", data)
        if body and ('"' in body.group() or ":" in body.group()) and r["group"] in ("integration", "kafka"):
            add("BODY_" + r["id"].replace(".", "_"), body_file(key, r["id"]), "TESTDATA_FILE_REF", "FILE_NAME_REF", r)
        if r["group"] not in ("ui", "mobile"):
            for m in re.finditer(r"[\"«]([^\"»]{1,60})[\"»]", expected):
                value = m.group(1).strip()
                if value and not value.startswith("__"):
                    add("EXPECTED_" + field_name(r), value, "TEST_CLASS_STATIC_FINAL", "LOCAL_FIELD_REF", r)
    return found


def camel(field):
    parts = [p for p in re.split(r"[^A-Za-z0-9]+|(?<=[a-z0-9])(?=[A-Z])", field) if p]
    return (parts[0].lower() + "".join(p[:1].upper() + p[1:].lower() for p in parts[1:])) if parts else "value"


def variables(rows, values=()):
    found = []
    for v in values:
        found.append((camel(v[2]), v[1], "результат шага " + v[1] + ": поле " + v[2] + " (в тесте вместо значения " + v[0] + ")"))
    for r in rows:
        for m in re.finditer(r"__([A-Za-z][A-Za-z0-9_]*)__", r["data"] + " " + r["action"]):
            name = m.group(1)[0].lower() + m.group(1)[1:]
            if name not in [v[0] for v in found]:
                found.append((name, r["id"], "генерируется перед шагом"))
        if r["bind"] == "produces":
            found.append(("response" + r["id"].replace(".", "_"), r["id"], "результат шага"))
    return found


def class_index(env, groups_needed):
    roots = env.get("project", {}).get("test_roots") or [str(p) for p in Path(".").glob("**/src/test/java") if "target" not in p.parts]
    index = {}
    for root in roots:
        for path in sorted(Path(root).rglob("*")):
            if path.suffix not in (".java", ".kt") or any(part in ("target", "build") for part in path.parts):
                continue
            try:
                source = path.read_text(encoding="utf-8")
            except (OSError, UnicodeDecodeError):
                continue
            if re.search(r"@(Test|ParameterizedTest)\b", source):
                continue
            methods = re.findall(r"(?m)^\s*public\s+(?:static\s+)?[\w<>\[\], ?]+\s+([a-z]\w*)\s*\(", source)
            if path.stem.endswith("Flow") or re.search(r"\bimplements\s+[\w, ]*\bFlow\b", source):
                # класс-флоу проекта (MR-44): тест стиля flow дополняет его, а не заводит новый (переиспользование)
                index.setdefault("flow", []).append((str(path).replace("\\", "/"), path.stem, methods[:30]))
            for group, pattern in CLASS_HINTS:
                if group in groups_needed and re.search(pattern, source):
                    index.setdefault(group, []).append((str(path).replace("\\", "/"), path.stem, methods[:30]))
    return index


def class_name(tc):
    """Имя тест-класса - из ключа ТК: DEPOEFS-T1906 -> Depoefs1906Test. Русские слова латиницей (транслит) в имена
    не попадают: это нарушает соглашения Java проекта. ТК нет (ключ NOTC-<n>) - имя из строки «Класс теста» TC.md."""
    given = tc.get("fields", {}).get("Класс теста", "-")
    code = tc.get("fields", {}).get("Источник", "-") == "code"  # старый тест: имя класса один в один, без окончания Test тоже
    if given != "-" and JAVA_NAME.fullmatch(given) and (given.endswith("Test") or code):
        return given
    parts = re.findall(r"[A-Za-z]+|[0-9]+", tc["key"])
    code = next((p for p in parts if p.isalpha() and p.upper() != "T"), "Case")
    digits = "".join(p for p in parts if p.isdigit())
    name = code[:1].upper() + code[1:].lower() + digits + "Test"
    return name if JAVA_NAME.fullmatch(name) else "Case" + digits + "Test"


def java_name(name):
    """Имя метода без нижнего подчёркивания (MR-45): testRMOCBack_11 -> testRMOCBack11, check_status -> checkStatus."""
    parts = name.split("_")
    return parts[0] + "".join(p[:1].upper() + p[1:] for p in parts[1:])


def test_method(tc):
    """Имя тест-метода: из старого теста (строка «Метод теста» TC.md), «_» убран по MR-45; иначе «-» (сборщик возьмёт из имени класса)."""
    given = tc.get("fields", {}).get("Метод теста", "-")
    return java_name(given) if re.fullmatch(r"[a-z][A-Za-z0-9_]*", given) else "-"

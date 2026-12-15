#!/usr/bin/env python3
"""Общие проверки Java-кода и компиляция проекта для скиллов pvatf-kit-autotest-gen и pvatf-kit-autotest-review.

Модуль, а не команда: его импортируют at_tools.py и review.py из той же папки scripts/.
Python 3.8+, только стандартная библиотека.
"""
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pvatf_paths as pp  # noqa: E402 - копия shared/scripts

ENV_JSON = pp.env_dir() / "ENV.json"

# (правило, регулярное выражение, что не так) - одна строка кода, комментарии не проверяются
CHECKS = [
    ("MR-33", r"(^|[^A-Za-z0-9_])var +[A-Za-z_][A-Za-z0-9_]* *(=|:)", "var вместо явного типа"),
    ("MR-29", r"Assertions\.|\bassert(Equals|True|False|NotNull|Null|That|All|Throws)\(|SoftAssertions|org\.junit\.Assert\b|org\.testng\.Assert\b", "JUnit/AssertJ-проверка вместо matcher фрейма"),
    ("MR-41", r"\.as\([A-Z][A-Za-z0-9_]*\.class\)|readValue\(|fromJson\(|\.getObject\(", "ответ превращают в объект (DTO)"),
    ("MR-4", r"^(?!.*@ru\.sber\.qa\.allure\.system\.System\b)[^/*\"]*[^A-Za-z0-9_.\"](org|com|ru|io|java)\.[a-z0-9_]+\.[a-z0-9_.]+\.[A-Z]", "полное имя класса в коде вместо import"),
    ("MR-43", r"\b(log|logger|LOG|LOGGER)\.(info|debug|trace|warn|error)\(|System\.(out|err)\.print|\.prettyPrint\(|\.prettyPeek\(", "ручное логирование"),
    ("MR-48", r"implements [A-Za-z.]*(Matcher|Condition)\b|List<[A-Za-z.]*Matcher>|matchers\.add\(|JacksonHelper|JsonNode|textOrNull|intOrNull|assertAll\(", "своя конструкция вокруг matcher или разбор ответа руками"),
    ("MR-49", r"^\s+(public |private |protected )?(static )?(final )?(class|interface|enum|record) [A-Z]", "вложенный класс"),
    ("MR-47", r"ConfigFactory\.create|new Properties\(\)|getResourceAsStream\([^)]*\.properties|ResourceBundle\.getBundle|System\.(getProperty|getenv)\(", "своё чтение настроек"),
    ("MR-52", r"(Path\.of|Paths\.get|new File|new FileInputStream|new FileReader)\(\s*\"(\./)?src/", "файл данных читают по пути от корня проекта: читай как ресурс classpath (путь без src/test/resources)"),
    ("MR-53", r"ofPattern\(\s*\"[^\"]*HH:mm\"\s*\)", "время сравнивают строкой до минуты: на смене минуты тест падает - сравнивай с допуском из ТК"),
    ("MR-47", r"readOptionalPropertyFileFromClasspath\(|readPropertyFileFromClasspath\(|\"perfeccionista\.properties\"", "свои настройки читают из perfeccionista.properties: там только ключи фрейма, свои - отдельный файл и своя конфигурация"),
    ("MR-15", r"\"https?://|\"(jdbc|kafka|ldap)s?:|(password|passwd|token|secret)\s*=\s*\"[^\"]+\"", "адрес или секрет прямо в коде - только ключ настроек"),
    ("MR-45", r"(^|[ .(])[a-z][A-Za-z0-9]*_[A-Za-z0-9_]*( *\(| *=| *;|,|\))", "имя с нижним подчёркиванием"),
    ("MR-14", r"Thread\.sleep|TimeUnit\.[A-Z]+\.sleep", "sleep вместо ожидания фрейма"),
    ("MR-21", r"\b(TODO|FIXME)\b|TODO-CONST|ЗАПОЛНИ", "TODO или метка ЗАПОЛНИ каркаса в коде - место не доделано"),
    ("STUB", r"//\s*STUB\b", "заглушка: шаг не сгенерирован"),
    ("MR-54", r"^\s*(public |protected |private )?(static )?(final )?[\w<>\[\],.? ]+\s[a-z]\w*\s*\([^()]*,[^()]*\)\s*(throws [\w., ]+)?\{",
     "больше 5 параметров - один объект входных данных с билдером"),
]
# только для тест-класса (класса с @Test)
TEST_ONLY = [("MR-42", r"^\s*(private|protected|static) [^=]*\([^)]*\)\s*(throws [A-Za-z, ]+)?\{", "вспомогательный метод в тест-классе (место - класс шагов)")]
# правила, которые ищутся и в комментариях
IN_COMMENTS = ("MR-21", "STUB")


def read(path):
    try:
        return Path(path).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return ""


def comment_lines(lines):
    """Номера строк (с 1), которые целиком комментарий, import или package."""
    result, in_block = set(), False
    for number, line in enumerate(lines, 1):
        trimmed = line.strip()
        if trimmed.startswith("/*"):
            in_block = True
        if in_block or trimmed.startswith("//") or trimmed.startswith("*") or trimmed.startswith("import ") or trimmed.startswith("package "):
            result.add(number)
        if "*/" in trimmed:
            in_block = False
    return result


def params(line):
    """Число параметров в объявлении метода на одной строке. Запятые внутри <...> не считаются."""
    inside = line[line.find("(") + 1:line.rfind(")")]
    while re.search(r"<[^<>]*>", inside):
        inside = re.sub(r"<[^<>]*>", "", inside)
    return len([p for p in inside.split(",") if p.strip()])


def scan_items(lines, checks, layer=True):
    """Находки по строкам: список (правило, номер строки, что не так, строка).
    layer=False - без проверок слоя шагов (файл человека, в который G дописал метод)."""
    found, comments = [], comment_lines(lines)
    for number, line in enumerate(lines, 1):
        for rule, pattern, message in checks:
            if number in comments and rule not in IN_COMMENTS:
                continue
            if re.search(pattern, line, re.ASCII):
                if rule == "MR-49" and re.search(r"static (final )?class [A-Za-z]*Builder\b", line):
                    continue
                if rule == "MR-15" and re.match(r"\s*@(Link|TmsLink|Issue)\s*\(", line):
                    continue  # ссылка allure на ТК или задачу - не адрес стенда и не секрет
                if rule == "MR-54" and params(line) <= 5:
                    continue
                if rule == "MR-53" and not re.search(r"(?i)contains\(", line + (lines[number - 2] if number > 1 else "")):
                    continue  # формат до минуты без сравнения «содержит» - не находка
                found.append((rule, number, message, line.strip()[:140]))
    if any(rule == "MR-42" for rule, _, _ in checks):  # тест-класс
        found += flow_chains(lines, comments)
    if layer:
        found += layer_checks(lines, comments)
    return found


# имя с номером на конце: response2, data1. Не находка: sha256, base64, utf8, md5, v2 - номер часть имени
NUMBERED = re.compile(r"^\s*(?:(?:private|protected|public|static|final)\s+)*[A-Z][\w<>\[\],.?]*(?:<[^=;()]*>)?\s+([a-z][A-Za-z]*[A-Za-z](\d+))\s*(=|;|,|\))")
NUMBER_OK = re.compile(r"(?i)(sha|md|base|utf|iso|crc|ipv|http|oauth|x|v|s)\d+$")
FIELD = re.compile(r"^\s*(?:private|protected|public)\s+(?!static\b)(?:final\s+)?[\w<>\[\],.? ]+\s+(\w+)\s*(=[^=]|;)")
LITERAL = re.compile(r'"((?:[^"\\]|\\.){4,})"')
LITERAL_MIN = 2  # MR-15а: значение 2 и более раз в файле - одна константа


def code_view(lines, comments):
    """Строки без комментариев и без содержимого текстовых блоков Java (тройные кавычки): SQL в них - не строки кода."""
    out, in_text = [], False
    for number, line in enumerate(lines, 1):
        if in_text:
            in_text = '"""' not in line
            out.append("")
            continue
        if '"""' in line and line.count('"""') % 2 == 1:
            in_text = True
            out.append(line.split('"""', 1)[0])
            continue
        out.append("" if number in comments else line)
    return out


def layer_checks(lines, comments):
    """Проверки слоя шагов и флоу по всему файлу: имена с номером, повтор строки, одинаковые по смыслу методы,
    метод с возвратом, который меняет поля, isBetween с одинаковыми границами, время строкой до минуты с contains."""
    found, code = [], code_view(lines, comments)
    for number, line in enumerate(code, 1):
        m = NUMBERED.match(line)
        if m and not NUMBER_OK.search(m.group(1)) and not re.match(r"\s*(return|new|throw|else)\b", line):
            found.append(("MR-40", number, "имя с номером " + m.group(1) + ": назови по смыслу - что лежит в переменной"
                          " (fsspDepart, createResponse), а не номер шага ТК", lines[number - 1].strip()[:140]))
        if re.search(r'isBetween\(\s*("[^"]*")\s*,\s*\1\s*\)', line):
            found.append(("MR-48", number, "isBetween с одинаковыми границами - это точное сравнение: equalToText",
                          lines[number - 1].strip()[:140]))
    # MR-15а: одна строка 2 и более раз в файле (кроме имён шагов, аннотаций и самих констант) - одна константа
    places = {}
    for number, line in enumerate(code, 1):
        if re.match(r"\s*(@|\.step\s*\(|.*\bstatic final\b)", line):
            continue
        for lit in set(LITERAL.findall(line)):  # повтор в одной строке (границы isBetween) - не повтор в файле
            places.setdefault(lit, []).append(number)
    for lit, numbers in places.items():
        if len(numbers) >= LITERAL_MIN:
            found.append(("MR-15а", numbers[1], "строка \"" + lit[:40] + "\" в файле " + str(len(numbers)) + " раза (строки "
                          + ", ".join(map(str, numbers[:6])) + "): одна константа в этом классе (MR-15а, случай 1), подставь её во все эти места",
                          lines[numbers[1] - 1].strip()[:140]))
    # MR-53: формат времени до минуты в переменной, переменная сравнивается «содержит»
    for m in re.finditer(r"(\w+)\s*=\s*[^;]*ofPattern\(\s*\"[^\"]*HH:mm\"\s*\)", "\n".join(code)):
        name = m.group(1)
        for number, line in enumerate(code, 1):
            if re.search(r"Contains\w*\([^;]*\b" + re.escape(name) + r"\b", line):
                found.append(("MR-53", number, "время " + name + " сравнивают строкой до минуты (contains): на смене минуты"
                              " тест падает - сравни с допуском из ТК (isBetween)", lines[number - 1].strip()[:140]))
    fields = {m.group(1) for line in code for m in [FIELD.match(line)] if m}
    shapes = {}
    for name, line, body, size in methods(lines):
        signature = lines[line - 1]
        assigned = [f for f in fields if re.search(r"(?<![\w.])" + re.escape(f) + r"\s*=[^=]", body)]
        if assigned and not re.search(r"\bvoid\s+" + re.escape(name) + r"\s*\(", signature) and not name.startswith("set"):
            found.append(("MR-58", line, "метод " + name + " возвращает значение и меняет поля " + ", ".join(sorted(assigned))
                          + ": скрытый побочный эффект - поля заполняй в своём методе шага, а этот пусть только возвращает",
                          signature.strip()[:140]))
        shape = re.sub(r"\b\d+\b", "0", body)
        if size >= 2 or len(body) >= 80:
            shapes.setdefault(shape, []).append((name, line))
    for shape, same in shapes.items():
        if len(same) >= 2:
            names = ", ".join(n for n, _ in same)
            for name, line in same[1:]:
                found.append(("MR-55", line, "методы " + names + " отличаются только значениями: один метод с параметром,"
                              " шаги зовут его с разными значениями", lines[line - 1].strip()[:140]))
    return found


def flow_chains(lines, comments):
    """MR-44: в одном методе @Test больше одной цепочки flowRunnerFor - у каждой свой экземпляр флоу,
    значения прошлых шагов теряются. Находка - на второй и следующих цепочках."""
    found, number = [], 0
    while number < len(lines):
        if not re.match(r"\s*@Test\b", lines[number]):
            number += 1
            continue
        # начало тела метода: «) {» в конце строки; скобки в @DisplayName("... {x}") не считаются
        start = next((i for i in range(number, len(lines)) if re.search(r"\)\s*(throws [\w., ]+)?\{\s*(//.*)?$", lines[i])), None)
        if start is None:
            break
        depth, chains, i = 0, 0, start
        while i < len(lines):
            code = re.sub(r'"(?:[^"\\]|\\.)*"', '""', lines[i].split("//", 1)[0])
            if i + 1 not in comments and re.search(r"\bflowRunnerFor\s*\(", code):
                chains += 1
                if chains > 1:
                    found.append(("MR-44", i + 1, "вторая цепочка FlowRunner в одном тесте: у неё новый экземпляр флоу,"
                                  " значения прошлых шагов теряются - все шаги теста в одну цепочку", lines[i].strip()[:140]))
            depth += code.count("{") - code.count("}")
            if depth <= 0 and (i > start or "}" in code):
                break
            i += 1
        number = i + 1
    return found


METHOD_START = re.compile(r"^\s*(public |protected |private )(static )?(final )?(synchronized )?[\w<>\[\],.? ]+\s([a-z]\w*)\s*\(")
DUP_MIN_LINES = 3  # тело короче 3 строк кода (геттер, вызов сервиса) - не дубль


def methods(lines):
    """Методы файла: [(имя, номер строки объявления, нормализованное тело, строк кода в теле)].

    Нормализация: без комментариев, строковые литералы -> "", пробелы схлопнуты. Два метода с
    одинаковым телом отличаются только строками (путь к ресурсу, текст ошибки) - это одна логика.
    """
    out, number = [], 0
    while number < len(lines):
        m = METHOD_START.match(lines[number])
        if not m or re.match(r"\s*(return|new|throw|else|if|for|while)\b", lines[number]):
            number += 1
            continue
        start = number
        while number < len(lines) and "{" not in lines[number].split("//", 1)[0] and ";" not in lines[number]:
            number += 1
        if number >= len(lines) or ";" in lines[number].split("{", 1)[0]:
            number += 1
            continue
        depth, body = 0, []
        i = number
        while i < len(lines):
            code = re.sub(r'"(?:[^"\\]|\\.)*"', '""', lines[i].split("//", 1)[0])
            if i > number:
                body.append(code.strip())
            depth += code.count("{") - code.count("}")
            if depth <= 0:
                break
            i += 1
        code_lines = [b for b in body if b and b not in ("}",) and not b.startswith("*") and not b.startswith("/*")]
        out.append((m.group(5), start + 1, " ".join(" ".join(code_lines).split()), len(code_lines)))
        number = i + 1
    return out


REUSE_MIN = 0.6     # доля общих слов тела: от неё метод проекта - кандидат «та же логика»
REUSE_LIMIT = 15    # кандидатов в задании агенту ревью слоя шагов


def words(body):
    """Слова тела метода без значений: строки и числа не различают логику."""
    return set(re.findall(r"[A-Za-z_]\w*", re.sub(r"\b\d+\b", "", body))) - {"return", "new", "final", "var", "this"}


def reuse_candidates(touched, others, limit=REUSE_LIMIT):
    """Пары «метод из touched - похожий метод проекта» по доле общих слов тела (не меньше REUSE_MIN).
    Строки «<файл>:<строка> <метод> ~ <файл>:<строка> <метод> · сходство <n>%», самые похожие первыми.
    Их проверяет агент ревью слоя шагов: читать весь проект ему не нужно."""
    own, rest, seen = [], [], set()
    touched_real = {Path(t).resolve() for t in touched}
    for path in list(touched) + list(others):
        real = Path(path).resolve()
        if real in seen:
            continue
        seen.add(real)
        for name, line, body, size in methods(read(path).splitlines()):
            item = (str(path), line, name, words(body))
            if size >= 2 and len(item[3]) >= 4:
                (own if real in touched_real else rest).append(item)
    pairs, done = [], set()
    for path, line, name, w in own:
        done.add((path, line))  # пара двух своих методов - 1 раз, не A~B и B~A
        for opath, oline, oname, ow in own + rest:
            if (opath, oline) in done:
                continue
            share = len(w & ow) / max(len(w | ow), 1)
            if share >= REUSE_MIN:
                pairs.append((share, "%s:%d %s ~ %s:%d %s · сходство %d%%" % (path, line, name, opath, oline, oname, round(share * 100))))
    pairs.sort(key=lambda p: -p[0])
    return [text for _, text in pairs[:limit]]


def duplicates(touched, others):
    """MR-55: метод в файлах теста (touched) с тем же телом, что у другого метода проекта.

    touched, others - списки путей .java. Находка - на методе из touched: «вынеси в utils».
    """
    index, seen = {}, set()
    for path in list(touched) + list(others):
        real = Path(path).resolve()
        if real in seen:  # один файл под разными путями (./src/..., абсолютный) - не дубль сам с собой
            continue
        seen.add(real)
        for name, line, body, size in methods(read(path).splitlines()):
            if size >= DUP_MIN_LINES:
                index.setdefault(body, []).append((str(path), line, name))
    found = []
    touched_set = {str(t) for t in touched}
    for body, places in index.items():
        if len(places) < 2:
            continue
        for path, line, name in places:
            if path not in touched_set:
                continue
            other = next(p for p in places if p != (path, line, name))
            found.append("MR-55 %s:%d - тело метода %s совпадает с %s:%d (%s): один метод в <корень>.utils,"
                         " вызывай его из обоих мест: %s" % (path, line, name, other[0], other[1], other[2], name + "(...)"))
    return found


def scan(path, lines, checks, layer=True):
    """Находки строками «<правило> <файл>:<строка> - <что не так>: <код>»."""
    return ["%s %s:%d - %s: %s" % (rule, path, number, message, code) for rule, number, message, code in scan_items(lines, checks, layer)]


def compile_project(timeout, env_json=ENV_JSON):
    """Компиляция командой из ENV.json. Возвращает (статус ok | failed | skipped, строки)."""
    try:
        env = json.loads(read(env_json) or "{}")
    except ValueError:
        env = {}
    argv = env.get("project", {}).get("compile_argv") or env.get("project", {}).get("compile_command", "-").split()
    command = " ".join(argv)
    if not argv or argv == ["-"]:
        return "skipped", ["нет команды компиляции в ENV.json - запусти pvatf-kit-env-check"]
    argv = [shutil.which(argv[0]) or argv[0]] + list(argv[1:])  # Windows: mvn -> полный путь к mvn.cmd
    try:
        result = subprocess.run(argv, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=timeout)
    except subprocess.TimeoutExpired:
        return "failed", ["таймаут " + str(timeout) + " с: " + command]
    except OSError as error:
        return "failed", [str(error)]
    if result.returncode == 0:
        return "ok", [command]
    output = result.stdout.decode("utf-8", "replace").splitlines()
    errors = [l.strip() for l in output if re.search(r"\bERROR\b|error:|cannot find symbol|FAILED", l)]
    if len(errors) > 20:  # вывод обрезан: по 20 строкам нельзя сказать, что ошибки только в одном месте
        return "failed", errors[:20] + [TRUNCATED + str(len(errors) - 20) + " - полный вывод даёт команда " + command]
    return "failed", errors or output[-20:]


TRUNCATED = "ОБРЕЗАНО: строк ошибок ещё "

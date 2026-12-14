#!/usr/bin/env python3
"""Тест-методы и места в коде старого теста (.java, .kt). Общий модуль (копия из shared/scripts), сам не запускается. Нужен для переноса тестов, составления очереди и сборки класса.

Комментарии и строки не мешают: перед поиском они заменяются пробелами той же длины, номера строк не сдвигаются.
Python 3.8+, только стандартная библиотека.
"""
import re
from pathlib import Path

IDENTIFIER = re.compile(r"[^\W\d]\w*")
TEST = ("Test", "ParameterizedTest", "RepeatedTest", "TestFactory", "TestTemplate")
BEFORE = ("BeforeEach", "BeforeAll", "BeforeMethod", "BeforeClass", "Before")
AFTER = ("AfterEach", "AfterAll", "AfterMethod", "AfterClass", "After")
TOKEN = re.compile(r'/\*.*?\*/|//[^\n]*|""".*?"""|"(?:[^"\\\n]|\\.)*"|\'(?:[^\'\\\n]|\\.)\'', re.S)
MODIFIER = re.compile(r"(?:public|protected|private|internal|static|final|abstract|synchronized|default|open|override|suspend)\b")
NAME = re.compile(r"(?:fun\s+(?:<[^>]*>\s*)?|[\w.]+(?:\s*<[^;{}()=]*>)?(?:\s*\[\])?\s+)(\w+)\s*\(")


def is_code(path):
    return str(path).lower().endswith((".java", ".kt"))


def blank(source, strings=True):
    """Код без комментариев (и без содержимого строк) той же длины."""
    def clean(m):
        if not strings and m.group()[0] in "\"'":
            return m.group()
        return re.sub(r"[^\n]", " ", m.group())
    return TOKEN.sub(clean, source)


def pair(text, start, left, right):
    """Позиция скобки, парной к text[start]; нет пары - конец текста."""
    depth = 0
    for i in range(start, len(text)):
        if text[i] == left:
            depth += 1
        elif text[i] == right:
            depth -= 1
            if depth == 0:
                return i
    return len(text) - 1


def line_at(text, pos):
    return text.count("\n", 0, pos) + 1


def methods(source):
    """Методы с аннотациями по порядку: name, notes (аннотации дословно), kind (test, before, after, other),
    mark (аннотация теста), first, start, end - строки: первая аннотация, объявление, конец тела;
    note_at - смещение первой аннотации, body - (начало, конец) тела в исходном тексте, class_name - класс метода, owner - вложенный класс или пусто."""
    text, found, pos = blank(source), [], 0
    classes = [(m.start(), pair(text, m.end() - 1, "{", "}"), m.group(1))
               for m in re.finditer(r"\bclass\s+(\w+)[^;{}]*\{", text)]
    while True:
        m = re.compile(r"@(?!interface\b)[A-Za-z_][\w.]*").search(text, pos)
        if not m:
            return found
        first, names, i = m.start(), [], m.start()
        while True:  # все аннотации и модификаторы подряд
            while i < len(text) and text[i].isspace():
                i += 1
            note = re.compile(r"@([A-Za-z_][\w.]*)").match(text, i)
            word = MODIFIER.match(text, i)
            if note:
                names.append(note.group(1).split(".")[-1])
                i = note.end()
                gap = re.compile(r"\s*\(").match(text, i)
                if gap:
                    i = pair(text, gap.end() - 1, "(", ")") + 1
            elif word:
                i = word.end()
            else:
                break
        notes_end = i
        at = re.compile(r"\s*").match(text, pair(text, i, "<", ">") + 1).end() if text[i:i + 1] == "<" else i
        decl = NAME.match(text, at)
        pos = max(i, m.end())
        if not decl:
            continue
        close = pair(text, decl.end() - 1, "(", ")")
        tail = re.compile(r"[^;{}=]*([{;=])").match(text, close + 1)
        if not tail:
            continue
        if tail.group(1) == "{":
            body = (tail.end(), pair(text, tail.end() - 1, "{", "}"))
        elif tail.group(1) == "=":  # Kotlin: fun test() = runTest { ... }
            open_at, stop = text.find("{", tail.end()), text.find("\n", tail.end())
            body = (tail.end(), pair(text, open_at, "{", "}") + 1 if 0 <= open_at < stop else (stop if stop > 0 else len(text)))
        else:
            body = (tail.end(), tail.end())
        mark = next((n for n in names if n in TEST), "")
        kind = "test" if mark else "before" if set(names) & set(BEFORE) else "after" if set(names) & set(AFTER) else "other"
        inside = [c for c in classes if c[0] < first < c[1]]
        found.append({"name": decl.group(1), "notes": source[first:notes_end], "kind": kind, "mark": mark,
                      "note_at": first, "first": line_at(text, first), "start": line_at(text, decl.start()), "end": line_at(text, body[1]),
                      "body": body, "class_name": inside[-1][2] if inside else "",
                      "owner": inside[-1][2] if len(inside) > 1 else ""})


def read(path):
    try:
        return Path(path).read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError):
        return ""


def tests(path):
    """Тест-методы файла по порядку. Закомментированные тесты и обычные методы не входят."""
    return [m for m in methods(read(path)) if m["kind"] == "test"] if is_code(path) else []


def unclear(path):
    """Почему тесты файла нельзя перенести с теми же именами: [строка]. Пусто - можно."""
    source = read(path)
    return source_issues(source, methods(source))


def source_issues(source, entries):
    """Проверка до записи очереди или ТК, в том числе для уже прочитанного файла."""
    found, names = [], {}
    for m in entries:
        if m["kind"] == "test":
            names.setdefault(m["name"], []).append((m["owner"] + " " if m["owner"] else "") + "строка " + str(m["start"]))
    found += ["имя " + n + " у тестов: " + "; ".join(places) for n, places in names.items() if len(places) > 1]
    marks = len(re.findall(r"@(?:[\w.]+\.)?(?:" + "|".join(TEST) + r")\b", blank(source)))
    known = sum(len(p) for p in names.values())
    if marks != known:
        found.append("аннотаций теста " + str(marks) + ", а методов с ними " + str(known))
    return found


# обращение к клиенту или сервису фрейма прямо в коде теста (PVATF и частые старые фреймы)
FRAME_CALL = re.compile(r"\bgetForCurrentThread\s*\(|\.(?:restClient|producerClient|consumerClient|dataBaseClient|"
                        r"executeSelect\w*|executeUpdate|getService)\s*\(|\bdataBase\s*\(|\bRestAssured\b|\bgiven\s*\(\s*\)|"
                        r"\bjdbcTemplate\b|\bDriverManager\.getConnection\b|\bnew\s+Kafka(?:Producer|Consumer)\b|"
                        r"\bHttpClient\b|\bWebClient\b|\bTestRestTemplate\b")


def step_logic(origin):
    """Где логика шагов в старом тесте. origin - «<файл>#<метод>» (поле «Файл источника» ТК).
    -> "inline": тело теста само обращается к клиентам (запрос, SQL, продюсер); "steps": тело только вызывает
    методы других классов; "-": метод не найден или файл не прочитан."""
    path, _, name = (origin or "").partition("#")
    source = read(path) if path and is_code(path) else ""
    found = [m for m in methods(source) if m["name"] == name and m["kind"] == "test"] if source else []
    if not found:
        return "-"
    start, end = found[0]["body"]
    body = blank(source)[start:end]
    return "inline" if FRAME_CALL.search(body) else "steps"


def statements(source, method):
    """Строки тела метода, в которых есть код: номера. Пустые строки, комментарии и одни скобки не входят."""
    text = blank(source, strings=False)
    start, end = method["body"]
    first, lines, found = line_at(text, start), text[start:end].split("\n"), []
    for n, line in enumerate(lines):
        if re.search(r"\w", line) and not re.fullmatch(r"\s*[{}()\[\];,]*\s*(?:else|try|finally|do)?\s*[{}()\[\];,]*\s*", line):
            found.append(first + n)
    return found

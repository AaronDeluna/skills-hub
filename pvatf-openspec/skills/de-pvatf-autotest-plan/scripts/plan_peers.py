#!/usr/bin/env python3
"""Планы других тестов того же класса. Весь класс планируется до кода, поэтому готовое ищется не только в проекте,
но и в планах: метод, который запланировал первый тест, второй вызывает, а не пишет заново. Сам не запускается."""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tc_common as tcc  # noqa: E402
from plan_common import FILL  # noqa: E402


def plans(key, earlier=False):
    """[(ключ, текст плана)] других тестов класса, у которых план уже есть."""
    found = []
    for other in tcc.pp.peers(key, earlier):
        path = tcc.pp.plan_file(other, create=False)
        if path.is_file():
            found.append((other, path.read_text(encoding="utf-8")))
    return found


def rows(text, title, width):
    from plan_build import table  # plan_build подключает этот модуль
    return [r for r in table(text, title) if len(r) >= width and r[0] != "-" and FILL not in " ".join(r[:3])]


def head_of(text):
    return dict(re.findall(r"(?m)^(\w+):[ \t]*(.*)$", text.split("\n---", 1)[0]))


def methods(key, earlier=False):
    """[(ключ теста, группа, путь файла, класс, метод, параметры, шаги)] из планов других тестов."""
    found = []
    for other, text in plans(key, earlier):
        group = {g[0]: g[2] for g in rows(text, "3. Порядок генерации", 3)}
        files = {Path(f[0]).stem: f[0] for f in rows(text, "11. Файлы", 4) if f[0].endswith((".java", ".kt"))}
        for m in rows(text, "12. Методы шагов", 6):
            found.append((other, group.get(m[0], "-"), files.get(m[1], "-"), m[1], m[2], m[5], m[3]))
    return found


def method_lines(key):
    return [m[3] + "." + m[4] + "(" + m[5] + ") - " + m[2] + " - план " + m[0] + ", шаги " + m[6] for m in methods(key)]


def add_to_index(key, index, groups):
    """Классы и методы из планов прошлых тестов - в индекс готового кода (раздел 6 плана)."""
    for _, group, path, stem, name, _, _ in methods(key, earlier=True):
        if path == "-":
            continue
        kinds = ([group] if group in groups else []) + (["flow"] if stem.endswith("Flow") else [])
        for kind in kinds:
            known = next((c for c in index.get(kind, []) if c[0] == path), None)
            if known is None:
                index.setdefault(kind, []).append((path, stem, [name]))
            elif name not in known[2]:
                known[2].append(name)
    return index


def planned_file(key, path, earlier=True):
    """Ключ теста, чей план пишет этот файл, или пусто."""
    for other, text in plans(key, earlier):
        if any(f[0] == path and f[1] in ("создать", "дополнить") for f in rows(text, "11. Файлы", 2)):
            return other
    return ""


def planned_code(key, path):
    """Что планы других тестов пишут об этом классе: основание для вызова, пока кода ещё нет."""
    stem, parts = Path(path).stem, []
    for _, text in plans(key):
        hits = [m for m in rows(text, "12. Методы шагов", 6) if m[1] == stem]
        parts += [" ".join(m) for m in hits]
        for gid in {m[0] for m in hits}:
            block = re.search(r"(?ms)^### " + re.escape(gid) + r"\b.*?(?=^### |^## |\Z)", text)
            parts.append(block.group() if block else "")
    return "\n".join(parts)


def conflicts(key, text, head):
    """Что не сходится с планами прошлых тестов. Находится до кода, а не при сборке общего класса."""
    found = []
    consts = {c[0]: c for c in rows(text, "4. Константы", 3)}
    settings = {s[0]: s for s in rows(text, "14. Настройки", 3)}
    files = {f[0]: f for f in rows(text, "11. Файлы", 2)}
    for other, theirs in plans(key, earlier=True):
        for f in rows(theirs, "11. Файлы", 2):
            mine = files.get(f[0])
            if mine and mine[1] == "создать" and f[1] in ("создать", "дополнить"):
                found.append("файл " + f[0] + ": его уже пишет план " + other + " - действие «дополнить»"
                             + ("; файл данных у каждого теста свой - дай другое имя" if not f[0].endswith((".java", ".kt", ".properties")) else ""))
            twin = next((p for p in files if f[0].endswith((".java", ".kt")) and Path(p).name == Path(f[0]).name and p != f[0]), "")
            if twin:
                found.append("файл " + twin + ": класс с этим именем план " + other + " кладёт в " + f[0] + " - возьми тот же файл")
        if head_of(theirs).get("test_file") == head.get("test_file"):
            for c in rows(theirs, "4. Константы", 3):
                mine = consts.get(c[0])
                if mine and mine[2] == c[2] == "TEST_CLASS_STATIC_FINAL" and mine[1] != c[1]:
                    found.append("константа " + c[0] + ": в общем классе у неё уже значение «" + c[1][:60] + "» (план " + other
                                 + ") - дай другое имя во всех разделах")
        for s in rows(theirs, "14. Настройки", 3):
            mine = settings.get(s[0])
            if mine and mine[1] == s[1] and mine[2] != s[2]:
                found.append("настройка " + s[0] + ": план " + other + " даёт ей значение «" + s[2][:60] + "» - дай другой ключ")
    return found

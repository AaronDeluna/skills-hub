"""Проверки разделов 4 и 6 карты, общие для создания карты и выбора следующего юнита."""
import re

UNIT_ID = re.compile(r"M-[0-9]+")
STATUSES = ("todo", "in-progress", "done", "blocked")
# В старых картах core и usage встречались как самостоятельные юниты.
TYPES = ("env", "tech", "arch", "cleanup", "markup", "fix", "review", "core", "usage")


def header_error(text):
    """Не давать последнему из двух противоречивых полей разрешить запуск."""
    head = re.match(r"\A---[ \t]*\n(.*?)^---[ \t]*$", text, re.S | re.M)
    if not head or re.search(r"(?m)^## ", head[1]):
        return "нужна шапка карты между двумя строками ---"
    fields = {}
    for key, value in re.findall(r"(?m)^[ \t]*(map_status|map_stage|scope|review_status|review_round|review_actions)[ \t]*:(.*)$", head[1]):
        if key in fields:
            return "повтор поля " + key + " в шапке карты"
        fields[key] = value.strip()
    if fields.get("map_status") in ("approved", "review"):
        if fields.get("review_status", "-") not in ("-", "clean", "findings", "incomplete", "manual"):
            return "неизвестный review_status в шапке карты"
        for key in ("review_round", "review_actions"):
            if key in fields and not re.fullmatch(r"[0-9]+", fields[key]):
                return "ожидается целое неотрицательное число в поле " + key
    return ""


def pending_questions(body):
    """Только одна заполненная строка ответа закрывает вопрос, в том числе после обрыва."""
    blocks = re.split(r"(?m)^[ \t]*[-*][ \t]+(?=Q-[0-9]+\b)", body)[1:]
    seen, pending = set(), {}
    for block in blocks:
        qid = re.match(r"Q-[0-9]+", block).group()
        answers = re.findall(r"(?im)^[ \t]*[-*][ \t]*ответ[ \t]*:[ \t]*(.*)$", block)
        if qid in seen or len(answers) != 1 or answers[0].strip().strip("`").strip() in ("", "-", "—", "–"):
            pending[qid] = block.split("\n", 1)[0]
        seen.add(qid)
    return list(pending.items())


class Archive:
    """Сжатые интервалы остаются интервалами даже при опечатке в правой границе."""
    def __init__(self, body, problems):
        self.ranges = []
        self.skipped = set()
        lines = re.findall(r"(?m)^В архиве[^:\n]*:(.*)$", body)
        if len(lines) > 1:
            problems.append("несколько строк «В архиве»")
        for line in lines:
            raw = line.replace("`", "").strip()
            if raw in ("", "-", "—"):
                continue
            for part in re.split(r"\s*[,;]\s*", raw):
                match = re.fullmatch(r"M-([0-9]+)(?:\s*\.\.\s*M-([0-9]+))?", part)
                if not match:
                    problems.append("не разобран архив: " + part)
                    continue
                start = int(match[1])
                end = int(match[2] or match[1])
                if start > end:
                    problems.append("обратный диапазон в архиве: " + part)
                else:
                    self.ranges.append((start, end))

    def __bool__(self):
        return bool(self.ranges or self.skipped)

    def __contains__(self, uid):
        number = int(uid[2:])
        return uid in self.skipped or any(lo <= number <= hi for lo, hi in self.ranges)


def units(body, problems):
    """Восемь колонок раздела 4. При неполной строке не передавать её исполнителю."""
    rows, seen, numbers = [], set(), set()
    for line in body.splitlines():
        stripped = line.strip()
        if not stripped.startswith("|"):
            if re.match(r"`?M-\d+\s*`?\s*\|", stripped):
                problems.append("нет начальной черты в строке: " + stripped)
            continue
        row = [s.strip() for s in re.split(r"(?<!\\)\|", stripped[1:])]
        if row[-1] == "":
            row.pop()
        if not row or row[0] == "ID" or re.fullmatch(r":?-+:?", row[0]):
            continue
        if (len(row) != 8 or not UNIT_ID.fullmatch(row[0]) or row[7] not in STATUSES
                or row[2] not in TYPES):
            problems.append("некорректная строка: " + stripped)
            continue
        uid, deps = row[0], row[5]
        number = uid[2:].lstrip("0") or "0"
        if number in numbers:
            problems.append("повтор ID " + uid)
            continue
        numbers.add(number)
        seen.add(uid)
        if deps not in ("-", "нет", "") and not re.fullmatch(r"M-[0-9]+(?:(?:\s*[,;]\s*|\s+)M-[0-9]+)*", deps):
            problems.append(uid + ": не разобраны зависимости " + deps)
        elif uid in UNIT_ID.findall(deps):
            problems.append(uid + ": юнит зависит от себя")
        rows.append(row)
    archive = Archive(body, problems)
    graph = {}
    for row in rows:
        uid = row[0]
        if uid in archive:
            problems.append(uid + " есть и в таблице, и в архиве")
        graph[uid] = set(UNIT_ID.findall(row[5]))
        for dep in graph[uid] - seen:
            if dep not in archive:
                problems.append(uid + ": нет зависимости " + dep + " ни в таблице, ни в архиве")
            graph[uid].discard(dep)
    # Каждую зависимость снимаем один раз, даже в длинной цепочке юнитов.
    dependents = {uid: [] for uid in graph}
    for uid, deps in graph.items():
        for dep in deps:
            dependents[dep].append(uid)
    ready = [uid for uid, deps in graph.items() if not deps]
    while ready:
        completed = ready.pop()
        del graph[completed]
        for uid in dependents[completed]:
            graph[uid].remove(completed)
            if not graph[uid]:
                ready.append(uid)
    if graph:
        problems.append("цикл зависимостей или ожидание цикла: " + ", ".join(sorted(graph)))
    return rows, archive

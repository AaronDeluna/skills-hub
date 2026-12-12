#!/usr/bin/env python3
"""Правки окружения делает агент pvatf-env-fixer, а не основной чат.

  env_fix.py task [<ключ ТК>]  - задание агенту: проблемы из ENV.json (и строки НУЖНО из ENV-TC.md),
                                 что прочитать до начала, отпечатки файлов окружения до правок
  env_fix.py merge             - проверка ответа агента: таблица по шаблону, каждый названный файл
                                 действительно изменён; блок дописывается в ENV-SETUP.md
  env_fix.py drop              - отменить выданное задание (агент 2 раза не ответил)

Коды возврата: 0 - готово, 1 - ответ не принят или нужен человек, 2 - ошибка вызова.
Python 3.8+, только стандартная библиотека.
"""
import datetime
import hashlib
import json
import re
import sys
from pathlib import Path

DATA = Path(".gigacode") / "data" / "autotest"
FIX = DATA / "env-fix"
TASK = FIX / "TASK.md"
ANSWER = FIX / "answer.md"
SKILL = Path(__file__).resolve().parent.parent
SKIP = {".git", ".gigacode", ".idea", "target", "build", "out", "node_modules", ".gradle", ".mvn"}
WATCH = re.compile(r"^(pom\.xml|build\.gradle(\.kts)?|settings\.gradle(\.kts)?|perfeccionista\.properties|simplelogger\.properties"
                   r"|.*EnvironmentConfiguration\.java|.*ServiceConfiguration\.java)$")
HEAD = ["Проблема", "Файл", "Что сделано", "Основание"]
NOT_FIXED = "не исправлено"


def read(path):
    try:
        return Path(path).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return ""


def sha(path):
    return hashlib.sha1(Path(path).read_bytes()).hexdigest()[:12] if Path(path).is_file() else "нет"


def watched():
    """Файлы окружения проекта: сборка, конфигурация окружения и сервисов, настройки."""
    found = []
    for path in Path(".").rglob("*"):
        if any(part in SKIP for part in path.parts) or not path.is_file():
            continue
        if WATCH.match(path.name):
            found.append(str(path).replace("\\", "/"))
    return sorted(found)


def tc_needs(key):
    """Строки таблицы ENV-TC.md (пишет env_tc.py): | Что нужно | Чего | Подробно | -> «НУЖНО: что · чего · подробно»."""
    out = []
    for line in read(DATA / key / "ENV-TC.md").splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")] if line.strip().startswith("|") else []
        if len(cells) == 3 and cells[0] not in ("Что нужно", "-") and not set(cells[0]) <= set("-: "):
            out.append("НУЖНО: " + " · ".join(cells))
    return out


def run_needs(key):
    """Падения запуска вида ОКРУЖЕНИЕ из RUN.md (пишет at_tools.py run): сервис, настройки, драйвер."""
    return ["НУЖНО: окружение · падение запуска " + m + " · " + msg
            for m, msg in re.findall(r"(?m)^\| (\S+) \| ОКРУЖЕНИЕ \| (.*) \| \S+ \|$", read(DATA / key / "RUN.md"))]


def cmd_task(key):
    try:
        env = json.loads(read(DATA / "ENV.json") or "{}")
    except ValueError:
        env = {}
    problems = ["ПРОБЛЕМА: %s · %s · %s · %s" % (p.get("severity"), p.get("code"), p.get("message"), p.get("details"))
                for p in env.get("problems", []) if p.get("severity") in ("critical", "warning")
                and not str(p.get("code", "")).startswith("COMPILE_") and p.get("code") != "JAVA_NOT_SET"]  # их чинит человек
    needs = []
    if key:
        needs = tc_needs(key) + run_needs(key)
    if not problems and not needs:
        print("ПРАВИТЬ НЕЧЕГО: в ENV.json нет проблем critical / warning" + (
            ", в ENV-TC.md нет строк «Что нужно», в RUN.md нет падений ОКРУЖЕНИЕ" if key else ""))
        return 1
    root = str(Path(".").resolve()).replace("\\", "/")
    read_first = [str(SKILL / "references" / "setup.md").replace("\\", "/") + " - разделы 3 «Правки» и 5.2 «Правки» целиком",
                  str(SKILL / "references" / "autotest-rules.md").replace("\\", "/") + " - правило 13 «Пакеты проекта»",
                  root + "/.gigacode/data/doc-notes/env.md - конспект документации: имена фрейма только отсюда"]
    if key and (DATA / key / "OLD-CONNECTIONS.md").is_file():
        read_first.append(root + "/" + str(DATA / key / "OLD-CONNECTIONS.md").replace("\\", "/")
                          + " - подключения старого проекта: значения берёшь из этих файлов и ключей, человека не спрашиваешь")
    if (DATA / "ENV-INIT.md").is_file():
        read_first.append(root + "/" + str(DATA / "ENV-INIT.md").replace("\\", "/") + " - корень пакетов и стиль шагов")
    files = watched()
    lines = ["# Задание pvatf-env-fixer", "", "- Статус задания: выдано", "- Выдано: " + datetime.datetime.now().strftime("%Y-%m-%d %H:%M"),
             "- Проект: " + root, "- Ключ ТК: " + (key or "-"), "- Ответ записать в: " + root + "/" + str(ANSWER).replace("\\", "/"), "",
             "## Прочитай до начала работы (по порядку)", ""] + ["- " + r for r in read_first]
    lines += ["", "## Что исправить (одна строка - одна правка)", ""] + ["- " + p for p in problems + needs]
    lines += ["", "## Файлы окружения до правок (путь - отпечаток)", ""] + ["- " + f + " - " + sha(f) for f in files] + (["- нет"] if not files else [])
    lines += ["", "## Шаблон ответа (дословно)", "", "```markdown", "# Ответ pvatf-env-fixer", "",
              "| " + " | ".join(HEAD) + " |", "|" + "|".join("---" for _ in HEAD) + "|",
              "| <код проблемы или НУЖНО> | <путь от корня проекта> | <что добавлено, без значений секретов; не сделал - «" + NOT_FIXED + ": <причина>»> | <D-<тех>-n из конспекта, «setup.md, раздел 3» или «старый проект: <файл>:<ключ>»> |",
              "", "Вопрос человеку: <одна строка - чего нет в документации (например версия драйвера); нет - «нет»>", "```"]
    FIX.mkdir(parents=True, exist_ok=True)
    if ANSWER.is_file():
        ANSWER.unlink()
    TASK.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("ЗАДАНИЕ: " + str(TASK).replace("\\", "/") + " · правок " + str(len(problems) + len(needs)) + " · файлов окружения " + str(len(files)))
    print("ПРОМПТ агенту pvatf-env-fixer: Прочитай задание " + root + "/" + str(TASK).replace("\\", "/")
          + " и выполни его. Ответ - по шаблону из задания.")
    print("ДАЛЬШЕ: вызови агента pvatf-env-fixer с этим промптом дословно, потом env_fix.py merge. Файлы проекта сам не правь")
    return 0


def rows(text):
    out = []
    for line in text.splitlines():
        cells = [c.strip() for c in re.split(r"(?<!\\)\|", line.strip())[1:-1]] if line.strip().startswith("|") else []
        if len(cells) == len(HEAD) and cells != HEAD and not set("".join(cells)) <= set("-: "):
            out.append(cells)
    return out


def cmd_merge():
    task = read(TASK)
    if "- Статус задания: выдано" not in task:
        print("ЗАДАНИЯ НЕТ: сначала env_fix.py task" if not task else "ЗАДАНИЕ УЖЕ ЗАКРЫТО: для новых правок - env_fix.py task")
        return 1
    answer = read(ANSWER)
    if not answer:
        print("НЕТ ОТВЕТА АГЕНТА: " + str(ANSWER).replace("\\", "/") + " не найден. Вызови агента pvatf-env-fixer с промптом из env_fix.py task."
              " Файлы проекта сам не правь")
        return 1
    before = dict(re.findall(r"(?m)^- (\S+) - (\S+)$", task.split("## Файлы окружения до правок", 1)[-1].split("## Шаблон", 1)[0]))
    found, errors = rows(answer), []
    if not found:
        errors.append("в ответе нет таблицы | " + " | ".join(HEAD) + " |")
    for problem, path, what, why in found:
        if what.startswith(NOT_FIXED):
            continue
        clean = path.strip("`")
        if not Path(clean).is_file() and not Path(clean).is_dir():
            errors.append(problem + ": файла " + clean + " нет")
        elif Path(clean).is_file() and before.get(clean) == sha(clean):
            errors.append(problem + ": файл " + clean + " не изменён, а в ответе «" + what + "»")
        if not re.search(r"D-[a-z]+-\d+|setup\.md|проект-пример|старый проект", why):
            errors.append(problem + ": основание «" + why + "» - нужен D-<тех>-n из конспекта, «setup.md, раздел 3», путь в проекте-примере"
                          " или «старый проект: <файл>:<ключ>»")
    if errors:
        for e in errors:
            print("  - " + e)
        print("ИТОГ: ответ не принят. Передай агенту pvatf-env-fixer тот же промпт ещё 1 раз и строки выше дословно, потом снова merge")
        return 1
    question = re.search(r"(?m)^Вопрос человеку: (.+)$", answer)
    stamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    block = ["", "## Настройка " + stamp + " (агент pvatf-env-fixer)", "| " + " | ".join(HEAD) + " |", "|" + "|".join("---" for _ in HEAD) + "|"]
    block += ["| " + " | ".join(r) + " |" for r in found]
    setup = DATA / "ENV-SETUP.md"
    setup.write_text((read(setup) or "# Настройка окружения\n") + "\n".join(block) + "\n", encoding="utf-8")
    TASK.write_text(task.replace("- Статус задания: выдано", "- Статус задания: принято " + stamp), encoding="utf-8")
    done = len([r for r in found if not r[2].startswith(NOT_FIXED)])
    print("ИТОГ: ответ принят · правок " + str(done) + " · не исправлено " + str(len(found) - done) + " · записано в ENV-SETUP.md")
    if question and question.group(1).strip() not in ("нет", "-"):
        print("НУЖНО: спроси человека одной строкой: " + question.group(1).strip())
    print("ДАЛЬШЕ: env_check.py (и env_tc.py <ключ>, если ключ есть) - проверка после правок")
    return 0


def cmd_drop():
    task = read(TASK)
    if "- Статус задания: выдано" not in task:
        print("ОТМЕНЯТЬ НЕЧЕГО")
        return 1
    TASK.write_text(task.replace("- Статус задания: выдано", "- Статус задания: отменено"), encoding="utf-8")
    print("ЗАДАНИЕ ОТМЕНЕНО: правки окружения не сделаны - в итог «Осталось человеку»")
    return 0


def pending():
    """Для env_check.py: задание выдано, ответ агента не принят."""
    return "- Статус задания: выдано" in read(TASK)


def main(args):
    if args[:1] == ["task"]:
        return cmd_task(args[1] if len(args) > 1 else "")
    if args[:1] == ["merge"]:
        return cmd_merge()
    if args[:1] == ["drop"]:
        return cmd_drop()
    print("Использование: env_fix.py task [<ключ ТК>] | merge | drop")
    return 2


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv[1:]))

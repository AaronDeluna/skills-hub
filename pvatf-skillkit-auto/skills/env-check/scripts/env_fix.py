#!/usr/bin/env python3
"""Правки окружения делает агент pvatf-env-fixer, а не основной чат.

  env_fix.py task <ключ ТК> --run - только падения ОКРУЖЕНИЕ текущего запуска
  env_fix.py task [<ключ ТК>]  - задание агенту: проблемы из ENV.json (и строки НУЖНО из ENV-TC.md),
                                 что прочитать до начала, отпечатки файлов окружения до правок
  env_fix.py merge             - проверка ответа агента: таблица по шаблону, каждый названный файл
                                 действительно изменён; блок дописывается в ENV-SETUP.md
  env_fix.py rollback          - вернуть только последний принятый круг настройки после сверки отпечатков
  env_fix.py drop              - отменить выданное задание (агент 2 раза не ответил)

Коды возврата: 0 - готово, 1 - ответ не принят или нужен человек, 2 - ошибка вызова.
Python 3.8+, только стандартная библиотека.
"""
import datetime
import hashlib
import json
from collections import Counter
import subprocess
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


def allowed(path):
    if (path.is_absolute() or ".." in path.parts or set(path.parts) & SKIP
            or path.resolve() != Path.cwd() / path):
        return False
    if path.is_dir():
        return path.parts[-3:] == ("src", "test", "java")
    return bool(WATCH.fullmatch(path.name) or ("src" in path.parts and (
        path.suffix == ".properties" or path.name.endswith(("Configuration.java", "Config.java")))))


def watched():
    """Файлы окружения проекта: сборка, конфигурация окружения и сервисов, настройки."""
    found = []
    for path in Path(".").rglob("*"):
        if not (path.is_file() or path.is_dir() and path.name == "java"):
            continue
        if allowed(path):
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
            for m, msg in re.findall(r"(?m)^\| (.+?) \| ОКРУЖЕНИЕ \| (.*?) \| .+? \|$", read(DATA / key / "RUN.md"))]


def prompt():
    if read(ANSWER).strip():
        print("ОТВЕТ УЖЕ ЕСТЬ: сначала env_fix.py merge, не вызывай агента повторно")
        return
    print("ПРОМПТ агенту pvatf-env-fixer: Прочитай задание " + TASK.resolve().as_posix()
          + " и выполни его. Ответ - по шаблону из задания.")
    print("ДАЛЬШЕ: вызови агента pvatf-env-fixer с этим промптом дословно, потом env_fix.py merge. Файлы проекта сам не правь")


def run_id(key):
    path = DATA / key / "RUN.md"
    return sha(path) + "-" + str(path.stat().st_mtime_ns) if path.is_file() else ""


def cmd_task(key, runtime=False):
    if (key and not re.fullmatch(r"[\w-]+", key)) or (runtime and not key):
        print("Нужен ключ ТК без пути")
        return 2
    if pending():
        old = read(TASK)
        if ("- Ключ ТК: " + (key or "-") not in old.splitlines()
                or runtime != ("- Запуск: " in old)):
            print("СТОП: не закрыто предыдущее задание. Проверь TASK.md и выполни env_fix.py merge")
            return 1
        if runtime and "- Запуск: " + run_id(key) not in old.splitlines():
            print("СТОП: изменился RUN.md. Не принимай старый ответ. Сверь изменения из TASK.md и закрой прежнее задание через env_fix.py drop")
            return 1
        print("ЗАДАНИЕ УЖЕ ВЫДАНО: " + TASK.as_posix())
        prompt()
        return 0
    try:
        env = json.loads(read(DATA / "ENV.json") or "{}")
    except ValueError:
        env = {}
    problems = ["ПРОБЛЕМА: %s · %s · %s · %s" % (p.get("severity"), p.get("code"), p.get("message"), p.get("details"))
                for p in env.get("problems", []) if p.get("severity") in ("critical", "warning")
                and not str(p.get("code", "")).startswith("COMPILE_") and p.get("code") != "JAVA_NOT_SET"]  # их чинит человек
    needs = []
    if runtime:
        problems, needs = [], run_needs(key)
    elif key:
        needs = tc_needs(key)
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
             "- Проект: " + root, "- Ключ ТК: " + (key or "-"), "- Ответ записать в: " + root + "/" + str(ANSWER).replace("\\", "/")]
    if runtime:
        lines.append("- Запуск: " + run_id(key))
    lines += ["", "## Прочитай до начала работы (по порядку)", ""] + ["- " + r for r in read_first]
    lines += ["", "## Что исправить (одна строка - одна правка)", ""] + ["- " + " ".join(p.splitlines()) for p in problems + needs]
    lines += ["", "## Файлы окружения до правок (путь - отпечаток)", ""] + ["- " + f + " - " + sha(f) for f in files] + (["- нет"] if not files else [])
    lines += ["", "## Шаблон ответа (дословно)", "", "```markdown", "# Ответ pvatf-env-fixer", "",
              "| " + " | ".join(HEAD) + " |", "|" + "|".join("---" for _ in HEAD) + "|",
              "| <код проблемы или НУЖНО, в порядке задания> | <путь от корня проекта, для нескольких файлов разделитель ; > | <что добавлено, без значений секретов; не сделал - «" + NOT_FIXED + ": <причина>»> | <D-<тех>-n из конспекта, «setup.md, раздел 3» или «старый проект: <файл>:<ключ>»> |",
              "", "Вопрос человеку: <одна строка - чего нет в документации (например версия драйвера); нет - «нет»>", "```"]
    FIX.mkdir(parents=True, exist_ok=True)
    if ANSWER.is_file():
        ANSWER.unlink()
    TASK.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("ЗАДАНИЕ: " + str(TASK).replace("\\", "/") + " · правок " + str(len(problems) + len(needs)) + " · файлов окружения " + str(len(files)))
    prompt()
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
    before = dict(re.findall(r"(?m)^- (.+) - (\S+)$", task.split("## Файлы окружения до правок", 1)[-1].split("## Шаблон", 1)[0]))
    found, errors, reported = rows(answer), [], set()
    if not found:
        errors.append("в ответе нет таблицы | " + " | ".join(HEAD) + " |")
    section = task.partition("## Что исправить")[2].partition("## Файлы окружения")[0]
    required = re.findall(r"(?m)^- ПРОБЛЕМА: [^·\n]+ · ([^·\n]+?) · ", section)
    required += ["НУЖНО"] * len(re.findall(r"(?m)^- НУЖНО:", section))
    if not required or Counter(required) != Counter(r[0].strip("`") for r in found):
        errors.append("нужна одна строка на каждый пункт задания, включая не исправленные. Ожидаются: " + ", ".join(required))
    run = re.search(r"(?m)^- Запуск: (\S+)$", task)
    key = re.search(r"(?m)^- Ключ ТК: ([\w-]+)$", task)
    if run and (not key or run.group(1) != run_id(key.group(1))):
        errors.append("после выдачи задания изменился RUN.md, этот ответ относится к другому запуску")
    for problem, path, what, why in found:
        if what.startswith(NOT_FIXED):
            continue
        if what in ("", "-"):
            errors.append(problem + ": нет описания правки")
        for item in path.split(";"):
            file = Path(item.strip().strip("`"))
            clean = file.as_posix()
            if not allowed(file) or not (file.is_file() or file.is_dir()):
                errors.append(problem + ": нужен существующий файл окружения от корня проекта: " + clean)
            else:
                reported.add(clean)
            if clean in reported and before.get(clean) == sha(file):
                errors.append(problem + ": файл " + clean + " не изменён, а в ответе «" + what + "»")
        if not re.search(r"D-[a-z]+-\d+|setup\.md|проект-пример|старый проект", why):
            errors.append(problem + ": основание «" + why + "» - нужен D-<тех>-n из конспекта, «setup.md, раздел 3», путь в проекте-примере"
                          " или «старый проект: <файл>:<ключ>»")
    after = {name: sha(name) for name in watched()}
    for name in sorted(set(before) | set(after)):
        if name not in reported and before.get(name) != after.get(name) and after.get(name) != "нет":
            errors.append("изменённый файл окружения не указан в ответе: " + name)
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
    accepted = task.replace("- Статус задания: выдано", "- Статус задания: принято " + stamp, 1)
    if not run:
        # Только отпечатки последнего задания. Настройки и значения ключей в журнал не копируем.
        changes = {name: [before.get(name), after[name]] for name in sorted(reported)}
        accepted += "\n## Правки последнего круга\n" + json.dumps(changes, ensure_ascii=False) + "\n"
    TASK.write_text(accepted, encoding="utf-8")
    done = len([r for r in found if not r[2].startswith(NOT_FIXED)])
    print("ИТОГ: ответ принят · правок " + str(done) + " · не исправлено " + str(len(found) - done) + " · записано в ENV-SETUP.md")
    if question and question.group(1).strip() not in ("нет", "-"):
        print("НУЖНО: спроси человека одной строкой: " + question.group(1).strip())
    if run:
        result = {"run_mtime_ns": (DATA / key.group(1) / "RUN.md").stat().st_mtime_ns, "changed": done}
        (DATA / key.group(1) / "ENV-FIX.json").write_text(json.dumps(result), encoding="utf-8")
        print("ДАЛЬШЕ: at_tools.py done " + key.group(1) + " - повторный запуск только при подтверждённой правке")
    else:
        print("ДАЛЬШЕ: env_check.py (и env_tc.py <ключ>, если ключ есть) - проверка после правок")
    return 0


def prior_content(name, fingerprints):
    """Отмена допустима лишь для записанной правки с сохранившейся исходной версией."""
    path = Path(name)
    if not allowed(path) or not path.exists() or path.stat().st_nlink > 1 and path.is_file():
        raise ValueError(name)
    if not isinstance(fingerprints, list) or len(fingerprints) != 2 or sha(path) != fingerprints[1]:
        raise ValueError(name)
    if fingerprints[0] is None:
        # Новый файл не должен оказаться в индексе. Каталог удаляется только пустым.
        tracked = subprocess.run(["git", "--literal-pathspecs", "ls-files", "-z", "--", name],
                                 stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=30, check=True)
        if tracked.stdout or path.is_dir() and any(path.iterdir()):
            raise ValueError(name)
        return None
    original = subprocess.run(["git", "show", ":./" + name], stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                              timeout=30, check=True).stdout
    if hashlib.sha1(original).hexdigest()[:12] != fingerprints[0]:
        raise ValueError(name)
    return original


def cmd_rollback():
    task = read(TASK)
    raw = task.partition("\n## Правки последнего круга\n")[2]
    if not raw or "- Статус задания: принято " not in task or "- Запуск: " in task:
        print("НЕТ ПРАВОК: последний круг настройки не подтверждён или уже отменён")
        return 1
    try:
        changes = json.loads(raw)
        if not isinstance(changes, dict) or not changes:
            raise ValueError("нет записанных правок")
        # Сначала проверить все файлы. При несовпадении хотя бы одного не трогать ни один.
        originals = {name: prior_content(name, pair) for name, pair in changes.items()}
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        print("КОНФЛИКТ ОТКАТА: не удалось подтвердить исходное или текущее состояние, ничего не изменено: " + str(error))
        return 1
    restored = []
    try:
        for name, content in originals.items():
            path = Path(name)
            if content is not None:
                path.write_bytes(content)
            elif path.is_dir():
                path.rmdir()
            else:
                path.unlink()
            restored.append(name)
        TASK.write_text(task.replace("- Статус задания: принято ", "- Статус задания: отменено ", 1), encoding="utf-8")
        with (DATA / "ENV-SETUP.md").open("a", encoding="utf-8") as journal:
            journal.write("\nОткат последнего круга: " + "; ".join(restored) + "\n")
    except OSError as error:
        print("ОШИБКА ОТКАТА: " + str(error) + ". Уже возвращены: " + ", ".join(restored))
        return 1
    print("ВОЗВРАЩЕНО: " + "; ".join(restored))
    return 0


def cmd_drop():
    task = read(TASK)
    if "- Статус задания: выдано" not in task:
        print("ОТМЕНЯТЬ НЕЧЕГО")
        return 1
    key = re.search(r"(?m)^- Ключ ТК: ([\w-]+)$", task)
    if key and "- Запуск: " + run_id(key.group(1)) in task.splitlines():
        root = DATA / key.group(1)
        result = {"run_mtime_ns": (root / "RUN.md").stat().st_mtime_ns, "changed": 0, "cancelled": True}
        (root / "ENV-FIX.json").write_text(json.dumps(result), encoding="utf-8")
    TASK.write_text(task.replace("- Статус задания: выдано", "- Статус задания: отменено"), encoding="utf-8")
    print("ЗАДАНИЕ ОТМЕНЕНО: правки окружения не подтверждены, проверь изменения - в итог «Осталось человеку»")
    return 0


def pending():
    """Для env_check.py: задание выдано, ответ агента не принят."""
    return "- Статус задания: выдано" in read(TASK)


def main(args):
    if args == ["task"] or (args[:1] == ["task"] and len(args) >= 2
            and re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_-]*", args[1]) and args[2:] in ([], ["--run"])):
        return cmd_task(args[1] if len(args) > 1 else "", "--run" in args)
    if args == ["merge"]:
        return cmd_merge()
    if args == ["rollback"]:
        return cmd_rollback()
    if args == ["drop"]:
        return cmd_drop()
    print("Использование: env_fix.py task [<ключ ТК> [--run]] | merge | rollback | drop")
    return 2


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv[1:]))

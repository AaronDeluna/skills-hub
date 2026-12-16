#!/usr/bin/env python3
"""Обновление версии фрейма PVATF в проекте (скилл env-update). Запуск из корня проекта:

  python3 <скилл>/scripts/env_update.py versions [--json]        - где объявлена версия фрейма, текущая версия
  python3 <скилл>/scripts/env_update.py latest <файл>            - самая новая версия в сохранённых release notes
  python3 <скилл>/scripts/env_update.py bump <версия> [--only 1,3] - заменить текущую версию на новую (с копией файлов)
  python3 <скилл>/scripts/env_update.py edit before|after <путь> - записать правку кода в журнал
  python3 <скилл>/scripts/env_update.py verify                   - сверить журнал и состояние исходников без записи
  python3 <скилл>/scripts/env_update.py rollback                 - вернуть сборку и исходники из проверенных копий
  python3 <скилл>/scripts/env_update.py reset                    - стереть копии и состояние прошлого обновления
  python3 <скилл>/scripts/env_update.py usages <файл имён>       - где в коде проекта встречаются имена из списка
  python3 <скилл>/scripts/env_update.py errors                   - ошибки компиляции из ENV.json, сгруппированные по файлам

Копии файлов сборки и состояние - в .gigacode/data/autotest/env-update/. Повторный bump на ту же
версию ничего не меняет. Python 3.8+, только стандартная библиотека.
Код выхода: 0 - выполнено, 1 - нечего делать или не найдено, 2 - неверные аргументы.
"""
import os
import hashlib
import json
import re
import shutil
import sys
from collections import Counter, OrderedDict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent / "helpers"))  # модули скилла
import frame_versions as fv  # noqa: E402

DATA = Path(".gigacode") / "data" / "autotest"
WORK = DATA / "env-update"
STATE = WORK / "state.json"
BACKUP = WORK / "backup"
CODE_SUFFIXES = (".java", ".kt", ".properties", ".yml", ".yaml", ".xml", ".json", ".gradle", ".kts")


def load_state():
    try:
        return json.loads(STATE.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {}
    except (OSError, ValueError):
        return None


def journal_ok():
    if WORK.resolve() != Path.cwd() / WORK or STATE.is_symlink() or BACKUP.is_symlink():
        return False
    state = load_state()
    if not isinstance(state, dict):
        return False
    files = state.get("backups", [])
    if not isinstance(files, list) or not all(isinstance(n, str) and safe_path(n) for n in files):
        return False
    if not files:
        return not BACKUP.exists() and not state.get("pending")
    if len(set(files)) != len(files) or not isinstance(state.get("changed", []), list):
        return False
    if not all(isinstance(state.get(key), dict) for key in ("before", "after", "sources")):
        return False
    pending = state.get("pending")
    return (set(files) == set(state["before"]) and set(files) == set(state["after"]) | ({pending} if isinstance(pending, str) else set())
            and all((BACKUP / n).is_file() and digest(BACKUP / n) == state["before"].get(n) for n in files))


def save_state(state):
    WORK.mkdir(parents=True, exist_ok=True)
    STATE.write_text(json.dumps(state, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def current_version(decls):
    decls = fv.primary_declarations(decls)
    if not decls:
        return None
    counts = Counter(d["value"] for d in decls)
    top = max(counts.values())
    return max((v for v, c in counts.items() if c == top), key=fv.version_key)


def cmd_versions(args):
    decls = fv.declarations(".")
    current = current_version(decls)
    if "--json" in args:
        print(json.dumps({"current": current, "declarations": decls}, ensure_ascii=False, indent=2))
        return 0 if decls else 1
    if not current:
        print("ВЕРСИЯ: не найдена - в файлах сборки нет зависимостей и свойств фрейма (метки: " + ", ".join(fv.FRAME_MARKERS) + ")")
        return 1
    print("ТЕКУЩАЯ: " + current)
    for number, d in enumerate(decls, 1):
        mark = "" if d["value"] == current and fv.primary_declarations([d]) else "  (другая версия - bump её не трогает без --only)"
        print("%d · %s:%d · %s · %s = %s · для %s%s" % (number, d["file"], d["line"], d["kind"], d["name"], d["value"], d["via"], mark))
    return 0


def cmd_latest(args):
    if not args:
        print("Использование: env_update.py latest <файл с release notes> [--allow-snapshot]")
        return 2
    text = fv.read(args[0])
    if not text:
        print("Файл пуст или не читается: " + args[0])
        return 1
    latest, ordered = fv.newest(text, "--allow-snapshot" in args)
    if not latest:
        print("ВЕРСИЙ НЕТ: в файле нет номеров версий вида 3.5.0")
        return 1
    stable = [v for v in ordered if "-" not in v]
    print("САМАЯ НОВАЯ: " + latest)
    if stable and ordered[0] != stable[0]:
        print("ЗАМЕТКА: есть предварительная " + ordered[0] + " - берём стабильную " + stable[0])
    print("ВСЕ (по убыванию): " + ", ".join(ordered[:15]))
    return 0


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else None


def safe_path(name):
    path = Path(name)
    return (not path.is_absolute() and ".." not in path.parts and path.resolve() == Path.cwd() / path
            and (BACKUP / path).resolve() == Path.cwd() / BACKUP / path)


def remember(state, name):
    path, copy = Path(name), BACKUP / name
    if not safe_path(name) or not path.is_file():
        return False
    if name in state["backups"]:
        return state.get("after", {}).get(name) == digest(path) and copy.is_file()
    copy.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(path, copy)
    state["backups"].append(name)
    state.setdefault("before", {})[name] = digest(copy)
    return True


def sources():
    result = {}
    for root, dirs, names in os.walk("."):
        dirs[:] = [d for d in dirs if not d.startswith(".") and d not in ("target", "build", "out", "node_modules")]
        for name in names:
            path = Path(root) / name
            if "src" in path.parts and path.suffix in CODE_SUFFIXES and not path.is_symlink() and path.is_file():
                result[path.as_posix()] = digest(path)
    return result


def cmd_verify(args):
    state = load_state()
    if not state.get("backups") or state.get("pending"):
        print("КОНФЛИКТ: нет копий или не завершена правка")
        return 1
    current = sources()
    before = state.get("sources", {})
    after = state.get("after", {})
    unknown = [n for n in set(current) | set(before) if current.get(n) != after.get(n, before.get(n))]
    unknown += [n for n in state["backups"] if not safe_path(n) or not Path(n).is_file() or digest(Path(n)) != after.get(n)]
    if unknown or "sources" not in state:
        print("КОНФЛИКТ: изменения вне журнала или нет исходного снимка: " + ", ".join(sorted(set(unknown))))
        return 1
    print("ПРОВЕРЕНО: изменения совпадают с журналом")
    return 0


def cmd_edit(args):
    """Снимок непосредственно до исправления и подтверждение результата после него."""
    state = load_state()
    if len(args) != 2 or not state.get("backups") or args[0] not in ("before", "after"):
        return 2
    mode, value = args
    name = Path(value).as_posix()
    if not safe_path(name) or Path(name).suffix not in CODE_SUFFIXES:
        return 2
    if mode == "before" and cmd_verify([]) == 0 and remember(state, name):
        state["pending"] = name
    elif mode == "after" and state.get("pending") == name and Path(name).is_file():
        state.setdefault("after", {})[name] = digest(Path(name))
        del state["pending"]
    else:
        print("КОНФЛИКТ: проверь файл и незавершённую правку " + str(state.get("pending", name)))
        return 1
    save_state(state)
    print("ЗАПИСАНО: " + mode + " " + name)
    return 0


def cmd_bump(args):
    usage = "Использование: env_update.py bump <версия, напр. 3.5.0> [--only 1,3]"
    if (len(args) not in (1, 3) or not fv.VERSION.fullmatch(args[0])
            or len(args) == 3 and (args[1] != "--only" or not re.fullmatch(r"[1-9]\d*(,[1-9]\d*)*", args[2]))):
        print(usage)
        return 2
    target = args[0]
    decls = fv.declarations(".", positions=True)
    if not decls:
        print("ВЕРСИЯ: не найдена - менять нечего")
        return 1
    state = load_state()
    current = current_version(decls)
    if state.get("backups") and state.get("to") == target and state.get("from"):
        current = state["from"]
    if len(args) == 3:
        picked = set(args[2].split(","))
        chosen = [d for n, d in enumerate(decls, 1) if str(n) in picked]
        if len(chosen) != len(picked):
            print(usage + " - укажите существующие номера из versions")
            return 2
    else:
        chosen = [d for d in fv.primary_declarations(decls) if d["value"] in (current, target)]
        if not chosen:
            print("ВЕРСИЯ: не найдена - нет объявлений PVATF для обновления")
            return 1
    if fv.primary_declarations(chosen):
        report = DATA / "ENV-UPDATE.md"
        if report.exists():
            head = re.match(r"\A---[ \t]*\n(.*?)^---[ \t]*$", fv.read(report), re.M | re.S)
            versions = re.findall(r"(?m)^to:[ \t]*(\S+)[ \t]*$", head[1]) if head else []
            if not head or not re.search(r"(?m)^update_status:[ \t]*in-progress[ \t]*$", head[1]) or versions != [target]:
                print("КОНФЛИКТ: перед bump " + target + " проверь статус и цель ENV-UPDATE.md: " + ", ".join(versions))
                return 1
    todo = [d for d in chosen if d["value"] != target]
    if not todo:
        print("УЖЕ: все выбранные объявления уже " + target + " - ничего не менял")
        return 1
    if any(fv.version_key(target) < fv.version_key(d["value"]) for d in todo):
        print("СТОП: понижение версии при обновлении запрещено. Ничего не менял")
        return 1
    if state.get("backups") and cmd_verify([]):
        return 1
    state.setdefault("sources", sources())
    state.setdefault("from", current)
    if fv.primary_declarations(chosen):
        state["to"] = target
    state.setdefault("backups", [])
    by_file = OrderedDict()
    for d in todo:
        by_file.setdefault(d["file"], []).append(d)
    replacements = {}
    # Проверяем все позиции до первой записи. В одной строке может быть несколько одинаковых чисел.
    for name, items in by_file.items():
        path = Path(name)
        if not safe_path(name) or not path.is_file():
            print("КОНФЛИКТ: недоступен файл сборки " + name)
            return 1
        raw = path.read_bytes()
        lines = raw.decode("utf-8").splitlines(keepends=True)
        for d in reversed(items):
            i, start = d["line"] - 1, d["column"]
            end = start + len(d["value"])
            if i >= len(lines) or lines[i][start:end] != d["value"]:
                print("НЕ ЗАМЕНЕНО: " + name + ":" + str(i + 1) + " - объявление изменилось. Ничего не менял")
                return 1
            lines[i] = lines[i][:start] + target + lines[i][end:]
        replacements[name] = (raw, "".join(lines).encode("utf-8"))
    for name, (original, _) in replacements.items():
        if Path(name).read_bytes() != original or not remember(state, name):
            print("КОНФЛИКТ: файл изменился после проверки " + name)
            return 1
    for name in replacements:
        state.setdefault("after", {}).setdefault(name, state["before"][name])
    save_state(state)
    for name, (original, updated) in replacements.items():
        path = Path(name)
        if path.read_bytes() != original:
            print("КОНФЛИКТ: файл изменился перед записью " + name)
            return 1
        path.write_bytes(updated)
        state.setdefault("after", {})[name] = digest(path)
        for d in by_file[name]:
            state.setdefault("changed", []).append({"file": name, "line": d["line"], "name": d["name"],
                                                     "was": d["value"], "now": target})
            print("ИЗМЕНЕНО: %s:%d · %s · %s -> %s" % (name, d["line"], d["name"], d["value"], target))
        save_state(state)
    print("ИТОГ: изменено объявлений " + str(len(todo)) + "; копии файлов - " + BACKUP.as_posix())
    return 0


def cmd_rollback(args):
    state = load_state()
    backups = state.get("backups", [])
    if not backups:
        print("КОПИЙ НЕТ: откатывать нечего")
        return 1
    if cmd_verify([]):
        return 1
    for name in backups:
        if (state.get("pending") or not safe_path(name) or not (BACKUP / name).is_file()
                or not Path(name).is_file() or state.get("before", {}).get(name) != digest(BACKUP / name)
                or state.get("after", {}).get(name) != digest(Path(name))):
            print("КОНФЛИКТ ОТКАТА: нет подтверждённой копии или файл изменился, ничего не тронуто: " + name)
            return 1
    for name in backups:
        shutil.copyfile(str(BACKUP / name), name)
        print("ВОЗВРАЩЁН: " + name)
    shutil.rmtree(str(BACKUP), ignore_errors=True)
    save_state({"rolled_back_from": state.get("to"), "version": state.get("from")})
    print("ИТОГ: файлов возвращено " + str(len(backups)))
    return 0


def cmd_usages(args):
    if not args:
        print("Использование: env_update.py usages <файл: по одному имени класса, метода или ключа на строку>")
        return 2
    names = [l.strip() for l in fv.read(args[0]).splitlines() if l.strip() and not l.strip().startswith("#")]
    if not names:
        print("Список имён пуст: " + args[0])
        return 1
    files = [f for f in fv.walk(".") if f.suffix in CODE_SUFFIXES]
    total = 0
    for name in names:
        pattern = re.compile(r"(?<![\w$])" + re.escape(name) + r"(?![\w$])")
        hits = []
        for f in files:
            for number, line in enumerate(fv.read(f).splitlines(), 1):
                if pattern.search(line):
                    hits.append(fv.rel(".", f) + ":" + str(number) + ": " + line.strip()[:160])
        total += len(hits)
        print("ИМЯ: " + name + " · мест " + str(len(hits)))
        for hit in hits[:20]:
            print("  " + hit)
        if len(hits) > 20:
            print("  ... ещё " + str(len(hits) - 20))
    print("ИТОГ: мест " + str(total))
    return 0 if total else 1


def cmd_errors(args):
    try:
        report = json.loads((DATA / "ENV.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        print("НЕТ ENV.json: сначала запусти env_check.py (скилл env-check)")
        return 1
    errors = report.get("compile", {}).get("errors", [])
    if report.get("compile", {}).get("status") == "ok":
        print("ОШИБОК НЕТ: компиляция ok")
        return 1
    groups = OrderedDict()
    for line in errors:
        m = re.search(r"([\w/\\.\-]+\.(?:java|kt))[:\[]\s*\[?(\d+)", line)
        key = m.group(1).replace("\\", "/") if m else "-"
        groups.setdefault(key, []).append(line)
    symbols = Counter(m.group(1) for line in errors for m in [re.search(r"symbol:\s+\w+\s+([\w.]+)", line)] if m)
    for key, lines in groups.items():
        print("ФАЙЛ: " + key + " · ошибок " + str(len(lines)))
        for line in lines[:10]:
            print("  " + line[:220])
    for name, count in symbols.most_common(20):
        print("СИМВОЛ: " + name + " · " + str(count))
    print("ИТОГ: файлов " + str(len(groups)) + ", строк ошибок " + str(len(errors)))
    return 0


def cmd_reset(args):
    report = DATA / "ENV-UPDATE.md"
    if report.exists() or load_state().get("pending"):
        print("СТОП: есть текущий отчёт или незавершённая правка. Копии сохранены, сначала проверь этап обновления")
        return 1
    if WORK.is_symlink() or WORK.resolve() != Path.cwd() / WORK or BACKUP.is_symlink() or STATE.is_symlink():
        print("СТОП: каталог или файл состояния обновления перенаправлен")
        return 1
    try:
        if BACKUP.exists():
            shutil.rmtree(str(BACKUP))
        if STATE.exists():
            STATE.unlink()
    except OSError as error:
        print("СТОП: не удалось очистить предыдущее состояние: " + str(error))
        return 1
    print("СБРОШЕНО: копий и состояния прошлого обновления нет")
    return 0


COMMANDS = {"verify": cmd_verify, "edit": cmd_edit, "versions": cmd_versions, "latest": cmd_latest, "bump": cmd_bump, "rollback": cmd_rollback,
            "reset": cmd_reset, "usages": cmd_usages, "errors": cmd_errors}


def main(args):
    if (not args or args[0] not in COMMANDS
            or args[0] in ("verify", "rollback", "reset", "errors") and len(args) != 1
            or args[0] == "versions" and args[1:] not in ([], ["--json"])
            or args[0] in ("latest", "usages") and (len(args) != 2 or args[1].startswith("--"))
            or args[0] == "edit" and (len(args) != 3 or args[1] not in ("before", "after"))):
        print("Использование: env_update.py " + " | ".join(COMMANDS) + " (подробности - в начале файла)")
        return 2
    if args[0] in ("bump", "edit", "verify", "rollback", "reset") and not journal_ok():
        print("КОНФЛИКТ ОТКАТА: журнал или копии повреждены. Ничего не менял")
        return 1
    return COMMANDS[args[0]](args[1:])


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv[1:]))

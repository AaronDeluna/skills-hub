"""Где в файлах сборки объявлена версия фрейма PVATF. Модуль: его импортируют env_check.py и
env_update.py из той же папки scripts/. Ещё две команды (запуск из корня проекта):

  python3 frame_versions.py latest <файл>         - самая новая версия по заголовкам release notes
  python3 frame_versions.py offline [<путь> ...]  - версия без MCP: исходники фрейма (теги git), потом
      проект-пример (версия фрейма в его сборке). Путей нет - ищет git-клоны фрейма на диске
      (~, /home, /opt, /work, /data, глубина 6; ~/.m2, jar и распаковка не используются).
  Код выхода: 0 - версия найдена, 1 - нет, 2 - неверный запуск.

Объявление - строка файла, где версия записана буквально: свойство (<pvat.version>3.4.1</pvat.version>,
pvatVersion=3.4.1, pvat = "3.4.1" в libs.versions.toml) или версия прямо в зависимости,
parent, плагине (<version>3.4.1</version>, "ru.sber.pvat:core:3.4.1"). Версия-ссылка
(${pvat.version}, $pvatVersion, version.ref) разворачивается до строки, где стоит число.
Python 3.8+, только стандартная библиотека.
"""
import os
import re
import subprocess
import sys
from pathlib import Path

FRAME_MARKERS = ["pvat", "pv-at", "platform-v-at", "perfeccionista", "sbt-at", "ru.sber.qa"]
BUILD_NAMES = {"pom.xml", "build.gradle", "build.gradle.kts", "gradle.properties", "libs.versions.toml", "settings.gradle", "settings.gradle.kts"}
SKIP_DIRS = {".git", ".gigacode", ".idea", ".gradle", "target", "build", "out", "node_modules"}
VERSION = re.compile(r"^[0-9]+(\.[0-9A-Za-z\-]+)*$")


def has_marker(text):
    low = text.lower()
    return any(marker in low for marker in FRAME_MARKERS)


DEP_GA = re.compile(r"<groupId>\s*([^<\s]+)\s*</groupId>\s*<artifactId>\s*([^<\s]+)\s*</artifactId>")
DEP_AG = re.compile(r"<artifactId>\s*([^<\s]+)\s*</artifactId>\s*<groupId>\s*([^<\s]+)\s*</groupId>")
DEP_BLOCK = re.compile(r"<dependency>(.*?)</dependency>", re.S)
DEP_GRADLE = re.compile(r"[\"']([\w.\-]+):([\w.\-]+)(?::[^\"'\s]*)?[\"']")


def framework_artifacts(text):
    """artifactId зависимостей фрейма (groupId с маркером фрейма) из текста файлов сборки, через пробел.
    Слова технологий ищутся только здесь: `slf4j-api` или `rest-assured` чужих групп модуль фрейма не изображают."""
    blocks = "\n".join(DEP_BLOCK.findall(text))  # Maven: только <dependency>, координаты самого проекта не в счёт
    pairs = DEP_GA.findall(blocks) + [(g, a) for a, g in DEP_AG.findall(blocks)] + DEP_GRADLE.findall(text)
    return " ".join(sorted({a.lower() for g, a in pairs if has_marker(g)}))


def walk(root):
    root = Path(root)
    stack = [root]
    while stack:
        folder = stack.pop()
        try:
            entries = sorted(folder.iterdir())
        except OSError:
            continue
        for entry in entries:
            if entry.is_symlink():
                continue
            if entry.is_dir():
                if entry.name not in SKIP_DIRS:
                    stack.append(entry)
            elif entry.is_file():
                yield entry


def build_files(root):
    return sorted((f for f in walk(root) if f.name in BUILD_NAMES), key=str)


def read(path):
    try:
        return Path(path).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return ""


def line_of(text, offset):
    return text.count("\n", 0, offset) + 1


def rel(root, path):
    try:
        return str(Path(path).resolve().relative_to(Path(root).resolve())).replace("\\", "/")
    except ValueError:
        return str(path)


def build_text(path):
    """Замаскировать комментарии без сдвига координат значений."""
    text = read(path)
    if path.name == "pom.xml":
        pattern = r"<!--[\s\S]*?-->"
    elif path.name.startswith("build.gradle"):
        pattern = r'''("(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*')|//[^\n]*|/\*[\s\S]*?\*/'''
    elif path.name == "libs.versions.toml":
        pattern = r'''("(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*')|#[^\n]*'''
    else:
        return text

    def blank(match):
        if match.lastindex:
            return match.group()
        return re.sub(r"[^\n]", " ", match.group())
    return re.sub(pattern, blank, text)


def property_locations(texts):
    """Значение и точная позиция в своём модуле. Одноимённые свойства соседей независимы."""
    props = {}
    for path, text in texts.items():
        def save(name, value, offset):
            props.setdefault((path, name), (path, offset, value))

        if path.name == "pom.xml":
            for block in re.finditer(r"<properties>(.*?)</properties>", text, re.S):
                for m in re.finditer(r"<([\w.\-]+)>\s*([^<\s]+)\s*</\1>", block[1]):
                    save(m[1], m[2], block.start(1) + m.start(2))
        elif path.name == "gradle.properties":
            for m in re.finditer(r"(?m)^[ \t]*([\w.\-]+)[ \t]*[=:][ \t]*([^\s#]+)[ \t]*$", text):
                save(m[1], m[2], m.start(2))
        elif path.name.startswith("build.gradle"):
            for m in re.finditer(r"(?:set\(\s*|ext\.|val\s+|def\s+)?['\"]?([\w.\-]+)['\"]?\s*(?:=|,)\s*['\"]([0-9][\w.\-]*)['\"]", text):
                save(m[1], m[2], m.start(2))
        elif path.name == "libs.versions.toml":
            versions = re.search(r"(?ms)^[ \t]*\[versions\][^\n]*\n(.*?)(?=^[ \t]*\[|\Z)", text)
            if versions:
                for m in re.finditer(r"(?m)^[ \t]*([\w.\-]+)[ \t]*=[ \t]*['\"]([^'\"]+)['\"]", versions[1]):
                    save(m[1], m[2], versions.start(1) + m.start(2))
    return props


def declarations(root, positions=False):
    """Версии фрейма. Для точечной замены positions добавляет столбец (с нуля)."""
    texts = {f: build_text(f) for f in build_files(root)}
    props = property_locations(texts)
    found = {}

    def add(f, offset, value, kind, name, via):
        if not VERSION.fullmatch(value):
            return
        text = texts[f]
        key = (rel(root, f), offset)
        if key not in found:
            row = {"file": key[0], "line": line_of(text, offset), "kind": kind, "name": name, "value": value, "via": via}
            if positions:
                row["column"] = offset - text.rfind("\n", 0, offset) - 1
            found[key] = row

    def property_ref(f, name, coords):
        if f.name == "libs.versions.toml":
            if (f, name) in props:
                add(*props[f, name], "свойство", name, coords)
            return
        names = ("pom.xml",) if f.name == "pom.xml" else (f.name, "gradle.properties", "build.gradle", "build.gradle.kts")
        for folder in f.parents:
            for filename in names:
                match = props.get((folder / filename, name))
                if match:
                    add(*match, "свойство", name, coords)
                    return

    for f, text in texts.items():
        if f.name == "pom.xml":
            for block in re.finditer(r"<(dependency|parent|plugin)>(.*?)</\1>", text, re.S):
                body = block[2]
                group = re.search(r"<groupId>\s*([^<\s]+)\s*</groupId>", body)
                artifact = re.search(r"<artifactId>\s*([^<\s]+)\s*</artifactId>", body)
                version = re.search(r"<version>\s*([^<\s]+)\s*</version>", body)
                coords = (group[1] if group else "") + ":" + (artifact[1] if artifact else "")
                if not version or not has_marker(coords):
                    continue
                ref = re.fullmatch(r"\$\{([\w.\-]+)\}", version[1])
                if ref:
                    property_ref(f, ref[1], coords)
                else:
                    add(f, block.start(2) + version.start(1), version[1], block[1], coords, coords)
        elif f.name.startswith("build.gradle"):
            for m in re.finditer(r"['\"]([\w.\-]+):([\w.\-]+):([^'\"]+)['\"]", text):
                coords = m[1] + ":" + m[2]
                if not has_marker(coords):
                    continue
                ref = re.fullmatch(r"\$\{?([\w.\-]+)\}?", m[3])
                if ref:
                    property_ref(f, re.sub(r"^project\.", "", ref[1]), coords)
                else:
                    add(f, m.start(3), m[3], "артефакт", coords, coords)
        elif f.name == "libs.versions.toml":
            for line_match in re.finditer(r"(?m)^.+$", text):
                line = line_match[0]
                lib = re.search(r"['\"]([\w.\-]+:[\w.\-]+)", line)
                group = re.search(r"\bgroup\s*=\s*['\"]([\w.\-]+)['\"]", line)
                name = re.search(r"\bname\s*=\s*['\"]([\w.\-]+)['\"]", line)
                coords = lib[1] if lib else (group[1] + ":" + name[1] if group and name else "")
                if not has_marker(coords):
                    continue
                ref = re.search(r"version\.ref\s*=\s*['\"]([\w.\-]+)['\"]", line)
                literal = re.search(r"version\s*=\s*['\"]([0-9][^'\"]*)['\"]|['\"][\w.\-]+:[\w.\-]+:([0-9][^'\"]*)['\"]", line)
                if ref:
                    property_ref(f, ref[1], coords)
                elif literal:
                    part = literal.lastindex
                    add(f, line_match.start() + literal.start(part), literal[part], "артефакт", coords, coords)
    for (f, name), place in props.items():
        if has_marker(name) and (f.name != "pom.xml" or "version" in name.lower()):
            add(*place, "свойство", name, name)
    return [found[key] for key in sorted(found)]


def primary_declarations(rows):
    """У Perfeccionista своя версия. Совпадение числа с PVATF не объединяет линейки."""
    return [d for d in rows if "perfeccionista" not in (d["name"] + " " + d["via"]).lower()]


# Убираем календарные даты. Двузначный патч в номере релиза (3.10.17) сохраняем.
DATE = re.compile(r"(?<![\w.])(?:[0-9]{1,2}\.[0-9]{1,2}\.[0-9]{4}|(?:от\s+|dated\s+|\()[0-9]{1,2}\.[0-9]{1,2}\.[0-9]{2}\)?)(?![\w.])", re.I)
# строка-заголовок релиза: markdown-заголовок, жирный текст или слово «версия / version / релиз / release»
HEADING = re.compile(r"^\s*(#{1,6}\s|[-*]?\s*\*\*|(версия|version|релиз|release)\b)", re.I)


def newest(text, allow_snapshot=False):
    """Номера версий в тексте release notes -> (самая новая стабильная или предварительная, все по убыванию).
    Даты (20.10.2025) не версии. Есть версии в строках-заголовках релизов -> берутся только они: номера из текста
    описаний (версии библиотек, Java, стендов) самой новой версией фрейма не становятся."""
    text = DATE.sub(" ", text or "")
    heads = "\n".join(line for line in text.split("\n") if HEADING.match(line))
    if re.search(r"[0-9]+\.[0-9]+", heads):
        text = heads
    found = []
    for m in re.finditer(r"(?<![\w.])v?([0-9]+\.[0-9]+(?:\.[0-9]+){0,2}(?:-[0-9A-Za-z.]+)?)(?![\w.])", text):
        value = m.group(1)
        if "SNAPSHOT" in value.upper() and not allow_snapshot:
            continue
        if value not in found:
            found.append(value)
    ordered = sorted(found, key=version_key, reverse=True)
    stable = [v for v in ordered if "-" not in v]
    return (stable[0] if stable else (ordered[0] if ordered else None)), ordered


def version_key(value):
    """Ключ сравнения версий: 3.10.0 > 3.9.2; 3.5.0 > 3.5.0-RC1 > 3.5.0-SNAPSHOT."""
    main, _, suffix = value.partition("-")
    numbers = tuple(int(p) if p.isdigit() else 0 for p in re.split(r"[.]", main))
    numbers = numbers + (0,) * (6 - len(numbers))
    if not suffix:
        rank = 3
    elif suffix.upper().startswith("RC"):
        rank = 2
    elif "SNAPSHOT" in suffix.upper():
        rank = 0
    else:
        rank = 1
    parts = tuple((1, int(x)) if x.isdigit() else (0, x.upper()) for x in re.findall(r"[0-9]+|[^0-9]+", suffix))
    return numbers, rank, parts


# ---------- версия без MCP ----------

MODULE_DIRS = {"rest", "kafka", "database", "websocket", "grpc", "core", "environment", "environment-junit5", "allure2"}
SOURCE_NAMES = re.compile(r"platform-v-at|pvat|perfeccionista", re.I)


def find_clones():
    """git-клоны фрейма и проектов-примеров на диске - те же правила, что в migration-map, Этап 1, п.6."""
    default = (os.path.expanduser("~"), "/home", "/opt", "/work", "/data")
    # PVATF_SEARCH_ROOTS - свои каталоги поиска через «:» (например, где лежат клоны в контуре)
    custom = [r for r in os.environ.get("PVATF_SEARCH_ROOTS", "").split(":") if r]
    roots = [r for r in (custom or default) if os.path.isdir(r)]
    command = ["find"] + roots + ["-maxdepth", "6", "-type", "d", "-name", ".git", "-not", "-path", "*/.m2/*",
                                  "-not", "-path", "*/node_modules/*"]
    try:
        out = subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=120).stdout
    except (OSError, subprocess.TimeoutExpired):
        return []
    found = []
    for line in out.decode("utf-8", "replace").splitlines():
        folder = line[:-len("/.git")] if line.endswith("/.git") else line
        if SOURCE_NAMES.search(folder) and folder not in found:
            found.append(folder)
    return sorted(found)[:20]


def kind_of(path):
    """исходники фрейма (подкаталоги-модули со своим src/main/java), проект-пример (подключает фрейм) или None."""
    path = Path(path)
    modules = [d for d in path.iterdir() if d.is_dir() and d.name in MODULE_DIRS and (d / "src" / "main" / "java").is_dir()] \
        if path.is_dir() else []
    if modules:
        return "исходники фрейма"
    if path.is_dir() and declarations(path):
        return "проект-пример"
    return None


def source_version(path):
    """Версия исходников фрейма: самый новый тег git вида v<версия>, иначе <version> корневого pom без SNAPSHOT."""
    try:
        out = subprocess.run(["git", "-C", str(path), "tag", "--list"], stdout=subprocess.PIPE,
                             stderr=subprocess.DEVNULL, timeout=60).stdout.decode("utf-8", "replace")
    except (OSError, subprocess.TimeoutExpired):
        out = ""
    tags = [t.strip().lstrip("vV") for t in out.splitlines()]
    tags = [t for t in tags if VERSION.match(t) and "." in t and "SNAPSHOT" not in t.upper()]
    if tags:
        return max(tags, key=version_key), "тег git"
    pom = read(Path(path) / "pom.xml")
    head = re.sub(r"<(parent|dependencies|dependencyManagement|build|profiles)>.*?</\1>", "", pom, flags=re.S)
    m = re.search(r"<version>\s*([^<\s]+)\s*</version>", head)
    if m and VERSION.match(m.group(1)) and "SNAPSHOT" not in m.group(1).upper():
        return m.group(1), "pom.xml"
    return None, "-"


def offline(paths):
    """[(вид, путь, версия, откуда)] по найденным источникам; первым - лучший."""
    rows = []
    given = {str(Path(p).resolve()) for p in paths}
    here = Path.cwd().resolve()
    # пути от человека или из паспорта + найденные git-клоны: исходники фрейма ищутся всегда
    for path in dict.fromkeys(list(paths) + find_clones()):
        if Path(path).resolve() == here:
            continue  # сам проект - не источник своей же версии
        kind = kind_of(path)
        if kind == "исходники фрейма":
            version, where = source_version(path)
            rows.append((kind, str(path), version, where))
        elif kind == "проект-пример":
            decl = [d for d in declarations(path) if "SNAPSHOT" not in d["value"].upper()]
            frame = primary_declarations(decl) or decl
            if frame:
                best = max(frame, key=lambda d: version_key(d["value"]))
                rows.append((kind, str(path), best["value"], best["file"] + ":" + str(best["line"])))
                for d in decl:
                    if "perfeccionista" in d["name"].lower():
                        rows.append(("perfeccionista", str(path), d["value"], d["file"] + ":" + str(d["line"])))
    order = {"исходники фрейма": 0, "проект-пример": 1, "perfeccionista": 2}
    # исходники фрейма - всегда первыми; среди проектов-примеров названный человеком важнее найденного
    rows.sort(key=lambda r: (order[r[0]], str(Path(r[1]).resolve()) not in given, r[2] is None,
                             tuple(-n for n in version_key(r[2] or "0")[0])))
    return rows


def main(args):
    if len(args) == 2 and args[0] == "latest":
        latest, _ = newest(read(Path(args[1])))
        print("САМАЯ НОВАЯ: " + (latest or "-"))
        return 0 if latest else 1
    if args and args[0] == "offline":
        rows = offline(args[1:])
        for kind, path, version, where in rows:
            if kind != "perfeccionista":
                print("ИСТОЧНИК: %s · %s · версия %s (%s)" % (kind, path, version or "не найдена", where))
        best = next((r for r in rows if r[2] and r[0] != "perfeccionista"), None)
        perf = next((r for r in rows if r[0] == "perfeccionista"), None)
        print("ВЕРСИЯ БЕЗ MCP: " + ("%s · %s %s" % (best[2], best[0], best[1]) if best else "не найдена"))
        print("PERFECCIONISTA БЕЗ MCP: " + ("%s · проект-пример %s (%s)" % (perf[2], perf[1], perf[3]) if perf else "не найдена"))
        return 0 if best else 1
    print("Использование: frame_versions.py latest <файл> | offline [<путь> ...]")
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

# How to inventory a project (and preserve context)

Read this before Stage 2. **Count and search with commands. Do not read files.**
Summarize each command output immediately in a short entry in `inventory/<модуль>.md`.
Limit long output with `| head -<n>`.

Do NOT do these actions:
- do not open all classes in sequence to understand the project;
- do not read `target/`, `build/`, `.gradle/`, `.idea/`, `node_modules/`, `*.jar`, `*.class`;
- do not look in `~/.m2` or caches. Use only MCP documentation for the framework API.

In all commands, `<SRC>` is the module source root (for example, `module-a/src`).

## 1. Passport

```
ls                                                  # что в корне
ls pom.xml build.gradle build.gradle.kts settings.gradle settings.gradle.kts 2>/dev/null
ls mvnw gradlew 2>/dev/null                         # есть ли wrapper
git branch -a | head -30                            # ветки, основная ветка, конвенция имён
git log --oneline -15                               # конвенция коммитов
ls checkstyle.xml config/checkstyle .editorconfig 2>/dev/null
```

Modules: Maven - `grep -n "<module>" pom.xml`; Gradle - `grep -n "include" settings.gradle*`.

Identify the test framework from imports, not dependencies:
```
grep -rhoE "import org\.(junit\.jupiter\.api|junit|testng\.annotations)\.Test" --include=*.java --include=*.kt . | sort | uniq -c
```

Runner: prefer the wrapper (`./mvnw` / `./gradlew`). Check that it starts (`<RUN> -v` / `<RUN> --version`).
Commands for the passport:
```
<RUN> -q -DskipTests compile test-compile      # Maven
<RUN> compileJava compileTestJava              # Gradle
```
Do not run the whole project to find out whether tests can run locally. Read README/CI (`Jenkinsfile`, `.gitlab-ci.yml`).
If this is unclear, ask the user. Write the result in the passport as it is.

## 2. Inventory one module

Do one module at a time. After each module, immediately write `inventory/<модуль>.md`.

Size:
```
find <SRC> -name "*.java" -o -name "*.kt" | wc -l
find <SRC> \( -name "*.java" -o -name "*.kt" \) -exec cat {} + | wc -l
```

Top imports by package (first 3 segments) - the primary input for the `G` matrix:
```
grep -rhoE "^import (static )?[a-zA-Z0-9_]+\.[a-zA-Z0-9_]+\.[a-zA-Z0-9_]+" --include=*.java --include=*.kt <SRC> | sed -E "s/^import (static )?//" | sort | uniq -c | sort -rn | head -60
```

For each non-JDK package in the top list, count the files that use it:
```
grep -rlE "^import (static )?<пакет>\." --include=*.java --include=*.kt <SRC> | wc -l
```

Base classes and interfaces (inheritance):
```
grep -rhoE "(extends|implements) [A-Z][A-Za-z0-9_<>, ]+" --include=*.java <SRC> | sort | uniq -c | sort -rn | head -40
```

Annotations (names and counts):
```
grep -rhoE "^\s*@[A-Z][A-Za-z0-9_]+" --include=*.java --include=*.kt <SRC> | sed -E "s/^\s+//" | sort | uniq -c | sort -rn | head -40
```

Test count:
```
grep -rE "^\s*@Test\b" --include=*.java --include=*.kt <SRC> | wc -l
```

Large files (candidates for separate units and architecture problems):
```
find <SRC> \( -name "*.java" -o -name "*.kt" \) -exec wc -l {} + | sort -rn | head -20
```

Package structure (directories only, 4 levels):
```
find <SRC> -type d -maxdepth 8 | head -80
```

Configs and resources:
```
find <SRC> -path "*resources*" -type f | head -60
```

What already uses the framework (PVATF) (framework package `ru.sber.qa`, with `io.perfeccionista.framework` under it):
```
grep -rlE "^import (static )?(ru\.sber\.qa|io\.perfeccionista)\." --include=*.java --include=*.kt <SRC> | wc -l
```
Imports of these packages indicate use of the framework. Compare the use with the documentation to check it.

## 3. Samples

For each usage pattern (a row of the future `G` matrix), open 1-3 sample files. Select the most typical, small files where possible.
Read enough to describe the pattern in one matrix row. Write the sample path in the «Образец в проекте» column.

## 4. Format of inventory/<модуль>.md

```markdown
# Инвентаризация: <модуль>

- Файлов: <n> · Строк: <n> · Тестов (@Test): <n>
- Уже на PVATF файлов: <n>

## Топ импортов (пакет - файлов)
- <пакет> - <n>

## Базовые классы / интерфейсы (имя - сколько наследников)
- <имя> - <n>

## Аннотации (имя - сколько)
- <имя> - <n>

## Большие файлы (путь - строк)
- <путь> - <n>

## Конфиги
- <путь> - <что это, 3-5 слов>

## Заметки
- <что бросилось в глаза: самописные обёртки, дубли, странности>
```

## 5. Architecture (for Stage 4)

Use the target architecture from the documentation (entry `D-common-3` in `doc-notes/common.md`). If it is incomplete, use the documentation agent.
First read it. Write the layers and rules in 5-10 lines in the notes. Then check the project.
Check these items with commands. Give a count and 1-2 examples for each:

| What to check | How to search |
|---------------|---------------|
| Tests use low-level components (driver, HTTP client, SQL) directly and bypass the layer required by the documentation | `grep -rl` for low-level imports in the test directory |
| Custom wrappers for capabilities that the framework already provides | Compare `*Utils`, `*Helper`, `*Wrapper`, `Base*` classes with the documentation |
| Giant classes | List of large files (> 500 lines) |
| Duplication (the same code in multiple modules) | Identical class names: `find . -name "*.java" -exec basename {} \; \| sort \| uniq -d` |
| Hardcoded values (addresses, logins, timeouts in code) | `grep -rnE "https?://\|Thread\.sleep\|password" --include=*.java <SRC> \| head -30` |
| Shared mutable static state | `grep -rnE "static [^f(]*=" --include=*.java <SRC> \| grep -v final \| head -30` |
| Code is in a layer or package that the documentation does not specify | Compare package structure with the documentation structure |
| Custom code in the framework package | `grep -rlE "^package ru\.sber\.qa" --include=*.java <SRC>` |

If you find a problem with no rule in the documentation, do not make the decision. Use the basis `нет в доке - на решение человека`. Put a question in section 6 of the map.

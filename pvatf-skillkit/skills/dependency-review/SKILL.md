---
name: dependency-review
description: 'Review dependency management in a Maven or Gradle autotest project with read-only access. The script finds dynamic versions and SNAPSHOT, different versions of one library across modules, families without a BOM, module cycles, framework (PVATF) version differences, and transitive conflicts from the dependency tree. Confirm disputed items (scope, exclusion, duplicate libraries, module direction) against the rules. The report is DEPENDENCY-ANALYSIS.md. Use when orchestrator gives ДЕЙСТВИЕ dependency-review: «проверь зависимости», «ревью зависимостей», «конфликты версий», «проверь pom.xml», «проверь build.gradle», «dependency review». Do NOT use to update the framework (env-update), set up the environment (env-check), or edit build files. The entry point is /orchestrator.'
---

# Dependency management review

`orchestrator` starts this skill. Only read project files. The script `deps.py` checks build files and builds the dependency tree. Confirm disputed lines against `references/rules.md`. Record the result with the script command. The script builds the report. The state is in `.gigacode/data/dependency/FINDINGS.md` (`deps_status` in the header). An interrupted chat thus continues from the same point.

## When to use / when not to use

| `deps_status` in `.gigacode/data/dependency/FINDINGS.md` | Action |
|---------------------------------------------------------|-------------|
| No file or `reported` | Steps 1-6 |
| `scanned` | Steps 2-6 |
| `tree-done` | Steps 3-6 |

Do not use this skill to update the framework; use `env-update`. To install framework dependencies, use `env-check` in setup mode. The user edits build files from the report.

## Preconditions

- Run from the project root. The root contains `pom.xml`, `build.gradle(.kts)` or `settings.gradle(.kts)`.
- Python 3.8+ (commands `python3 ...`; on Windows without `python3`, use `python ...` or `py -3 ...`).
- For step 2, Maven (`./mvnw` or `mvn`) or Gradle (`./gradlew` or `gradle`). If absent, use `--no-build` in step 2.
- Agent `pvatf-docs` in `.gigacode/agents/` (from the kit folder `agents/`) - only for line D-P2.

**The script is `.gigacode/skills/dependency-review/scripts/deps.py`.** If it is not at this path, find it once: `find . ~/.gigacode -path "*dependency-review/scripts/deps.py" 2>/dev/null | head -1`.

## Steps

1. Check the build files:
   ```
   python3 .gigacode/skills/dependency-review/scripts/deps.py scan
   ```
   If the exit code is 1 and the script prints `НЕТ СБОРКИ`, tell the user the output verbatim. Stop.
2. Build the dependency tree. Use a command timeout of 600 seconds. The script limits the build tool to 540 seconds for the whole command:
   ```
   python3 .gigacode/skills/dependency-review/scripts/deps.py tree
   ```
   The build tool downloads artifacts from the repository. If the user forbids a build, use `tree --no-build`.
3. Get the next line to check:
   ```
   python3 .gigacode/skills/dependency-review/scripts/deps.py next
   ```
   If the script prints `ВСЁ ПРОВЕРЕНО`, go to step 5.
4. Check the line against the section from «КАК ПРОВЕРИТЬ» in `references/rules.md`. Record the result:
   ```
   python3 .gigacode/skills/dependency-review/scripts/deps.py mark <N-n> <PASS | VIOLATION | N/A | NEEDS-HUMAN> --note "<что увидел>" [--where <файл:строка>] [--level <уровень>]
   ```
   For another location of the same rule, use `deps.py add <D-id> --where <файл:строка> --note "<что не так>"`.
   `mark` closes the line from `next` (number `N-n`). `add` adds a new violation line to the rule (number `D-n`). After `add`, still close the `N-n` line with `mark`.
   Example: `next` returned `N-13 D-20`, and there is a violation in two modules ->
   `deps.py mark N-13 VIOLATION --where core-utils/pom.xml:51 --note "hamcrest в compile, нужен только тестам"`
   and `deps.py add D-20 --where api-tests/pom.xml:30 --note "testng в compile, нужен только тестам"`.
   Do not read the source of `deps.py`. Use only the syntax here.
   For line D-P2, ask agent `pvatf-docs`. Use the order in section D-P2 of the rules file.
   Return to step 3.
5. Write a report conclusion in 2-3 sentences in plain language. State the dependency condition, what to fix first, and why. Use only `VIOLATION` and `NEEDS-HUMAN` lines from `FINDINGS.md`. Build the report:
   ```
   python3 .gigacode/skills/dependency-review/scripts/deps.py report --summary "<вывод>"
   ```
   If the exit code is 1 and the script prints `НЕ ПРОВЕРЕНО`, return to step 3.
6. Give the result from the template in the «Contract» section.

## Contract input -> output

Input: project root; optional - «сборку не запускать».

Output:
- `.gigacode/data/dependency/FINDINGS.md` - rule lines and statuses (written by the script);
- `.gigacode/data/dependency/DEPS.json` - the same data for the script;
- `.gigacode/data/dependency/tree.txt` - build tool output;
- `.gigacode/data/dependency/DEPENDENCY-ANALYSIS.md` - report (written by the script).

Use the exact template for the chat answer. Get the data from `report` output:
```
Зависимости: <СБОРКА> · <СТРУКТУРА> · отчёт .gigacode/data/dependency/DEPENDENCY-ANALYSIS.md
Находки: <строка НАХОДКИ>
Дерево: <строка ДЕРЕВО из шага 2>
Главное: <строка ГЛАВНОЕ>
Осталось человеку: <строки NEEDS-HUMAN из раздела «Требует внимания человека»; нет - «нет»>
Дальше: <строка ФРЕЙМ не «ok» -> «Напишите: /orchestrator обнови окружение»; иначе «правки файлов сборки - по отчёту, разделы по важности»>
```

## Error handling

| Condition | Action |
|---------------|-------------|
| `scan`, `next`, `mark`, `add` or `report` does not finish in 120 seconds | Interrupt the call. Show the output verbatim. Stop. Do not run it again. |
| `tree` prints `ТАЙМАУТ` or does not finish in 600 seconds | Retry `tree` no more than 2 times. The build tool will continue with downloaded artifacts. If it times out again, use `tree --no-build`. Give «Дерево: не построено: таймаут» in the result. |
| `tree`: line D-10 `NEEDS-HUMAN` «дерево не построено» | Do not retry. Continue. The line will go to «Осталось человеку». |
| `НЕТ ДАННЫХ` | Go to step 1. |
| `mark`: `НЕТ СТРОКИ` | Go to step 3. Get the line number from `СТРОКА:`. |
| `pvatf-docs`: `MCP НЕДОСТУПЕН` | Handle line D-P2 per section D-P2, item 3 of the rules file. |
| The user asks to edit build files | This skill does not do that. Say: «Ревью только читает проект. Правки - по отчёту; версию фрейма выравнивает /orchestrator обнови окружение» |

## Checklist

- [ ] Project files did not change: `git status --porcelain -- . ':!.gigacode'` is the same as before the run.
- [ ] Every `TODO` and `CANDIDATE` line was closed with `mark`; no lines in `FINDINGS.md` were edited independently.
- [ ] `report` returned 0.
- [ ] The chat answer follows the template; no commit was made.

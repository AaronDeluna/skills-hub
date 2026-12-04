---
name: env-check
description: 'Check, set up, and create an autotest project environment for the framework (PVATF). Create a project skeleton in init mode. Compare the framework version with the latest version in release notes. Check the build file, test directory, required dependencies, environment configuration, plugins, and test compilation. Check the test case (TC) environment before generation: framework modules, JDBC driver, services, and TC connections. Use when orchestrator gives ДЕЙСТВИЕ env-check, env-setup, or env-init: «проверь окружение», «настрой окружение», «создай проект автотестов», «почему не компилируется», or before autotest generation. Do NOT use for a framework version update (env-update), migration from an old framework (migration-map), or test generation (autotest-plan, autotest-gen). The entry point is /orchestrator.'
---

# Check and set up the PVATF environment

`orchestrator` starts this skill. Do not write test code or change the framework version.
Two exceptions are in `references/setup.md`, section 3: a new project without a version and `FRAME_VERSION_UNKNOWN`.
The orchestrator supplies the mode. `check` only checks. `setup` checks and installs missing items.
`setup <ключ ТК>` also prepares the environment for this test case (TC) before generation.
`init` creates a new project skeleton, then runs `setup`.
First, read `references/autotest-rules.md` for the common environment and generation rules.

## When to use / when not to use

| Request | Mode |
|---------|-------|
| «проверь окружение», «готов ли проект», before autotest generation | `check` |
| «настрой окружение», «подключи фрейм», «почини окружение по отчёту» | `setup` |
| ДЕЙСТВИЕ `env-setup <ключ>` from the orchestrator: autotest generation, TC environment is not ready | `setup <ключ>` |
| «создай проект автотестов», «новый проект с нуля», no build file in the directory | `init` |
| «обнови фрейм», «обнови окружение» | not this skill - `env-update` |

## Preconditions

- Start from the autotest project root, which contains `pom.xml` / `build.gradle(.kts)` and `.gigacode/`.
  For `init`, start from the empty directory of the future project.
- Python 3.8+ is required. Use `python3 ...`. On Windows without `python3`, use `python ...` or `py -3 ...`.
- Maven or Gradle, or the wrapper `mvnw` / `gradlew` in the root, is required for check E6.
- For `setup`, agent `pvatf-docs` from the kit `agents/` directory is required. Access MCP documentation only through this agent.

**The scripts are in `.gigacode/skills/env-check/scripts/`.** If the script is not at this path, find it once:
`find . ~/.gigacode -path "*env-check/scripts/env_check.py" 2>/dev/null | head -1`.
Use the path that the command finds.

## Steps

### check mode

1. Check whether the framework version needs a request:
   ```
   python3 .gigacode/skills/env-check/scripts/env_check.py --notes-fresh .gigacode/data/autotest/release-notes.md
   ```
   If the result is `RELEASE NOTES: СВЕЖИЕ`, do not call MCP or change the file. Run the check command below.
   If the result is `НУЖЕН ЗАПРОС`, call the MCP tool `get_pvat_release_notes` with a 120-second timeout.
   If a timeout or error occurs, repeat the call once.
   Write only release heading lines with version numbers to `.gigacode/data/autotest/release-notes.md`.
   Copy them verbatim, one line per release, with no more than 30 lines.
   The lines have the form `## <версия>` or «Версия <версия> от <дата>».
   Do not copy change descriptions. The script takes only version numbers from the file.
   Do not copy the full response. Do not write a version number yourself. Use only lines from the response.
   If the error occurs again, do not write the file.
   In the command below, replace `--release-notes <файл>` with `--offline`.
   If the user supplied an example project, also use `--example <путь>`.
   The script finds the version in the downloaded framework sources (git tags), then in the example project.
   It writes the version in the `САМАЯ НОВАЯ` line with the mark «без MCP».
   Do not find or select the version yourself.
   Run the command with a 600-second timeout. The script limits compilation to 540 seconds:
   ```
   python3 .gigacode/skills/env-check/scripts/env_check.py --release-notes .gigacode/data/autotest/release-notes.md
   ```
   The script selects the compilation command: `mvn -q -DskipTests test-compile` or `gradle -q testClasses`.
   The wrapper has priority. The script writes `.gigacode/data/autotest/ENV.json` and prints a summary.
2. Show the user the summary in the format in the Contract section.
   Show the `СТАТУС`, `E1`-`E6` and all `ПРОБЛЕМА` lines verbatim.
3. If `СТАТУС: failed`, suggest in one line: «Напишите: `/orchestrator настрой окружение`».
   Do not fix anything yourself.
4. If the output has `ПРОБЛЕМА: info · FRAME_OUTDATED`, the framework version is older than the latest version.
   This line does not change the status. Add to the «Дальше» line: «`/orchestrator обнови окружение` - обновить фрейм до <версия>».

### init mode

1. Get the skeleton values:
   ```
   python3 .gigacode/skills/env-check/scripts/env_init.py defaults
   ```
   If the result is `ПРОЕКТ УЖЕ ЕСТЬ`, the skeleton is not required. Run setup mode and stop.
   If the request specifies groupId, artifactId, the package root and the step style, use them.
   Otherwise, ask in one message. This question is permitted. Wait for the answer:
   «1) groupId, artifactId и корень пакетов через запятую? Пустой ответ - <значения из строки ПО УМОЛЧАНИЮ>.
   2) Как писать шаги тестов: `steps` - классы шагов предметной области, или `flow` - классы-флоу
   и FlowRunner? Выбор сохранится, все следующие тесты пойдут в том же стиле. Пустой ответ - `steps`».
2. Create the skeleton. Only Maven is supported because the framework example project uses Maven.
   If the user requests Gradle, say that the skeleton uses only Maven and stop:
   ```
   python3 .gigacode/skills/env-check/scripts/env_init.py create --group <groupId> --artifact <artifactId> --package <корень пакетов> --style <steps | flow>
   ```
   The script writes `pom.xml` without framework dependencies, directories `<корень>`, `<корень>/config`,
   `<корень>/steps`, `<корень>/tests`, and `ENV-INIT.md` with the root, test package and step style.
   For the package layout, see `references/autotest-rules.md`, rule 13.
   The script does not write framework names. Setup mode takes them from the documentation.
3. Complete setup mode. Then complete the «Новый проект» section of `references/setup.md`.

### setup mode

1. Do step 1 of check mode.
   If `СТАТУС: ok` and there is no TC key, say «окружение в порядке» and stop.
   If `СТАТУС: ok` and there is a TC key, go to step 5.
2. Open `references/setup.md` and follow it in order. Each `ПРОБЛЕМА` line requires one fix from the table.
   Take names only from the `pvatf-docs` response or the example project.
3. After all fixes, run env_check.py again (step 1 of check mode).
4. If there are more new problems or the same `critical` problem remains, revert the fixes.
   Use the list in `ENV-SETUP.md`. For a changed file, use `git checkout -- <файл>`.
   For a created file or directory, use `rm -r <путь>`.
   Use only a path from `ENV-SETUP.md` inside the project root. Write the reason and stop.
   If there are fewer problems but `СТАТУС` is not `ok`, repeat step 2 for the remaining `ПРОБЛЕМА` lines.
   Do no more than 3 fix-and-check rounds. After the third round, do not revert the fixes.
   Write the remaining problems in `ENV-SETUP.md` with the line «не исправлено: 3 круга».
   At the end of steps 2-4, if there is a TC key and `СТАТУС` is not `failed`, go to step 5.
   Only `warning` problems remain; warnings do not block the TC environment.
   If `СТАТУС: failed` or there is no key, stop.
5. Only with a TC key, check the TC environment. Run the command with a 600-second timeout:
   ```
   python3 .gigacode/skills/env-check/scripts/env_tc.py <ключ>
   ```
   If the result is `ОКРУЖЕНИЕ ТК: готово`, stop. Include «Окружение ТК: готово» in the answer.
   Otherwise, open `references/setup.md`, section 5 «Окружение под ТК», and follow it.
   Each `НУЖНО` line requires one question to `pvatf-docs` and one fix.
   Do not leave any `НУЖНО` item to the user.
   Add the modules, driver, service configuration classes and configuration keys yourself.
   Register the services in `getServiceConfigurations()` of the environment configuration class yourself.
   After the fixes, run `env_tc.py <ключ>` again. Do no more than 3 fix-and-check rounds.
   If `НУЖНО` lines remain for which the documentation answered «НЕТ В ДОКЕ», ask the user in one message.
   For example, the driver version can be missing. Use one list line per `НУЖНО`.
   State what is required and what is missing from the documentation. Write these items in `ENV-SETUP.md` and stop.

## Contract input -> output

Input: mode (`check` / `setup` / `init`) and an optional example project path (draft).
For `init`, also provide groupId, artifactId and package.

Output:
- `.gigacode/data/autotest/ENV.json` - the full result. The script writes it; do not edit it by hand.
- setup mode - `.gigacode/data/autotest/ENV-SETUP.md` in the `references/setup.md` template.
- init mode - also `pom.xml`, test directories, `.gigacode/data/autotest/ENV-INIT.md` and a base test class.
- `.gigacode/data/autotest/release-notes.md` - release heading lines from `get_pvat_release_notes`, no more than 30.
- setup mode with a key - `.gigacode/data/autotest/<ключ>/ENV-TC.md`. `env_tc.py` writes it; do not edit it by hand.
- Chat answer strictly in this template:

```
Окружение: <ok | warning | failed> (проверено <дата время из ENV.json>)
Проект: <строка ПРОЕКТ из вывода>
Версия фрейма: <строки ВЕРСИЯ через «; » или «не найдена»> · самая новая <строка САМАЯ НОВАЯ дословно, с пометкой «без MCP», если она есть; нет - «не найдена: <причина>»>
Проверки:
- E1..E6 · <название> · <статус> · <детали>
Проблемы: <по строке на ПРОБЛЕМА; нет - «нет»>
Сделано (только setup): <файл - что изменено; нет - «ничего»>
Окружение ТК (только setup с ключом): <готово | не готово: строки НУЖНО>
Дальше: <одна команда для человека>
```


env_check.py exit codes: 0 - ok or warning, 1 - failed, 2 - invalid invocation.

## Error handling

| Event | Action |
|-------|--------|
| A skill script without compilation or an MCP call does not finish in 120 seconds | Stop the call. Show the output verbatim. Do not continue or run it again. |
| Exit code 2 | Show the output verbatim. Check that you run it from the project root. Run it again. If it returns 2 again, stop. |
| `COMPILE_TIMEOUT` | Repeat the same command no more than 2 times, with a 600-second timeout. Maven will continue from the downloaded data. If it times out again, tell the user to check access to the dependency repository. Do not continue. |
| `BUILD_TOOL_NOT_FOUND` | Tell the user which command is missing. Do not install anything yourself. |
| `BUILD_FILE_MISSING` | In `init` mode, this is expected. Continue with init mode. Otherwise say: «Нет pom.xml и build.gradle: запуск не из корня проекта или проекта ещё нет - для нового проекта напишите `/orchestrator создай проект автотестов`». Do not make fixes. Stop. |
| `get_pvat_release_notes`: timeout or error after a repeat | Run env_check.py with `--offline` in place of `--release-notes` (step 1). If `FRAME_VERSION_NOT_FOUND`, only the user can supply the framework version: `references/setup.md`, section 3. |
| env_init.py: `НЕВЕРНО` | Show the line verbatim. Ask for the values again in one line. |
| `REPORT_NOT_WRITTEN` | Show the `ПРОБЛЕМА` line verbatim. Do not make fixes. Stop. |
| `pvatf-docs` returned `MCP НЕДОСТУПЕН` or «НЕТ В ДОКЕ» | Do not fix this problem. Write «не исправлено: нет в документации» in `ENV-SETUP.md`. |
| env_tc.py: `НЕ ЗАПИСАН: <файл>` | The TC environment is not confirmed. Generation will not start without `ENV-TC.md`. Show the line verbatim and stop. |
| env_tc.py: `НЕТ ПЛАНА` | There is no TC plan. The TC environment cannot be checked. Show the line verbatim and stop. |
| A script failed with a traceback | Show the last 20 output lines. Do not fix anything by hand. |

## Checklist

- [ ] env_check.py ran in this chat. `ENV.json` is fresh: the summary date is today.
- [ ] The answer has all six E1-E6 lines and all `ПРОБЛЕМА` lines.
- [ ] Setup mode: each dependency and class name in the fixes is in the `pvatf-docs` response or example project.
- [ ] Setup mode: the check ran again after the fixes. Its status is in the answer.
- [ ] Test code and framework version did not change, except for a new project or `FRAME_VERSION_UNKNOWN`. In these cases the version equals the `САМАЯ НОВАЯ` line.
- [ ] New project: the framework version in the build equals `САМАЯ НОВАЯ` from release notes. It is not a number from documentation or memory. The last check has no `FRAME_VERSION_UNKNOWN` line.
- [ ] Setup mode with a key: `env_tc.py <ключ>` ran last and its result is in the answer. Each `НУЖНО` line has a fix or is in `ENV-SETUP.md` with reason «НЕТ В ДОКЕ».
- [ ] `get_pvat_release_notes` was called in this chat or `--notes-fresh` returned `СВЕЖИЕ`. The «Версия фрейма» line has «самая новая».
- [ ] `release-notes.md` has only release heading lines, no more than 30, and no change descriptions.
- [ ] Init mode: env_init.py create returned 0. Then setup mode and the «Новый проект» section of `references/setup.md` were completed.

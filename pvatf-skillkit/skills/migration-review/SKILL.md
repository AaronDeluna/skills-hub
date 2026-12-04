---
name: migration-review
description: 'Checks the migration of an autotest project to the framework PVATF, with or without migration files: old code and dependencies, code rules (var, imports, assertions instead of matchers, response DTOs, layers over the framework, long methods, classes with multiple responsibilities), and legacy removal. Does not fix anything. Finds problems, writes a report, and adds fix migration units to the migration map for migration-step. Use when migration is complete or the user asks "проверь миграцию", "как прошла миграция", "проверь, что агент не накосячил", "сделай ревью миграции"; orchestrator normally calls it after all migration units are complete. Use when orchestrator gives ДЕЙСТВИЕ migration-review or the user asks to check migration. Do NOT use to fix findings (fix migration units in migration-step), build a map, or generate autotests. Entry point - /orchestrator.'
---

# PVATF migration review (migration-review)

Migration took place in small parts in different chats. Review the whole result.
Determine whether the project is cleanly migrated to the framework or old code and rule violations remain.
**Do not fix anything or change project code.** Find problems, write a report, and create fix migration units.
`migration-step` fixes them in other chats. After fixes, run the review again until it is clean.

## When to use / when not to use

| Condition | Action |
|-----------|-------------|
| All map migration units are `done`, `review_status` is not `clean` | Start a new review round |
| Migration files are absent and the user asks for a review | Use the mode without a map |
| The user asks to fix findings | Use `migration-step` for `fix` migration units, not this skill |

## Preconditions

- Run from the project root; the map `.gigacode/data/migration/MIGRATION-MAP.md`, if present.
- Review agents per `references/review-subagent.md`.
- Do not change project code: only `migration-step` makes changes.

## Steps

1. Add Steps 1-7 to todo.
2. Follow them in order. Immediately append each step result to the report file; the chat can end.
3. If you lose track, see «Если потерял нить».

## Review rules

First read the general migration rules in `references/core-rules.md`. The rules below apply to review.

1. **Read only.** Do not change project code, build files, or configuration files.
   Write only to `.gigacode/data/migration/`: the report, new migration unit cards, migration unit table, map header, and architecture plan in the mode without a map.
2. **Check against the checklist, not personal preference.** A finding violates a specific item (`V1`..`V26` in `references/review-subagent.md` or `P1`..`P16` in Step 3) and has a file and line number.
   Without an item or a line number, it is not a finding.
3. **Agents read files, not you.** Do not open whole source files in your context.
   Count with commands and collect tables from review agents. A review agent only reads and replies with a table.
4. **Do not check `keep` technologies for migration.** Their old code, dependencies, and configuration files remain legitimately.
   Code rules (`V1`, `V2`, `V10`..`V16`) apply only if the file changed during migration.
5. **Do not examine the framework API or call MCP.** The map contains the target state (blocks `T`, tables `G` and `L`).
   Without a map, the checklist is sufficient; see the mode without a map. Do not reject a review because the map is absent.

## Step 1 - Open the map and check the input

Read the header, «1. Паспорт проекта» (commands, technology table, branches), «2. Что мигрируем» (tables `G`, `L`, blocks `T`), and «4. Юниты работ» from `.gigacode/data/migration/MIGRATION-MAP.md`.
Migration units in the row «В архиве» above the table count as `done`.
Older material removed from the map during compression is in `archive/MAP-ARCHIVE.md`; read it only with `grep`.

Gates:
- If the map is absent (no `.gigacode/data/migration/` directory or no `MIGRATION-MAP.md` in it), do not stop.
  Use the **«без карты»** mode below, then return to Step 2.
- If the map exists but `map_status` is not `approved`, **СТОП**: the map is still under construction; review is premature.
- If migration units are `todo` / `in-progress` / `blocked`, except those that wait because of `scope: core`:
  - If the user expressly asked for a review now, check only technologies with all `cleanup` substeps `done` in their `tech` migration unit card.
    Write «проверка частичная» in the report and list unchecked technologies.
  - Otherwise, **СТОП**: complete the migration units first.
- If `scope: core`, review only the core. Skip `P1`, `P2`, `P3` in Step 3: tests and legacy are not yet migrated.
  Write «проверка для scope core» in the report.

Set the round number to `review_round` in the map header + 1. If the field is absent, use round 1.
Create `.gigacode/data/migration/MIGRATION-REVIEW.md` from `references/report-template.md`.
If the file exists, do not erase the old round. Append a new section «Круг <n>».

## Mode «без карты» (migration files are absent)

A review can run on any project already migrated to PVATF, even if the migration directory was removed or never existed.
A map is not mandatory. Collect all required information from the project.

1. Create the directory: `mkdir -p .gigacode/data/migration/units`.
2. **Collect the project profile yourself.** Write it at the start of the report in section «Паспорт для проверки»:
   - Build and compilation command: if `pom.xml` exists, use `./mvnw -q -DskipTests test-compile` (without wrapper, `mvn ...`).
     If `build.gradle(.kts)` exists, use `./gradlew compileTestJava -x test` (without wrapper, `gradle ...`).
   - Source directories: `find . -type d -path "*src*" -name java -not -path "*/target/*" -not -path "*/build/*"`.
   - Current branch: `git branch --show-current`. Main branch: `git symbolic-ref --short refs/remotes/origin/HEAD 2>/dev/null`.
     If empty, use `master` or `main`, whichever exists in `git branch -a`.
3. **Determine what is old.** You have no `G` or `L` list. Get the list as follows:
   - If the user named old libraries or packages in the request, use that list.
   - Otherwise, use the standard list of libraries replaced by the framework:
     `io.restassured`, `org.assertj`, `org.hamcrest`, `org.skyscreamer.jsonassert`,
     `net.javacrumbs.jsonunit`, `org.awaitility`, `org.sql2o`, `org.springframework.jdbc`,
     `com.github.tomakehurst.wiremock`. Mark findings from the standard list `предположительно старое` in the report: items may have been kept intentionally.
4. **Changes to checks:**
   - `P1` - use the list from item 3.
   - Skip `P2`, `P3`. Write `не проверялось: нет карты, список legacy неизвестен` in the report.
     Instead, run `grep -rn "<artifactId библиотеки из п.3>" --include=pom.xml
     --include=*.gradle --include=*.kts --include=*.toml .`.
     If the dependency remains in the build but its packages have no source imports, record a `P2` finding.
   - `P5` - there is no basis for comparison. Check only disabled tests.
   - `P7` - find the Java version with:
     `grep -rnE "maven\.compiler\.(source|target|release)|<java\.version>|sourceCompatibility|targetCompatibility|languageVersion|jvmTarget" --include=pom.xml --include=*.gradle --include=*.kts --include=gradle.properties .`.
   - You do not know the `keep` technologies. Treat all technologies as migrated.
     Write in the final summary: «Если что-то оставлено на старой реализации намеренно - скажите, уберу эти
     находки».
5. **File list (Step 2):** If the current branch is not the main branch, use `git diff --name-only` between them, as in Step 2.
   If on the main branch or the diff is empty, use all source files: `find <каталоги исходников> \( -name "*.java" -o -name "*.kt" \)`.
   The round number is 1, or the next number if `MIGRATION-REVIEW.md` already exists.
6. **If fix migration units are needed (Step 6)**, first create a minimal map `.gigacode/data/migration/MIGRATION-MAP.md` for `migration-step`.
   The template is in `references/fix-unit-template.md`, section «Минимальная карта».
   Write `-` in the «Целевая картина» field of `fix` cards.

Use the normal procedure for everything else (Steps 3-7, checklist, report).

## Step 2 - Collect the list of files for review

```
git diff --name-only <основная ветка из паспорта>...<ветка миграции из паспорта> -- '*.java' '*.kt' | while read f; do [ -f "$f" ] && echo "$f"; done
```

These files were created or changed by migration and exist now. Record their number in the report.
If the command fails because a branch is absent, use files from the «Файлы юнита» tables of `core`, `usage`, `arch`, `review`, `fix` cards (action `создать` / `изменить`).

For round 2 and later, check only files from `fix` and `arch` migration units of the previous round.
Also complete the project checks in Step 3.

## Step 3 - Project checks with commands (P1-P16)

Use source directories and build files from the project profile. Take counts and the first 30 lines of output.
Do not copy the complete raw output into the report. Exclude `target/` and `build/` directories.

| № | Check | Method | Finding if |
|---|---------------|-----|---------------|
| P1 | Old imports | For each `G` row with decision «заменить»: `grep -rln "import <старый пакет>" --include=*.java --include=*.kt <src> \| grep -v "/target/\\|/build/"` | the list is not empty (except `keep` technologies) |
| P2 | Legacy remains | For each `L` row: class/file - `find . -name "<Имя>.java" -not -path "*/target/*"`; dependency/plugin - `grep -rn "<artifactId>" --include=pom.xml --include=*.gradle --include=*.kts --include=*.toml --include=gradle.properties .` | a result exists |
| P3 | References to removed items | For each class in `L` and in «Чего НЕ будет» of `T` blocks: `grep -rln "\\b<Имя>\\b" --include=*.java --include=*.kt <src>` | the list is not empty |
| P4 | Compilation | the compilation command from the profile, timeout 600 seconds; on timeout, stop it and record `не проверено: таймаут компиляции` | compilation fails |
| P5 | Tests remain | `grep -rE "^\\s*@Test\\b" --include=*.java --include=*.kt <src> \| wc -l` and compare with the sum of «Тестов» in `inventory/*.md`; `grep -rnE "@Disabled\|@Ignore\|enabled *= *false" --include=*.java --include=*.kt <src>` | the test count decreased; disabled tests appeared |
| P6 | The framework configuration in `config` | `grep -rlE "class [A-Za-z0-9_]*(EnvironmentConfiguration\|ServiceConfiguration)" --include=*.java <src>` | the file is outside directory `config` |
| P7 | Java version | the command from the profile (grep for the version in the build) | a version below 17 remains |
| P8 | Changes in the worktree | `git status --short` | uncommitted changes exist |
| P9 | Classes outside the architecture plan | `git diff --name-only --diff-filter=A <основная ветка>...<ветка миграции>` - for each new source file, find the class name in `ARCHITECTURE.md` (`grep -c "<ИмяКласса>"`). If the plan file is absent, skip the check and record `плана нет` | a new class is absent from sections 3 and 5 of the plan; section 5 has more than 5 classes (the plan needs work - show the list to the user) |
| P10 | Old logging | three commands below the table | another logger configuration or dependency remains (logback, log4j); `simplelogger.properties` is absent from test resources; `slf4j-simple` or `slf4j-api` is absent from the build |
| P11 | Custom configuration classes | two commands below the table | a custom class stores or reads connection settings for a migrated technology (not a framework configuration class); an old settings file remains after its values were moved |
| P12 | Incomplete connection: a class exists but is not connected | two commands below the table | no code calls the new class; calls to a framework service recur outside step classes, although a step class exists for this action |
| P13 | Custom constructs around checks | commands `MR-48` below the table, for all test sources | a custom matcher wrapper, custom matcher or condition class, matchers in a loop, response parsing into `JsonNode`, a number or date checked as text, `assertAll` |
| P14 | Extra layers | commands `MR-49` below the table, for all test sources | a delegate method (facade), nested class in a step class, a «всё общее» class (`...Common`, `...Helper`, `...Utils`) |
| P15 | Connection data not moved | two commands below the table | a framework settings file has a key without a value or a stub (`TODO`, `changeme`, `<...>`), but the project has a value (in `CONNECTIONS.md` or old files on the main branch) |
| P16 | Tests have no markup | Commands from section 5 of `references/markup-rules.md`, for the test directory | The profile has `Разметка: нужна`, and a test class has no agent set annotation, directly or through a base class. `@Team` does not count; it is desirable (section 1 of the rules). The agent set is in section 1 of the rules; values are in the «Разметка» row of the profile. Test methods without `@TmsLink` and without a key in annotations are not findings. Write one `решить человеку` row with their count. For keys, run `python3 .gigacode/skills/migration-step/scripts/markup_keys.py missing <каталоги тестов>` and `... dup <каталоги тестов>` (section 5 of the rules). A `missing` row with one key absent from `dup` output is a finding: the agent had to add `@TmsLink`. A row with two keys, «значение не разобрать», or a key from `dup` is `решить человеку`. Do not count the last `итого:` row. An annotation with value `-` in the profile is not required. Skip this item for `Разметка: не нужна`, `Разметка: не делается`, `scope: core`, or mode «без карты» |

Commands for `P10`:
```
find . \( -name "logback*.xml" -o -name "log4j*.xml" -o -name "log4j*.properties" \) -not -path "*/target/*" -not -path "*/build/*"
grep -rnE "logback|log4j|slf4j-(log4j12|reload4j)" --include=pom.xml --include=*.gradle --include=*.gradle.kts .
find . -name simplelogger.properties -not -path "*/target/*" -not -path "*/build/*"
grep -rnE "slf4j-(simple|api)" --include=pom.xml --include=*.gradle --include=*.gradle.kts --include=*.toml .
```

The commands for `P13` and `P14` are `MR-48` and `MR-49` from «Быстрая самопроверка
grep-ом» (`code-rules.md` of skill `migration-step`). Use `-r --include=*.java <каталоги исходников тестов>` instead of `<файлы юнита>`:
```
grep -rnE "implements [A-Za-z.]*(Matcher|Condition)\b|List<[A-Za-z.]*Matcher>|matchers\.add\(|\.toArray\(new [A-Za-z.]*Matcher|static [A-Za-z.<>]*(Matcher|Condition) [a-z][A-Za-z0-9]*\(" --include=*.java <каталоги исходников тестов>
grep -rnE "getRestHistory\(\)\.getLast\(\)|JacksonHelper|JsonNode|textOrNull|intOrNull|compareNumbers|assertDatesEqual|bigDecimalsEqual|equalToText\(String\.valueOf|assertAll\(" --include=*.java <каталоги исходников тестов>
grep -rnE "^\s+(public |private |protected )?(static )?(final )?class [A-Z]" --include=*.java <каталоги исходников тестов>
grep -rnE "^\s+return [A-Z][A-Za-z0-9]*\.[a-z][A-Za-z0-9]*\([a-zA-Z, ]*\);" --include=*.java <каталоги исходников тестов>
find <каталоги исходников тестов> \( -name "*Common.java" -o -name "*Helper.java" -o -name "*Utils.java" \) -not -path "*/target/*"
```
Write the line count for each file in the report. In «Как исправить», refer to `MR-48` / `MR-49`.
Open the line with `return Класс.метод(...)` and check it.
If its parameters match the method parameters and the method contains nothing else, it is a delegate and a `P14` finding.
Otherwise, it is not a finding.

Commands for `P12`. Run the first command for each new source file outside tests from `P9`.
Without a map, run it for each class in the steps directory:
```
grep -rl "\b<ИмяКласса>\b" --include=*.java --include=*.kt <каталоги исходников> | grep -v "<ИмяКласса>.java" | wc -l
grep -rlE "<прямое обращение к сервису фрейма, из конспекта технологии>" --include=*.java --include=*.kt <каталоги исходников>
```
If the first command returns 0, record a `P12` finding: «класс <Имя> никто не вызывает».
Remove step classes from the second command's list. Use section 3 of the plan.
Without a plan, use files from the steps directory for this technology.
If files remain and the project has a step class for this action, record a `P12` finding for each file: «обращается к сервису фрейма сам, в обход <КлассШагов>».
If there are no doc notes, skip the second command and record this in the report.

Commands for `P15`. The first finds empty values and stubs in test resource settings files:
```
grep -rnE "^[^#!]+=\s*$|TODO|changeme|CHANGE_?ME|<[a-zA-Z _-]+>" --include=*.properties <каталоги ресурсов тестов>
grep -rnE "TODO|changeme|CHANGE_?ME|<[a-zA-Z _-]+>|:\s*\"\"\s*$" --include=*.yml --include=*.yaml <каталоги ресурсов тестов>
```
For each line found, find its value in `CONNECTIONS.md` (`grep -n "<слово ключа>"
.gigacode/data/migration/CONNECTIONS.md`). Without a registry, use old files on the main branch:
`git grep -niE "<слово ключа>" <основная ветка> -- '*.properties' '*.yml' '*.yaml' '*.java' | head -20`.
If a value is found, record a `P15` finding. In «Как исправить», write «записать в `<файл>` ключ `<ключ>` =
`<значение>` (откуда: `<файл: ключ>`)». If no value is found, it is not a finding. Record the line in the report.
Commands for `P11`. Remove framework configuration classes `*EnvironmentConfiguration` and
`*ServiceConfiguration` and `keep` technology classes from the output:
```
find <каталоги исходников> \( -name "*Config.java" -o -name "*Config*.java" -o -name "*Propert*.java" -o -name "*Settings.java" -o -name "Endpoints*.java" \) -not -path "*/target/*" -not -path "*/build/*"
grep -rlE "ConfigFactory\.create|new Properties\(\)|ResourceBundle\.getBundle|System\.(getProperty|getenv)\(" --include=*.java --include=*.kt <каталоги исходников>
```
Open the first 40 lines (`head -40`) of each file found. Determine if it stores or reads connection settings.
If it does, record a `P11` finding. Otherwise, it is not a finding.

`simplelogger.properties` is the project logging configuration for the framework.
Each module with tests must have it in the test resources.
If the third `P10` command finds nothing, or the file has no `org.slf4j.simpleLogger.defaultLogLevel` line, record a `P10` finding.
In «Как исправить», write «создать `<каталог ресурсов тестов>/simplelogger.properties`» with this content:
```
org.slf4j.simpleLogger.defaultLogLevel=INFO
org.slf4j.simpleLogger.showShortLogName=true
org.slf4j.simpleLogger.showDateTime=true
org.slf4j.simpleLogger.dateTimeFormat=HH:mm:ss:SSS
org.slf4j.simpleLogger.logFile=System.out

#org.slf4j.simpleLogger.log.ru.sber.at=INFO
```
If the fourth command does not find `slf4j-simple` or `slf4j-api`, record a `P10` finding.
In «Как исправить», write «добавить в сборку зависимости `org.slf4j:slf4j-simple` и `org.slf4j:slf4j-api`
с одной версией `${log.version}` (свойство `log.version`, 2.0.16)».
Also perform this check in mode «без карты».

Quick counters for code rules: use only files from Step 2. Compare them with agent findings later:

```
grep -cE "(^|[^A-Za-z0-9_])var +[A-Za-z_][A-Za-z0-9_]* *(=|:)" <файл>
grep -cE "Assertions\.|assert(Equals|True|False|NotNull|Null|That|All)\(|SoftAssertions" <файл>
grep -cE "\.as\([A-Z][A-Za-z0-9_]*\.class\)|readValue\(|fromJson\(" <файл>
grep -c "getForCurrentThread()" <файл>
grep -cE "Thread\.sleep|TODO|FIXME" <файл>
grep -cE "\b(log|logger|LOG|LOGGER)\.(info|debug|trace|warn|error)\(|System\.(out|err)\.print|\.log\(\)\.(all|body|headers|ifValidationFails)|(Request|Response)LoggingFilter|\.prettyPrint\(|\.prettyPeek\(|\.peek\(" <файл>   # ручное логирование (V21)
grep -cE "ConfigFactory\.create|new Properties\(\)|getResourceAsStream\(|ResourceBundle\.getBundle|System\.(getProperty|getenv)\(|@Value\(|PropertiesLoader|ConfigReader|PropertyReader" <файл>   # своё чтение настроек (V24)
# только для файлов с @Test: вспомогательные методы в тест-классе (должно быть 0)
grep -cE "^\s*(private|protected|static) .*\(.*\)\s*(throws [A-Za-z, ]+)?\{" <тест-класс>
# обращения к фрейму в тест-классе: само по себе не находка (в теле теста разово - можно); находка, если счётчик вспомогательных методов не ноль или одно действие повторяется в нескольких тестах
grep -cE "getForCurrentThread\(\)|restClient\(\)|dataBaseClient\(|executeSelect\(|consumerClient\(|producerClient\(" <тест-класс>
```

Write the table «файл - счётчики» in the report. Include only files with at least one nonzero counter.

## Step 4 - Code review by agents

Read `references/review-subagent.md`.

1. Divide the files from Step 2 into groups of no more than 8 files. Group by package to keep related classes together.
2. Start review agents in waves of no more than 3 at once. Use the prompt verbatim.
3. Append each agent's findings table to the report immediately. Mark the group as checked in «Проверенные группы».
4. **Size limit.** Review no more than 6 groups (48 files) per chat.
   If there are more files, stop after the sixth group. Set `состояние: проверка не закончена` in the report.
   Say: «Откройте новый чат и напишите: `/orchestrator Продолжи проверку миграции`».
   In the new chat, continue from the first unchecked group. Do not repeat Step 3.
5. Review agents are mandatory. Only if an agent call returns an error, show the error in the chat.
   A long wait or an easier manual review is not an error. Write `сабагент не запустился: <ошибка>` in the report.
   Check `V1`..`V26` yourself, one file at a time, for no more than 10 files per chat.

Compare the results. If a Step 3 counter for a file is nonzero, check the agent's findings for the corresponding rule.
The rules are `V1`, `V4`, `V19`, `V6`, `V9`/`V18`, `V21`, `V20`.
If the agent found nothing for that rule in the file, add a finding from the grep line yourself.

## Step 5 - Verdict

Count the findings. Write a summary in the report with the count for each `P` and `V` item.

- If there are no `P` or `V` findings but an item is `не проверено`, the verdict is `incomplete`.
  Examples are a compilation timeout, a failed check, or a file group without an agent response.
  Write each such item and its reason in `MIGRATION-REVIEW.md`. Do not create fix migration units; skip Step 6.
  The next run repeats the check.
- If there are no `P` or `V` findings and no `не проверено` items, the verdict is `clean`.
- If there are findings, the verdict is `findings`.

Do not understate findings. A checklist violation is a finding even if it is «мелочь» or «и так сойдёт».

## Step 6 - Create fix migration units

Do this only for verdict `findings`. Read `references/fix-unit-template.md`.

1. Group findings into migration units. Complex logic is already migrated.
   Fix migration units are medium-sized and larger than migration units:
   - For `просто` findings and `P1`, `P2`, `P3`, `P6`, `P7`, `P10`, `P11`, `P15`, `P16`, create `fix` migration units.
     Use up to 10 files and 30 findings per migration unit. Group by technology, then by package.
   - For each `крупно` finding, create a separate `arch` migration unit with up to 6 files.
     Examples are splitting a class, removing a layer, and moving code between classes.
   - For `P9`, check the class outside the architecture plan.
     If it duplicates a class in the plan, create an `arch` migration unit «перенести код в <класс из плана> и удалить лишний».
     If the class is needed and duplicates nothing, do not create a migration unit. Add it to section 5 of `ARCHITECTURE.md`.
   - For `P13`, create `fix` migration units with up to 3 files each:
     «переписать проверки в <файлы> готовыми matchers фрейма по `references/matchers.md`,
     «Как писать проверку»; удалить обёртки, свои классы matcher, списки matchers, разбор
     в `JsonNode`». Remove wrappers and custom classes in the migration unit that removes the last call.
   - For `P14`, create `arch` migration units: «убрать делегаты <класс>: вызывающих
     перевести на настоящий метод, делегат удалить»; «вынести вложенный класс»;
     «разнести класс <...Common> по слоям плана». Include caller files in the same migration unit.
   - For `P12`, create `fix` migration units with up to 3 files each: «заменить в <файл>
     свои обращения к сервису фрейма на вызовы `<КлассШагов>.<метод>`, свой код запроса
     убрать». If no code calls the class and no callers can move to it, create a `fix` migration unit «удалить
     класс <Имя>».
   - **Rewrite instead of patching.** Count `V8`, `V25`, `V26`, `P13`, `P14` findings together in one technology or package.
     If there are 3 or more, the code has «своей архитектурой».
     Examples are wrappers over wrappers, nested classes, delegates, twin methods, and custom constructs around checks.
     Do not fix this code line by line. Remove it and write it again using `MR-49` layers.
     Instead of separate migration units for these findings, create `arch` migration units for the technology.
     Add «переделка» to their names:
     1. «создать»: the technology base layer and step classes from `ARCHITECTURE.md`.
        Name each method for an action that callers perform now.
     2. «перевести»: move each file that calls the removed classes to the classes from item 1.
        Use up to 6 files per migration unit; use multiple migration units in batches.
     3. «удалить»: name each class to remove in the last migration unit.
        Include delegates, facades, `...Common`, classes with nested classes, and custom matchers.
     4. Checkpoints: `grep -rn "<имена удалённых классов>" <src>` is empty; self-checks `MR-48` and `MR-49` are empty; the test count has not decreased.
     In mode «без карты», there is no plan. Before these migration units, create `.gigacode/data/migration/ARCHITECTURE.md` using `references/architecture-template.md`.
     Include only this technology in sections 1 and 3. The executor needs this plan to build the code.
   - For `P4`, create one `fix` migration unit first. All other migration units depend on it.
   - For `P5` and `P8`, do not create a migration unit. Add a question for the user to section 6 of the map.
2. Use the next available `M-<nnn>` numbers after the last migration unit in the map.
3. For each migration unit, create a card `.gigacode/data/migration/units/M-<nnn>.md` from the template.
   Add a row at the end of the section 4 table in the map: phase `6`, status `todo`.
   Put `arch` migration units after all `fix` migration units for this round.
4. As the last migration unit of the round, add one `review` migration unit for all `arch` migration unit files of this round.
   If there are no `arch` migration units, do not add one.

## Step 7 - Record the result and stop

1. If a map exists, update its header: `review_round: <номер круга>`, `review_status: clean | findings | incomplete`, `updated`.
   Add a row to «7. Журнал сессий».
   If there is no map and mode «без карты» gives `clean`, do not create a map.
   The round number and result are in `MIGRATION-REVIEW.md`.
2. Show the user:
   - the verdict and round number;
   - a summary: the count for each item and the 5 most frequent items;
   - the count of fix migration units (`fix` / `arch`) and their numbers;
   - questions for the user, if any;
   - the path to the report.
3. Next actions:
   - For `findings`, say: «Откройте новый чат и напишите: `/orchestrator Продолжи миграцию`».
     The orchestrator will execute fix migration units and then run the review again.
     Small `fix` migration units can run in a batch: «сделай с M-<a> по M-<b>»;
   - For `clean`, say: «Миграция проверена, замечаний нет».
     Do not delete `.gigacode/data/migration/` yourself. The user decides; the orchestrator will ask.
   - If round 3 still gives `findings`, say directly that three rounds did not resolve the findings.
     List items that recur in each round. The user should examine them.

## If you lose track

1. Read this SKILL.md again.
2. Open `MIGRATION-REVIEW.md`. The last round sections show completed steps and checked file groups.
3. Continue from the first empty section. The report is the source of truth, not the chat.

## Contract input -> output

Input: a project after migration and a map, if present.
Output: `.gigacode/data/migration/MIGRATION-REVIEW.md` from `references/report-template.md`, `fix` / `arch` migration units in map section 4, and map header fields `review_round`, `review_status`.
The chat response follows Step 7.

## Error handling

| Condition | Action |
|---------------|-------------|
| A skill script without compilation or an MCP call does not finish in 120 seconds | Stop the call, show its output verbatim, and stop. Do not run it again |
| A P1-P16 check command fails | Show the error. Mark the item `не проверено: <причина>` in the report |
| A review agent response does not match the template | Restart it once. If it fails again, mark the file group `не проверено` in the report |
| Context was compressed | See «Если потерял нить» above |

## Checklist

- [ ] All Steps 1-7 are in the report for this round.
- [ ] Every finding has a file, line, and item (P-n / V-n).
- [ ] Every finding has a fix migration unit or an explanation in the report.
- [ ] Project code was not changed.

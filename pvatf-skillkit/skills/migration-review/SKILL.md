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
| P16 | Тесты не размечены | команды из раздела 5 `references/markup-rules.md`, по каталогу тестов | в паспорте `Разметка: нужна`, а тест-класс без аннотации из набора агента - ни своей, ни через базовый класс; `@Team` не считается, она желательная (раздел 1 правил) (набор агента - раздел 1 правил, значения - строка «Разметка» паспорта). Тест-методы без `@TmsLink` и без ключа в аннотациях - не находка: одна строка `решить человеку` с их числом. Ключи - `python3 .gigacode/skills/migration-step/scripts/markup_keys.py missing <каталоги тестов>` и `... dup <каталоги тестов>` (раздел 5 правил): строка `missing` с одним ключом, которого нет в выводе `dup`, - находка (агент должен был поставить `@TmsLink`); с двумя ключами, со строкой «значение не разобрать» или с ключом из `dup` - `решить человеку`; последнюю строку `итого:` не считай. Аннотация со значением `-` в паспорте не требуется. `Разметка: не нужна`, `Разметка: не делается`, `scope: core` или режим «без карты» - пункт пропускается |

Команды для `P10`:
```
find . \( -name "logback*.xml" -o -name "log4j*.xml" -o -name "log4j*.properties" \) -not -path "*/target/*" -not -path "*/build/*"
grep -rnE "logback|log4j|slf4j-(log4j12|reload4j)" --include=pom.xml --include=*.gradle --include=*.gradle.kts .
find . -name simplelogger.properties -not -path "*/target/*" -not -path "*/build/*"
grep -rnE "slf4j-(simple|api)" --include=pom.xml --include=*.gradle --include=*.gradle.kts --include=*.toml .
```

Команды для `P13` и `P14` - это команды `MR-48` и `MR-49` из раздела «Быстрая самопроверка
grep-ом» (`code-rules.md` скилла `migration-step`), только вместо `<файлы юнита>` -
`-r --include=*.java <каталоги исходников тестов>`:
```
grep -rnE "implements [A-Za-z.]*(Matcher|Condition)\b|List<[A-Za-z.]*Matcher>|matchers\.add\(|\.toArray\(new [A-Za-z.]*Matcher|static [A-Za-z.<>]*(Matcher|Condition) [a-z][A-Za-z0-9]*\(" --include=*.java <каталоги исходников тестов>
grep -rnE "getRestHistory\(\)\.getLast\(\)|JacksonHelper|JsonNode|textOrNull|intOrNull|compareNumbers|assertDatesEqual|bigDecimalsEqual|equalToText\(String\.valueOf|assertAll\(" --include=*.java <каталоги исходников тестов>
grep -rnE "^\s+(public |private |protected )?(static )?(final )?class [A-Z]" --include=*.java <каталоги исходников тестов>
grep -rnE "^\s+return [A-Z][A-Za-z0-9]*\.[a-z][A-Za-z0-9]*\([a-zA-Z, ]*\);" --include=*.java <каталоги исходников тестов>
find <каталоги исходников тестов> \( -name "*Common.java" -o -name "*Helper.java" -o -name "*Utils.java" \) -not -path "*/target/*"
```
Число строк по файлам - в отчёт; в «Как исправить» - ссылка на `MR-48` / `MR-49`. Строку
с `return Класс.метод(...)` открой и проверь: параметры те же, что у самого метода, и
больше в методе ничего нет -> делегат, находка `P14`; иначе не находка.

Команды для `P12`. Первая - для каждого нового исходного файла не из тестов (список из `P9`;
без карты - для каждого класса в каталоге шагов):
```
grep -rl "\b<ИмяКласса>\b" --include=*.java --include=*.kt <каталоги исходников> | grep -v "<ИмяКласса>.java" | wc -l
grep -rlE "<прямое обращение к сервису фрейма, из конспекта технологии>" --include=*.java --include=*.kt <каталоги исходников>
```
Первая дала 0 -> находка `P12`: «класс <Имя> никто не вызывает». Вторая: из списка убери
классы шагов (из раздела 3 плана; без плана - файлы каталога шагов этой технологии);
остались файлы, а класс шагов с этим действием в проекте есть -> находка `P12` на каждый
такой файл: «обращается к сервису фрейма сам, в обход <КлассШагов>». Конспекта нет -
вторую команду пропусти и запиши это в отчёт.

Команды для `P15`. Первая - пустые значения и заглушки в файлах настроек ресурсов тестов:
```
grep -rnE "^[^#!]+=\s*$|TODO|changeme|CHANGE_?ME|<[a-zA-Z _-]+>" --include=*.properties <каталоги ресурсов тестов>
grep -rnE "TODO|changeme|CHANGE_?ME|<[a-zA-Z _-]+>|:\s*\"\"\s*$" --include=*.yml --include=*.yaml <каталоги ресурсов тестов>
```
Для каждой найденной строки ищи значение: в `CONNECTIONS.md` (`grep -n "<слово ключа>"
.gigacode/data/migration/CONNECTIONS.md`), без реестра - в старых файлах основной ветки:
`git grep -niE "<слово ключа>" <основная ветка> -- '*.properties' '*.yml' '*.yaml' '*.java' | head -20`.
Значение нашлось -> находка `P15`, «Как исправить»: «записать в `<файл>` ключ `<ключ>` =
`<значение>` (откуда: `<файл: ключ>`)». Не нашлось нигде -> не находка, строка в отчёт.
Команды для `P11` (из вывода убери классы конфигурации фрейма - `*EnvironmentConfiguration`,
`*ServiceConfiguration` - и классы технологий `keep`):
```
find <каталоги исходников> \( -name "*Config.java" -o -name "*Config*.java" -o -name "*Propert*.java" -o -name "*Settings.java" -o -name "Endpoints*.java" \) -not -path "*/target/*" -not -path "*/build/*"
grep -rlE "ConfigFactory\.create|new Properties\(\)|ResourceBundle\.getBundle|System\.(getProperty|getenv)\(" --include=*.java --include=*.kt <каталоги исходников>
```
Каждый найденный файл открой на первые 40 строк (`head -40`) и реши: хранит или читает
настройки подключения -> находка `P11`; иначе - не находка.

`simplelogger.properties` - настройка логирования проекта на фрейме, она должна быть в
ресурсах тестов каждого модуля с тестами. Третья команда `P10` ничего не нашла, или в файле
нет строки `org.slf4j.simpleLogger.defaultLogLevel` -> находка `P10`, «Как исправить»:
«создать `<каталог ресурсов тестов>/simplelogger.properties`» с содержимым:
```
org.slf4j.simpleLogger.defaultLogLevel=INFO
org.slf4j.simpleLogger.showShortLogName=true
org.slf4j.simpleLogger.showDateTime=true
org.slf4j.simpleLogger.dateTimeFormat=HH:mm:ss:SSS
org.slf4j.simpleLogger.logFile=System.out

#org.slf4j.simpleLogger.log.ru.sber.at=INFO
```
Четвёртая команда не нашла `slf4j-simple` или `slf4j-api` -> находка `P10`, «Как
исправить»: «добавить в сборку зависимости `org.slf4j:slf4j-simple` и `org.slf4j:slf4j-api`
с одной версией `${log.version}` (свойство `log.version`, 2.0.16)».
Эта проверка делается и в режиме «без карты».

Быстрые счётчики по правилам кода (только по файлам из Шага 2; нужны, чтобы сверить потом с
находками сабагентов):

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

Запиши в отчёт таблицу «файл - счётчики» только для файлов, где хоть один счётчик не ноль.

## Шаг 4 - Ревью кода сабагентами

Прочитай `references/review-subagent.md`.

1. Раздели файлы из Шага 2 на группы не больше 8 файлов (по пакетам, чтобы связанные классы
   были вместе).
2. Запускай сабагентов ревью волнами: не больше 3 одновременно, промпт дословно.
3. Таблицу находок каждого сабагента СРАЗУ дописывай в отчёт и отмечай группу как
   проверенную в разделе «Проверенные группы».
4. **Остановка по размеру.** За один чат - не больше 6 групп (48 файлов). Файлов больше ->
   остановись после шестой группы, в отчёте поставь `состояние: проверка не закончена`,
   скажи: «Откройте новый чат и напишите: `/orchestrator Продолжи проверку миграции`». В новом чате продолжай с
   первой непроверенной группы; Шаг 3 повторно не выполняй.
5. Сабагенты ревью обязательны. Только если вызов сабагента вернул ошибку (не «долго» и не «проще самому») -> покажи ошибку в чате, запиши в отчёт `сабагент не запустился: <ошибка>` -
   пройди чек-лист `V1`..`V26` сам, по одному файлу, не больше 10 файлов за чат.

Сверка: если счётчик из Шага 3 по файлу не ноль, а сабагент по этому файлу ничего не
нашёл по соответствующему правилу (`V1`, `V4`, `V19`, `V6`, `V9`/`V18`, `V21`, `V20`) - добавь находку
сам по строке из grep.

## Шаг 5 - Вердикт

Посчитай находки и запиши в отчёт сводку: по каждому пункту `P` и `V` - сколько находок.

- находок нет (ни `P`, ни `V`), но есть пункт `не проверено` (таймаут компиляции, упавшая
  проверка, группа файлов без ответа сабагента) -> вердикт `incomplete`: каждый такой пункт -
  строка с причиной в `MIGRATION-REVIEW.md`, юниты исправления не заводятся (Шаг 6 пропусти),
  следующий запуск повторяет проверку;
- находок нет (ни `P`, ни `V`) и пунктов `не проверено` нет -> вердикт `clean`;
- находки есть -> вердикт `findings`.

Не занижай: «мелочь» и «и так сойдёт» - тоже находка, если нарушен пункт чек-листа.

## Шаг 6 - Заведи юниты исправления

Только при вердикте `findings`. Прочитай `references/fix-unit-template.md`.

1. Сгруппируй находки в юниты. Сложная логика уже мигрирована, поэтому юниты исправления
   среднего размера - крупнее, чем юниты миграции:
   - находки `просто` и находки `P1`, `P2`, `P3`, `P6`, `P7`, `P10`, `P11`, `P15`, `P16` -> юниты типа `fix`: до 10 файлов
     и до 30 находок на юнит; группируй по технологии, внутри неё - по пакету;
   - каждая находка `крупно` (разделить класс, убрать прослойку, перенести код между
     классами) -> отдельный юнит типа `arch`, по лимиту `arch` (до 6 файлов);
   - `P9` (класс вне архитектурного плана) -> класс делает то же, что класс из плана, -
     юнит `arch` «перенести код в <класс из плана> и удалить лишний»; класс нужен и ничего
     не повторяет - не юнит: допиши его в раздел 5 `ARCHITECTURE.md`;
   - `P13` (свои конструкции вокруг проверок) -> юниты типа `fix`, до 3 файлов на юнит:
     «переписать проверки в <файлы> готовыми matchers фрейма по `references/matchers.md`,
     «Как писать проверку»; удалить обёртки, свои классы matcher, списки matchers, разбор
     в `JsonNode`». Обёртки и свои классы удаляются в том юните, где исчез последний
     вызов;
   - `P14` (лишние слои) -> юниты типа `arch`: «убрать делегаты <класс>: вызывающих
     перевести на настоящий метод, делегат удалить»; «вынести вложенный класс»;
     «разнести класс <...Common> по слоям плана». Вызывающие файлы входят в тот же юнит;
   - `P12` (нить не сошлась) -> юниты типа `fix`, до 3 файлов на юнит: «заменить в <файл>
     свои обращения к сервису фрейма на вызовы `<КлассШагов>.<метод>`, свой код запроса
     убрать». Класс никто не вызывает и переводить на него некого -> юнит `fix` «удалить
     класс <Имя>»;
   - **переделка вместо латания.** В коде одной технологии (или одного пакета) набралось 3
     и больше находок `V8`, `V25`, `V26`, `P13`, `P14` вместе - он построен «своей
     архитектурой» (обёртки над обёртками, вложенные классы, делегаты, методы-близнецы,
     свои конструкции вокруг проверок). Такой код по строчке не чинят: его сносят и пишут
     заново по слоям `MR-49`. Вместо отдельных юнитов по этим находкам заведи на технологию
     юниты типа `arch` с пометкой «переделка» в названии:
     1. «создать»: базовый слой технологии и классы шагов из `ARCHITECTURE.md`, методы
        поимённо - действия, которые сейчас делают вызывающие;
     2. «перевести»: каждый файл, который вызывает сносимые классы, - на классы из п.1
        (до 6 файлов на юнит, несколько юнитов - пачками);
     3. «удалить»: каждый сносимый класс поимённо (делегаты, фасады, `...Common`, классы с
        вложенными классами, свои matchers) - последним юнитом;
     4. чекпоинты: `grep -rn "<имена удалённых классов>" <src>` пуст; проверки `MR-48` и
        `MR-49` из самопроверки пусты; число тестов не уменьшилось.
     В режиме «без карты» плана нет -> перед этими юнитами создай
     `.gigacode/data/migration/ARCHITECTURE.md` по `references/architecture-template.md`
     только для этой технологии (разделы 1 и 3), иначе исполнителю не по чему строить;
   - `P4` (не компилируется) -> первым юнитом `fix`, один, остальные зависят от него;
   - `P5` (пропали или отключены тесты) и `P8` -> не юнит, а вопрос человеку в раздел 6 карты.
2. Номера - следующие свободные `M-<nnn>` после последнего юнита карты.
3. На каждый юнит: карточка `.gigacode/data/migration/units/M-<nnn>.md` по шаблону и строка
   в конец таблицы раздела 4 карты (фаза `6`, статус `todo`). Юниты `arch` ставь после всех
   `fix` этого круга.
4. Последним юнитом круга добавь один юнит типа `review` на файлы всех `arch`-юнитов этого
   круга (если `arch`-юнитов нет - не добавляй).

## Шаг 7 - Запиши итог и останови

1. Карта есть -> в её шапке: `review_round: <номер круга>`, `review_status: clean | findings | incomplete`,
   `updated`; строка в «7. Журнал сессий». Карты нет (режим «без карты», итог `clean`) -> карту
   не создавай, номер круга и итог есть в `MIGRATION-REVIEW.md`.
2. Покажи пользователю:
   - вердикт и номер круга;
   - сводку: сколько находок по каждому пункту, 5 самых частых;
   - сколько юнитов исправления заведено (`fix` / `arch`) и их номера;
   - вопросы к человеку, если появились;
   - путь к отчёту.
3. Что дальше:
   - `findings` -> «Откройте новый чат и напишите: `/orchestrator Продолжи миграцию`» (оркестратор будет
     выполнять юниты исправления, потом снова запустит проверку). Мелкие `fix`-юниты можно
     запускать пачкой: «сделай с M-<a> по M-<b>»;
   - `clean` -> «Миграция проверена, замечаний нет». Служебную папку
     `.gigacode/data/migration/` сам не удаляй - это решает человек (спросит оркестратор);
   - круг 3 и вердикт всё ещё `findings` -> скажи прямо: за три круга не сошлось, перечисли
     пункты, которые повторяются из круга в круг, - их стоит посмотреть человеку.

## Если потерял нить

(1) перечитай этот SKILL.md; (2) открой `MIGRATION-REVIEW.md` - разделы последнего круга
показывают, какие шаги сделаны и какие группы файлов проверены; (3) продолжи с первого
незаполненного раздела. Отчёт - источник истины, не чат.

## Контракт «вход -> выход»

Вход: проект после миграции; карта - если есть. Выход: `.gigacode/data/migration/MIGRATION-REVIEW.md`
по `references/report-template.md`, юниты `fix` / `arch` в разделе 4 карты, шапка карты
`review_round`, `review_status`. Ответ в чате - по Шагу 7.

## Обработка ошибок

| Что случилось | Что делаешь |
|---------------|-------------|
| Скрипт скилла без компиляции и без MCP-вызова не закончил работу за 120 секунд | Прерви вызов, покажи вывод дословно, дальше не иди. Повторно не запускай |
| Команда проверки P1-P16 упала | Покажи ошибку, пункт отметь `не проверено: <причина>` в отчёте |
| Сабагент ревью ответил не по шаблону | Перезапусти 1 раз; снова - группу файлов в отчёт как `не проверено` |
| Контекст сжался | «Если потерял нить» выше |

## Чек-лист проверки

- [ ] Все шаги 1-7 есть в отчёте этого круга.
- [ ] Каждая находка - с файлом, строкой и пунктом (P-n / V-n).
- [ ] На каждую находку заведён юнит исправления или она объяснена в отчёте.
- [ ] Код проекта не менялся.

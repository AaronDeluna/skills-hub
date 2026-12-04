# Test markup (allure-annotations)

Markup consists of `allure-annotations` (`ru.sber.qa`) library annotations.
Allure TestOps uses them to filter tests and build statistics.
Markup does not use framework documentation. This file contains everything necessary for markup.
Do not invent other markup annotations.

These skills use this file:
- `orchestrator`, separate markup check (`references/markup.md`) - checks the project and adds missing markup with user consent, without migration;
- `migration-map`, Stage 2, step 1б - checks whether the project has markup and collects values;
- `migration-step`, `markup` migration unit - adds annotations (agent `pvatf-marker`);
- `migration-review`, item `P16` - checks that markup is present.

## 0. Search only in the project

Markup consists of five to seven annotations from the section 1 table.
This file contains everything you need to know about them. Do not search for them elsewhere.

Run all markup commands from the project root on project files (path `.` or the test directory).
**Prohibited:**
- Go outside the project root: `find /`, `find ~`, `cd ..`, absolute paths outside the project, other projects on the computer.
- Use the framework project, its source code, the example project or MCP documentation. Markup does not need them.
- Use `~/.m2`, `~/.gradle`, .jar contents (`unzip`, `jar tf`, `javap`), decompilation or the internet, except as stated below.
If you do not find a package, version or value in the project, do not search further.
This is normal. Use the applicable rule: packages - section 2 table, item 5; dependency and version - dependency tree only (section 5); value - ask the user (section 4) or use `-`.

**One exception - the allure-annotations library jar itself.**
If the build uses version 2.x (existing, newly added or upgraded), you can inspect its jar.
Do this only to check an annotation absent from the import table (section 2, item 5; section 5, «Пакет и аннотации - из
jar библиотеки»). Annotations in the table do not need a jar check.
Use only this jar and the commands specified there: path from the build, `jar tf`, `javap`.
Other jars, the rest of `~/.m2` and `~/.gradle`, source code and unpacking are still prohibited.
If the version is below 2.x, do not inspect the jar.

**Java and Kotlin only.** These rules apply to Java and Kotlin tests.
Cucumber tests (`.feature` files) use `@allure.label.<лейбл>:<значение>` tags in the `.feature` files.
This kit does not mark them up.
If `.feature` files exist (`find . -name "*.feature" -not -path "*/target/*" -not -path "*/build/*" | head -3`), mark up only Java/Kotlin tests.
Add this line to the report: `решить человеку: в проекте есть
сценарии Cucumber (.feature) - их разметку тегами @allure.label ставит человек`.

## 1. Required annotations

Markup has five base annotations: stage, layer, system, team and TMS link.
For a test model in Allure TestOps, add regression and task annotations.
The question `model` asks where the model is stored: Allure TestOps, Zephyr or another TMS (section 4).

| Annotation | Meaning | Required | Who adds it and where the value comes from |
|-----------|------------|-------------|------------------------------|
| `@TestStage` (or a ready annotation: `@IsolatedTest`, `@DevStandTest`, `@StStandTest`, `@IftStandTest`, `@PsiStandTest`, `@PromStandTest`) | stage where the automated test runs | always | agent, question `stage` |
| `@TestLayer` (or a ready annotation: `@ApiTest`, `@DbTest`, `@MqTest`, `@UiTest`) | layer where the test runs (section 3) | always | agent, no question |
| `@System("<КЭ>")` | system component under test | always | agent, question `system` |
| `@Team("<команда> (<ФОС>)")` - for one team and for multiple teams | team that owns the automated test, with ФОС in parentheses, for example `@Team("uwptext (00CG0000)")` | recommended: the library documentation does not require it | agent, questions `teams`, `team`, `fos` (subsection «Команда и ФОС», section 4) |
| `@TmsLink("<ключ>")` | link between the automated test and the manual test in TMS | always, above each test method | **the user**: only TMS has the manual test key. The agent adds it in one case: a test case (TC) key (`<КОД>-T<цифры>`) is already in an annotation of this test method - `@DisplayName`, `@Zephyr` or another (section 2а). Do not change that annotation. The agent does not invent the key. The agent shows other test methods without it in the report. |
| `@Regress` or `@CriticalRegress` | the test is in regression / critical regression; do not add both | only for a model in Allure TestOps | agent, question `regress` |
| `@Story("<задача>")` or `@Issue("<задача>")` | link between the test and a task | only for a model in Allure TestOps | agent, question `story` |

**Agent set** - all rows of the table except `@TmsLink`.
Use this set to decide whether the project has markup (section 5).
Check `@TmsLink` separately.
The agent copies test case (TC) keys from test method annotations (section 2а).
The report lists the rest as work for the user.

**`@Team` is recommended, not required** (per the library documentation).
Ask questions `teams`, `team`, `fos` as before.
If a value is available, the agent adds `@Team` with the other annotations.
The `@Team` value must be `<команда> (<ФОС>)`: name, space, ФОС in parentheses.
The parentheses are required: the system takes ФОС from them.
If there are multiple teams, each team has its own ФОС in the same format: `@Team("payments (00CG0000)")`, `@Team("cards (00CG0001)")`.
Decide whether the project has markup without this annotation.
A test class with only `@Team` missing from the agent set has markup (section 5, check result, `P16`).
Add a separate line to the report: `желательно: @Team нет у <классы>`.

Ready annotations and values:

| Ready annotation | Equivalent |
|-------------------|-------------|
| `@ApiTest` | `@TestLayer("api")` |
| `@DbTest` | `@TestLayer("db")` |
| `@MqTest` | `@TestLayer("mq")` |
| `@UiTest` | `@TestLayer("ui")` |
| `@UnitTest` | `@TestLayer("unit")` |
| `@PerformanceTest` | `@TestLayer("performance")` |
| `@CdcConsumerTest` | `@TestLayer("cdcConsumer")` |
| `@CdcProviderTest` | `@TestLayer("cdcProvider")` |
| `@IsolatedTest` | `@TestStage("code")` |
| `@DevStandTest` | `@TestStage("dev")` |
| `@StStandTest` | `@TestStage("st")` |
| `@IftStandTest` | `@TestStage("ift")` |
| `@PsiStandTest` | `@TestStage("psi")` |
| `@PromStandTest` | `@TestStage("prom")` |

## 2. Add annotations in a cascade

An annotation above a class applies to all its tests.
An annotation above an abstract base class applies to all tests of its descendants.
Do not add the full set above each method.

1. If a value is the same for the whole project (`@System`, `@Team`, `@TestStage`, common `@Regress`, common `@Story`), add it above the base test class.
   This is the class from which test classes inherit (from `ARCHITECTURE.md`).
   Without a map, this is the class after `extends` in test classes.
   Add the annotations above it even if it is not abstract.
   Do not add these annotations above its descendants.
   If test classes inherit from different base classes, add them above each base class.
   If a test class has no base class, add them above the test class.
2. Add `@TestLayer` above the test class.
   If tests of one layer inherit from a base class for that layer, add it above the base class.
   If a test class uses multiple layers to access the system, select the layer from what the class tests.
   Use the layer to which the request goes and whose response the test checks.
3. Add `@TmsLink` only above a test method, with one for each test.
   The agent adds it only per section 2а, with a key from the test method annotation.
4. If an annotation is already above a method, class or base class, do not change it.
   Do not duplicate it lower in the hierarchy.
   If an annotation is absent above the base class but present above some descendants, do not add it above the base class.
   Add it above descendants that lack it, both directly and through an ancestor.
   Do not move or remove annotations added by others.
   The exception is a correction per the review report: a row `MK-<n>` with `агент` (section 7).
5. Use explicit imports without `*`, one per annotation: **each annotation has its own package**.
   Use imports from this table only. Do not search for them:

   | Annotation | Import |
   |-----------|--------|
   | `@TestLayer` | `ru.sber.qa.allure.layer.TestLayer` |
   | `@ApiTest`, `@DbTest`, `@MqTest`, `@UiTest` | `ru.sber.qa.allure.layer.layers.<Имя>` |
   | `@TestStage` | `ru.sber.qa.allure.stage.TestStage` |
   | `@DevStandTest`, `@StStandTest`, `@IftStandTest`, `@PsiStandTest`, `@PromStandTest` | `ru.sber.qa.allure.stage.stages.<Имя>` |
   | `@System` | `ru.sber.qa.allure.system.System` |
   | `@Team` | `ru.sber.qa.allure.team.Team` |
   | `@Regress`, `@CriticalRegress` | `ru.sber.qa.allure.regress.<Имя>` |
   | `@TmsLink`, `@Story`, `@Issue` | `io.qameta.allure.<Имя>` - these are Allure annotations, not allure-annotations |

   Annotations outside the table are `@IsolatedTest` (by analogy with adjacent annotations - `ru.sber.qa.allure.stage.stages.IsolatedTest`) and `@UnitTest`, `@PerformanceTest`, `@CdcConsumerTest`, `@CdcProviderTest` (by analogy - `ru.sber.qa.allure.layer.layers.<Имя>`).
   Before you add an annotation, check that its class is in the jar (section 5, «Пакет и аннотации - из jar библиотеки»).
   If it is absent from the jar, do not add it.
   Add this to the report: `<аннотация> - не поставлена: нет в allure-annotations <версия>`.
   Do not substitute an annotation with a similar meaning.

   **`@System` and `java.lang.System`.** The import `ru.sber.qa.allure.system.System` hides the standard `System` in the file.
   `System.getProperty(...)`, `System.out`, `System::currentTimeMillis` will no longer compile.
   Before you add `@System`, check the file for each occurrence of `System` except the annotation and imports:
   `grep -nE "\bSystem\b" <файл> | grep -vE "@System\(|^[0-9]+:[[:space:]]*import "`.
   If the result is empty, use the usual import.
   If the result is not empty, use the full name without an import only in this file:
   `@ru.sber.qa.allure.system.System("<КЭ>")`.

   Do not search to fix a «cannot find symbol» error on an annotation import.
   Remove the annotation and record it in the report.
6. First, check dependency `ru.sber.qa:allure-annotations` and its version in the dependency tree (section 5, «Зависимость и версия»).
   Do this before any changes.
   If the module with tests lacks the dependency, add it to that module's build from scratch.
   Use scope `test` (Gradle - `testImplementation`).
   Use the version from the markup values (`2.0.2` if the user did not specify another).
   If the dependency exists, including through another library, do not change its version or scope.
   There is one exception: the markup values have `версия: поднять <старая> -> 2.0.2` (section 2б, item 2).
   Replace the version number with `2.0.2` where the project records it, in the dependency or property.
   Use command «Где записан номер версии» (section 5).
   If the project has no version number, add the dependency explicitly to the test module build with version `2.0.2`.
   This applies if a BOM or parent pom sets the version, or if the dependency comes through another library.
   Do not make other build changes.
   Do not search for the version in .jar, `~/.m2` or the internet.

## 2а. Test case (TC) key in test method annotations

Search for keys in **all** test classes in the project.
A test class with markup from a base class can still need `@TmsLink` above its methods.
For a list of these methods, use command «Ключи тест-кейсов без `@TmsLink`» (section 5).

A manual test case (TC) key can already be in an annotation above a test method.
Each project can use a different location, for example:
- in the test name: `@DisplayName("[SBOLCRM-T1234] Создание заказа")`;
- in the parameterized test name template: `@ParameterizedTest(name = "[SBOLCRM-T1234] {0}")`;
- in a project annotation: `@Zephyr("SBOLCRM-T1234")`, `@TestCase(id = "SBOLCRM-T1234")` and similar annotations.

Search for the key by its format below, not by the annotation name.
Any test method annotation except `@TmsLink` is eligible.
Exclude data sources (`@CsvSource`, `@ValueSource`, `@MethodSource` and other `@...Source`), `@Disabled...` and task links (`@Link`, `@Issue`, `@Story`).
The agent **copies** this key to `@TmsLink` for the test method.
**Do not change the annotation with the key.**
Do not remove its key or text. Do not remove `@Zephyr` or similar annotations.

A **test case (TC) key** has the format `<КОД ПРОЕКТА>-T<цифры>`.
The project code starts with an uppercase Latin letter, followed by uppercase Latin letters and digits.
A hyphen, the letter `T` and digits follow the project code.
These keys are eligible: `SBOLCRM-T1234`, `PVATF-T12`, `AB2-T7`.
The letter `T` before the digits identifies a test case (TC).
Without it (`PVATF-4567`, `SBOLCRM-123`), the key identifies a task, bug or story, not a test case (TC).
Do not use that key even if it is the only key for the method.

Use the key only if all these conditions are met:
1. The test method annotations together contain exactly one test case (TC) key (`-T<цифры>`).
   The same key in `@DisplayName` and `@Zephyr` counts as one key. Different keys count as two.
   The position of the key in the value does not matter.
2. The test method does not have `@TmsLink` yet.
3. No other test method has the same test case (TC) key in any annotation or in its `@TmsLink`.
   A parameterized test is one method. Its runs do not count. `@DisplayName` above a class does not count.

Check condition 3 before you add `@TmsLink`.
First run command «Одинаковые ключи тест-кейсов» (section 5). Then make the changes.
Do not remove an existing `@TmsLink` (section 6).
If any condition is not met, do not add it. Include the test method in the report as work for the user.
**In the report, give the reason in words, not the condition number.** This shows that the agent did not fail:
- Duplicate key (condition 3): use one line per key, with all its test methods:
  `<ключ> - одинаковый в <Класс.метод>, <Класс.метод>: новый @TmsLink не поставлен,
  уже стоит у <Класс.метод / никого>, решите, какому тесту он принадлежит`.
  To find it, use command «Одинаковые ключи тест-кейсов» (section 5).
- Two keys in one method (condition 1): `<Класс.метод> - в аннотациях два ключа
  тест-кейса: <ключ>, <ключ>`.
- `@TmsLink` already has a different key (condition 2): `<Класс.метод> - уже @TmsLink("<ключ>"),
  в аннотации <ключ>`.
- The script could not read an annotation value (a constant or method call): `<Класс.метод> - значение
  аннотации не разобрать скриптом, проверьте вручную`.

**A parameterized test (`@ParameterizedTest`) is also a test method.**
It runs many times with different data, but it is one method and one test case (TC).
Add `@TmsLink` above it as you would above `@Test`.
This is not a duplicate key (condition 3). Condition 3 applies to a key in two different methods.
Take the key from its annotations, including the name template `@ParameterizedTest(name = "[SBOLCRM-T1234] {0}")`:
```java
@TmsLink("SBOLCRM-T1234")
@ParameterizedTest(name = "[SBOLCRM-T1234] {0}")
@ValueSource(strings = {"a", "b"})
void create(String value) { ... }
```
The same key in `@DisplayName` and `name` of the same method counts as one key.
Different keys count as two (condition 1).

How to add it:
- Above the test method, add `@TmsLink("<ключ>")` with the exact key from the annotation, without brackets or separators:
  `@DisplayName("[SBOLCRM-T1234] Создание заказа")` -> `@TmsLink("SBOLCRM-T1234")`,
  `@Zephyr("SBOLCRM-T1234")` -> `@TmsLink("SBOLCRM-T1234")`. Do not change the annotation with the key.
- Do not change annotations above a class (`@DisplayName`, `@Zephyr` and others). Do not take keys from them: the class is not a test method.

## 2б. Three checks before changes

Add markup only per the rules in this file. The rules apply to allure-annotations 2.x.
Here and below, «2.x» means major version 2 or greater (`2.0.2`, `2.5.0`, `3.0.0`).
«ниже 2.x» means major version 0 or 1. Before the first change, do these checks in order:

1. **Uncommitted changes.** From the project root, run:
   `git status --porcelain -- . ':(exclude).gigacode'`.
   If the output is not empty, do not make changes. Stop.
   Tell the user: «В проекте есть незакоммиченные изменения: <файлы из вывода>.
   Закоммитьте их, и я продолжу разметку».
   Markup is a separate commit. Other changes must not enter it. A markup rollback would also remove them.
2. **Library version.** Get the version from the dependency tree (section 5, «Зависимость и версия»).
   Do not search the files for it. The first number before the first dot is the major version:
   `1.8.3` -> 1, `2.0.2` -> 2.
   - If the dependency is absent, it will be added with version `2.0.2`. The check passed.
   - If the major version is 2 or greater, the check passed.
   - If the dependency tree fails (section 5: the command fails), the dependency is unknown.
     Do not make changes. Stop. Tell the user: «Не удалось построить дерево зависимостей, поэтому
     не понять, есть ли allure-annotations и какой версии: <первые строки ошибки>.
     Исправьте сборку и повторите запрос».
   - If the major version is 0 or 1, markup per the rules is not possible.
     Ask the user to upgrade the version to 2.0.2 (question `upgrade`, section 4).
     If `да`, write `версия: поднять <старая> -> 2.0.2` in the markup values.
     Upgrade the version with the markup (section 2, item 6).
     If `нет`, do not make changes. Stop. Tell the user: «Разметить тесты по правилам не
     получится: в проекте allure-annotations <версия>, а нужна 2.x».
   In migration, `migration-map` asks on Stage 2 (step 1б).
   In a separate markup check, `orchestrator` asks before the values.
   The markup agent does not ask. The agent checks the values.
   If the build has major version 0 or 1 and the markup values lack `поднять`, stop with status
   «не сделан: allure-annotations <версия>, нужна 2.x».
3. **Compilation.** Before changes, run the project compilation command with a timeout of 600 seconds.
   On timeout, interrupt the command. This is an error with text «таймаут компиляции».
   On error, do not make changes. Stop. Tell the user: «Проект не компилируется, поэтому разметку поставить нельзя:
   <первые строки ошибки>. Исправьте сборку и повторите запрос».
   Otherwise, after markup, you cannot distinguish a new error from an existing one.

If all three checks pass, you can add markup. Fix a compilation error after the changes yourself: markup caused it.

The agent `pvatf-marker` does checks 1 and 3 when it adds markup. If you add markup without an agent, do the checks yourself.
The agent does not write to the user. It returns status «не сделан: <причина>».
The person who launched the agent sends the user the message from this section.

## 3. Layer

A layer is the level at which a test works with the system, not a technology.
Check how the test accesses the system and whose response it checks.
The technology label in the map only suggests the layer:

| How the test works with the system | Annotation | Hint: map technology |
|------------------------------------|-----------|-----------------------------|
| System API: HTTP requests, gRPC, GraphQL, WebSocket, API stubs | `@ApiTest` | `rest`, `grpc`, `graphql`, `websocket`, `sbermock` |
| User interface: browser, mobile application | `@UiTest` | `ui-selenide`, `ui-playwright`, `appium-android`, `appium-ios` |
| Database directly | `@DbTest` | `db`, `datasource` |
| Message queues | `@MqTest` | `kafka` and other queues |
| Project code directly, without a running application: unit tests, module tests | `@UnitTest` | - |
| Load: load tests | `@PerformanceTest` | - |
| Consumer contract (consumer-driven contract) | `@CdcConsumerTest` | - |
| Provider contract | `@CdcProviderTest` | - |
| Other | `@TestLayer("<слой>")` | - |

## 4. Questions for the user

Question `upgrade` concerns the library version (section 2б, item 2).
Ask the other questions only for annotations absent from the project.
If a value is in the project, use it and do not ask the question.
The value can be in an annotation, settings, README or Jenkinsfile.
Ask questions in table order. For migration, ask them at Stage 2 of the map (step 1б).

**A separate markup check (`orchestrator`, `references/markup.md`) is different.**
Always ask `teams`, `team`, `fos`, `system`, `stage`, `model`, `regress`, `story` first, before project analysis.
Ask them even if the annotation is already in the project.
Do not search the project before these questions. Use the first text for `fos` and `system`.
There, the “When to ask” column only removes questions based on answers.
For `teams: несколько`, omit `fos`. If `model` is not `testops`, omit `regress` and `story`.
The analysis compares the answers with the project.
Ask a separate discrepancy question for each mismatch, such as a different system component, team or stage.
Ask `upgrade` after the analysis.

| Key | Question | When to ask | Answer |
|------|--------|----------------|-------|
| `upgrade` | В проекте allure-annotations версии ниже 2.x, а разметка по правилам требует 2.x. Поднять версию до 2.0.2: да или нет? | major version in the build is 0 or 1 (section 2б, item 2); ask first | `да` / `нет`. For `нет`, do not ask the other questions or add markup |
| `teams` | Сколько команд пишут автотесты в этом проекте: одна или несколько? | no `@Team`; ask first among value questions | `одна` / `несколько`. For `несколько`, use the second text for `team`. The answer includes each team’s ФОС; do not ask `fos` separately (subsection «Команда и ФОС») |
| `team` | Первый текст (`teams: одна`): Как называется команда? Полное название, как в справочнике команд. Второй текст (`teams: несколько`): Какие команды пишут автотесты, какой ФОС у каждой и чьи это тесты? Названия - полные, как в справочнике команд. Например: payments (00CG0000) - модуль payments-tests; cards (00CG0001) - каталог src/test/java/cards | after `teams` | one: name; multiple: `<команда> (<ФОС>) - <тест-классы, модуль или каталог>; ...` |
| `fos` | Первый текст: Какой ФОС у команды? Например, 00CG0000. Второй текст - найденные ФОС пунктами (подраздел «Команда и ФОС») | `teams: одна` | ФОС: two digits, a letter, a letter or digit, then digits (`[0-9]{2}[a-zA-Z][a-zA-Z0-9][0-9]+`) |
| `system` | Первый текст: Какой КЭ у тестируемой системы? Например, CI02546875. Второй текст - найденные КЭ пунктами (подраздел «КЭ» ниже) | no `@System`, and no system component found or multiple found without explicit ownership (subsection «КЭ» below) | system component; multiple: `<КЭ> - <тест-классы>; ...` |
| `model` | Где хранится тестовая модель: в Allure TestOps или в Zephyr? | always, if markup is needed | `Allure TestOps` -> `testops`; `Zephyr` -> `tms: Zephyr`; another TMS from the user -> `tms: <название>` |
| `stage` | На каком контуре работают автотесты: code, dev, st, ift, psi или prom? | no `@TestStage` or ready stage annotations | one value |
| `regress` | Тесты входят в регресс: regress - в регрессе, critical - в критичном регрессе, `-` - не входят? | `model: testops`, no `@Regress`/`@CriticalRegress` | `regress` / `critical` / `-` |
| `story` | Какая задача у тестов? Например, PVATF-4567, или `-`, если задачи нет. | `model: testops`, no `@Story`/`@Issue` | task / `-` |
Ask one question at a time. Use the exact text in the “Question” column.
Do not paraphrase it or add explanations.
- Use only actual values as answer options: values from “Answer”, the project, or a discrepancy in a separate markup check.
  Project values apply to the second text of `fos` and `system`.
- **The last item in the question window is always a field for the user's answer.**
  Do not add options «Укажу своё значение», «Введу сам», «Напишу в чате», «Другое», «Свой вариант», «Иное».
  The user can select such an option without an answer, and the question will be lost.
- If a free-text question has no found values, give no options.
  This applies to team name, ФОС, system component and task.
  Send a normal message and add «Укажите в поле ввода.» at the end.
- Record an answer from the input field. Do not ask again.
If an answer does not match “Answer”, repeat the same question once.

**Follow each questionnaire step. Do not skip a question.**
1. Before the first question, make a list. Go through the table from top to bottom.
   For EVERY key, decide if the project has the value, the question is needed, or the question is not needed.
   Use the “When to ask” column. Do not skip a key without a decision.
   If markup is needed, `model` is always needed.
   If their annotations are absent from the project, `teams`, `system`, `stage` are always needed.
2. Send one question per message. Wait for the answer. Do not put two questions in one message.
3. When you receive an answer, record it and remove questions that are no longer needed.
   `teams: несколько` removes `fos`, and `team` uses the second text.
   If `model` is not `testops`, remove `regress` and `story`.
   Ask the next question from the list.

Before you finish the questions, check the markup values.
They must contain ALL keys: `team`, `system`, `model`, `stage`, `regress`, `story`.
Each key must have a project value, an answer, `-` or `не нужно (<почему>)`.
For one team, `team` is `<команда> (<ФОС>)`. For multiple teams, it is `<команда> (<ФОС>) - <тесты>; ...`.
It can also be `-`. Ask `teams` first, then `team` and `fos`.
If a key is missing, ask its question now.
Check team (`teams`, `team`, `fos`), system component (`system`), stage (`stage`) and model (`model`) first.
These are the keys most often missed.

For migration, record the answer in the map passport, in the «Разметка» line (map template).
For an answer `-`, do not add the annotation. Record that decision.
Do not ask about `@TmsLink`. The user adds manual test keys.

### Team and ФОС

Write `@Team` as `@Team("<команда> (<ФОС>)")`, for example `@Team("uwptext (00CG0000)")`.
ФОС is the team code: two digits, a letter, a letter or digit, then digits
(`[0-9]{2}[a-zA-Z][a-zA-Z0-9][0-9]+`, example `00CG0000`).

1. If the project already has `@Team` (command «Проверка, что размечено», section 5), take its value.
   Do not ask `teams`, `team` or `fos`.
2. If `@Team` is absent, **the first question about values is `teams`**: «Сколько команд пишут автотесты в
   этом проекте: одна или несколько?».
3. For `несколько`, ask `team`, second text (table above): which teams and whose tests.
   The same answer gives the ФОС of each team. Do not ask `fos` separately.
   Before the question, find ФОС in the project with the command in item 4.
   If found, add «В проекте
   найдено: 1) <ФОС> - <файл>; 2) <ФОС> - <файл>» to the question.
   If a team has no ФОС in the answer or it does not match the pattern above, ask once more.
   If it is still absent, leave that team's tests without `@Team`.
   Add to the report: `желательно: @Team нет у <классы> - нет ФОС команды <команда>`.
   The value is `team: <команда> (<ФОС>) - <тест-классы, модуль или каталог>; <команда> (<ФОС>) - <...>`.
   Put `<команда> (<ФОС>)` in `@Team`.
   Use the placement rule for `@System` with multiple КЭ (subsection «КЭ», item 5).
   If all descendants of a base class belong to one team, add it above the base class.
   Otherwise, add it above each test class of that team.
   Leave tests without `@Team` if the user did not identify their team.
   Add to the report: `желательно: @Team нет у <классы> - команда не названа`.
4. For `одна`, ask `team` (name), then `fos`.
   Before `fos`, find ФОС in the project from the root:
   `grep -rnowE "[0-9]{2}[a-zA-Z][a-zA-Z0-9][0-9]+" --include='*.java' --include='*.kt' --include='*.properties' --include='*.yml' --include='*.yaml' --include='*.xml' --include='*.md' --include='Jenkinsfile*' . | grep -v "/target/\|/build/\|\.gigacode" | head -20`
   An output line is `<файл>:<строка>:<ФОС>`. Identical values count as one ФОС.
   Do not select a ФОС from the output or add it without an answer: unrelated strings also match this pattern.
   - If nothing is found, ask `fos`, first text.
   - If values are found, ask `fos`, second text, with each found ФОС on a separate line:
     ```
     Какой ФОС у команды? В проекте найдено:
     1) <ФОС> - <файл>
     2) <ФОС> - <файл>
     ```
     The answer is an item number or a ФОС. If the user gives another ФОС, use it.
   If the answer does not match the ФОС pattern above, repeat question `fos` once.
5. The value is `team: <команда> (<ФОС>)`.
   The agent puts it in `@Team` exactly like this: name, space, ФОС in parentheses.
   Missing parentheses or ФОС is an error for one team and for multiple teams.
   For answer `-` to `team` or `fos`, use `team: -`. Do not add `@Team`.

### КЭ: search and multiple КЭ in a project

A project can have multiple КЭ (2-4 is normal).
Each test class gets the КЭ of its system.

1. Find all КЭ from the project root:
   `grep -rnowE "CI[0-9]+" --include='*.java' --include='*.kt' --include='*.properties' --include='*.yml' --include='*.yaml' --include='*.xml' --include='*.gradle' --include='*.kts' --include='*.md' --include='Jenkinsfile*' . | grep -v "/target/\|/build/\|\.gigacode"`
   An output line is `<файл>:<строка>:<КЭ>`. Identical values count as one КЭ.
2. Association. A КЭ belongs to a test class if it is explicit at the class location:
   - in the test class file (`@System`, constant, comment, URL, string) - that test class;
   - in a base class file - all its descendants;
   - in module settings or a build file (`<модуль>/src/test/resources/`, `<модуль>/pom.xml`,
     `<модуль>/build.gradle`) - all test classes of that module.
   The nearest location takes precedence: class file, then base class, then module.
   A КЭ in README, Jenkinsfile or root settings is a project КЭ. It does not associate a class.
3. Result:
   - If no КЭ is found, ask `system`, first text (table above).
   - If one КЭ is found, use it for all test classes. Record `из проекта: <файл>`. Do not ask.
   - If multiple КЭ are found, give each test class with an explicit association (item 2) its КЭ.
     Do not ask about it.
     Ask `system`, second text, for test classes without an explicit association and classes with two different КЭ at one location.
     Ask once per group (module, directory or list of classes). Do not select a КЭ by meaning.
   The second question text lists each found КЭ on a separate line:
   ```
   В проекте найдено несколько КЭ:
   1) <КЭ> - <где найден: файл>
   2) <КЭ> - <где найден: файл>
   К какому КЭ относятся тесты <модуль / каталог / классы>?
   ```
   The answer is an item number or a КЭ. If the user gives a КЭ outside the list, use it.
4. The `system` value for one КЭ is `<КЭ>`; for multiple КЭ it is `<КЭ> - <тест-классы, модуль или
   каталог>; <КЭ> - <...>`.
5. If all descendants of a base class have one КЭ, add `@System` above the base class.
   If descendants have different КЭ, add it above each test class. Do not add it above the base class.

## 5. When markup is not needed

Markup (the `markup` unit or changes in a separate check) is not needed in these cases:
- Every test class already has the agent set (section 1, directly or through a base class).
  Do not count `@Team`: it is recommended (section 1).
  Also, no test method annotation has a test case (TC) key eligible for `@TmsLink` (section 2а).
- `scope: core` - tests do not change in this mode (migration only).
- The build has allure-annotations below 2.x and the user refused an upgrade (section 2б, item 2).
  Markup per the rules is not possible.

Проверка, что размечено (per test directory):
```
grep -rlE "@(TestLayer|ApiTest|DbTest|MqTest|UiTest|UnitTest|CdcConsumerTest|CdcProviderTest|PerformanceTest)\b" --include='*.java' --include='*.kt' <каталог тестов>
grep -rlE "@(TestStage|IsolatedTest|DevStandTest|StStandTest|IftStandTest|PsiStandTest|PromStandTest)\b" --include='*.java' --include='*.kt' <каталог тестов>
grep -rlE "@(ru\.sber\.qa\.allure\.system\.)?System\(" --include='*.java' --include='*.kt' <каталог тестов>
grep -rlE "@Team\(" --include='*.java' --include='*.kt' <каталог тестов>
grep -rlE "@(Regress|CriticalRegress)\b" --include='*.java' --include='*.kt' <каталог тестов>
grep -rlE "@(Story|Issue)\b" --include='*.java' --include='*.kt' <каталог тестов>
```
If a file is in the output, its class has the annotation.
Check visually that it is above `class`, not only above a method.
Regression and task are two different rows in the set. Check each separately.

Use the build dependency tree for the dependency and version. Do not search files.
The timeout for each tree command is 600 seconds. On timeout, interrupt it: this is «команда упала».
The tree shows the version that reaches the tests, even if a property, parent pom, BOM or another library sets it.
Run from the project root:
- Maven (if `mvnw` is absent, use `mvn`):
  ```
  ./mvnw dependency:tree -Dincludes=ru.sber.qa:allure-annotations
  ```
  The tree prints a block for each module (line `--- ... @ <модуль> ---`).
  If the module block has `ru.sber.qa:allure-annotations:jar:<версия>:<scope>`, the module has the dependency.
  The fourth field is the version. If the line is absent, the module does not have it.
- Gradle (if `gradlew` is absent, use `gradle`), for each module with tests.
  For one module, omit `:<модуль>`:
  ```
  ./gradlew -q :<модуль>:dependencies --configuration testRuntimeClasspath | grep "ru.sber.qa:allure-annotations"
  ```
  The line `ru.sber.qa:allure-annotations:<версия>` shows the dependency is present.
  If the line has `->` (`...:1.8.3 -> 2.0.2` or `ru.sber.qa:allure-annotations -> 2.0.2`), the version follows `->`.
  The marks `(*)`, `(c)` at the end are not part of the version.
  Empty output means the module lacks the dependency. grep found nothing: this is not a command error.
Record `есть <версия>` or `нет` for each module with tests.
If versions differ between modules, use the lowest for section 2б, item 2.
If the command fails, the dependency is unknown.
Examples are Maven `BUILD FAILURE`, Gradle `FAILURE:` or `What went wrong`: no network, failed downloads or build error.
Show the first error lines. For the next action, see section 2б, item 2.
Do not search files, .jar, `~/.m2` or the internet for the dependency. Use only the tree.

«Allure в сборке» checks for `allure-java-commons` (section 6, item 5) with the same dependency tree:
- Maven: `./mvnw dependency:tree -Dincludes=io.qameta.allure:allure-java-commons`.
  The line `io.qameta.allure:allure-java-commons:jar:<версия>:<scope>` in the module block means it is present.
- Gradle: `./gradlew -q :<модуль>:dependencies --configuration testRuntimeClasspath | grep "io.qameta.allure:allure-java-commons"`.
  A line means it is present. Empty output means it is absent.
If the command fails, the result is unknown. Add the first error lines to the report. This does not stop markup.

Пакет и аннотации - из jar библиотеки (section 0, exception).
Use this only when version 2.x is already in the build and only for an annotation absent from the import table (section 2, item 5).
First get the jar path from the build. Do not search directories:
- Maven:
  ```
  ./mvnw -q dependency:build-classpath -Dmdep.outputFile=/dev/stdout | tr ':' '\n' | grep "allure-annotations-.*\.jar" | sort -u
  ```
- Gradle - this exact directory, with the version from the tree:
  ```
  find ~/.gradle/caches/modules-2/files-2.1/ru.sber.qa/allure-annotations/<версия> -name "allure-annotations-<версия>.jar"
  ```
Then list the annotations and their packages:
```
jar tf <путь к jar> | grep '\.class$' | grep -v '\$'
```
Each line is one annotation with its package: `ru/sber/qa/allure/layer/layers/UiTest.class`
means class `UiTest`, import `ru.sber.qa.allure.layer.layers.UiTest` (replace slashes with dots, omit `.class`).
Record the package for each annotation from section 1 separately. Packages differ.
If the annotation syntax is unclear, check what it accepts (whether it has `value`):
`javap -cp <путь к jar> <пакет>.<Аннотация>`.
Do not inspect anything else in the jar. Do not unpack or decompile it. Do not open other jars.

Где записан номер версии (needed only for a version upgrade, section 2, item 6):
```
grep -rn "allure-annotations" --include=pom.xml --include='*.gradle' --include='*.kts' --include='*.toml' . | grep -v "/target/\|/build/"
```
If a property sets the version (`${allure.annotations.version}`, `libs.versions.toml`), the property is the location:
`grep -rn "<имя свойства>" --include=pom.xml --include='*.gradle' --include='*.kts' --include='*.properties' --include='*.toml' .`.

Use the script, not grep, for test case (TC) keys.
The script selects only test methods (`@Test`, `@ParameterizedTest`, `@RepeatedTest`, `@TestTemplate`) with return type `void` (Kotlin - `fun`).
It searches all their annotation values for keys (section 2а): strings, text blocks and their concatenation with `+`.
It understands multiline annotations, a line break before `(`, full annotation names, annotations on the method line and Kotlin.
It excludes comments, annotations above classes, `@...Source`, `@Disabled...`, `@Link`, `@Issue`, `@Story`.
The last output line is always `итого: <n>`, not a test method.
The other lines are findings. `итого: 0` means no findings.
If there are multiple test directories, list all of them, separated by spaces.

Ключи тест-кейсов без `@TmsLink` (candidates for section 2а):
```
python3 .gigacode/skills/migration-step/scripts/markup_keys.py missing <каталог тестов>...
```
A line has this format: `<файл>:<строка>: <метод> - <ключи> - нет @TmsLink (из <аннотации>)`.
If a line has two or more keys, condition 1 of section 2а is not met.
The line `<файл>:<строка>: <метод> - значение не
разобрать, проверьте вручную` means the script could not read the value with the key (a constant or method call).
Do not add `@TmsLink`. This is work for the user (section 2а).
The line `<файл>:<строка>:
<метод> - <значения> - похоже на ключ без T, решить человеку` means the value has `<КОД>-<цифры>` without `T` (`CLI-1244`).
This can be a test case (TC) key or a task number. Do not add `@TmsLink`.
Add this line to the report for the user: `<Класс.метод> - <значение> - похоже на ключ без T, решить человеку`.
The last line is `итого: <n>`.

Одинаковые ключи тест-кейсов у разных тест-методов (condition 3 of section 2а):
The script counts keys from all test method annotations and from `@TmsLink`.
```
python3 .gigacode/skills/migration-step/scripts/markup_keys.py dup <каталог тестов>...
```
A line has this format: `<ключ> - <файл>:<строка>:<метод> <файл>:<строка>:<метод> ...`.
The line `<файл>:<строка>:<метод> - значение не разобрать, проверьте вручную` means the method key is unknown.
Include it in the report for the user. `итого: 0` means there are no duplicate keys.

Разметка каждого тест-класса - use the script, not grep (grep does not see inheritance):
```
python3 .gigacode/skills/migration-step/scripts/markup_keys.py classes --need <ключи> <каталог тестов>...
```
`--need` specifies the required annotations from the set, separated by commas without spaces.
Always include `stage` (stage) and `layer` (layer).
Include `system` (КЭ) and `team` (team) if their values are not `-`.
Include `regress` and `story` only if `model: testops` and their values are not `-`.
Example: `--need stage,layer,system,team`.
The script prints one line per test class:
`<файл>:<строка>: <Класс> · база: <Base <- Lib (не из проекта) / нет> · контур: <аннотация / аннотация (в <базовый класс>) / НЕТ / нет> · слой: ... · КЭ: ... · команда: ... · регресс: ... · задача: ...`.
`(в BaseTest)` means the annotation is above an ancestor from the project.
`НЕТ` means the required annotation is absent above the class and its ancestors: the class has no markup.
`нет` means the annotation is absent but not required (not in `--need`).
An ancestor marked `(не из проекта)` is from a library. The script does not know its annotations.
The next-to-last line is `тест-классов: <n>, с НЕТ: <n>`.
The last line is `итого: <n>` (classes with `НЕТ`).
If there are multiple test directories, list all of them. A base class can be in another directory.

Test methods without `@TmsLink` (work for the user, not a reason for agent changes):
```
grep -rhoE "@(Test|ParameterizedTest)\b" --include='*.java' --include='*.kt' <каталог тестов> | wc -l
grep -rhoE "@TmsLink\(" --include='*.java' --include='*.kt' <каталог тестов> | wc -l
grep -rlE "@(Test|ParameterizedTest)\b" --include='*.java' --include='*.kt' <каталог тестов> | xargs grep -LE "@TmsLink\("
```
The first two commands count all test methods and those linked to TMS.
The third command lists test classes without any `@TmsLink`.

## 6. Final recheck - mandatory

The last step of all markup comes after all changes, before the commit.
Without it, the work is not complete.
A common error is to add annotations above a class but omit `@TmsLink` above test methods with a key in an annotation.
Examples of these annotations are `@DisplayName` and `@Zephyr`. The recheck finds this error.

1. **Ключи тест-кейсов без `@TmsLink`.** First run command «Одинаковые ключи тест-кейсов» (section 5) for all test directories.
   Do not assign keys from its output to any method (section 2а, condition 3).
   Then run command «Ключи тест-кейсов без `@TmsLink`» (section 5) from the project root for all test directories:
   ```
   python3 .gigacode/skills/migration-step/scripts/markup_keys.py missing <каталог тестов>...
   ```
   Each output line is a test method with a test case (TC) key but no `@TmsLink`.
   For each line, check the conditions in section 2а.
   If they are met, add `@TmsLink` with that key.
   Otherwise, include the line in the report with the reason in words.
   For a duplicate key, include all its test methods (section 2а).
   Correct or explain every output line in the report. Do not skip a line without explanation.
   `итого: 0` means all keys are covered.
   **Never remove or move `@TmsLink`**, including one added by another person or during this markup.
   An output line for a method that already has `@TmsLink` with that key is a check error.
   Do not change anything. Add this line to the report:
   `<Класс.метод> - перепроверка показала «нет @TmsLink», но он стоит`.
   **If the file is absent from the plan (or «Файлах юнита»), add it anyway.**
   For example, test classes can receive annotations through a base class.
   UI tests under `@UiTest` on a base UI class can have keys, but not be in the plan.
   In such a file, change only `@TmsLink` above a test method and the import `io.qameta.allure.TmsLink`.
   Add this line to the report: `<файл> - добавлен по перепроверке`.
   Include every key from command «Одинаковые ключи тест-кейсов» in the report with all its test methods.
   This report line is mandatory even if the output is empty.
2. **Agent set.** Run commands «Проверка, что размечено» from section 5 for the test classes of this markup.
   These are files from the plan (package) and descendants of its base classes.
   Each such test class must have each agent set annotation with a value other than `-`.
   The annotation can be on the class or its base class.
   Another migration unit adds markup to the other test classes in the project (there are multiple markup units).
   Do not change them or record them as findings. Check test case (TC) keys (item 1) in all test directories.
3. **Imports.** Each added annotation has an import from the table in section 2, item 5.
   The full name of `@System` from that item is also permitted. There are no imports with `*`.
4. **Existing code lines are unchanged.** Markup only adds lines (annotations and imports).
   Thus, test source files must not have deleted or changed lines. This preserves `@DisplayName` and test logic:
   `git diff HEAD -- '*.java' '*.kt' | grep -E "^-[^-]"` - empty.
   Before the markup commit, all its changes are still uncommitted. After the commit, use the base instead of `HEAD`.
   The exception is a correction per the report (section 7).
   Deleted and changed lines can only be annotations and imports from plan rows `MK-<n>`. Any other line is an error.
5. **Allure configuration** (check only, do not change it). The library documentation states:
   - The link from `@TmsLink` uses a template in `allure.properties`. If at least one `@TmsLink` exists, run:
     `grep -rn "allure.link.tms.pattern" --include='allure.properties' . | grep -v "/target/\|/build/"`.
     If the output is empty, add this line to the report: `решить человеку: в allure.properties нет
     allure.link.tms.pattern - ссылка из @TmsLink в отчёте Allure не соберётся, адрес TMS задаёт человек`.
     Do not invent the TMS address or create the file.
   - The library needs dependency `allure-java-commons`. Run command «Allure в сборке» (section 5).
     If no module with tests has it, add this line to the report: `решить человеку: в сборке нет
     io.qameta.allure:allure-java-commons - разметка не попадёт в отчёт Allure, подключите Allure
     к проекту`. Do not add it yourself.
6. If you made a correction, repeat compilation and items 1-4 until only lines explained in the report remain.
   These are duplicate keys, two keys and an existing different `@TmsLink`.
   Do not clear these lines: do not add `@TmsLink` for them.

## 7. Check against rules - report for the user

Use this check when the user asks to check markup («проверь разметку»).
The report lists problems. The user checks their work against it and then asks for corrections
(`/orchestrator Поправь разметку по отчёту`). Find problems here. Do not correct them.

Run all commands from the project root for each test directory (`<каталог>`).
An output line has the format `<файл>:<строка>:<текст>`.

A **problem** is a violation of one item below, with a file and line.
Without a file and line, it is not a problem. If you are unsure, use `замечание`, not `ошибка`.
Do not invent values absent from the project. Record the problem; ask for the value during correction (section 4).

Each check item gives a rule, search method, type (`ошибка` / `замечание`) and who corrects it (`агент` / `человек`).

- **П-1. allure-annotations 2.x** (section 2б, item 2). The dependency tree (section 5) shows major version 0 or 1, or no dependency.
  `ошибка`, `агент` (question `upgrade`).
- **П-2. Agent set on each test class**, directly or through an ancestor (sections 1, 5).
  Run command «Разметка каждого тест-класса» (`markup_keys.py classes`, section 5), with `--need
  stage,layer,system,team` (+ `regress,story` when `model: testops`). Each `НЕТ` in the output is a problem.
  Use one line per annotation with a list of test classes that lack it.
  `ошибка`, `агент` (values - questions in section 4). If only `@Team` is absent, use `замечание`.
- **П-3. `@Team` follows the team rule** (section 1; section 4, «Команда и ФОС»). First, list all `@Team` values in the project:
  ```
  grep -rnoE '@Team\("[^"]*"\)' --include='*.java' --include='*.kt' <каталог> | sed 's/.*@Team/@Team/' | sort | uniq -c
  ```
  Compare names without the part in parentheses: `uwptext` and `uwptext (00CG0000)` are one team.
  Each `@Team` must have format `<команда> (<ФОС>)`, for one team or multiple teams:
  ```
  grep -rnE "@Team\(" --include='*.java' --include='*.kt' <каталог> | grep -vE '@Team\("[^"(]+ \([0-9]{2}[a-zA-Z][a-zA-Z0-9][0-9]+\)"\)'
  ```
  An output line is `ошибка`, `агент`. For one team, use question `fos`.
  For multiple teams, get that team's ФОС as the second text in question `team`.
- **П-4. `@System` - КЭ in format `CI<цифры>`** (section 1; section 4, «КЭ»):
  ```
  grep -rnE "@(ru\.sber\.qa\.allure\.system\.)?System\(" --include='*.java' --include='*.kt' <каталог> | grep -vE 'System\("CI[0-9]+"\)'
  ```
  Use `ошибка`, `агент` (question `system`). If the value is a constant or call, use `замечание: значение
  не разобрать, проверьте`.
- **П-5. `@TestStage` - code, dev, st, ift, psi or prom** (section 1):
  ```
  grep -rnE "@TestStage\(" --include='*.java' --include='*.kt' <каталог> | grep -vE '@TestStage\("(code|dev|st|ift|psi|prom)"\)'
  ```
  Use `ошибка`, `агент` (question `stage`).
- **П-6. The layer is not a technology** (section 3):
  ```
  grep -rnE "@TestLayer\(" --include='*.java' --include='*.kt' <каталог> | grep -vE '@TestLayer\("(api|db|mq|ui|unit|performance|cdcConsumer|cdcProvider)"\)'
  ```
  If the value is a technology (`rest`, `http`, `grpc`, `kafka`, `selenide`, `sql` or similar), use `ошибка`, `агент`.
  Use the layer from the table in section 3. For another value, use `замечание: свой слой, проверьте`.
- **П-7. No contradictions on the test class** or its ancestors (sections 1, 2).
  Check the inheritance chain for two different stages, layers or КЭ, or both `@Regress` and `@CriticalRegress`.
  Use `ошибка`, `человек`. The user decides what to keep.
- **П-8. `@TmsLink` only above a test method** (section 2, item 3):
  ```
  grep -rnE -A4 "^[[:space:]]*@TmsLink\(" --include='*.java' --include='*.kt' <каталог> | grep -E "^[^:]+-[0-9]+-.*\b(class|interface|object)\b"
  ```
  An output line means `@TmsLink` is above a class. Use `ошибка`, `человек`.
  The user decides which test method owns the key.
- **П-9. The key in `@TmsLink` is a test case (TC) `<КОД>-T<цифры>`** (section 2а):
  ```
  grep -rnoE '@TmsLink\("[^"]*"\)' --include='*.java' --include='*.kt' <каталог> | grep -vE '@TmsLink\("[A-Z][A-Z0-9]*-T[0-9]+"\)'
  ```
  Use `замечание`, `человек`: a task key (`PVATF-4567`) belongs in `@Issue` or `@Story`.
- **П-10. No duplicate test case (TC) keys** (section 2а, condition 3). Use command «Одинаковые
  ключи тест-кейсов» (section 5). Use one line per key with all its test methods.
  Use `ошибка`, `человек`. The user decides which test owns the key.
- **П-11. The test case (TC) key from the method annotation is in `@TmsLink`** (section 2а).
  Use command «Ключи тест-кейсов без `@TmsLink`» (section 5).
  If the conditions in section 2а are met, use `ошибка`, `агент`.
  Otherwise, this is П-10 or work for the user, not П-11.
- **П-12. Annotation imports are from the table in section 2, item 5, without `*`**:
  ```
  grep -rnE "^import (ru\.sber\.qa\.allure|io\.qameta\.allure)\.[a-zA-Z0-9_.]*\*;" --include='*.java' --include='*.kt' <каталог>
  grep -rnE "^import [a-zA-Z0-9_.]+\.(TestLayer|TestStage|System|Team|Regress|CriticalRegress|ApiTest|DbTest|MqTest|UiTest|TmsLink|Story|Issue);" --include='*.java' --include='*.kt' <каталог>
  ```
  The first command finds an import with `*`: use `ошибка`. The second prints all imports of these annotations.
  Compare the package in each line with the table in section 2, item 5.
  A matching package is not a finding. For a different package, use `ошибка`. The `агент` corrects it.
- **П-13. Common annotations above the base class, without duplicates** (section 2, items 1, 4).
  `@System`, `@Team` or `@TestStage` with one value is above each descendant but not the base class.
  Or the same annotation with the same value is above a class and its ancestor.
  Use `замечание`, `агент`. The agent corrects it only if the user agrees.
- **П-14. Allure configuration** (section 6, item 5): `allure.link.tms.pattern` and
  `allure-java-commons`. Use `замечание`, `человек`.
- **П-15. Cucumber scenarios** (section 0): `.feature` exists. Use `замечание`, `человек`.
  The user marks them up with `@allure.label` tags.

If the model (Allure TestOps or another TMS) is unknown during the check, do not check `@Regress` and `@Story` in П-2.
Add this line to the report: `только для Allure TestOps: регресс и задача не
проверялись`.

Write each problem as a line in the «Проблемы» section of the report. Number `MK-<n>` in order:
```
- [ ] MK-<n> · П-<n> · <ошибка / замечание> · <агент / человек> · <файл>:<строка> · <что не так, одна фраза> · <как исправить, одна фраза>
```
Use one line per location. If the same problem occurs in more than 15 locations, list the first 15.
Add the line `и ещё <n> мест: <файлы через запятую>`. If there are no problems, write `нет`.

**Correction per the report** (`/orchestrator Поправь разметку по отчёту`) changes only what a `MK-<n>` line with `агент` specifies.
This is an exception to section 2, item 4: you can correct or remove only that annotation or import.
The agent does not touch lines with `человек`. They remain in the report.
Do not remove or move `@TmsLink` keys (section 6, item 1).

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

### Команда и ФОС

`@Team` пишется так: `@Team("<команда> (<ФОС>)")`, например `@Team("uwptext (00CG0000)")`.
ФОС - код команды: две цифры, буква, буква или цифра, дальше цифры
(`[0-9]{2}[a-zA-Z][a-zA-Z0-9][0-9]+`, пример `00CG0000`).

1. `@Team` уже стоит в проекте (команда «Проверка, что размечено», раздел 5) -> значение
   бери оттуда, вопросов `teams`, `team`, `fos` нет.
2. `@Team` нет -> **первый вопрос о значениях - `teams`**: «Сколько команд пишут автотесты в
   этом проекте: одна или несколько?».
3. `несколько` -> вопрос `team`, второй текст (таблица выше): какие команды и чьи тесты.
   ФОС каждой команды - в том же ответе, отдельный вопрос `fos` не задаётся. Перед вопросом
   найди ФОС в проекте командой из п.4; нашлось -> допиши к вопросу строку «В проекте
   найдено: 1) <ФОС> - <файл>; 2) <ФОС> - <файл>». У команды в ответе нет ФОС или он не
   похож на ФОС (шаблон выше) -> переспроси ФОС этой команды 1 раз; снова нет -> тесты этой
   команды без `@Team`, в отчёт: `желательно: @Team нет у <классы> - нет ФОС команды <команда>`.
   Значение `team: <команда> (<ФОС>) - <тест-классы, модуль или каталог>; <команда> (<ФОС>) - <...>`;
   в `@Team` - `<команда> (<ФОС>)`. Куда
   ставить - как `@System` при нескольких КЭ (подраздел «КЭ», п.5): все наследники базового
   класса одной команды -> над базовым классом, иначе - над каждым тест-классом своей
   команды. Тесты, про которые человек не сказал, чьи они, - без `@Team`, в отчёт:
   `желательно: @Team нет у <классы> - команда не названа`.
4. `одна` -> вопрос `team` (название), затем `fos`. Перед `fos` найди ФОС в проекте, из
   корня:
   `grep -rnowE "[0-9]{2}[a-zA-Z][a-zA-Z0-9][0-9]+" --include='*.java' --include='*.kt' --include='*.properties' --include='*.yml' --include='*.yaml' --include='*.xml' --include='*.md' --include='Jenkinsfile*' . | grep -v "/target/\|/build/\|\.gigacode" | head -20`
   Строка вывода - `<файл>:<строка>:<ФОС>`. Одинаковые - один ФОС. Сам ФОС из вывода не
   выбирай и в разметку без ответа не ставь: под этот шаблон попадают и посторонние строки.
   - ничего не нашлось -> вопрос `fos`, первый текст;
   - нашлось -> вопрос `fos`, второй текст - найденные ФОС пунктами, каждый на своей строке:
     ```
     Какой ФОС у команды? В проекте найдено:
     1) <ФОС> - <файл>
     2) <ФОС> - <файл>
     ```
     Ответ - номер пункта или ФОС. Человек написал свой ФОС -> бери его.
   Ответ не похож на ФОС (шаблон выше) -> повтори вопрос `fos` один раз.
5. Значение: `team: <команда> (<ФОС>)` - его агент и ставит в `@Team`, ровно так: название,
   пробел, ФОС в круглых скобках. Без скобок или без ФОС - ошибка, и при одной команде, и при нескольких. Ответ `-` на `team`
   или `fos` -> `team: -`, `@Team` не ставят.

### КЭ: поиск, несколько КЭ в проекте

В одном проекте может быть несколько КЭ (2-4 - это нормально). Каждый тест-класс
размечается КЭ той системы, к которой он относится.

1. Найди все КЭ, из корня проекта:
   `grep -rnowE "CI[0-9]+" --include='*.java' --include='*.kt' --include='*.properties' --include='*.yml' --include='*.yaml' --include='*.xml' --include='*.gradle' --include='*.kts' --include='*.md' --include='Jenkinsfile*' . | grep -v "/target/\|/build/\|\.gigacode"`
   Строка вывода - `<файл>:<строка>:<КЭ>`. Одинаковые КЭ - один КЭ.
2. Принадлежность. КЭ относится к тест-классу, если найден явно там, где этот класс:
   - в файле тест-класса (`@System`, константа, комментарий, URL, строка) -> этот тест-класс;
   - в файле базового класса -> все его наследники;
   - в настройках или файле сборки модуля (`<модуль>/src/test/resources/`, `<модуль>/pom.xml`,
     `<модуль>/build.gradle`) -> все тест-классы этого модуля.
   Ближнее место главнее: файл класса, потом базовый класс, потом модуль. КЭ в README,
   Jenkinsfile, корневых настройках - КЭ проекта: принадлежность класса он не задаёт.
3. Итог:
   - КЭ не найден -> вопрос `system`, первый текст (таблица выше);
   - найден один КЭ -> он у всех тест-классов, `из проекта: <файл>`, вопроса нет;
   - найдено несколько -> тест-класс с явной принадлежностью (п.2) получает свой КЭ, вопроса
     про него нет. Тест-классы без явной принадлежности, а также класс, у которого в одном
     месте два разных КЭ, -> вопрос `system`, второй текст: по вопросу на группу (модуль,
     каталог или список классов). Сам КЭ по смыслу не выбирай.
   Второй текст вопроса - найденные КЭ пунктами, каждый на своей строке:
   ```
   В проекте найдено несколько КЭ:
   1) <КЭ> - <где найден: файл>
   2) <КЭ> - <где найден: файл>
   К какому КЭ относятся тесты <модуль / каталог / классы>?
   ```
   Ответ - номер пункта или КЭ. Человек написал КЭ не из списка -> бери его.
4. Значение `system`: один КЭ -> `<КЭ>`; несколько -> `<КЭ> - <тест-классы, модуль или
   каталог>; <КЭ> - <...>`.
5. Куда ставить `@System`: все наследники базового класса с одним КЭ -> над базовым
   классом. Наследники с разными КЭ -> над каждым тест-классом, над базовым классом не ставь.

## 5. Когда разметка не нужна

Разметка (юнит `markup` или правки в отдельной проверке) не нужна, если:
- каждый тест-класс уже размечен набором агента (раздел 1, сам или через базовый класс;
  `@Team` не считается - она желательная, раздел 1) и
  нет ключей тест-кейсов в аннотациях тест-методов, которые можно взять в `@TmsLink` (раздел 2а);
- `scope: core` - тесты в этом режиме не меняются (только миграция);
- allure-annotations в сборке ниже 2.x, а поднять версию человек отказался (раздел 2б,
  п.2): разметить по правилам нельзя.

Проверка, что размечено (по каталогу тестов):
```
grep -rlE "@(TestLayer|ApiTest|DbTest|MqTest|UiTest|UnitTest|CdcConsumerTest|CdcProviderTest|PerformanceTest)\b" --include='*.java' --include='*.kt' <каталог тестов>
grep -rlE "@(TestStage|IsolatedTest|DevStandTest|StStandTest|IftStandTest|PsiStandTest|PromStandTest)\b" --include='*.java' --include='*.kt' <каталог тестов>
grep -rlE "@(ru\.sber\.qa\.allure\.system\.)?System\(" --include='*.java' --include='*.kt' <каталог тестов>
grep -rlE "@Team\(" --include='*.java' --include='*.kt' <каталог тестов>
grep -rlE "@(Regress|CriticalRegress)\b" --include='*.java' --include='*.kt' <каталог тестов>
grep -rlE "@(Story|Issue)\b" --include='*.java' --include='*.kt' <каталог тестов>
```
Файл есть в выводе -> аннотация стоит над его классом (проверь глазами, что над `class`, а
не над одним методом). Регресс и задача - две разные строки набора: каждая проверяется
отдельно.

Зависимость и версия - по дереву зависимостей сборки, не поиском по файлам (таймаут каждой команды дерева - 600 секунд; таймаут -> прерви, это «команда упала»). Дерево
показывает версию, которая реально попадёт в тесты, даже если её задают свойство,
родительский pom, BOM или другая библиотека. Из корня проекта:
- Maven (нет `mvnw` -> `mvn`):
  ```
  ./mvnw dependency:tree -Dincludes=ru.sber.qa:allure-annotations
  ```
  Дерево печатается по каждому модулю (строка `--- ... @ <модуль> ---`). Строка
  `ru.sber.qa:allure-annotations:jar:<версия>:<scope>` в блоке модуля -> в модуле есть, версия -
  четвёртое поле. Строки нет -> в модуле нет;
- Gradle (нет `gradlew` -> `gradle`), по каждому модулю с тестами (один модуль - без
  `:<модуль>`):
  ```
  ./gradlew -q :<модуль>:dependencies --configuration testRuntimeClasspath | grep "ru.sber.qa:allure-annotations"
  ```
  Строка `ru.sber.qa:allure-annotations:<версия>` -> есть. В строке есть `->`
  (`...:1.8.3 -> 2.0.2` или `ru.sber.qa:allure-annotations -> 2.0.2`) -> версия - то, что
  после `->`. Пометки `(*)`, `(c)` в конце строки не часть версии. Пусто -> в модуле нет:
  grep ничего не нашёл - это не ошибка команды.
Запомни по каждому модулю с тестами: `есть <версия>` или `нет`. В разных модулях разные
версии -> для раздела 2б, п.2 бери самую низкую.
Команда упала (Maven - `BUILD FAILURE`, Gradle - `FAILURE:` или `What went wrong`: нет сети,
не скачались зависимости, ошибка сборки) -> зависимость не
определена: покажи первые строки ошибки; что делать - раздел 2б, п.2. По файлам, .jar,
`~/.m2` и в интернете зависимость не ищи - только дерево.

«Allure в сборке» - есть ли `allure-java-commons` (раздел 6, п.5), тем же деревом зависимостей:
- Maven: `./mvnw dependency:tree -Dincludes=io.qameta.allure:allure-java-commons` - строка
  `io.qameta.allure:allure-java-commons:jar:<версия>:<scope>` в блоке модуля -> есть;
- Gradle: `./gradlew -q :<модуль>:dependencies --configuration testRuntimeClasspath | grep "io.qameta.allure:allure-java-commons"` -
  строка есть -> есть, пусто -> нет.
Команда упала -> не определено: в отчёт первые строки ошибки, разметку это не останавливает.

Пакет и аннотации - из jar библиотеки (раздел 0, исключение; только когда версия 2.x уже
в сборке и только для аннотации, которой нет в таблице импортов раздела 2, п.5). Сначала путь к jar - его даёт сама сборка, по папкам не ищи:
- Maven:
  ```
  ./mvnw -q dependency:build-classpath -Dmdep.outputFile=/dev/stdout | tr ':' '\n' | grep "allure-annotations-.*\.jar" | sort -u
  ```
- Gradle - ровно эта папка, с версией из дерева:
  ```
  find ~/.gradle/caches/modules-2/files-2.1/ru.sber.qa/allure-annotations/<версия> -name "allure-annotations-<версия>.jar"
  ```
Потом список аннотаций и их пакет:
```
jar tf <путь к jar> | grep '\.class$' | grep -v '\$'
```
Каждая строка - одна аннотация со своим пакетом: `ru/sber/qa/allure/layer/layers/UiTest.class`
-> класс `UiTest`, импорт `ru.sber.qa.allure.layer.layers.UiTest` (косые черты - точки, без
`.class`). Запиши пакет для каждой аннотации из раздела 1 отдельно, пакеты разные. Что принимает аннотация (есть ли `value`), если неясно, как её писать:
`javap -cp <путь к jar> <пакет>.<Аннотация>`. Больше в jar ничего не смотри: не распаковывай,
не декомпилируй, другие jar не открывай.

Где записан номер версии (нужно только для подъёма версии, раздел 2, п.6):
```
grep -rn "allure-annotations" --include=pom.xml --include='*.gradle' --include='*.kts' --include='*.toml' . | grep -v "/target/\|/build/"
```
Версия записана свойством (`${allure.annotations.version}`, `libs.versions.toml`) -> место -
это свойство: `grep -rn "<имя свойства>" --include=pom.xml --include='*.gradle' --include='*.kts' --include='*.properties' --include='*.toml' .`.

Ключи тест-кейсов - скриптом, не grep-ом. Скрипт берёт только тест-методы (`@Test`,
`@ParameterizedTest`, `@RepeatedTest`, `@TestTemplate`) с типом возврата `void` (Kotlin - `fun`) и ищет ключ в значениях
всех их аннотаций (раздел 2а): строки, текстовые блоки и их склейка через `+`. Понимает многострочные
аннотации, перенос строки перед `(`, полные имена аннотаций, аннотации на одной строке с методом
и Kotlin. Не берёт комментарии, аннотации над классом, `@...Source`, `@Disabled...`, `@Link`,
`@Issue`, `@Story`. Последняя строка вывода - всегда `итого: <n>`, это не тест-метод: остальные
строки - находки, `итого: 0` - находок нет. Каталогов тестов несколько -> перечисли все через пробел.

Ключи тест-кейсов без `@TmsLink` (кандидаты для раздела 2а):
```
python3 .gigacode/skills/migration-step/scripts/markup_keys.py missing <каталог тестов>...
```
Строка: `<файл>:<строка>: <метод> - <ключи> - нет @TmsLink (из <аннотации>)`. Ключей в строке два
и больше - условие 1 раздела 2а не выполнено. Строка `<файл>:<строка>: <метод> - значение не
разобрать, проверьте вручную` - ключ стоит в значении, которое скрипт не прочитал (константа,
вызов метода): `@TmsLink` не ставь, это работа человека (раздел 2а). Строка `<файл>:<строка>:
<метод> - <значения> - похоже на ключ без T, решить человеку` - в значении стоит `<КОД>-<цифры>` без
`T` (`CLI-1244`): это может быть ключ тест-кейса, а может быть номер задачи. `@TmsLink` не ставь,
в отчёт человеку строкой `<Класс.метод> - <значение> - похоже на ключ без T, решить человеку`.
Последняя строка - `итого: <n>`.

Одинаковые ключи тест-кейсов у разных тест-методов (условие 3 раздела 2а; считаются ключи
из всех аннотаций тест-метода и из `@TmsLink`):
```
python3 .gigacode/skills/migration-step/scripts/markup_keys.py dup <каталог тестов>...
```
Строка: `<ключ> - <файл>:<строка>:<метод> <файл>:<строка>:<метод> ...`. Строка
`<файл>:<строка>:<метод> - значение не разобрать, проверьте вручную` - ключ этого метода неизвестен,
в отчёт человеку. `итого: 0` - одинаковых ключей нет.

Разметка каждого тест-класса - скриптом, не grep-ом (наследование grep не видит):
```
python3 .gigacode/skills/migration-step/scripts/markup_keys.py classes --need <ключи> <каталог тестов>...
```
`--need` - какие аннотации набора нужны, через запятую, без пробелов: `stage` (контур), `layer`
(слой) - всегда; `system` (КЭ), `team` (команда) - если значение не `-`; `regress`, `story` -
только при `model: testops` и значении не `-`. Пример: `--need stage,layer,system,team`.
Строка на тест-класс:
`<файл>:<строка>: <Класс> · база: <Base <- Lib (не из проекта) / нет> · контур: <аннотация / аннотация (в <базовый класс>) / НЕТ / нет> · слой: ... · КЭ: ... · команда: ... · регресс: ... · задача: ...`.
`(в BaseTest)` - аннотация стоит над предком из проекта. `НЕТ` - нужной аннотации нет ни над
классом, ни над его предками: класс не размечен. `нет` - аннотации нет, но она не нужна
(не в `--need`). Предок `(не из проекта)` - из библиотеки, его аннотаций скрипт не знает.
Предпоследняя строка - `тест-классов: <n>, с НЕТ: <n>`, последняя - `итого: <n>` (классов с
`НЕТ`). Каталогов тестов несколько -> перечисли все: базовый класс может лежать в другом.

Тест-методы без `@TmsLink` (работа человека, не повод для правок агента):
```
grep -rhoE "@(Test|ParameterizedTest)\b" --include='*.java' --include='*.kt' <каталог тестов> | wc -l
grep -rhoE "@TmsLink\(" --include='*.java' --include='*.kt' <каталог тестов> | wc -l
grep -rlE "@(Test|ParameterizedTest)\b" --include='*.java' --include='*.kt' <каталог тестов> | xargs grep -LE "@TmsLink\("
```
Первые две команды - сколько всего тест-методов и сколько из них связаны с TMS, третья -
тест-классы, где нет ни одной `@TmsLink`.

## 6. Перепроверка в конце - обязательна

Последний шаг любой разметки - после всех правок, до коммита. Без него работа не сделана.
Частая ошибка: аннотации над классом поставлены, а `@TmsLink` над тест-методами с ключом в
аннотации (`@DisplayName`, `@Zephyr` и другие) пропущены. Перепроверка ловит именно это.

1. **Ключи тест-кейсов без `@TmsLink`.** Сначала команда «Одинаковые ключи тест-кейсов»
   (раздел 5) по всем каталогам тестов: ключи из её вывода не ставь никому (условие 3
   раздела 2а). Потом из корня проекта команда «Ключи тест-кейсов без `@TmsLink`»
   (раздел 5) по всем каталогам тестов:
   ```
   python3 .gigacode/skills/migration-step/scripts/markup_keys.py missing <каталог тестов>...
   ```
   Каждая строка вывода - тест-метод, где есть ключ тест-кейса, а `@TmsLink` нет. По каждой строке: условия раздела 2а выполнены -> поставь `@TmsLink` с
   этим ключом; не выполнены -> в отчёт с причиной словами (раздел 2а: одинаковый ключ -
   со всеми его тест-методами). Каждая строка вывода должна быть либо исправлена, либо
   объяснена в отчёте - молча пропускать нельзя. `итого: 0` -> всё взято.
   **`@TmsLink` не снимай и не переноси никогда** - ни чужой, ни свой, поставленный в этой
   же разметке. Строка вывода про метод, над которым `@TmsLink` с этим ключом уже стоит, -
   ошибка проверки, а не повод для правки: ничего не меняй, в отчёт -
   `<Класс.метод> - перепроверка показала «нет @TmsLink», но он стоит`.
   **Файла нет в плане (или в «Файлах юнита») - всё равно ставь.** Так бывает с тест-классами,
   которые получают аннотации через базовый класс (например, UI-тесты под `@UiTest` на
   базовом UI-классе): в план они не попали, а ключи в них есть. В таком файле можно менять
   только это: `@TmsLink` над тест-методом и импорт `io.qameta.allure.TmsLink`. В отчёте:
   `<файл> - добавлен по перепроверке`.
   Каждый ключ из вывода команды «Одинаковые ключи тест-кейсов» - в отчёт со всеми
   тест-методами. Это обязательная строка отчёта, даже если вывод пустой.
2. **Набор агента.** Команды «Проверка, что размечено» из раздела 5 - по тест-классам этой
   разметки: файлы из плана (пакета) и наследники базовых классов из него. Каждый такой
   тест-класс размечен (сам или через базовый класс) каждой аннотацией набора агента, у
   которой есть значение (не `-`). Остальные тест-классы проекта размечает другой юнит
   (юнитов разметки несколько): их не трогай и в находки не пиши. Ключи тест-кейсов (п.1) -
   наоборот, по всем каталогам тестов.
3. **Импорты.** У каждой поставленной аннотации - импорт из таблицы раздела 2, п.5 (или
   полное имя `@System` по тому же пункту); импортов со `*` нет.
4. **Существующие строки кода не изменились:** разметка только добавляет строки (аннотации
   и импорты), поэтому в исходниках тестов не должно быть ни одной удалённой или изменённой
   строки - так `@DisplayName` и логика тестов точно не тронуты:
   `git diff HEAD -- '*.java' '*.kt' | grep -E "^-[^-]"` - пусто (до коммита разметки все её
   правки ещё не закоммичены; после коммита вместо `HEAD` - база).
   Исключение - исправление по отчёту (раздел 7): удалённые и изменённые строки есть, но
   только аннотации и импорты из строк `MK-<n>` плана. Любая другая - ошибка.
5. **Настройка Allure** (только проверка, правок не делай). По документации библиотеки:
   - ссылка из `@TmsLink` собирается из шаблона в `allure.properties`. Есть хоть один `@TmsLink` ->
     `grep -rn "allure.link.tms.pattern" --include='allure.properties' . | grep -v "/target/\|/build/"`.
     Пусто -> в отчёт строкой `решить человеку: в allure.properties нет
     allure.link.tms.pattern - ссылка из @TmsLink в отчёте Allure не соберётся, адрес TMS задаёт человек`.
     Адрес TMS не придумывай и файл не создавай;
   - библиотеке нужна зависимость `allure-java-commons`. Команда «Allure в сборке» (раздел 5).
     Её нет ни в одном модуле с тестами -> в отчёт строкой `решить человеку: в сборке нет
     io.qameta.allure:allure-java-commons - разметка не попадёт в отчёт Allure, подключите Allure
     к проекту`. Сам не добавляй.
6. Что-то поправил -> компиляция и пп.1-4 заново, пока не останутся только строки,
   объяснённые в отчёте (одинаковый ключ, два ключа, уже другой `@TmsLink`). Их не
   «дочищай»: `@TmsLink` им не ставится.

## 7. Проверка по правилам - отчёт для человека

Нужна, когда человек просит проверить разметку («проверь разметку»). Итог - список проблем
в отчёте: человек по нему быстро перепроверяет себя, а потом просит поправить
(`/orchestrator Поправь разметку по отчёту`). Здесь ничего не правишь - только находишь.

Все команды - из корня проекта, по каждому каталогу тестов (`<каталог>`). Строка вывода -
`<файл>:<строка>:<текст>`.

**Проблема** - нарушение одного пункта ниже, с файлом и строкой. Нет файла и строки - это
не проблема. Сомневаешься - это `замечание`, а не `ошибка`. Значения, которых нет в проекте,
не придумывай: проблема пишется, а значение спросят при исправлении (раздел 4).

Пункты проверки. У каждого: правило, как искать, вид (`ошибка` / `замечание`), кто
исправит (`агент` / `человек`).

- **П-1. allure-annotations 2.x** (раздел 2б, п.2). Дерево зависимостей (раздел 5): мажорная
  версия 0 или 1, или зависимости нет. `ошибка`, `агент` (вопрос `upgrade`).
- **П-2. Набор агента у каждого тест-класса** - сам или через предка (разделы 1, 5). Команда
  «Разметка каждого тест-класса» (`markup_keys.py classes`, раздел 5), `--need
  stage,layer,system,team` (+ `regress,story` при `model: testops`): каждое `НЕТ` в выводе.
  Одна строка на аннотацию со списком тест-классов без неё. `ошибка`, `агент` (значения - вопросы раздела 4); нет только
  `@Team` - `замечание`.
- **П-3. `@Team` по правилу команды** (раздел 1; раздел 4, «Команда и ФОС»). Сначала
  все значения `@Team` в проекте:
  ```
  grep -rnoE '@Team\("[^"]*"\)' --include='*.java' --include='*.kt' <каталог> | sed 's/.*@Team/@Team/' | sort | uniq -c
  ```
  Названия сравнивай без части в скобках: `uwptext` и `uwptext (00CG0000)` - одна команда.
  Каждая `@Team` - и при одной команде, и при нескольких - должна быть `<команда> (<ФОС>)`:
  ```
  grep -rnE "@Team\(" --include='*.java' --include='*.kt' <каталог> | grep -vE '@Team\("[^"(]+ \([0-9]{2}[a-zA-Z][a-zA-Z0-9][0-9]+\)"\)'
  ```
  Строка вывода - `ошибка`, `агент` (одна команда - вопрос `fos`; несколько - ФОС этой
  команды в вопросе `team`, вторым текстом).
- **П-4. `@System` - КЭ вида `CI<цифры>`** (раздел 1; раздел 4, «КЭ»):
  ```
  grep -rnE "@(ru\.sber\.qa\.allure\.system\.)?System\(" --include='*.java' --include='*.kt' <каталог> | grep -vE 'System\("CI[0-9]+"\)'
  ```
  `ошибка`, `агент` (вопрос `system`). Значение - константа или вызов -> `замечание: значение
  не разобрать, проверьте`.
- **П-5. `@TestStage` - code, dev, st, ift, psi или prom** (раздел 1):
  ```
  grep -rnE "@TestStage\(" --include='*.java' --include='*.kt' <каталог> | grep -vE '@TestStage\("(code|dev|st|ift|psi|prom)"\)'
  ```
  `ошибка`, `агент` (вопрос `stage`).
- **П-6. Слой - не технология** (раздел 3):
  ```
  grep -rnE "@TestLayer\(" --include='*.java' --include='*.kt' <каталог> | grep -vE '@TestLayer\("(api|db|mq|ui|unit|performance|cdcConsumer|cdcProvider)"\)'
  ```
  Значение - технология (`rest`, `http`, `grpc`, `kafka`, `selenide`, `sql` и т.п.) -> `ошибка`,
  `агент` (слой по таблице раздела 3). Другое значение -> `замечание: свой слой, проверьте`.
- **П-7. Нет противоречий у тест-класса** - у него самого и у предков (разделы 1, 2). По
  цепочке наследования: два разных контура, два разных слоя, два разных КЭ, `@Regress` и
  `@CriticalRegress` вместе. `ошибка`, `человек` - решает, что оставить.
- **П-8. `@TmsLink` - только над тест-методом** (раздел 2, п.3):
  ```
  grep -rnE -A4 "^[[:space:]]*@TmsLink\(" --include='*.java' --include='*.kt' <каталог> | grep -E "^[^:]+-[0-9]+-.*\b(class|interface|object)\b"
  ```
  Строка вывода - `@TmsLink` над классом. `ошибка`, `человек` - ключ какого тест-метода.
- **П-9. Ключ в `@TmsLink` - тест-кейс `<КОД>-T<цифры>`** (раздел 2а):
  ```
  grep -rnoE '@TmsLink\("[^"]*"\)' --include='*.java' --include='*.kt' <каталог> | grep -vE '@TmsLink\("[A-Z][A-Z0-9]*-T[0-9]+"\)'
  ```
  `замечание`, `человек`: ключ задачи (`PVATF-4567`) - её место в `@Issue` или `@Story`.
- **П-10. Одинаковых ключей тест-кейсов нет** (раздел 2а, условие 3). Команда «Одинаковые
  ключи тест-кейсов» (раздел 5). Одна строка на ключ со всеми тест-методами. `ошибка`,
  `человек` - какому тесту ключ.
- **П-11. Ключ тест-кейса из аннотации метода взят в `@TmsLink`** (раздел 2а). Команда
  «Ключи тест-кейсов без `@TmsLink`» (раздел 5), условия раздела 2а выполнены. `ошибка`,
  `агент`. Условия не выполнены - это П-10 или работа человека, не П-11.
- **П-12. Импорты аннотаций - из таблицы раздела 2, п.5, без `*`**:
  ```
  grep -rnE "^import (ru\.sber\.qa\.allure|io\.qameta\.allure)\.[a-zA-Z0-9_.]*\*;" --include='*.java' --include='*.kt' <каталог>
  grep -rnE "^import [a-zA-Z0-9_.]+\.(TestLayer|TestStage|System|Team|Regress|CriticalRegress|ApiTest|DbTest|MqTest|UiTest|TmsLink|Story|Issue);" --include='*.java' --include='*.kt' <каталог>
  ```
  Первая команда находит импорт со `*` - это `ошибка`. Вторая печатает все импорты этих
  аннотаций: сравни пакет каждой строки с таблицей раздела 2, п.5. Пакет совпал - не находка.
  Не совпал - `ошибка`. Исправляет `агент`.
- **П-13. Общие аннотации - над базовым классом, без дублей** (раздел 2, пп.1, 4).
  `@System`, `@Team`, `@TestStage` с одним значением стоят над каждым наследником, а над
  базовым классом нет; или та же аннотация с тем же значением и над классом, и над его
  предком. `замечание`, `агент` - только если человек согласен.
- **П-14. Настройка Allure** (раздел 6, п.5): `allure.link.tms.pattern` и
  `allure-java-commons`. `замечание`, `человек`.
- **П-15. Сценарии Cucumber** (раздел 0): есть `.feature`. `замечание`, `человек` - их
  размечают тегами `@allure.label`.

Модель (Allure TestOps или другая TMS) при проверке не известна -> `@Regress` и `@Story`
в П-2 не проверяются: в отчёт строкой `только для Allure TestOps: регресс и задача не
проверялись`.

Каждую проблему запиши в раздел «Проблемы» отчёта строкой, нумерация `MK-<n>` по порядку:
```
- [ ] MK-<n> · П-<n> · <ошибка / замечание> · <агент / человек> · <файл>:<строка> · <что не так, одна фраза> · <как исправить, одна фраза>
```
Одна строка - одно место. Одинаковая проблема больше чем в 15 местах -> первые 15 и строкой
`и ещё <n> мест: <файлы через запятую>`. Проблем нет -> `нет`.

**Исправление по отчёту** (`/orchestrator Поправь разметку по отчёту`) меняет только то, что
названо в строке `MK-<n>` с `агент`: исключение из раздела 2, п.4 - ровно эту аннотацию или
этот импорт можно поправить или убрать. Строки с `человек` агент не трогает - они остаются в
отчёте. Ключи `@TmsLink` по-прежнему не снимаются и не переносятся (раздел 6, п.1).

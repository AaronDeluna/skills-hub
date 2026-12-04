# General rules for the environment and test generation

These rules apply to `env-check`, `env-update`, `autotest-plan`, `autotest-gen`, `autotest-review`, `dependency-review`.
Read this whole file at the start of the skill.
SKILL.md contains only the rules for one skill. If rules differ, this file takes priority.

1. **Use only the framework information in the documentation.** Use these sources in order:
   First, use doc notes `.gigacode/data/doc-notes/`.
   Next, use MCP documentation through agent `pvatf-docs`.
   Next, use the example project through agent `pvatf-examples`, only if the user supplied its path.
   Next, use the project code and its current implementation.
   If these sources do not answer the question, leave the item undone. Record it in the report.
   Do not call `get_pv_at_doc` yourself.
   Call `get_pvat_release_notes`, `get_pvat_changelog` and Jira `zephyr_get_testcase` yourself.
   Use a timeout of 120 seconds. If a timeout or error occurs, retry 1 time.
   If it occurs again, follow the skill error table for a tool error.
   Immediately save the answer to a file verbatim.
   ЗАПРЕЩЕНО: Open `.jar`, access `~/.m2`, `.gradle` or IDE caches, or run `javap`.
   Do not search the internet. Do not write «по памяти» or «по аналогии».
   - do not: «`KafkaService.producerClient()` - так обычно делают» ->
     do: «`D-kafka-2`:
   `KafkaService.producerClient()`».
2. **Check doc notes before a documentation question.**
   `python3 .gigacode/skills/<скилл>/scripts/notes.py find <tech> <2-4 слова>`.
   If a record with status `найден` answers the question, do not ask it.
   `pvatf-docs` writes its answer to a file; the answer does not come to you.
   The script moves the answer to the doc notes:
   1. Before you start the agent, run `python3 .gigacode/skills/<скилл>/scripts/notes.py task <tech> doc-notes`.
      Copy the two output lines verbatim to the end of the task (rule 3).
   2. If the agent returns `ЗАПИСАНО: ...`, run `python3 .gigacode/skills/<скилл>/scripts/notes.py merge <tech> doc-notes`.
      Use a timeout of 60 seconds.
      Exit code 0 and line `ОК: ...` mean the records are in `.gigacode/data/doc-notes/<tech>.md`.
      Their IDs and statuses are in that line. Use `notes.py show <ID>` for the record text.
      If the code is 1, start the agent again with the same task and line `- Прошлый файл не прошёл проверку: <строки ошибок>`.
      Run `merge` again. If the code is 1 again, treat the questions as `НЕТ В ДОКЕ`.
   3. If the agent returns text blocks, start it again with the line «Ответ - в файл из строки
      «Записать в», в ответе одна строка ЗАПИСАНО».
   - do not: Copy the agent answer into doc notes by editing the file -> do: Use `notes.py merge`.
   Run no more than one agent per technology at a time.
3. **Use only this template for a task to agent `pvatf-docs`.** Ask no more than 5 questions:
   ```
   - Технология: <метка> · <обычное название>
   - Раздел документации: <название раздела или «нет в списке»>
   - Вопросы:
     1. <вопрос с именами: что сделать, каким классом фрейма>
   - Якорь технологии: <класс-якорь из таблицы ниже или «нет»>
   - Ключевые слова из прошлых ответов документации: <раздел «Ключевые слова документации» конспекта или «нет»>
   - Формулировки, которые уже пробовали и они НИЧЕГО не дали: <из конспекта или «нет»>
   - Уже есть в конспекте: <ID и вопросы или «нет»>
   - Артефакт: <«Лог: ...», «Код: ...», «ТК: ...» или «нет»>
   - Записать в: <первая строка вывода notes.py task>
   - Номер первой записи: <вторая строка вывода notes.py task>
   ```
   An artifact is text that the agent uses for direct documentation search (`retrieve_doc_by_*`).
   Use no more than 40 lines.
   For `env-update`, use compilation error lines (`Лог:`).
   For `autotest-gen`, use this G step's lines from section 2 of `PLAN.md` (`ТК:`).
   For `autotest-review`, use the test method with the finding (`Код:`).
   For the others use «нет».
   An anchor is a class that already appears in the kit generation examples.
   If you do not know it, use «нет» (the agent starts with the section name).

   | Label | Documentation section | Anchor |
   |-------|---------------------|-------|
   | `env` | Быстрый старт | environment-junit5 |
   | `rest` | Работа с Rest API | RestService |
   | `websocket` | Работа с WebSocket | WebSocketService |
   | `grpc` / `graphql` | Работа с gRPC / Работа с GraphQL | нет |
   | `db` | Работа с Базами Данных | DatabaseService |
   | `opensearch` | Работа с OpenSearch/ElasticSearch | OpenSearchService |
   | `kafka` | Работа с Kafka | KafkaService |
   | `ui` | Работа с UI Playwright / Работа с UI Selenide | нет |
   | `mobile` | Работа с Appium Android / Работа с Appium iOS | AndroidPage |
   | `audit` / `journals` / `abyss` / `metrics` | Работа с Единым Аудитом / Журналами ЕФС и ППРБ / PVM-ABYSS / хранилищем метрик | AuditFlow / JournalFlow / нет / MetricsFlow |
   | `fixtures` / `testcontainers` / `sbermock` / `toggler` / `launcher` | Сервис для работы с Fixtures / Работа с TestContainers / Работа с SberMock / Работа с Toggler / Работа с Launcher | FixtureService / ContainerService / SberMockService / TogglerService / LauncherService |
   | `timeouts` / `openshift` / `dataconverter` | Сервис для работы с Таймаутами / Работа с OpenShift и Kubernetes / Работа с DataConverter | нет / нет / DataConverterService |
   | `value` / `sessions` / `invocation` | ValueService / Работа с Сессиями / Работа с Invocation | ValueService / нет / нет |
4. **Files are the memory, not the chat.** Environment state is in `.gigacode/data/autotest/ENV*.md`, `ENV.json`.
   Generation state is in `.gigacode/data/autotest/<ID ТК>/`.
   Write the stage result to a file immediately. Then do the next stage.
   If you are unsure of your position, the file takes priority over your memory.
5. **Do only your own work.** Change only the files that the stage specifies.
   If you find another item to fix, add it to the report («Осталось человеку»).
   Do not change that item.
6. **Code follows the kit rules.** Layers: test -> domain steps -> base technology layer -> framework.
   Use framework matchers in `.should(...)` for checks.
   Do not use JUnit `assert*`, AssertJ, `Thread.sleep`, `var`, custom matchers, response DTOs or helper methods in the test class.
   Do not write connection values (addresses, logins, tokens) in code. Write only setting keys.
   Use the stage script for the code self-check, not «посмотрел - вроде нормально».
7. **The active skill starts agents** with prepared tasks from its `references/`.
   Do not use an answer that does not follow the agent template.
   Restart the agent 1 time. If the answer still does not follow the template, leave the item undone.
   Record the reason in the report.
   Kit agents are in `.gigacode/agents/` (the kit's `agents/` folder). Start an agent by name.
   Do not use `fork` mode. If the tool does not know the agent name, use a regular agent.
   Use this first line in the task: «Прочитай файл
   .gigacode/agents/<имя>.md - текст после второй строки --- это твоя инструкция, выполняй
   её.» Then give the same task.
8. **Ask the user questions only where the skill says «спроси человека».**
   If there is no answer, stop. Do not change the state in the file.
9. **Use a timeout for every external call.** A shell command must not exceed 600 seconds, the tool limit.
   Kit scripts limit a build to 540 seconds.
   If the build prints `COMPILE_TIMEOUT`, `ТАЙМАУТ` or `timeout`, repeat the same command.
   Use no more than 2 retries. Maven and Gradle continue from the downloaded data.
   Do not run your own commands for more than 600 seconds.
   If an MCP answer does not arrive in 120 seconds, retry 1 time.
   Then handle the error with the skill table.
10. **Git.** Use commits, `push` and PRs only on a direct request from the user.
    At the end of the work, show the changed files (`git status --short`).
11. **Language.** Write in Russian. Use a short hyphen `-`.
    Use Latin characters for IDs (`TC-...`, `G-3`, `D-rest-2`) and statuses (`planned`, `done`, `ok`, `stub`).
    Address the user with «вы» and keep the text short.
12. **Do not read agent settings or secrets.** Your work is the project files and the kit files.
    ЗАПРЕЩЕНО: Open, print (`cat`, `head`, `grep`) or summarize agent settings
    (`~/.gigacode/`, `~/.qwen/`, `.gigacode/settings.json`, `.qwen/settings.json`, any
    `settings.json` outside the project), files with keys and passwords (`.env`, `*.env`,
    `secret*.properties`, `credentials*`, `~/.ssh/`, `~/.m2/settings*.xml`,
    `~/.gradle/gradle.properties`), or complete environment variables (`env`, `printenv`, `set`).
    This also applies to agent directories outside `.gigacode/agents/` and `~/.gigacode/agents/`.
    - do not: «MCP недоступен - посмотрю `cat ~/.qwen/settings.json`, как он подключён» ->
      do: «MCP недоступен» - follow the skill error table (stop or ask the user).
      The user configures the connection.
    - do not: `grep -rn password .` in the project -> do: Get the setting name from the file
      that the step specifies (`application.properties`, `ENV.json`). Do not print the secret value.
    - do not: `printenv | grep TOKEN` -> do: Check that the variable is set:
      `test -n "$ИМЯ" && echo задана || echo нет`.
    If you see a key, token or password by accident, do not repeat it in the chat, files or agent tasks.
13. **Project packages.** In a new project (with `ENV-INIT.md`), all classes are under one root.
    The «Корень пакетов» line in `ENV-INIT.md` gives this root (default `ru.sber.<имя проекта>`):
    | Item | Package |
    |-----|-------|
    | `BaseTest` | `<корень>` |
    | framework configuration classes (`*EnvironmentConfiguration`, `*ServiceConfiguration`) | `<корень>.config` |
    | domain steps classes (style `steps`) or flow classes (style `flow`) | `<корень>.steps` |
    | base technology layer (`RestSteps`, `DbSteps`) | `<корень>.steps.base` |
    | endpoints, request bodies, SQL, test data | `<корень>.data` |
    | test classes | `<корень>.tests` |
    - do not: Put a test class next to `BaseTest` in `<корень>`, or configuration in `<корень>.tests.config` ->
      do: `ru.sber.demo.tests.Bnk101Test`, `ru.sber.demo.config.DemoEnvironmentConfiguration`.
    If the project already existed (no `ENV-INIT.md`), use its existing class packages.
    The «Стиль шагов» line in `ENV-INIT.md` gives the step style (`steps` or `flow`).
    Select it once at project creation. Keep it thereafter.
    `steps` uses steps classes and does not introduce FlowRunner; `flow` uses flow classes and FlowRunner.

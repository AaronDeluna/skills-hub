# Stage 2 - Project passport and inventory

This is part of the `migration-map` skill. For common rules, see `references/core-rules.md`. For map rules and the stage order, see `SKILL.md`.

Read `references/inventory-guide.md` and follow it. Obtain the results below.

0. **Project technologies** (table in the passport). First read `references/frame-topics.md`. It lists framework documentation sections with technology labels (`rest`, `kafka`, `db`, `openshift` ...). Then use one of these branches:
   - **Branch A - the user named the technologies** in the request or through the orchestrator. Use the list as given. Do NOT start the technology agent. Write `от пользователя` in the «Откуда» column.
   - **Branch B - no technologies were named:** Start the project technology agent per `references/inventory-subagents.md` (section 2). Use the prompt verbatim. Write its report as given to `.gigacode/data/migration/inventory/technologies.md`. Take the technology list from the report. Write `сабагент` in the «Откуда» column. Do not search the project for technologies yourself.

   For each technology, complete a row in the «Технологии проекта» table in the passport:
   - **Метка** - take it from `frame-topics.md`. If the technology is absent from the list, create a label in Latin letters (for example, `otel`, `db-oracle`). Use this label everywhere after this. Use `common` for general items that do not concern one technology.
   - **Раздел документации** - the section name from `frame-topics.md` or `нет в списке`.
   - **Решение** - use `migrate` for now. Stage 3 sets the final decision. If the documentation does not cover the technology, use `keep` (map rule 4).
   - **Порядок** - the number that sets the migration order for technologies (map rule 6). If the user named an order, use it. Otherwise use the order below. Skip items that are absent from the project:
     1) `rest`; 2) `db`, `datasource`; 3) `kafka`; 4) `graphql`, `websocket`; 5) `grpc`;
     6) other framework services (`sbermock`, `sessions`, `audit`, `opensearch`, `metrics`,
     `journals` and others); 7) `ui-selenide`, `ui-playwright`, `appium-android`,
     `appium-ios`; 8) `openshift`, `testcontainers` last.
1. **Passport** (section 1 of the map): Record the build system and runner (wrapper or system), modules, languages, and test framework. Identify the test framework from `@Test` imports, not dependencies. Record the main branch, compile and test commands, and whether tests can run locally or need a test stand. Record the code style/checkstyle and the branch and commit conventions.
   **Execution mode** (passport row): `менеджер` is the default. A separate executor agent with clean context does each substep. The main chat maintains the card, checks, and commits. Use `сам` only if the user asked for it («подшаги делай сам», «без сабагентов»). If GigaCode agents cannot change files, the executor changes the mode at the first substep. Do not check this here.
   **Java version - mandatory.** The framework requires Java 17 or higher. Find the version set in the build and ALL places where it is set. Write them in the passport:
   ```
   grep -rnE "maven\.compiler\.(source|target|release)|<java\.version>|<source>|<target>|<release>|sourceCompatibility|targetCompatibility|languageVersion|jvmTarget|JavaVersion\." --include=pom.xml --include=*.gradle --include=*.kts --include=gradle.properties .
   java -version 2>&1 | head -1
   ```
   - If the build version is 17 or higher, write `Java <n> - менять не надо`.
   - If the version is below 17 (8, 11 ...), write `Java <n> -> нужно 17` and list the locations. In Stage 5, this becomes the FIRST migration unit in the map (see phase 1). This is mandatory. Do not ask the user.
   - If the locally installed JDK (`java -version`) is below 17, add a question to the user in section 6: «нужен JDK 17, сейчас установлен <n>». The project cannot compile without it.
   **Step style - `flow` or `steps` (passport row «Стиль шагов»).** The framework has FlowRunner. A test uses a chain of named steps. Actions and checks are in a flow class. This is the recommended method for ИФТ tests and tests already written as steps. Decide as follows. Do not ask the user:
   - If the user specified how to write («через FlowRunner», «без флоу»), follow that instruction.
   - Otherwise, calculate:
     ```
     grep -rliE "ифт|[^a-z]ift[^a-z]" --include=*.properties --include=*.yml --include=*.yaml --include=pom.xml --include=*.gradle --include=*.md --include=Jenkinsfile . | grep -v "/target/\|/build/\|\.gigacode" | head
     grep -rlE "@Step|Allure\.step\(|[^A-Za-z]step\(\"|// *(Шаг|Step|шаг) *[0-9]" --include=*.java --include=*.kt <каталог тестов> | wc -l
     grep -rl "@Test" --include=*.java --include=*.kt <каталог тестов> | wc -l
     ```
     If the first command finds a test stand, profile, tag, or description of ИФТ, use `flow`.
     If the second command finds steps in at least one third of the test classes, use `flow`.
     Otherwise, use `steps` (ordinary step classes).
   - For `scope: core`, write `steps`. This mode does not change tests or steps.
   For `flow`, start the documentation agent for technology `common` with this question:
   «FlowRunner: как создать класс-флоу (интерфейс Flow), как описать шаги теста через step
   и запустить, как передавать данные между шагами (поле класса-флоу, Stash), пример теста и
   класса-флоу». Write the answer as `D-common-7`. Ask a second question:
   «Какие готовые интерфейсы
   технологий можно подключить к классу-флоу (RestFlow, DataBaseFlow и другие), какие
   готовые шаги и методы они дают (DatabaseSteps, выполнение запроса из шаблона SQL -
   SqlTemplates), как сделать свой подключаемый интерфейс флоу». Write the answer as
   `D-common-8`. If the documentation does not answer, use the sources ladder. In the example project, look at the package with `*Flow` classes.
   **Spring - passport row «Spring».** Check if the project uses Spring:
   ```
   grep -rlE "org\.springframework" --include=pom.xml --include=*.gradle --include=*.kts . | grep -v "/target/\|/build/" | head
   grep -rlE "@SpringBootTest|@ContextConfiguration|@Autowired|@Component|@Configuration|SpringExtension" --include=*.java --include=*.kt <каталог тестов> | wc -l
   ```
   If the first command has no output and the second prints `0`, write `Spring: нет`.
   If either command finds a result, always add a question for the user to section 6.
   The question filter does not apply: the decision changes the whole map. Text:
   «В проекте используется Spring (<где: зависимости, n классов с аннотациями>). Как
   поступаем?», options:
   1) убрать Spring полностью: тесты на JUnit 5 и фрейме, без контекста Spring
      (рекомендуем - проще и меньше кода);
   2) оставить Spring: фрейм подключается к проекту на Spring через свой стартер.
   Before the answer, write `Spring: есть, ждём ответа` in the passport. After the answer:
   - **«оставить»** -> `Spring: оставить`. Start the documentation agent for technology
     `common` with this question: «Как подключить фрейм к проекту на Spring: стартер, зависимости,
     конфигурация, как тесты и шаги получают сервисы фрейма в Spring-контексте». Write the answer as
     `D-common-9`. Write new code per this record. Keep Spring annotations required by the documentation.
   - **«убрать»** -> `Spring: убрать`. Spring is a separate technology with label `spring`
     and decision `migrate`. Its order is LAST among the technologies. Its unit removes the Spring context
     from tests (`@SpringBootTest`, `@Autowired`, `@Component`,
     `@Configuration` classes, `SpringExtension`), Spring dependencies, and Spring configurations.
     Tests stay on JUnit 5 with framework annotations. In units for other technologies, write new code
     WITHOUT Spring (without `@Component` and `@Autowired`). Keep old beans until the `spring` unit.
1а. **Connection registry - file `CONNECTIONS.md` (mandatory).** The project works and its tests run.
   Thus it already has all addresses, ports, logins, passwords, tokens, clientId and clientSecret values,
   certificates and their passwords, topics, groups, DB schemas, OpenShift namespaces and clusters,
   and Sbermock stub addresses. Collect them now in
   `.gigacode/data/migration/CONNECTIONS.md` (template: `references/map-template.md`,
   section «Шаблон CONNECTIONS.md»). Neither you nor the executor asks the user later for data in the project.
   Do each item in order. Do not skip an item:
   1) Configuration files:
      ```
      find . -type f \( -name "*.properties" -o -name "*.yml" -o -name "*.yaml" -o -name "*.conf" -o -name "*.cfg" -o -name "*.ini" -o -name "*.env" -o -name ".env*" -o -iname "*config*.json" -o -iname "*config*.xml" -o -iname "*settings*.json" \) -not -path "*/target/*" -not -path "*/build/*" -not -path "*/.git/*" -not -path "*/.gigacode/*" -not -path "*/.idea/*" -not -name "gradle-wrapper.properties"
      find . -type f \( -name "Jenkinsfile*" -o -name ".gitlab-ci.yml" -o -name "docker-compose*.yml" -o -name "*.groovy" \) -not -path "*/target/*" -not -path "*/build/*" -not -path "*/.git/*"
      ```
   2) Certificates and keystores:
      ```
      find . -type f \( -name "*.jks" -o -name "*.p12" -o -name "*.pfx" -o -name "*.pem" -o -name "*.crt" -o -name "*.cer" -o -name "*.key" -o -name "*.keystore" -o -name "*.truststore" \) -not -path "*/target/*" -not -path "*/build/*" -not -path "*/.git/*"
      ```
      For each file, find who connects it and where its password is:
      `grep -rn "<имя файла>" --include=*.java --include=*.kt --include=*.properties --include=*.yml --include=*.yaml --include=pom.xml --include=*.gradle* . | grep -v "/target/\|/build/"`.
   3) Values set externally: environment variables, system properties, build profiles:
      ```
      grep -rhoE "System\.(getenv|getProperty)\(\"[^\"]+\"|@Value\(\"[^\"]+\"|\$\{[A-Za-z0-9_.-]+\}" --include=*.java --include=*.kt --include=*.properties --include=*.yml --include=*.yaml --include=pom.xml --include=*.gradle --include=*.kts . | sort -u | head -80
      grep -nE "<profile>|<id>|<systemPropertyVariables>|<environmentVariables>|<argLine>|systemProperty|environment\(|jvmArgs" pom.xml */pom.xml build.gradle* */build.gradle* 2>/dev/null | head -60
      ```
      For each name, find where its value is set:
      `grep -rn "<ИМЯ>" --include=Jenkinsfile* --include=*.yml --include=*.yaml --include=pom.xml --include=*.gradle* --include=*.md --include=*.properties . | grep -v "/target/\|/build/\|\.gigacode"`.
   4) Addresses and credentials hard-coded in the code:
      ```
      grep -rnE "\"(https?|wss?|jdbc:[a-z0-9]+)://[^\"]+\"|\"[a-z0-9.-]+\.[a-z]{2,}:[0-9]{2,5}\"|(password|passwd|pass|token|secret|clientId|client_id|login|username|user)[A-Za-z]* *= *\"[^\"]+\"" --include=*.java --include=*.kt <каталоги исходников> | head -60
      ```
   5) **Read each file from item 1 in FULL.** If a file has more than 300 lines, use this command instead:
      `grep -nE "host|url|uri|port|server|broker|bootstrap|topic|group|jdbc|schema|user|login|pass|token|secret|client|cert|ssl|tls|keystore|truststore|sasl|jaas|namespace|cluster|openshift|mock|stub|alias" <файл>`.
      If a file contains test data (request bodies, expected responses), mark it `данные, не подключение` in «Откуда собрано».
      Do not examine it further.
   6) Assign each key to a technology by the key name, file name, and reader:
      `grep -rn "<ключ>" --include=*.java --include=*.kt <каталоги исходников> | head -5`.
      Use these words as a guide:

      | Technology | Words in keys, files, and classes |
      |------------|----------------------------------|
      | `kafka` | kafka, bootstrap, broker, topic, group.id, consumer, producer, security.protocol, sasl, jaas, ssl |
      | `db` | jdbc, datasource, db, database, schema, driver; user and password near jdbc |
      | `rest` | base.url, baseUri, api, host, endpoint, clientId, clientSecret, token, oauth, auth; ssl near http |
      | `sbermock` | sbermock, mock, stub |
      | `openshift` | openshift, ocp, k8s, kubernetes, namespace, cluster, project; token near api |
      If a key applies to multiple technologies, write it in each one. If it applies to none, use section `common`.
   7) Write all results in `CONNECTIONS.md` per the template. Write each value exactly as in the project:
      write a `${VAR}` reference as a reference and a password as recorded.
      If a value comes from outside (CI or a run parameter), write `снаружи: <имя переменной>` in «Значение».
      Also write where it is set. For multiple test stands, write one row per test stand.
   Gate: `CONNECTIONS.md` has a section for EACH technology in «Технологии проекта».
   For a technology that needs no connection, write one row: `подключение не нужно -
   <почему>`. If a section is empty but the technology is in the project, the search was incomplete.
   The project uses the technology, so it connects somewhere. Repeat items 4-6 with words from the technology and class names (`KafkaConfig`, `DbClient` ...).
   Read these classes.
1б. **Test markup - passport row «Разметка».** After migration, tests get allure-annotations annotations (unit `markup`, Stage 5).
   Collect their values now at the start of the map. There are no questions after the map is approved.
   Read `references/markup-rules.md`. Search only the project per section 0 of the rules.
   Do not search `~/.m2`, .jar files, the framework project, or other computer folders. Do these steps in order:
   1) For `scope: core`, write `Разметка: не нужна - scope core` in the passport. Go no further.
   2) First find the dependency and version with the dependency tree. Use the command «Зависимость и версия» from section 5 of the rules.
      Do not search build files for the dependency. Use only the tree.
      If present, write `версия: есть в сборке <версия>`. If absent, write `версия: 2.0.2`.
      The markup unit will add it from scratch. If the command fails, write `версия: не определена - дерево зависимостей не
      построилось`. Do not ask the `upgrade` question. The markup agent will build the tree again before changes.
      Do not search .jar files, `~/.m2`, or the internet for the version.
      If the major version (the number before the first dot) is 0 or 1, markup per the rules requires an upgrade to 2.x.
      In item 5, ask the `upgrade` question first (rules section 2б, item 2).
   3) Run the other check commands from section 5 of the rules, including keys in test method annotations
      (`@DisplayName`, `@Zephyr` and others, rules section 2а). Each test class may already have the agent set from section 1 of the rules,
      directly or through a base class. `@Team` does not count (rules section 1).
      If this is true and there are no test case (TC) keys for `@TmsLink` (rules section 2а),
      write `Разметка: не нужна - проект размечен`. Go no further.
   4) For each key in section 4 of the rules (`teams`, `team`, `fos`, `system`, `model`,
      `stage`, `regress`, `story`), search the project for a value: annotations, configuration, README, Jenkinsfile
      (`grep -rniE "CI[0-9]+|@Team|team|testops|zephyr|allure" --include='*.md' --include='*.properties' --include='*.yml' --include='Jenkinsfile*' . | grep -v "/target/\|/build/\|\.gigacode" | head`).
      If found, write it in the passport with `из проекта: <файл>`. For КЭ (`system`), use only subsection «КЭ» of section 4:
      find all КЭ by `CI[0-9]+` and their test classes. For team and ФОС (`teams`, `team`, `fos`),
      use only subsection «Команда и ФОС» of section 4: use `@Team("<команда> (<ФОС>)")` for one or multiple teams.
      Each team has its own ФОС. Do not select ФОС from the search yourself. It goes into the question.
   5) For keys without values, ask the user. The question filter does not apply: only the user has these values.
      Ask **now, one at a time**, exactly per «Опроснику» in section 4 of the rules.
      First list all keys. Ask `teams` first (one or multiple teams), then `team` (and `fos` for one team).
      Then ask about КЭ and continue in table order. Use an ordinary message with the exact text from «Вопрос».
      Do not add explanations or options (section 4, «Как задавать»). Before the first question, say:
      «Для разметки тестов нужны значения, которых нет в проекте. Задам несколько вопросов
      по одному». Before an answer, write each question in section 6 of the map:
      ```
      - Q-<n> · <вопрос из раздела 4 правил> · относится к: разметка:<ключ>
        - Где это в проекте: <каталог тестов> - <аннотации нет ни в одном тест-классе / какие классы без неё>
        - Варианты ответа: <из колонки «Ответ»>
        - ответ: -
      ```
      When the user answers, write `ответ: <значение>` and the value in the passport row. Ask the next question.
      For `upgrade`: `да` -> `версия: поднять <версия> -> 2.0.2`; `нет` -> passport
      `Разметка: не делается - allure-annotations <версия>, поднять до 2.x отказались`.
      Tell the user: «Разметить тесты по правилам не получится: в проекте allure-annotations
      <версия>, а нужна 2.x. Миграция продолжится без разметки». Do not ask the other markup questions.
      The `model` answer removes questions needed only for another answer (`regress` and `story` only for `testops`).
      If `teams` is `несколько`, use the second `team` text (teams, each ФОС, and whose tests).
      Do not ask `fos` separately. In the passport, write `team: <команда> (<ФОС>) - <тесты>; ...`.
      Put each team's ФОС in parentheses. If the answer is `одна`, ask `team` and `fos`.
      Write one passport value `team: <команда> (<ФОС>)`. Parentheses around ФОС are mandatory.
      If the user does not answer, the question retains `ответ: -`. The gate before Stage 5 will close it.
      After the last questions, check «Опросника» in section 4 of the rules.
      The passport row «Разметка» has `team`, `system`, `model`, and `stage`.
      For `model: testops`, it also has `regress` and `story`. If a key is absent, ask its question now, before item 2.
2. **Module inventory - use agents (mandatory).** Start inventory agents per `references/inventory-subagents.md` (section 1).
   The number is `min(3, число модулей)`. Use the prompt verbatim. Write each returned template to
   `.gigacode/data/migration/inventory/<модуль>.md`. Gate: a file exists for EACH module.
3. In section 1 of the map, write the summary table of modules (module, files, lines, language).

**Project size - use the script.** Do not estimate the size yourself. Run this command (timeout 120 seconds):
```
python3 .gigacode/skills/migration-map/scripts/map.py size
```
Write the first output line (`Размер: большой (...)` or `Размер: обычный (...)`) in the passport as given.
If the project is large (more than 150 files, or 10,000 lines, or 5 modules), the chat ends after Stages 2, 3, and 4.
`map.py done` reports this with the line `СТОП`.
Do not count lines and decide «20 249 строк - это обычный». Use the line from `map.py size`.

**Close the stage - use the script** (timeout 60 seconds):
```
python3 .gigacode/skills/migration-map/scripts/map.py done 2
```
- Exit code 0 and line `ОК: Этап 2 отмечен` -> the stage is closed.
  If the output has `СТОП`, tell the user its text and end the chat. The next stage is in a new chat.
- Exit code 1 -> the script lists missing items. Complete each item and run the script again.
Do not set `[x]` and `map_stage` by editing the map. Use `map.py done 2`.
The script marks the stage only after the gate passes.

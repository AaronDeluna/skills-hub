# Stage 3 - Matrix «как сейчас -> как в PVATF» (map section 2)

This is part of the `migration-map` skill. See `references/core-rules.md` for general rules.
See `SKILL.md` for map rules and the order of stages.

This is the core of the map. Use each usage pattern from the inventory: the old framework, custom wrappers,
and methods to write tests, steps, pages, API calls, configurations, and reports.

1. Follow the technology list in the passport. Process ONE technology at a time.
   For each technology, run the documentation agent twice, in sequence (`references/subagents.md`, section 1).
   Put «Якорь технологии» from `references/frame-topics.md` in the Run A prompt.
   The agent starts with a query for the service name (`RestService`, `DatabaseService`, `KafkaService` ...).
   It returns a dictionary of documentation keywords. `notes.py merge` writes it as the second line of the doc notes («Ключевые слова: ...»).
   Use THESE words for Run B questions: the class and method names from this line.
   Put the dictionary in the prompt. The runs are:
   - **Run A - how the module works.** Use EXACTLY these questions. Substitute the technology:
     1. Which framework module handles <технология>, and what can it do?
     2. Which dependencies and plugins does <технология> need?
     3. How do you set up and configure <технология>: configuration files, parameters, and connection to the test stand?
     4. How do you perform the main actions with <технология> (<действия, которые делает проект:
        напр. отправить запрос и разобрать ответ>): classes, methods, and an example?
     5. What does a test or step with <технология> on the framework look like? Give an example.
   - **Run B - replacements for what the project has.** Ask one question for each usage pattern of this technology in the inventory.
     Ask about the ACTION, not the old class name: «как <что делает старый код>».
     If there are more than 5 questions, use multiple runs.
   Immediately after each run, run `notes.py merge <tech> migration/doc-notes "этап 3"`.
   See `references/subagents.md`, section 1, for the order.
   The script writes entries `D-<tech>-<n>` to `.gigacode/data/migration/doc-notes/<технология>.md`.
   Do not edit the doc notes. If the status is `найден
   частично` or `НЕТ В ДОКЕ`, follow «Сначала конспект, потом сабагент». Ask again with different words.
   - **The first Run B questions are always about checks.** Read `references/matchers.md`.
     Ask questions according to it: (1) «Какой объект возвращает <операция технологии> и как у
     него вызвать проверку через .should()?».
     (2) Ask one question for each TYPE of check the project uses for this technology.
     Examples are response code, JSON field, row count, cell value, and topic message.
     Include the matcher class name from the keyword table. The answers replace old assertions and response DTOs (map rule 5).
   - **The documentation is silent about the whole technology.** If Run A question 1 ends with `НЕТ В ДОКЕ`, use `keep` (map rule 4).
     Use 8 phrasings; see `references/subagents.md`. In «Технологии проекта», write `keep` and the reason.
     Add the technology to «Остаётся как есть» in section 2. Do not do Run B.
     Do not write `G` or `L` rows for it. Do not create a question for the user.
     Run `map.py tech-done <метка>`. The script adds the label to map section 0.
     Continue with the next technology.
   - **The documentation is silent about PART of the technology.** For example, it covers `db`, but not Oracle.
     Add a separate row for this part in «Технологии проекта» (label `db-oracle`, decision `keep`).
     Migrate the rest.
2. Write a `G-<n>` row in map section 2: technology -> current state -> location and quantity -> replacement in PVATF -> documentation basis -> example project file.
   Use the passport label for the technology. Use the same label for all items of one technology.
   Give modules and file count for location and quantity. Use the **exact** names from the documentation for the replacement.
   Use `D-<tech>-<n>` for the documentation basis.
3. If the documentation does not identify a replacement or fully describe the process, first check «Документация молчит» below the DTO table.
   This includes unclear calls or additional configuration. If a row applies, use its decision. Do not create a question.
   If no row applies, follow the sources ladder in `references/sources-ladder.md`, section 4.
   Check framework sources, then the example project; the passport has their paths.
   Then put a question with options for the user in map section 6.
   Until there is an answer, put `НЕТ В ДОКЕ` in the replacement column. Do not select a replacement yourself.
4. Mark items already implemented on PVATF according to the documentation as `уже PVATF`. Do not migrate them.
5. **Legacy под удаление.** For each technology, write `L-<n>` rows in «Legacy под удаление» in map section 2.
   Include all old items that must disappear COMPLETELY after migration of the technology to PVATF:
   custom classes and wrappers, including wrappers for RestAssured, JDBC, and the Kafka client;
   base classes, utilities, helpers, custom assertion classes and assertions, comparators, and JSON parsers;
   custom filters, interceptors, and utilities for request and response logs (the framework logs calls itself, `MR-43`);
   all old project logs (see below), custom settings read code, and old connection settings files (see below);
   old packages, build dependencies and plugins, configurations, and resources.
   Do not write `L` rows for technologies with the decision `keep`.
   **Connection settings - the framework reads them.** The framework reads its own settings files and configures services (`MR-47`).
   For each technology, do the following. (a) In `CONNECTIONS.md`, fill in «Перенос в фрейм» in the technology section.
   List the files and keys the framework needs, from the answer to Run A question 3.
   For each key, give its value from «Сейчас в проекте».
   Transfer values as data to framework properties, where and as specified in the doc notes.
   Do not repeat the old project substitution method: profiles, `-D`, filtering, or file selection in code.
   That method was only necessary to find the values.
   If there are multiple test stands, the framework uses different property keys for them, as in the doc notes.
   Use separate keys for each test stand's values. Select the test stand as described in the documentation.
   If the table has no value for a framework key:
   1) Repeat the search in step 1a, points 4-6, with the key's words. Inspect the history:
      `git log --all -p -S "<слово>" -- '*.properties' '*.yml' '*.yaml' | head -60`;
   2) If you find it, add it to both tables.
   3) If you do not find it and the key is optional or has a default value in the doc notes,
      write `<ключ> - необязательный / по умолчанию <...>, D-...` in «Чего фрейму не хватает».
   4) If you do not find it, the key is mandatory, and the project uses its function, the value comes from outside.
      Find how it comes in (step 1a, point 3). Write `снаружи: <имя>`.
   5) If the project does not use its function, the key is not needed (question filter, check 3).
   Ask the user only if a mandatory value is still missing after points 1-5 and the project explicitly uses it.
   The question must also pass «Фильтр вопросов».
   (b) Create `L` rows for old code that reads settings and builds connections, and for old settings files.
   Find them:
   ```
   grep -rlE "ConfigFactory\.create|new Properties\(\)|ResourceBundle\.getBundle|System\.(getProperty|getenv)\(|@Value\(" --include=*.java --include=*.kt <src>
   find <src> -name "*Config*.java" -o -name "*Propert*.java" -o -name "*Settings*.java" | head -40
   ```
   Transfer values to framework settings files in the technology's `env` substep (phase 2).
   Remove the old settings reader code and files in its `cleanup` substep.
   **Custom configuration classes** (`DbConfig`, `KafkaConfig`, `ApiConfig`, the class with hosts)
   are not needed after migration. The framework does their work. Write an `L` row for each class:
   - If the class serves one technology, remove it in that technology's `cleanup`.
   - If the class serves multiple technologies, add the step «убрать из <Класс> поля и методы
     <технология>» to each technology's `cleanup`. Put the `L` row for the class in the last migration unit.
   Do not put framework configuration classes (`*EnvironmentConfiguration`, `*ServiceConfiguration`) in `L`.
   **Logging - always in `L`, technology `common`.** On the framework, logging uses one
   `simplelogger.properties` file in the test resources (the SLF4J simple logger). Nothing else is needed.
   Find all old items and write `L` rows for them:
   ```
   find . \( -name "logback*.xml" -o -name "log4j*.xml" -o -name "log4j*.properties" -o -name "logging.properties" \) -not -path "*/target/*" -not -path "*/build/*"
   grep -rnE "logback|log4j|slf4j-(log4j12|reload4j|jdk14)|jul-to-slf4j|jcl-over-slf4j" --include=pom.xml --include=*.gradle --include=*.gradle.kts --include=*.toml .
   grep -rlE "import (org\.apache\.logging\.log4j|org\.apache\.log4j|java\.util\.logging|ch\.qos\.logback)" --include=*.java --include=*.kt <src>
   ```
   Use «конфиг» and «зависимость» `L` rows for logger configurations and dependencies.
   Use «класс» rows for custom appenders, filters, and formatters.
   Put files from the third command in the `usage` substeps of their technologies.
   These files use a logger other than SLF4J. Add the step «убрать ручное
   логирование запросов и ответов; оставшиеся сообщения перевести на `org.slf4j.Logger`».
   **The `simplelogger.properties` file is mandatory.** Check if it exists:
   `find . -name simplelogger.properties -not -path "*/target/*" -not -path "*/build/*"`.
   If it does not exist, the `env` substep of technology `common` creates it in phase 2.
   Add the step «создать `<каталог ресурсов тестов>/simplelogger.properties`» to the card.
   Add the file contents EXACTLY, six lines:
   ```
   org.slf4j.simpleLogger.defaultLogLevel=INFO
   org.slf4j.simpleLogger.showShortLogName=true
   org.slf4j.simpleLogger.showDateTime=true
   org.slf4j.simpleLogger.dateTimeFormat=HH:mm:ss:SSS
   org.slf4j.simpleLogger.logFile=System.out

   #org.slf4j.simpleLogger.log.ru.sber.at=INFO
   ```
   If the file differs in doc notes `D-common-6` or the example project, use that version.
   **Logger build dependencies are mandatory.** Without them, nothing reads the file.
   In the same card step, add EXACTLY this to `pom.xml` inside `<dependencies>`.
   If there is a shared `<dependencyManagement>`, add it there too:
   ```xml
   <!-- Logger -->
   <dependency>
       <groupId>org.slf4j</groupId>
       <artifactId>slf4j-simple</artifactId>
       <version>${log.version}</version>
   </dependency>
   <dependency>
       <groupId>org.slf4j</groupId>
       <artifactId>slf4j-api</artifactId>
       <version>${log.version}</version>
   </dependency>
   ```
   Add the property `<log.version>2.0.16</log.version>` to `<properties>`.
   If the version differs in the example project or doc notes, use that version.
   For Gradle, use the same two dependencies `org.slf4j:slf4j-simple` and `org.slf4j:slf4j-api` with one version variable.
   If they already exist, do not duplicate them. Check only that both use the same version.
   If the project has multiple modules with tests, each module needs the file in its test resources.
   If the file already exists, add the step «проверить, что в нём задан `defaultLogLevel`» to the card.
   Do not overwrite its contents. Remove old logger configurations and dependencies in phase 4 (final cleanup),
   when the code no longer uses them.
   **Check the build in ALL locations where it stores dependencies.** Write an `L` row for each location:
   - Maven: `<dependency>` and `<plugin>` in each module's `pom.xml`; `<dependencyManagement>`
     and `<pluginManagement>` in the parent `pom.xml`; version properties in `<properties>`
     (such as `<restassured.version>`); `<exclusions>` written for the old library;
     `<profile>` profiles that include it;
   - Gradle: `dependencies` and `plugins` blocks in each module's `build.gradle(.kts)`;
     `gradle/libs.versions.toml` (rows in `[versions]`, `[libraries]`, `[bundles]`,
     `[plugins]`); `gradle.properties` (versions); `buildSrc/` and convention plugins;
     `ext { ... }` with versions; `settings.gradle(.kts)`;
   - old technology configurations and resources in `src/*/resources` (properties, yml, templates).
   Command to find all locations: `grep -rn "<artifactId или имя библиотеки>" --include=pom.xml
   --include=*.gradle --include=*.kts --include=*.toml --include=gradle.properties .`
   Principle: the framework and its implementation replace everything built on the old technology.
   Do not keep anything «на всякий случай» or «для совместимости».

6. **Technology target state.** For each `migrate` technology, write a `T-<tech>` block in map section 2.
   The template is in `references/map-template.md`. Describe how the technology code must look AFTER migration.
   Use only doc notes `doc-notes/<технология>.md` as the source: the test example from Run A question 5,
   configuration from question 3, and the matchers entry for checks.
   If information is missing, ask the agent: «как выглядит полный тест <технология> на фрейме от
   настройки до проверки». The block has four lists:
   - **Что будет:** State which classes and files remain or appear in the project and why.
     Use the documentation: framework configuration, service configuration, and test.
     In `T-common`, include a **base test class**. This class has only framework connection annotations:
     the framework extension and environment configuration, with names from `D-common-4`.
     Test classes inherit from it. Do not repeat framework annotations in each test.
     If the project already has a base test class, keep its name.
     Put its clients, helpers, and methods in `L` or in steps;
   - **Что вызывается и кем:** (a) The TEST calls steps and checks the result through `.should(...)`.
     List matchers with doc notes entry IDs. (b) STEPS call the framework.
     List exact names of framework mechanisms for actions with entry IDs.
     Always put actions needed by multiple tests or requiring preparation in steps.
     A single short framework call in one test body is permitted. Helper methods in the test class are not;
   - **Слой шагов:** State where action logic resides: requests, database queries, and Kafka reads.
     Give the step package and classes by domain. State how the documentation specifies their structure.
     See «Как работает Flow и ConfigurationService». If the doc notes lack this, ask the agent.
     For each step class, list its actions. If the project has no step classes, create them.
     Add them to «Что будет». **Step style `flow` in the passport:** the step layer consists of flow classes
     (entry `D-common-7`). For each flow class, list its scenario or domain.
     List the ready framework technology interfaces it connects (entry `D-common-8`) and what it takes from them.
     List its custom action and check methods and what it stores between steps.
     The test in «Что вызывается и кем» is a chain of FlowRunner steps. Each step calls one flow method;
   - **Как проект пользуется технологией сейчас:** In 1-3 lines, state what it calls, where, and how.
     Example: «вызывает заглушённые REST-эндпоинты Сбермок по адресу из
     `rest.properties`, ключ `sbermock.host`; заглушки включает API управления».
     After migration, the project uses the technology in the SAME way. Only the mechanism changes to the framework mechanism.
     Do not plan actions the framework cannot perform. Each action in «Что вызывается и кем» must be in the doc notes;
   - **Данные подключения:** Link to the technology section in `CONNECTIONS.md`.
     In one line, give the number of framework files and keys and state whether all values exist.
     Example: «`CONNECTIONS.md`, `## kafka`: 2 файла фрейма, 9 ключей, значения есть у всех».
     The executor takes values from there and never asks the user;
   - **Данные проекта, которые переезжают как данные:** Keep endpoint addresses and paths, request bodies,
     DTOs that build those bodies, SQL queries, topic names, and test data. Tests need these data.
     Put them where the documentation specifies, outside old classes. **RESPONSE DTOs are excluded:**
     the framework checks a response through `.should(...)` on a validatable object. A custom object is not needed;
   - **Чего НЕ будет:** List old intermediary classes for this technology by name from the inventory:
     custom clients, base classes, wrappers, helpers, and assertions. List response DTOs used only to compare fields with assertions.
     Remove them instead of migrating them. Also add `L` rows for them. To find response DTOs, run:
     `grep -rnE "\.as\([A-Z][A-Za-z0-9_]*\.class\)|readValue\(|fromJson\(" --include=*.java <src>` -
     the classes in these calls are response DTOs. Use only the table below for DTOs, models, Jackson, and JAXB.
     Do not ask the user about them.

   **DTO, Jackson, JAXB - decision table.**

   | What the project has | Decision (always this, not a question) |
   |---------------|-----------------------------------|
   | Response DTO or model: the response is parsed into an object (`.as(X.class)`, `readValue`, `fromJson`, `unmarshal`, `JacksonHelper.parse...`) to check fields | Remove it. The response is already in a framework validatable object. Call `.should(...)` on it with matchers for the field path. Deserialization for checks is not needed |
   | One response value is needed later in the scenario (an id for the next request, a token) | Get it with one call on the validatable object, as in the doc notes. A DTO is not needed |
   | DTO or model that builds the request or message BODY (including JAXB XML models) | Keep it as project data with Jackson and JAXB annotations. Pass the body to the framework request as shown in the doc notes |
   | One model for both the request body and response parsing | Keep it as the request body model. Remove response parsing into it. Use `.should(...)` for checks |
   | Custom Jackson or JAXB wrapper (`JacksonHelper`, `XmlUtils`, `JsonUtils`) | Remove response parsing methods and their calls. Keep methods that build request bodies or read test data files while they are in use. Remove an empty class |
   | The documentation has no JSON/XML deserialization into an object, no response body as a string, and no mention of Jackson or JAXB | This is not a documentation gap. The framework does not need this. Check the response through `.should(...)`. Do not ask a question |
   | No matcher found for the required field | Use a standard assertion (`MR-29`) on a value from the validatable object, not a DTO. Add a row to «Входящие» |

   **Документация молчит - decision table.** The framework does not have to describe every project library.
   A documentation silence is almost never a question. First find a row here.
   If a row applies, write its decision in the map (`G` and `L` rows, `T` block). Continue without an entry in section 6.

   | What the project has and the documentation does not describe | Decision (always this, not a question) |
   |----------------------------------------------|-----------------------------------|
   | General-purpose library, not a wrapper for a framework technology: Lombok, Apache Commons, Guava, Awaitility, test data generators and similar libraries | Keep it with its dependencies, plugins, and build settings (`annotationProcessorPaths` and similar settings). New code can use it. Do not rewrite it in «чистую Java» |
   | Mapper generator (MapStruct and similar tools) used only for response DTOs | Remove it with those DTOs (see the DTO table). Add `L` rows for mappers, dependencies, and plugins |
   | Driver or client for a specific database, broker, or protocol absent from the documentation (Oracle `ojdbc` when the documentation covers only PostgreSQL) | This part is `keep` (map rule 4). Keep the driver, dependency, and code as they are |
   | Custom report annotations and labels: Allure annotations from the project or an external jar (`@Team`, `@Regress`, `@AllureId`, `@Link`, `@LabelAnnotation`) | Keep them as they are. Do not change test markup. If labels disappear from the report after framework connection, review finds it. Do not ask in advance |
   | Test data file reads (JSON, XML, CSV) from resources, with no standard method in the documentation or section «в разработке» | Keep the custom file reads. Reduce the helper to file reads without response parsing. Add a row to «Входящие»: «вернуться, когда в доке появится штатный способ» |
   | Database result rows are mapped to DTOs (`RowMapper`, `BeanListHandler`, custom `ResultSet` mapper) to check fields | As with response DTOs, remove the mapping. Check with database matchers by column name from the doc notes. Get one value for a later scenario with one call from the doc notes |
   | Technology, module, or infrastructure that tests do not actually use (0 callers, 0 tests: Selenium wrapper without UI tests) | This is dead code. Add `L` rows. Remove it with its dependencies and configurations. Do not connect a framework module for it. A choice between modules is not needed |
   | Log level and logger settings | Always use `simplelogger.properties` (see the logging step above). Add `L` rows for Log4j, Logback, their configurations, and logger wrappers |
   | Multiple test stands (ИФТ, DEV...) | The framework uses different properties keys for test stands: value sets under a test stand name prefix, per the doc notes. Take each test stand's values from `CONNECTIONS.md` with its keys. Add `L` rows for old test stand selection: profiles, `-D`, file selection in code, `@BeforeAll`, and static fields |
   | Standard library key names (`ssl.keystore.location`, `ssl.truststore.password`, `security.protocol`, `sasl.*`, `bootstrap.servers`) are absent from framework documentation | These are standard client names (Kafka, JDBC). Write them as they are, with the prefix from the doc notes. Take values from `CONNECTIONS.md` |
   | The framework needs something absent from the project and unavailable from it (a service account token instead of login and password) | This is not a map question. Create the key with value `снаружи: <ИМЯ_ПЕРЕМЕННОЙ>`; derive the name from the key. Add `решить человеку: получить <что>` to «Входящие». If the documentation says whom to ask, include that information. Migration does not stop |
   | A documentation example does not cover the whole case | Follow the example. Use the project's current method for missing values, names, and data |

   If no row applies, follow the sources ladder (point 3 above), then «Фильтр вопросов».

   Ask the documentation about checks as described in `references/matchers.md`.
   It describes framework checks and the words to use in questions.
   Take matcher names for block `T` from the documentation answer, with doc notes entry IDs.
   In `T-common`, state that framework configuration classes (`ApiEnvironmentConfiguration` and the others)
   reside in the project's existing `config` package (`src/main/java` or `src/test/java`).
   If it does not exist, use a new `<базовый пакет>.config`. Give the exact path.
   **Target state gate.** The lists «Что будет», «Что вызывается и кем» and «Слой
   шагов» must contain EXACT names from the doc notes (class, method, matcher) with entry IDs.
   Entries such as «использовать сервис фрейма» and «проверять через matchers» without names are not a target state.
   If sources lack the names, follow the sources ladder (`references/sources-ladder.md`), up to a question for the user.
   Do not divide a technology with an incomplete target state into migration units.
   Distinction: an old class has DATA (what to call, send, and expect) and MECHANICS (how to call, parse, and compare).
   Keep the data. The framework replaces the mechanics completely.

**Mark technologies and do not do all work in one chat.** When a technology is complete,
its doc notes are written, and its `G`, `L`, and `T` entries are in the map, run
`python3 .gigacode/skills/migration-map/scripts/map.py tech-done <метка>`.
The script adds the label to «Этап 3 сделан для технологий» in section 0.
If you completed 4 technologies in this chat and the passport has more, stop and say:
«Откройте новый чат и напишите: `/orchestrator Продолжи миграцию`».
In the new chat, continue with the first technology absent from this line.

Check completeness. Each passport technology must be in «Этап 3 сделан для
технологий» and have a `migrate` or `keep` decision. Each top import package in `inventory/*.md`
that is not JDK or PVATF must be in a `G-<n>` row or in «остаётся как есть» with a reason.

**Close the stage with the script** (timeout 60 seconds):
```
python3 .gigacode/skills/migration-map/scripts/map.py done 3
```
- Exit code 0 and line `ОК: Этап 3 отмечен`: the stage is closed. If there is a `СТОП` line,
  tell the user its text and end the chat. The next stage is in a new chat.
- Exit code 1: the script lists missing items. Complete each item and run it again.
Do not set `[x]` and `map_stage` by editing the map. Use `map.py done 3`.
It marks the stage only when the gate passes.
The script also checks framework names in `G` rows against the doc notes and file paths in the last column.

**Size stop** - `map.py done 3` announces it with a `СТОП` line.

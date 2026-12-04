# PVATF framework documentation sections (request reference)

This is the table of contents for the framework documentation. It contains section names ONLY.
It does not describe how to use technologies, classes, dependencies or settings.
Get that information only from the documentation through an agent.

Use this list as follows:
1. **Documentation requests.** The section name is the most exact request text.
   Pass it to the agent in «Раздел документации».
2. **Technology labels.** Use labels from this list for project technologies.
   Do not invent a label if a suitable one exists.
3. **Framework support.** If the technology is absent from this list, the framework may not support it.
   This is NOT a final conclusion: the list may be outdated. Ask the documentation anyway.
   If the documentation has no information about the technology, decide `keep`.
   Do not migrate the technology. Keep its old implementation.

Write the section name in the request exactly as shown here.

## Technology anchor - first documentation request

Each framework technology has a service. The service name is the **anchor**.
Use only the anchor in the first documentation request for a technology.
The answer shows the words that the documentation uses (classes, methods, settings).
Use these words for subsequent questions.

| Label | Anchor | Source |
|-------|-------|-----------------|
| `rest` | `RestService` | from documentation |
| `db` | `DatabaseService` | from documentation |
| `kafka` | `KafkaService` | from documentation |
| `sbermock` | `SberMockService` | assumption from pattern |
| `grpc` | `GrpcService` | assumption from pattern |
| `graphql` | `GraphQlService` | assumption from pattern |
| `websocket` | `WebSocketService` | assumption from pattern |
| `openshift` | `OpenShiftService` | assumption from pattern |
| `ragas` | `RagasService` | from documentation |
| others | `<Название технологии>Service` | form from the pattern |


The anchor is a word FOR A REQUEST, not for code. «Предположение» can differ from the actual name.
If the anchor request returns little or incorrect information, this is normal.
The second anchor request (the section name) shows the actual service name.
Use only the name from the documentation answer in code.

## Basic concepts (label `common`)

| Documentation section | Content |
|---------------------|-------|
| Структура проекта | test project layers, packages, modules |
| Что такое Service? | framework services - the main building block |
| Работа с Environment | environment, run configuration |
| Как работает Flow и ConfigurationService | flow interfaces, configurations |
| Exceptions | framework exceptions |
| Logging | logs |
| Matchers and Conditions | checks and conditions |

## Framework services

| Label | Documentation section | Related project items |
|-------|---------------------|------------------------------|
| `fixtures` | Сервис для работы с Fixtures | data preparation and cleanup, before/after |
| `timeouts` | Сервис для работы с Таймаутами | waits, retries, Awaitility, sleep |
| `value` | ValueService | value substitution and generation |
| `rest` | Работа с Rest API | RestAssured, HTTP clients |
| `kafka` | Работа с Kafka | kafka-clients, producer/consumer |
| `db` | Работа с Базами Данных | JDBC, sql2o, SQL queries |
| `sup` | Работа с СУП-Параметрами | СУП parameters |
| `sbermock` | Работа с SberMock | mocks, stubs |
| `grpc` | Работа с gRPC | io.grpc |
| `sessions` | Работа с Сессиями | authorization, sessions, tokens |
| `audit` | Работа с Единым Аудитом | audit event checks |
| `openshift` | Работа с OpenShift и Kubernetes | pods, deployment, kubernetes-client |
| `opensearch` | Работа с OpenSearch/ElasticSearch | log and index search |
| `metrics` | Работа с хранилищем метрик Thanos/Victoria Metrics | metrics, monitoring |
| `journals` | Работа с Журналами ЕФС и ППРБ | ЕФС, ППРБ journals |
| `ui-selenide` | Работа с UI Selenide | Selenide, Selenium |
| `ui-playwright` | Работа с UI Playwright | Playwright |
| `websocket` | Работа с WebSocket | WebSocket |
| `appium-android` | Работа с Appium Android | mobile tests Android |
| `appium-ios` | Работа с Appium iOS | mobile tests iOS |
| `graphql` | Работа с GraphQL | GraphQL |
| `allure` | Работа с Allure2 | reports, steps, attachments |
| `invocation` | Работа с Invocation | call wrappers, retries |
| `testcontainers` | Работа с TestContainers | test containers |
| `dataconverter` | Работа с DataConverter | data conversion, JSON/XML |
| `datasource` | Работа с DataSource | test data sources, Stash |
| `abyss` | Работа с PVM-ABYSS | PVM-ABYSS |
| `toggler` | Работа с Toggler | feature-toggle |
| `launcher` | Работа с Launcher | ФП Launcher |
| `sbercms` | Работа с SberCMS | SberCMS |
| `scheduler` | Работа с TaskScheduler | task scheduler |
| `techbreak` | Работа с TechBreak | technical breaks |
| `history` | Работа с Историей Операций | operation history |
| `smartcare` | Работа с SmartCare | SmartCare |
| `ragas` | Работа с Ragas - тестирование агентов | AI agent tests |

## Test frameworks (label `runner`)

| Documentation section |
|---------------------|
| Работа с TestNG |
| Работа с Cucumber7 |
| Работа с Spring |
| Работа с Ванильной Java |
| Работа с Junit4 |
| Работа с Junit5 |

Select the section for the project test framework from the passport.

## Additional materials (label `common`)

| Documentation section |
|---------------------|
| Разметка автотестов (Allure-Annotations) |
| Пакетная разметка автотестов (Allure-Markup-Tool) |
| Настройка выгрузки в Jira на Gradle |
| Работа с Драфтами (проект-пример) |
| Библиотека Mockito для разработки Unit-тестов |
| Expectations |
| JsonEditor |
| Часто задаваемые вопросы |
| Типичные ошибки при сборке |

## Items absent from the list

Examples: OpenTelemetry, RabbitMQ and queues other than Kafka, file storage, email.
Apply point 3 above: ask the documentation. If there is no answer, use `keep`.

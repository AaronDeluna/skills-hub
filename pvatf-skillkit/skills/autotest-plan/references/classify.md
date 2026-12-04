# Classification of steps and constants (manual check)

This file is part of the skill `autotest-plan`. Open it only when step 5 or 6 of SKILL.md directs you here.
Change only the rows identified by `ПРОВЕРИТЬ:` (confidence LOW or UNKNOWN).

## Step type (column «Тип»)

Use the first match from the top, based on the action verb:

| Type | Indicator | Example |
|-----|---------|--------|
| `ASSERT` | проверить, убедиться, должен, содержит, совпадает | «Проверить код ответа 200» |
| `TEARDOWN_CLEANUP` | удалить созданное, очистить, закрыть сессию | «Удалить созданный заказ» |
| `NAVIGATION` | перейти, открыть страницу / раздел / экран | «Открыть раздел Платежи» |
| `AUTH_SESSION` | авторизоваться, войти, получить токен | «Войти под пользователем ADMIN» |
| `OPERATION` | отправить, выполнить, создать, изменить, нажать, ввести | «Отправить POST /orders» |
| `SETUP` | подготовить, настроить, сгенерировать данные | «Подготовить пользователя фикстурой» |
| `PRECONDITION` | состояние до теста из «Предусловий» | «Пользователь авторизован» |

## Group and technology (columns «Группа», «Технология», «Метка»)

Find a marker in the step action and data. If two markers belong to different groups, use the object of the check
(«Проверить на странице, что запись появилась в БД» -> `db`).

| Group | Technology | Label | Markers |
|--------|------------|-------|---------|
| `integration` | Работа с Rest API / gRPC / GraphQL / WebSocket | `rest` / `grpc` / `graphql` / `websocket` | POST, GET, эндпоинт, `/api/`, код ответа, JSONPath; gRPC; GraphQL; ws:// |
| `db` | Работа с Базами Данных / DataSource / OpenSearch/ElasticSearch | `db` / `db` / `opensearch` | SQL, SELECT, таблица, БД; DataSource; OpenSearch, Elastic |
| `kafka` | Работа с Kafka | `kafka` | Kafka, топик, продюсер, консьюмер |
| `ui` | Работа с UI Playwright / Работа с UI Selenide | `ui` | страница, кнопка, поле, клик, браузер |
| `mobile` | Работа с Appium Android / Работа с Appium iOS | `mobile` | Android, iOS, Appium, мобильное приложение |
| `logs_metrics` | Единый Аудит / Журналы ЕФС и ППРБ / PVM-ABYSS / метрики / СУП | `audit` / `journal` / `abyss` / `metrics` / `sup` | аудит; журнал, ЕФС, ППРБ; ABYSS; Thanos, Victoria, метрика; СУП |
| `tools` | Fixtures / Таймауты / TestContainers / SberMock / OpenShift / DataConverter / Toggler / Launcher | `fixtures` / `timeouts` / `testcontainers` / `sbermock` / `openshift` / `dataconverter` / `toggler` / `launcher` | по названию сервиса |
| `other` | ValueService / Работа с Сессиями / Работа с Invocation | `value` / `session` / `invocation` | сгенерировать значение; сессия, авторизован; Invocation |

If there are no markers, use the group of the adjacent step that checks or prepares the same thing.
In «Основание», write `как у шага <n>: <почему>`.
For the precondition «пользователь авторизован» without markers, use `other` / Работа с Сессиями / `session`.

## G steps (column «G» and section 3)

Start a new G when the group or technology changes, when a UI step goes to a new screen, and after 4 steps in one G.
Keep the check of a request result in the G of that request.
If you change the group of a step, move it to a matching G in section 3 (column «Шаги»).
Or add a new G row with status `todo` and reference `tech-<группа>.md` (`logs_metrics` -> `tech-logs-metrics.md`).

## Constants (section 4, column «Источник»)

| Value | Source | Form |
|----------|----------|-------|
| service address, host, login, password, token, topic name | `PROPERTIES_FILE` | `PROPERTIES_REF` |
| request path, response code, SQL, JSONPath, expected value, pattern | `TEST_CLASS_STATIC_FINAL` | `LOCAL_FIELD_REF` |
| request body, messages, data file | `TESTDATA_FILE_REF` | `FILE_NAME_REF` |
| value already in the project constants class | `GLOBAL_CONSTANTS_CLASS` | `CONSTANTS_FIELD_REF` |
| value from a project enumeration | `ENUM` | `ENUM_VALUE_REF` |

Generated values (`__traceId__`, «сгенерировать UUID») are variables, not constants (section 5).
UI button and field text is not a constant. It is a locator argument in the page class.

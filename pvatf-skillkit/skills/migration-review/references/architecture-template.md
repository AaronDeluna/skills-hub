# Architecture plan template

Path: `.gigacode/data/migration/ARCHITECTURE.md`.
This plan describes the project AFTER migration: packages, classes and class responsibilities.
`migration-map` creates it in Stage 4.
`migration-step` reads it before each migration unit.
Fill in only `<...>`. Do not change the headings or column names.

```markdown
# Архитектурный план · <имя проекта>

## 1. Слои и кто кого вызывает

Основание: <D-common-n>

| Слой | Пакет | Что в нём лежит | Кого может вызывать |
|------|-------|-----------------|---------------------|
| тесты | <пакет> | тест-классы: только сценарий | шаги |
| шаги | <пакет> | действия предметной области с `@Step`: собирают данные запроса, вызывают базовый слой, возвращают валидируемый объект | базовый слой технологии, данные |
| базовый слой технологии | <пакет> | один класс на технологию (`RestSteps`, `DbSteps`, `KafkaSteps`): общие операции - get/post/put/delete, выполнить SQL, отправить и прочитать сообщение; только здесь обращение к клиенту фрейма | сервисы фрейма |
| данные | <пакет> | эндпоинты, тела запросов, запросы SQL, тестовые данные | - |
| конфигурация | <...>.config | классы конфигурации фрейма | - |

## 2. Дерево пакетов после миграции

<корень исходников>
  <пакет>/            - <что лежит, 3-6 слов>
    <подпакет>/       - <...>

## 3. Классы

Одна строка - один класс. Тест-классы и классы данных поимённо не перечисляй: одна строка
на пакет («тест-классы пакета <...>: <n> файлов»).

| Класс | Пакет | Слой | Технология | За что отвечает (одно предложение) | Кто вызывает | Откуда | Юнит |
|-------|-------|------|------------|------------------------------------|--------------|--------|------|
| <Имя> | <пакет> | шаги | rest | <отправляет запросы к API заказов> | <тесты пакета ...> | новый / остаётся / вместо <СтарыйКласс> | <M-nnn, заполняется на Этапе 5> |

## 4. Чего в проекте не будет

Старые классы, которые исчезают, - в таблице «Legacy под удаление» карты (строки `L`).
Здесь - только общие запреты этого проекта: <например: нет базовых классов с клиентами и
методами запросов, нет классов Utils и Helper, нет своих классов проверок>

## 5. Добавлено по ходу миграции

Заполняет `migration-step`, когда в плане не нашлось класса с нужной ответственностью.

| Класс | Пакет | Слой | Технология | За что отвечает | Почему не подошёл ни один класс из раздела 3 | Юнит |
|-------|-------|------|------------|-----------------|----------------------------------------------|------|
```

## Rules for section 3

Check EVERY row against these rules before you write a class in the plan.

1. **One responsibility.** Write one sentence with one action verb in the «За что отвечает» column.
   If the sentence contains «и», «а также», «разное», «общие» or «вспомогательные», it describes two classes or an unnecessary class.
   Split or remove the class.
2. **No duplicates.** The plan has no two classes with identical or overlapping responsibilities.
   One action (a request to one API, a query to one table, or a message to one topic) belongs in ONE class.
   If you find an overlap, combine the classes into one.
3. **A class has a caller.** The «Кто вызывает» column is not empty.
   If no caller exists, the class is not needed. Do not plan it «на будущее».
   For a new steps class, list the current callers (technology consumers) in this column.
   In Stage 5, each caller gets a `usage` migration unit that moves it to this class.
4. **The name describes the class action.** Do not use `Utils`, `Helper`, `Common`, `Manager`,
   `Base...` or `Abstract...` for common code, or `...Wrapper` around a framework service.
   The base test class is an exception (see rule 8).
5. **One class - one technology.** A steps class works with one technology and one domain (orders API; customer tables).
   If a scenario needs two technologies, compose it in the test from steps of two classes.
   Do not compose it in an «всё сразу» class.
   A flow class is an exception (style `flow`, see below).
   It runs one scenario and can use more than one technology for that scenario.
6. **Do not use one class for everything.** If a technology has more than 15 actions or the class exceeds 500 lines, split it by domain.
   Do this in the plan before implementation.
7. **Do not create unnecessary classes.** Plan a new class only if the framework does not cover its responsibility.
   If the framework covers it, no class is necessary.
   Also check that no other class in the plan covers the responsibility.
8. **The plan always has a base test class.** This class has the framework connection annotations (framework extension and environment configuration).
   Test classes inherit it so that annotations do not repeat in each test.
   For other permitted and prohibited content, see `code-rules.md`, `MR-46`.
   Use one class per environment configuration.
   If the project already has a base test class, keep its name in the plan.
   Set «Откуда» to `остаётся`.
   Set «За что отвечает» to «подключает фрейм с конфигурацией
   <имя> для тестов».
   Move items that `MR-46` does not permit to steps or delete them.
   If no base test class exists, create a new `BaseTest` in the test root package.
   Do not put clients, request methods or checks in it.
9. **Match the target state.** Include each class from «Слой шагов» and «Что будет» in map `T` blocks in section 3.
   Do the reverse check too: section 3 must not have a technology class absent from its `T` block.
10. **Keep the layers free of unnecessary classes.** Each technology has exactly one base layer class.
   The plan has no facade classes that pass calls to another class, nested classes or «всё общее» classes (`...Common`, `...Helper`).
   If the project already has tens of methods with the same body, plan one base layer method.
   The same request with different paths is an example of these methods.
   Plan thin domain steps for those methods (`MR-49`).

## Если стиль шагов - flow (строка паспорта «Стиль шагов»)

Tests use the framework FlowRunner (exact names come only from record `D-common-7`).
The structure is as follows:

- **Test** - a chain of named steps: start the flow -> step «<название>» -> step
  «<название>» -> execute. Each step calls ONE flow class method. The test has no custom logic.
  Take step names from the old test (`@Step` text, comment «Шаг 1»).
  Do not change the step order.
- **Flow class** - the steps layer. It receives framework clients once, in the constructor.
  It contains action methods (send a request, query the DB, send to Kafka).
  It contains check methods (check the previous step result with `.should(...)`).
  It stores data for subsequent steps (a validatable response) in a field or as the documentation shows.

- **Compose the flow from parts.** The flow class implements the framework flow interface.
  It connects the necessary parts through `implements`:
  - Ready framework technology interfaces (REST, DB and others - list and methods in record `D-common-8`).
    These provide ready steps, including DB queries and requests from SQL templates.
    Do not repeat framework functions in custom code.
  - The project's custom attachable parts - a steps interface or class with logic for one domain («действия с API заказов»).
    Write the logic in these parts once. Each flow that needs this logic connects the part.
  In plan section 3, add a separate row for each custom attachable part.
  In the flow class «За что отвечает» column, list the parts it connects.

In plan section 1, write «флоу» for the «шаги» layer.
In section 3, write the scenario for each flow class in «За что отвечает»:
«ведёт сценарий создания заказа: запрос в API,
проверка записи в БД, проверка сообщения в Kafka».

To determine the necessary flows:

1. List the test scenarios: their steps and step order in test classes.
   Use 2-3 examples per test package. Do not read all tests.
2. **One flow - one group of scenarios from one domain** (orders, customers, payments).
   Тесты одного тест-класса обычно идут в один флоу.
   <!-- STE: not translated, reason: the frequency is not specified more precisely. -->
3. Do NOT create one flow for the whole project, a separate flow per test, or two flows with identical methods.
   Do NOT create a custom class that repeats ready framework steps.
   If two flows need the same action, move it to one attachable part (a custom interface or steps class).
   Both flows connect this part.
4. If a flow has more than 15 methods or exceeds 500 lines, split it by scenario.
5. Create a flow that uses more than one technology in the migration unit for the LAST technology.
   Apply the same rule to tests that use more than one technology.
6. You do not have to convert tests without steps (one request - one check) to a flow.
   A regular steps class is permitted for these tests. Record this in the plan.

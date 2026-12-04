# How to ask the documentation about checks (matchers)

The framework uses **matchers** for checks instead of asserts.
Only the documentation knows which matchers exist and their names (section «Matchers and Conditions»).
This file has NO method list. It describes checks and gives request words to find the necessary documentation.

**Words in this file are for a REQUEST, not for code.**
Use only the documentation agent answer in code and in «Таблицу подтверждений» (doc notes record `D-<tech>-<n>`).

## How framework checks work (you must understand this)

1. A framework operation returns a **validatable object**, not a «сырой» response:

   | Operation | Return value |
   |-------------|---------------|
   | REST request | `ValidatableResponseWrapper` |
   | SQL query | `ValidatableTable` (row - `ValidatableRow`, column - `ValidatableColumn`) |
   | Kafka read | `KafkaConsumerClient`, record - `ValidatableConsumerRecord` |
   | JSON (response body, cell, message, any string) | `ValidatableJson` |
   | XML | `ValidatableXml` |

2. A check is a call on the validatable object: `.should(...)` (hard, like a normal assert), `.shouldSoft(...)` (all checks, like soft assert), or `.shouldAny(...)` (at least one).
   Pass matchers to the call.
3. Matchers use **conditions** for flexible comparison (conditions for text, numbers, boolean and dates).
4. **You do not have to convert the response to a custom object to check it.**
   The request method returns the validatable object. The step or test calls `.should(...)` on it.
   Custom response DTOs, manual JSON parsing and `assertEquals` are not necessary (`MR-29`, `MR-41`).

## Как писать проверку - по шагам, без отступлений

Do this for EACH check you migrate. Do not invent a check method.
The framework already has the necessary features. Find a ready matcher and call it.

**Step 1. Write the check in words.** Use one line: what is checked and what it is compared with.
«поле `result.status` ответа равно `true`»; «ячейка `state` строки равна 3»; «в массиве
`result.items` 5 элементов»; «поле `result.date` ответа равно колонке `doc_date` из БД».

**Step 2. Identify the expected value type.** Use the table to choose a check:

| Expected value | Check (words for the request and doc notes) |
|--------------------|-----------------------------------------------|
| text | field value matcher + text condition (`TextConditions`) |
| number (`int`, `long`, `BigDecimal`) | field value matcher + number condition (`NumberConditions`) or «значение равно» matcher with a number |
| `true` / `false` | field value matcher + boolean condition (`BooleanConditions`) or «значение равно» with a boolean |
| date, time | field value matcher + date condition (`DateTimeConditions`) |
| «поля нет» / `null` | a separate absence or `null` matcher |
| array size, row count | collection size / table size matcher |
| the whole object or array | comparison with reference JSON or a collection matcher |
| response code, header | REST response matchers (`RestMatchers`) |
| DB row cell | row and table matchers (`DatabaseMatchers`) |

Do NOT check a number as text. Do NOT check a date as text. Do NOT check a boolean as text.
If you use `String.valueOf(...)` or `.toString()` to pass a number or date to a text condition, the matcher is incorrect.

**Step 3. Get the matcher name from doc notes** (`doc-notes/<технология>.md`).
If it is absent, ask the documentation agent using «Какими словами спрашивать» below.
The documentation always has a matcher for field equality, collection size, null, response code and table cell.
If you do not find one, reword the request. Do not write your own matcher.

**Step 4. Write ONE check call on the validatable object.** Put the matchers directly inside the call, separated by commas:
```java
response.toValidatableJson().shouldSoft(
        <matcher поля fileName>,
        <matcher поля state>,
        <matcher поля reportDate>);
```
Use `.should(...)` for one check or if the old code stopped at the first error.
Use `.shouldSoft(...)` if the old code checked multiple fields with `assertAll` or `SoftAssertions`.

**Step 5. Source of the expected value.** The expected value is ДАННЫЕ: a constant, a step parameter or a DB row value (`row.getCellValue("doc_date", ...)`).
Pass it to the matcher as the expected value.
Do not extract the actual value (the service response) manually.
The matcher checks it on the object that the request returned.
One exception: if neither the doc notes nor documentation has a field matcher, see `code-rules.md`, `MR-41`, «Matcher для нужного
поля не нашёлся» (standard assert and a line in «Входящие»).

## Запрещённые приёмы (видели в реальных миграциях - не повторяй)

Each item shows what is prohibited -> what is required. Example names help identify the technique in code.
Use names from doc notes in your code.

**1. Custom matcher wrapper.** A method returns a matcher and only calls a framework matcher inside:
```java
// НЕЛЬЗЯ
static ValidatableJsonMatcher jsonTextMatcher(String path, String expected, String message) {
    return JsonMatchers.haveJsonValue(path, TextConditions.equalToText(expected), message);
}
response.should(ReportServiceCommon.jsonTextMatcher("result.name", name, "Проверка name"));
// НУЖНО - matcher фрейма прямо в проверке
response.should(JsonMatchers.haveJsonValue("result.name", TextConditions.equalToText(name), "Проверка name"));
```
Sign: the method returns `...Matcher` or `...Condition` and has one body line,
`return <КлассФрейма>.<метод>(...)`. Delete this unnecessary method.
Callers use the framework matcher themselves.

**2. Custom matcher or condition class.** Never use `class X implements ValidatableJsonMatcher`,
`implements TextCondition`, `implements ...Matcher`, or an anonymous class with `check(...)` or `test(...)`.
The framework has conditions for text, numbers, dates and null.
If you cannot find the required condition (doc notes, agent, framework source `docs` folder), keep the standard JUnit assert (`MR-29`).
Add a line to «Входящие». Do not write a custom matcher. Do not ask a question.

**3. Matcher list and loop.**
```java
// НЕЛЬЗЯ
List<ValidatableJsonMatcher> matchers = new ArrayList<>();
for (int i = 0; i < rows.size(); i++) {
    matchers.add(jsonTextMatcher("result.items[" + i + "].name", rows.get(i).getCellValue("name", String.class), "..."));
}
response.shouldSoft(matchers.toArray(new ValidatableJsonMatcher[0]));
```
Do not collect matchers in a list, return lists from methods (`List<...Matcher> cardPageInfoMatchers(...)`), or add them in a loop.
First ask the documentation: «как проверить все элементы массива JSON» / «как сравнить массив JSON с
таблицей БД» / «как сравнить с эталонным JSON».
If the documentation gives no method, this is permitted (do not ask a question):
```java
// МОЖНО, если matcher для массива целиком нет
for (int i = 0; i < rows.size(); i++) {
    ValidatableRow row = rows.get(i);
    String item = "result.items[" + i + "]";
    response.shouldSoft(
            JsonMatchers.haveJsonValue(item + ".name", TextConditions.equalToText(row.getCellValue("name", String.class)), "name"),
            JsonMatchers.haveJsonValueEqualTo(item + ".count", row.getCellValue("count", Integer.class)));
}
```
Use one check call per element. Put matchers directly inside it, without a list or helpers.

**4. One condition for everything.** Checking all values as text
(`TextConditions.equalToText(String.valueOf(number))`) or with an expression string
(`evaluateJsonPathExpression("result.count == " + count)`) is НЕЛЬЗЯ.
Choose a matcher for the type (Step 2).
Use an expression string (`evaluate...Expression`) only for a condition that a field matcher cannot express (for example, «одно поле больше другого»).
For «поле равно значению», always use a field matcher.

**5. Read the response again and parse it manually.**
```java
// НЕЛЬЗЯ
String body = restService().getRestHistory().getLast().response().body();
JsonNode result = JacksonHelper.convertStringToJson(body).path("result");
assertEquals(row.getCellValue("state", Integer.class), intOrNull(result, "state"));
```
Do not take the response from request history, convert it to `JsonNode`, extract fields with `.path(...)`, `textOrNull`, `intOrNull`, `getJsonPath().get(...)`, and compare them.
The request step returns a validatable object. Check that object.

**6. Asserts instead of matchers.** Do not use `assertAll(...)`, `assertEquals`, `assertTrue`,
`assertNotNull`, custom `compareNumbers`, `assertDatesEqual`, `bigDecimalsEqual`,
`normalizeDateFraction` to compare a response or DB row. The framework has conditions for numbers and dates.

**7. Helper «достать значение».** Do not use methods `jsonTextValue`, `jsonNumber`, `jsonLong`,
`cellOf`, `dayOf`, `textOrNull` and similar methods to extract a response value for comparison (see item 5).
You can extract a value in 2 cases, both with the documented method and without a helper:
DATA for the next step (id for the next request), and the Step 5 exception (no field matcher, `MR-41`).

**8. `assertAll` around framework checks.** Framework matchers wrapped in `assertAll` lambdas are НЕЛЬЗЯ:
```java
// НЕЛЬЗЯ
assertAll("ШАГ 4. Блок debiting.requisites",
        () -> response.should(JsonMatchers.haveJsonValueEqualTo("debiting.requisites.type", "FL")),
        () -> response.should(JsonMatchers.haveJsonValueEqualTo("debiting.requisites.kpp", "0")));
// НУЖНО - несколько проверок сразу: один вызов .shouldSoft(...)
response.shouldSoft(
        JsonMatchers.haveJsonValueEqualTo("debiting.requisites.type", "FL"),
        JsonMatchers.haveJsonValueEqualTo("debiting.requisites.kpp", "0"));
// НУЖНО - если проверки должны быть отдельным шагом в отчёте: обычный шаг Allure
Allure.step("ШАГ 4. Блок debiting.requisites", () -> response.shouldSoft(
        JsonMatchers.haveJsonValueEqualTo("debiting.requisites.type", "FL"),
        JsonMatchers.haveJsonValueEqualTo("debiting.requisites.kpp", "0")));
```
Do not use `assertAll` around framework matchers, around steps or as a check group «заголовка».
For a check group, use `.shouldSoft(...)`.
For a named report step, use `Allure.step("<описание>", () -> ...)` (or a step method with `@Step`).
Use ordinary step and check calls inside it. The `assertAll` heading text becomes the step description.
Write standard asserts retained under `MR-29` (no matcher found) without `assertAll`, one after another.

**Before you finish a substep**, run the `MR-48` check command from `code-rules.md` on your files.
Any output line indicates one of the techniques above. Fix it.

## Какими словами спрашивать

Build a request from three parts: **section name** + **matcher class** + **what you check**.
The section name is «Matchers and Conditions». Select the class from the table:

| Что проверяет старый код | Ключевые слова для запроса |
|--------------------------|----------------------------|
| код ответа REST, заголовки, куки, тело ответа | `RestMatchers`, `ValidatableResponseWrapper`, REST matchers, статус, заголовок, тело |
| поля JSON, наличие ключа, значение по jsonPath, сравнение с эталонным JSON, JSON-схема, размер массива | `JsonMatchers`, `ValidatableJson`, JSON matchers, jsonPath, `toValidatableJson` |
| строки и ячейки таблицы БД, значение ячейки равно X, типизированное значение ячейки, количество строк, null в ячейке, JSON в ячейке | `DatabaseMatchers`, `ValidatableTable`, `ValidatableRow`, Table matchers, ячейка, колонка, cell value equal, typified cell value |
| сообщения Kafka: количество, ключ, значение, ожидание сообщения | `KafkaMatchers`, `KafkaConsumerClient`, `ValidatableConsumerRecord`, Kafka matchers, запись, ключ, значение |
| XML: значение по пути, сравнение, схема | `XmlMatchers`, `ValidatableXml`, XML matchers, xmlPath |
| сравнение текста: равно, содержит, начинается, регулярное выражение, пусто | `TextConditions`, Text conditions |
| сравнение чисел: больше, меньше, равно | `NumberConditions`, Number conditions |
| true / false | `BooleanConditions`, Boolean conditions |
| даты: равно, раньше, позже, в диапазоне | `DateTimeConditions`, DateTime conditions |
| несколько проверок, чтобы упали все сразу (soft assert, assertAll) | `shouldSoft`, мягкая проверка |
| своё сообщение об ошибке в проверке | `errorMessage`, кастомное сообщение matcher |

## Example questions for the documentation agent

Ask about a specific check in the migration unit file, not «какие есть matchers»:

| Old code | Question to the agent | Documentation section in the task |
|---------------|------------------|-------------------------------|
| `assertEquals(200, response.statusCode())` | «Каким matcher из RestMatchers проверить код ответа REST через .should()?» | Matchers and Conditions |
| `assertEquals("x", json.getString("a.b"))` | «Каким matcher из JsonMatchers проверить, что значение JSON по jsonPath равно строке?» | Matchers and Conditions |
| `assertTrue(list.size() > 0)` по массиву в JSON | «Каким matcher из JsonMatchers проверить размер коллекции в JSON по jsonPath с NumberConditions?» | Matchers and Conditions |
| `assertEquals(1, rows.size())` | «Каким matcher из DatabaseMatchers проверить количество строк ValidatableTable?» | Matchers and Conditions |
| `assertEquals("x", row.get("col"))` | «Каким matcher из DatabaseMatchers проверить значение ячейки ValidatableRow по имени колонки?» | Matchers and Conditions |
| ожидание сообщения в топике и проверка поля | «Каким matcher из KafkaMatchers дождаться записи в топике и проверить значение записи как JSON?» | Matchers and Conditions |
| ответ десериализуется в DTO и сравниваются поля | «Как из ValidatableResponseWrapper получить ValidatableJson и проверить поля тела ответа без десериализации в объект?» | Matchers and Conditions |
| `SoftAssertions` / `assertAll` | «Как выполнить несколько matchers так, чтобы были проверены все (shouldSoft)?» | Matchers and Conditions |

Request rules:
- Ask one question per check. Ask no more than 5 questions per agent run.
- Name the matcher class and validatable object from the table in the question.
  The vector database uses these words to find the necessary text.
- Ask about identical checks once. The answer is in doc notes; use it thereafter.
- If the documentation returns a matcher, use its exact name in code.
- If 8 wordings do not find a matcher, this is an exception to `MR-29`.
  Keep the standard assert. Add a record to «Входящие».

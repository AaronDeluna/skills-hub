# Code rules (MR)

These rules apply to `migration-step`, `autotest-gen` and `autotest-review`.
Test generation (`autotest-gen`) uses its own fixed set of numbers; `scripts/at_tools.py rules` lists them.

These rules describe HOW to write code. Get WHAT to write (framework classes and methods) only from MCP documentation.

**Do not read this whole file.** Each substep (migration unit) needs 5-15 rules.
Their numbers are in the card field «Правила подшага».
`scripts/unit.py rules` puts their text and «добавлено человеком» in `.gigacode/data/migration/tmp/rules-now.md`
(`references/work.md`, Step 5, item 1).

**Rules for each substep** are in the table in `references/substep-rules.md` (one for the whole kit).
If the card field «Правила подшага» is empty (an old map), `unit.py rules` gets the numbers from that table.

**Do not read the mechanical rules as text.** «Быстрая самопроверка grep-ом» finds them
(section below; `scripts/unit.py check` runs it) in Step 6 of each substep that changes code:
`MR-4`, `MR-5`, `MR-6`, `MR-14`, `MR-15`, `MR-17`, `MR-21`, `MR-22`, `MR-33`,
`MR-34`, `MR-35`, `MR-45`. If the script finds an item and the fix is unclear, find the rule by number (`grep -n "MR-<n> ·"`).
Read only that rule.

**The rules apply to the whole migration unit file, not only your lines.**
If you open a migration unit file and find a violation of `MR-33`, `MR-34`, `MR-35`, `MR-36`, `MR-41`, `MR-42`, `MR-43` or `MR-4`, fix it.
Fix it even if someone else wrote the line or the migration does not concern it.
Do not claim «не заметил» or «это было до меня».
Do not touch files OUTSIDE the migration unit. Record violations there in the map «Входящие».

Conflict priority: framework documentation > project code style (checkstyle, map passport)
> «добавлено человеком» below > `MR` rules below.

## Class structure

- **MR-1 · Class member order.** From top to bottom: constants (`static final`) -> static
  fields -> instance fields -> constructors -> public methods -> `protected` and
  package-private methods -> **private methods at the very end of the class**.
  A private method between public methods is a violation. Nested classes follow all methods.
  If the class already has a different established order and you add 1-2 methods, still put private methods last.
- **MR-2 · Private fields.** Make new fields `private` and `final` when possible.
  Do not expand existing member visibility without a need.
- **MR-3 · One class - one responsibility.** Do not add a new responsibility to the class under migration.
  Create a new class only if the card table «Файлы юнита» lists it.

## Imports and names

- **MR-4 · Use `import` for classes.** Do not write a class's full package name in code (`ru.sber.qa.x.Foo foo`).
  Add an import. An exception is a conflict between two identical names,
  for example `@ru.sber.qa.allure.system.System("<КЭ>")` in a file with `java.lang.System`
  (markup rules, section 2, item 5).
- **MR-5 · Clean imports.** Remove imports that are unused after migration.
  Do not add a wildcard import if the project does not use them.
- **MR-6 · No old imports.** After migration, a migration unit file must not retain imports that the card says to replace.
  The grep from «Критериев готовности» returns no results.
- **MR-28 · Do not change public methods in an `in-place` mode `core` migration unit.**
  Keep the core public method names, parameters, return types and exceptions. Change only the body.
  Otherwise the change breaks calling code outside your migration unit.
  The exception is a card marked «сигнатура меняется, вызывающие файлы включены».
- **MR-7 · Do not rename.** Keep class, method, test and package names unless the card steps specify a rename.
  MR-45 permits renaming a test method with `_`.
- **MR-8 · No custom code in the framework package.** Do not declare classes in `package ru.sber.qa...`.
  You can import `ru.sber.qa`. Do not declare custom code there.

## Test meaning

- **MR-9 · A test checks the same items as before.** Keep the same steps, checks, test data and report names/descriptions.
  Change the form, not the content.
- **MR-10 · Tests remain.** Do not delete tests, add `@Disabled`/`@Ignore` or `enabled = false`, or comment out a test body.
  The test count after migration must be >= the count before migration.
- **MR-11 · Do not weaken checks.** Do not remove asserts or replace an exact check with a weaker one.
  Do not wrap a check in `try/catch` with an empty `catch` to make the test pass.

## Framework use

- **MR-12 · Confirmed items only.** Each PVATF name in code is in the card «Таблице
  подтверждений». If it is absent from the table, do not write it.
- **MR-13 · Do not write what the framework already provides.** Do not create custom utilities, wrappers, base classes or waits if the documentation provides them.
  If the card says so, replace an old custom wrapper with a framework mechanism. Do not «адаптируй» it.
- **MR-14 · No `Thread.sleep`.** Use a framework wait mechanism from the documentation.
  If you do not find one, do not add `sleep`. Leave the item unchanged and defer it (`решить человеку` in «Входящие»).
- **MR-15 · No hardcoded values.** Do not put addresses, logins, passwords, timeouts or test stand names in code.
  Use the framework documentation configuration section to decide where they go.
  If existing hardcoded values have no card step, do not change them. Record them in «Входящие».
- **MR-15а · Use a constant only where it is needed.** Create a `static final` constant for:
  test case (TC) data (expected values, ids, bodies, endpoint paths - plan section «Константы»)
  and values used 2 or more times in the file.
  Write a header name or value, JSON path or check expression at the call if it occurs once.
  ```java
  // нельзя
  private static final String RESPONSE_FORMAT_HEADER = "Accept";
  private static final String OPERATION_STATUS_JSON_PATH = "code";
  spec.header(RESPONSE_FORMAT_HEADER, ACCEPT_HEADER_VALUE) ... haveBodyJsonValueEqualTo(OPERATION_STATUS_JSON_PATH, ...)
  // нужно
  spec.header("Accept", "*/*") ... haveBodyJsonValueEqualTo("code", expectedResultCode)
  ```
  Declare the expected test case (TC) value in the test class. Pass it to the step method as a parameter.
  The steps class has no `EXPECTED_*` constants.
  Name the constant for its meaning (`EXPECTED_STATUS_CODE`), not its value (`EXPECTED_STATUS_200`).
- **MR-16 · Dependencies come only from documentation.** Do not add a library or plugin absent from the framework documentation or card steps.
  Keep versions where the project keeps them (BOM, `dependencyManagement`, version catalog), not in the module.
  Get framework and perfeccionista version numbers from «Версии фрейма» in the map passport (tool `get_pvat_release_notes`).
  Do not use memory or old code.

- **MR-29 · Use framework matchers for checks; remove `Assertions`.**
  `references/matchers.md` describes the framework checks and words to ask the documentation about a matcher.
  Read it before changing checks. Get matcher names from the documentation answer (doc notes), not memory.
  In a `usage` migration unit, convert EVERY check in its files to framework matchers and conditions:
  `Assertions.*`, `assertEquals`/`assertTrue`/`assertThat`, AssertJ, Hamcrest,
  `SoftAssertions`/`assertAll` (-> `.shouldSoft(...)`), custom `assertXxx`/`checkXxx`, and manual JSON parsing for comparison.
  Check the same items as before (`MR-9`, `MR-11`). Transfer the old assert message to matcher parameter `errorMessage`.
  There is one exception: no matcher for the check is found in the documentation after 8 request wordings (see `references/matchers.md`).
  Keep the STANDARD assert (`Assertions` from JUnit/TestNG, AssertJ, Hamcrest).
  In map «Входящие», write the file, line and what you could not convert.
  In the substep «Сделано», write `исключение MR-29: <файл>:<строка>`.
  `unit.py check` uses that line to exclude the assert from findings. Never keep custom assert classes.
- **MR-48 · Use a ready framework matcher for a check, in steps, without custom constructs.**
  This is the most frequent migration error, so this rule is long.
  The order is in `references/matchers.md`, section «Как писать проверку»:
  (1) Write the check in words.
  (2) Determine the expected value type. Use the table to select the check.
  Numbers, dates, booleans, null, sizes and text use different conditions.
  (3) Get the matcher name from doc notes or the documentation agent.
  (4) Make one `.should(...)` / `.shouldSoft(...)` call on the validatable object.
  List matchers directly inside the call.
  (5) The expected value is data (constant, parameter, DB cell). Never extract the actual value manually.
  ЗАПРЕЩЕНО (each technique has an example in `references/matchers.md`, section «Запрещённые приёмы»):
  1. Custom wrapper methods that return a framework matcher (`jsonTextMatcher(...)`, `jsonNumberMatcher(...)`).
  2. Custom classes that implement framework matcher or condition interfaces.
  3. Matcher lists (`List<...Matcher>`), `matchers.add(...)` in a loop,
     `shouldSoft(matchers.toArray(...))`, or methods that return matcher lists.
  4. One condition for everything: a number, date or boolean with a text condition or expression string.
  5. Read the response again from request history (`getRestHistory().getLast()`), parse it into
     `JsonNode` (`JacksonHelper`, `.path(...)`), or use helpers `textOrNull` / `intOrNull`.
  6. `assertAll` / `assertEquals` / `assertTrue` or custom `compareNumbers` /
     `assertDatesEqual` next to a response or DB row.
  7. Helpers that extract a response value for later comparison.
  8. `assertAll` anywhere, including with lambdas `() -> response.should(...)` inside.
     Use `.shouldSoft(...)` for a group of checks.
     For a named report step, use `Allure.step("<описание>", () -> ...)` or a step method with `@Step`.
     Also write standard asserts retained under `MR-29` without `assertAll`, one after another.
  If the required matcher is absent from doc notes, the agent and framework source `docs` folder, keep the standard JUnit assert (`MR-29`).
  Add a line to «Входящие». Do not block the substep or ask a question.
  Do not work around this with custom code (wrapper, custom matcher).
  If no array matcher exists for array elements against DB rows, loop through the rows.
  In the loop, make one `.shouldSoft(...)` call with matchers for `[i]` directly inside it, without a list.
  The self-check is the `MR-48` command at the end of this file.
- **MR-41 · Do not convert a response to a DTO for checks.**
  A framework request returns a validatable object. Check it with `.should(...)`:
  ```java
  // нельзя: ответ -> свой объект -> ассерты по полям
  OrderDto order = response.as(OrderDto.class);
  Assertions.assertEquals("NEW", order.getStatus());
  Assertions.assertEquals(53, order.getCode());
  // нужно: метод, который делает запрос, возвращает валидируемый объект наверх,
  // а шаг или тест проверяет его
  createOrder(body)                       // возвращает ValidatableResponseWrapper
          .should(<matcher кода ответа>)
          .toValidatableJson()
          .should(<matcher поля status>, <matcher поля code>);
  ```
  This means:
  - A lower-level method (a REST, DB or Kafka request method) returns a framework validatable object, not a DTO, `String`, `Map` or old-library `Response`.
  - Do not create new response DTOs. Do not wrap the response in custom result classes.
  - After check conversion to matchers, delete an old response DTO used only for asserts if no caller uses it.
    Delete it in this migration unit if 0 references remain; otherwise delete it in `cleanup`.
  - If a response value is needed LATER in the scenario, extract it from the validatable object.
    An example is the created entity id for the next request.
    Use the documented method, not a DTO.
  Apply these decisions for DTOs, models, Jackson and JAXB. Do not ask a question:

  | Project item | Decision (always; do not ask) |
  |---------------|-----------------------------------|
  | Response DTO or model: parse a response into an object (`.as(X.class)`, `readValue`, `fromJson`, `unmarshal`, `JacksonHelper.parse...`) to check fields | Delete it. The response is already in a framework validatable object. Call `.should(...)` on it with matchers for field paths. Deserialization is not needed for checks. |
  | One response value is needed later in the scenario (id for the next request, token) | Extract it with one call on the validatable object, using the doc notes method. No DTO is needed. |
  | DTO or model used to build a request or message BODY (including JAXB XML models) | Keep it as project data with its Jackson and JAXB annotations. Pass the body to the framework request as shown in doc notes. |
  | The same model is used for the request body and response parsing | Keep it as a request body model. Remove response parsing into it. Use `.should(...)` for checks. |
  | Custom wrapper for Jackson or JAXB (`JacksonHelper`, `XmlUtils`, `JsonUtils`) | Delete response parsing methods and their calls. Keep methods that build request bodies or read test data files while they are used. Delete an empty class. |
  | Documentation has no JSON/XML object deserialization, response body as a string, or mention of Jackson or JAXB | This is not a documentation gap. The framework does not need these; check the response with `.should(...)`. Do not ask a question. |
  | Matcher для нужного поля не нашёлся | Use a standard assert (`MR-29`) on the value extracted from the validatable object, not a DTO. Add a line to «Входящие». |

  **Do not replace an assert mechanically. Examine the whole chain.**
  If an assert or check uses a manually extracted value (`dto.getStatus()`, `response.jsonPath().get(...)`,
  `row.getString(...)`, `record.value()`, custom `checkXxx(dto)`), do not replace only the `assertEquals` line with a similar one.
  Trace BACK from the assert. Answer three questions:
  1. Where does the value come from? If from a REST response, DB row or Kafka message, it checks the call result.
     The check belongs on the validatable object with `.should(...)`.
     If the test calculated it (sum, custom list length, flag), there is no framework check for it.
     Keep `Assertions` (`MR-29`).
  2. What is between the call and assert?
     Обычно это: метод делает запрос -> превращает
     ответ в DTO -> возвращает DTO -> геттер достаёт поле -> check-метод или ассерт
     сравнивает.
     <!-- STE: not translated, reason: the frequency is not specified more precisely. -->
     Everything between «сделал запрос» and «проверил» is unnecessary.
  3. Does another item need the value besides the check (id for the next request)?
     If yes, extract only that value from the validatable object with the documented method, without a DTO.
  Then rewrite the whole chain, not only its end.
  The request method returns the framework validatable object. Delete extraction, DTO mapping and the check method.
  Write the check with `.should(...)` and a matcher for the field (matcher from doc notes).
  Then check `grep -rn "<ИмяDto>" <src>`. If no references remain, delete the DTO class.
  If the file is outside the migration unit, add an item to «Входящие».
  If outside files call the DTO method and a change would break them, do not leave half the chain.
  Record the files that retain the old chain in «Входящие».
  Do not keep the DTO and getter while replacing `assertEquals(a, dto.getX())` with a string check.
  Do not extract a field into a variable and check that variable. Do not wrap the old check method in a new one.
  **Never keep a response DTO.** Each framework request returns a validatable object
  (REST - `ValidatableResponseWrapper`, body - `ValidatableJson` or `ValidatableXml`, DB -
  `ValidatableTable`/`ValidatableRow`, Kafka - record), and it always has `.should(...)`.
  A check without a DTO is always possible. This is not a question or exception.
  A typical old chain and its replacement:
  ```java
  // БЫЛО: запрос -> разбор в DTO -> DTO передаётся дальше -> геттеры -> ассерты
  SdcRequest sdcRequest = mapper.readValue(response.body(), SdcRequest.class);
  verifyDebitingRequisites(sdcRequest, idocDebtor);          // внутри assertEquals(..., sdcRequest.getDebiting()...getInn())
  // СТАЛО: шаг запроса возвращает валидируемый объект, его и передаём дальше
  ValidatableJson sdcRequest = SdcSteps.getSdcRequest(...);  // без DTO
  verifyDebitingRequisites(sdcRequest, idocDebtor);          // внутри sdcRequest.shouldSoft(<matchers по путям debiting.requisites.*>)
  ```
  - The method that returned the response DTO now returns a validatable object.
  - Methods that accepted a response DTO now accept a validatable object (or one value for the next request).
  - Each «геттер DTO -> ассерт» becomes a matcher for the field path (`debiting.requisites.inn`).
  - Convert all caller files that break when the type changes in the same substep.
    Add mechanical changes to the substep. For many changes, add a new `usage` substep immediately after it.
  - Delete the response DTO class when no references remain.
  A DTO that BUILDS THE REQUEST BODY is data. Keep it.
- **MR-44 · Step style `flow`: a test is a FlowRunner step chain; logic is in the flow class.**
  This applies only if the map passport says «Стиль шагов: flow».
  Get exact class and method names from doc notes record `D-common-7`. The structure is:
  ```java
  // тест: только названия шагов и вызовы методов флоу
  FlowRunner.flowRunnerFor(OrderFlow.class)
          .step("Создаём заказ", f -> f.createOrder(body))
          .step("Проверяем ответ", OrderFlow::validateResponse)
          .step("Проверяем запись в БД", OrderFlow::validateOrderRow)
          .run();

  // класс-флоу: клиенты фрейма, действия, проверки, состояние между шагами
  public class OrderFlow implements Flow, RestFlow, DataBaseFlow {
      private final RestClient restClient;
      private ValidatableResponseWrapper response;   // нужно следующим шагам
      ...
      public void createOrder(OrderRequest body) { response = restClient.post(...); }
      public void validateResponse() { response.should(<matchers>); }
  }
  ```
  - Rewrite an old test with steps (`@Step`, `Allure.step`, comments «Шаг 1») as a chain.
    Use one `.step(...)` per old step. Keep the step name and order.
  - Each step calls ONE flow method (method reference or short lambda with parameters).
    A lambda longer than 3 lines, or a condition or loop in it, is logic. Move it to a flow method.
  - In `flow` style, a flow action method can return nothing and store the validatable object in a field.
    A flow check method can contain the `.should(...)` check. This does not violate `MR-41` or `MR-42`.
    Do not create response DTOs.
  - **Compose the flow from ready parts.** First examine and call the framework technology interfaces connected with `implements`.
    Record `D-common-8` describes ready steps for DB, REST, requests from SQL templates and others.
    Do not write a custom method or class with the same function (custom «выполнить select», SQL file loading and parameter substitution).
  - Write logic needed by more than one flow once, in a custom attachable part.
    Use an interface or steps class from the architecture plan.
    The flows connect that part. Do not copy methods between flows.
  - A flow class runs one scenario and can use more than one technology. This does not violate `MR-38`.
    One flow for everything and one flow per test are violations.
  - The architecture plan defines each flow's responsibility. Do not create a flow «по ходу» if the plan has a suitable flow.
  If the passport style is `steps`, do not introduce FlowRunner. Write ordinary steps classes.
- **MR-43 · Do not log requests and responses manually; the framework logs them.**
  The framework logs each call and its response.
  These include REST requests and responses, DB queries and results, and Kafka message sends and reads.
  During migration, delete the old manual logs for these items. Do NOT migrate them:
  - Logger calls and `System.out.println` that print URL, method, headers, request or response body, or status code.
    This also applies to calls that print SQL text and result or a Kafka message.
  - Old-library logging filters and settings (`.log().all()`, `RequestLoggingFilter`, `ResponseLoggingFilter`, `.prettyPrint()`, `.peek()`), custom logging filters and interceptors.
  - Lines such as «Отправляем запрос...», «Получен ответ...», «Выполняем SQL...» around a framework call.
  If the logger field (`Logger log`, `@Slf4j`) is unused afterward, delete it and its imports.
  Do not add such logging in new code.
  **Configure logging in one place - file `simplelogger.properties`** in test resources (`src/test/resources/`).
  The framework logs through the SLF4J simple logger (`SimpleLogger`). The project needs no other logger.
  To change the level of detail, change the level in this file, not code. Typical file content:
  ```
  org.slf4j.simpleLogger.defaultLogLevel=INFO
  org.slf4j.simpleLogger.showShortLogName=true
  org.slf4j.simpleLogger.showDateTime=true
  org.slf4j.simpleLogger.dateTimeFormat=HH:mm:ss:SSS
  org.slf4j.simpleLogger.logFile=System.out

  #org.slf4j.simpleLogger.log.ru.sber.at=INFO
  ```
  The file is required in every migrated project. If absent, create it with this content in the migration unit specified by the card.
  The last line is a commented example of a level for one package.
  If the file in `doc-notes/common.md` or the example project differs, use that version.
  Set a package level with `org.slf4j.simpleLogger.log.<пакет>=<уровень>`.
  The SLF4J simple logger reads this file. The build requires two dependencies with the same version:
  `org.slf4j:slf4j-simple` and `org.slf4j:slf4j-api`, version `${log.version}`
  (property `<log.version>2.0.16</log.version>` in `<properties>`, unless the card specifies otherwise).
  If absent, add them in the same migration unit as the file.
  All other project logging is old and must be deleted in the migration units specified by the card:
  configurations `logback.xml`, `logback-test.xml`, `log4j.xml`, `log4j2.xml`,
  `log4j.properties`, `log4j2.properties`, `logging.properties`; logger dependencies and SLF4J bridges including
  (`logback-classic`, `logback-core`, `log4j-core`, `log4j-api`,
  `log4j-slf4j-impl`, `log4j-slf4j2-impl`, `slf4j-log4j12`, `slf4j-reload4j`, `jul-to-slf4j`);
  custom appenders, filters and log formatters.
  Do not add another logger's configuration or dependency to the project.
  If a scenario progress message remains, use only logger `org.slf4j.Logger` (or `@Slf4j`),
  not `org.apache.logging.log4j`, `java.util.logging` or `ch.qos.logback`.
  You can keep messages about items the framework cannot know: scenario progress and domain values («создан заказ <id>», «ждём смены статуса»).
  If unsure whether a line duplicates the framework log, delete it.
- **MR-42 · Keep the test class clean: do not put logic «снаружи» the test.**
  A class with `@Test` contains test methods, annotations, test data constants and setup and cleanup methods (`@BeforeEach`/`@AfterEach`).
  The test body reads as a scenario: prepare data -> perform an action -> check with `.should(...)`.
  **Do not put helper methods in the test class.** Do not use private or other non-test methods that:
  - send requests or access DB or Kafka (`postExecutionReport(...)`, `selectXxx(...)`, `queryTable(...)`);
  - read files and build requests (`loadSqlFile`, `Files.readString`, `replaceSqlPlaceholders`), or select a schema or alias conditionally (`if ... return "..."`);
  - map a response or table row to an object (`toXxxRow(...)`, `cellValue(...)`, groups of `dto.setXxx(...)`), or serialize (`JacksonHelper`, `ObjectMapper`).
  This logic belongs in technology or domain steps classes (layer and package from target state `T-common`, `T-<tech>`).
  A steps class uses a framework service and provides action methods: «сделать запрос в
  API», «отправить в Kafka», «выбрать из БД».
  A step method returns a framework validatable object (`MR-41`). The test checks it.
  **A direct framework call IN THE test method BODY is permitted** for a short one-time action for this test.
  It must be one service call and a check through `.should(...)`, with no suitable step available.
  This is not a violation.
  If a second test needs the same action, move it to a steps class, not a private test method.
  Do the same if the call needs preparation (file read, SQL construction, mapping, branching).
  Move logic as follows:
  1. If the step method already exists in a steps class, call it from the test.
  2. If the steps class exists but the method does not, add the method there.
     The file must be in the card or «добавлен по
     ходу» for a mechanical change.
  3. If no steps class exists and the card does not list one, do NOT put logic in private test methods «временно».
     Create a steps class from the architecture plan (rule «один
     незапланированный класс за подшаг» - `references/work.md`, Step 5, item 2).
     Alternatively, in a `tech` migration unit, add a `core` substep that creates it. Execute it immediately.
     Do not ask a question.
  Keep identical helper logic (load SQL from a file, substitute parameters) in ONE place. Do not copy it to each test class.
- **MR-30 · Access the framework directly, without an intermediate layer.**
  Access framework mechanisms as the documentation shows: through the base technology layer (`MR-49`), not an intermediate class.
  Do not wrap a framework client or service in your own `RestHelper`, `ApiClient`, `DbUtils`, `KafkaHelper`, base class or static utility «чтобы было как раньше».
  Distinguish these:
  - **Intermediate layer (prohibited):** a generic method that repeats the framework -
    `RestHelper.post(url, body)`, `DbUtils.select(sql)`, `KafkaHelper.send(topic, msg)`.
  - **Step (required):** a method with a domain action name -
    `postExecutionReport(body, headers)`, `selectExecutionReportConfig()`.
    It calls the framework directly and returns a validatable object.
    Steps belong in steps classes, not private methods in a test class (`MR-42`).
  **The base technology layer is not an intermediate layer** (`MR-49`).
  It is one class per technology in the architecture plan, with common operations (`get`/`post`/`put`/`delete`, execute SQL).
  Each operation returns a framework validatable object.
  An intermediate layer is a second class over it, a class with old library signatures, or a class that hides the framework.
  Remove old intermediate classes in `cleanup`.
  The only exception is an `in-place` mode `core` migration unit: the old core class temporarily keeps its old public methods (see `MR-23`).
- **MR-49 · Use exactly the layers in the architecture plan. No delegates, facades or nested classes.**
  Arrange code in layers. Each layer has its own role:

  | Layer | Contents | Calls |
  |------|-----------|---------------|
  | tests | scenario: data, step calls, `.should(...)` checks | steps |
  | domain steps (`OrderSteps`, `ReportSteps`) | domain actions with `@Step`: build body and headers, call base layer, return a validatable object | base technology layer, data |
  | base technology layer (`RestSteps`, `DbSteps`, `KafkaSteps` - one class per technology) | common technology operations: `get` / `post` / `put` / `delete` with parameters (path, body, headers, request settings), execute SQL from a file, send and read a message. The framework client call is assembled here; steps and tests do not repeat it | framework |
  | data | endpoints, request bodies, SQL files, constants | - |

  A one-time framework call in the test body (`MR-42`) also uses the base layer if the operation exists there.
  With step style `flow` (`MR-44`), flow classes form the steps layer.
  Ready framework technology interfaces (`RestFlow`, `DataBaseFlow` - from `D-common-8`) and custom attachable parts serve as the base layer.
  The prohibitions below also apply.

  Prohibited techniques:
  1. **Facade with delegation.** A method only calls the same method of another class with the same parameters:
     ```java
     // НЕЛЬЗЯ
     public static ValidatableJson postJournalDetailed(String body, Map<String, String> headers) {
         return ReportServiceIdocJrnSteps.postJournalDetailed(body, headers);
     }
     ```
     If you split a large class, move callers to the new class. Do not leave the old one as a «тонким фасадом».
     Include caller files outside the card in the substep or add an item to «Входящие».
     Never write a facade.
  2. **Nested classes.** Do not use `static class`, an inner class, a holder class
     (`JournalExpectations`) or an anonymous class inside a steps class.
     A static `Builder` in a data class under `MR-34` is the exception.
     If you need a data structure, use a data layer class from the plan.
  3. **Twin methods.** Do not use two or more methods with identical bodies that differ only in path, table, SQL file or header.
     Put the common part (request assembly, settings, client call, response code check) in ONE parameterized base layer method.
     A domain step calls it in one or two lines.
  4. **«всё общее» class.** Do not use `...Common`, `...Helper`, `...Utils` for constants, service access, matcher wrappers and helpers.
     Put each item in its layer.
  5. **Division «на всякий случай».** Create new steps classes only if the plan lists them (`ARCHITECTURE.md`).
     Split a large class according to the plan, not into 10 classes at your discretion.
  6. **Layer chains.** Test -> step -> base layer -> framework.
     A step does not call a step of another class for the same request. The base layer does not call steps.
- **MR-50 · The data layer contains simple classes and files, without custom mechanics.**
  Data is WHAT we send and WHAT we expect: endpoints, request bodies, SQL files, test values.
  The architecture plan «данные» layer specifies their location. Their form:

  | Item | Storage | Prohibited |
  |-----|--------------|--------|
  | endpoints (paths) | `static final String` constants in the domain steps class, or one endpoint class per service if already in the project | endpoint enum with methods, path builder, «реестр» class with logic |
  | request body | body DTO/model (with builder, `MR-34`) or JSON/XML resource file - as in the project | body factory, `...Factory`/`...Generator` class with branches, body inheritance for «общих полей» |
  | SQL | resource `.sql` file or constant - as before; execution by the base technology layer | custom SQL loader and template engine if the framework has one (`D-common-8`) |
  | test values | constants in the test class or a domain test data class | «держатели» classes inside steps (`MR-49`, item 2), `Map` «поле -> значение» for checks (`MR-48`) |

  A data class contains only fields, constants and a builder.
  It has no methods with logic (requests, checks, reading settings, test stand branches).
  Do not create custom data classes absent from the plan. Move existing project data as is (`MR-32`).
- **MR-31 · Do not touch `keep` technologies.**
  Do not migrate or delete code, dependencies or configurations for a technology marked `keep` in the map passport.
  An `arch` migration unit is the exception; follow the card steps exactly.
- **MR-51 · Markup uses only cascading annotations.**
  The `markup` migration unit applies allure-annotations exactly as `references/markup-rules.md` specifies.
  Use the values from passport line «Разметка»: above the base class for a common value; above the test class for its own value.
  If an annotation already exists, do not duplicate it lower in the hierarchy.
  Do not change test logic, steps or checks. Do not change `@DisplayName`, `@Zephyr` or other annotations with a test case (TC) key.
  Copy the key from them only into `@TmsLink` (markup rules section 2а). Do not invent other markup annotations.
  Get annotation names from `references/markup-rules.md`, not doc notes. This is an exception to `MR-12`.
- **MR-52 · A data file is a classpath resource, not a path from the project root.**
  Read a request body, SQL or template from `src/test/resources` as a resource.
  Use the method in doc notes (resource file reading record) or a class loader. The path starts at the resource root.
  The path `src/test/resources/...` in code works only when the test runs from the project root.
  - do not: `Files.readString(Path.of("src/test/resources/testdata/6-body.json"))` ->
    do: Use resource `testdata/6-body.json` with the doc notes method, for example
    `getClass().getClassLoader().getResourceAsStream("testdata/6-body.json")`.
- **MR-53 · Use the time tolerance from the test case (TC), not a minute string.**
  If the test case (TC) says «время создания (±1
  минута)», check that the value is in `время запроса ± допуск`.
  If the test case (TC) has no tolerance, use 1 minute.
  Get the range matcher from doc notes (question to `pvatf-docs`: «каким matcher
  проверить, что дата-время в диапазоне»).
  - do not: `haveCellValueContains("DATE_CR", callTime.format(ofPattern("yyyy-MM-dd HH:mm")))` -
    request at 12:00:59, record at 12:01:00 -> test fails -> do: Check the range
    `callTime.minusMinutes(1)` ... `callTime.plusMinutes(1)` with a framework matcher.

## How to write code (strict rules, no exceptions by preference)

- **MR-33 · Do not use `var`. Use explicit types only.** Do not use it in local variables,
  `for`, `try` or lambdas. Write the full type:
  ```java
  // нельзя
  var entity = new EridProductExecEntity();
  for (var entry : headers.entrySet()) { ... }
  // нужно
  EridProductExecEntity entity = ...;
  for (Map.Entry<String, String> entry : headers.entrySet()) { ... }
  ```
  If you do not know the type, check the method signature on the right or in the documentation.
  Do not use `var`. If a migration unit file already has `var`, replace it with an explicit type.
- **MR-34 · Create an object with multiple fields with a builder, not a group of setters.**
  Do not use `new Foo()` followed by 4 or more `foo.setXxx(...)` calls.
  ```java
  // нельзя
  EridProductExecEntity entity = new EridProductExecEntity();
  entity.setId(...);
  entity.setProductId(...);
  entity.setDebtorId(...);
  // ... ещё 25 строк
  return entity;
  // нужно
  return EridProductExecEntity.builder()
          .id(...)
          .productId(...)
          .debtorId(...)
          .build();
  ```
  If the class already has a builder, use it.
  If a project class has no builder, add one.
  If the project has Lombok (grep `lombok` in build files), add `@Builder` to the class.
  Otherwise, add a static nested `Builder` class with field methods and `build()`.
  Add the class file to the card with `добавлен по ходу`.
  If a library class has no builder, keep the setters. This is not a violation.
- **MR-35 · Get a framework service in ONE place in the class, not in each method.**
  Do not repeat `Environment.getForCurrentThread().getService(...)` in each method:
  ```java
  // нельзя: одна и та же цепочка в каждом методе
  private void sendToKafka(...) {
      KafkaProducerClient producer = Environment.getForCurrentThread()
              .getService(KafkaService.class).producerClient(KAFKA_ALIAS);
      ...
  }
  private ConsumerRecord<String, String> receiveFromKafka(...) {
      KafkaConsumerClient<String, String> consumer = Environment.getForCurrentThread()
              .getService(KafkaService.class).consumerClient(KAFKA_ALIAS, ...);
      ...
  }
  // нужно: получение сервиса - один приватный метод, остальные вызывают его
  private KafkaService kafkaService() {
      return Environment.getForCurrentThread().getService(KafkaService.class);
  }
  ```
  Put one private method per service (`kafkaService()`, `restService()`, `databaseService()`) at the end of the class (`MR-1`).
  If test class documentation shows another way to get the service once (field, method parameter), follow it.
  Do not put the `getForCurrentThread()` result in a `static` field. The environment is bound to a thread.
  Clients with DIFFERENT connection aliases (`producerClient(ALIAS_A)` and `producerClient(ALIAS_B)`) are different clients.
  You can get them in different places, but get the service through the same single method.
  This private method is not a wrapper and does not violate `MR-30`.
  Do not create a separate helper class for it.
- **MR-46 · Put framework annotations once, on the base test class.**
  Framework connection annotations are identical for all tests with one environment configuration.
  Put them on the base test class, not on each test class. Tests inherit from it:
  ```java
  @ExtendWith(PerfeccionistaExtension.class)
  @SetEnvironmentConfiguration(ApiEnvironmentConfiguration.class)
  public class BaseTest {
  }

  public class OrderTests extends BaseTest {   // аннотаций фрейма на самом тесте нет
      @Test
      void whenOrderCreatedExpectStatusNew() { ... }
  }
  ```
  (Get the exact annotations from doc notes `doc-notes/common.md`.)
  - **This base class is correct and required.** The ban on «базовые классы» (`MR-25`, `MR-30`) concerns a different class.
    That class has clients and methods, and tests inherit from it for access to them.
  - A base test class can contain framework and test framework annotations (extensions, environment configuration, common tags).
    It can contain constants common to all tests and shared `@BeforeAll`/`@BeforeEach`/`@AfterEach`, if ALL subclasses need them.
  - A base test class cannot contain framework clients and services in fields, request methods, check methods, file reads or «для удобства» helpers.
    These belong in steps classes.
  - Use one base test class per environment configuration (one for API tests, another for UI tests).
    See the architecture plan for the class in the project. Do not create a second class for the same configuration.
  - If the project already has a base test class (`TestBase`, `BaseTest`), use it.
    Keep its name, remove old clients and helpers, and keep framework annotations.
  - If you write or rewrite a test class, make it inherit from the base class. Remove framework annotations from the test class.
    If no base class exists in the project, card or plan, add an item to «Входящие».
    For now, put annotations on the test class.
- **MR-47 · The framework reads connection settings. Do not migrate old configuration reads.**
  The framework has its own settings files (`*.properties` in test resources: a common framework file and technology files for DB, Kafka and stubs).
  The framework finds and reads them. It uses them to configure services: address, login, DB alias, Kafka brokers and topics, and timeouts.
  During migration:
  - Move values from old configurations (addresses, aliases, topics, credentials, timeouts) to framework settings files.
    Get file and key names only from technology doc notes (question 3 «как настроить»). Do not invent them.
    Put only framework keys (`scanPackages`, `attachment.dir`, `session.*`) in `perfeccionista.properties`.
    Put custom project parameters (custom service host, login) in a separate settings file and custom configuration class.
    Put the test stand in the test stand selection file (`app.properties`). Never put a session token (sid) in settings.
  - Do NOT migrate old settings read CODE. Delete custom `ConfigReader`, `PropertyReader`, `PropertiesLoader`, Owner interfaces (`ConfigFactory.create`),
    `new Properties().load(...)`, `ResourceBundle`, `System.getProperty` / `System.getenv` for an address or login,
    `@Value`, and settings holder classes (`KafkaConfig`, `DbConfig`, `Endpoints` with hosts).
  - Do not assemble a connection manually. Do not use custom `Properties` for a Kafka client
    (`bootstrap.servers`, serializers, SSL), a custom JDBC string, `DataSource` or base URL in code.
    Get the client from the framework service by alias. The framework does the rest with its settings.
  - Delete old settings files after their values are moved (lines `L`).
  - Do not create a «переходник» that reads old configuration and supplies values to the framework.
  **Custom project configuration classes are not needed after migration.** A class that stores or supplies connection settings
  (`DbConfig`, `DatabaseProperties`, `KafkaConfig`, `ApiConfig`, `Endpoints` with hosts, `TestConfig` with url/login/password)
  did what the framework now does with its settings files. Apply these rules:
  - After a technology is migrated, nothing must read its part of the class.
    Remove calls to it from migration unit files. Get the framework service by alias and the address from framework settings.
  - If the class served one technology, delete it in that technology's `cleanup`.
  - If the class serves multiple technologies, remove it in parts. In each technology unit, remove its fields and methods.
    When the class is empty, delete it. Start cleanup before migration ends. Do not keep it «на всякий случай».
  - If the class has connection settings and custom project parameters (test data), remove connections.
    Move parameters as the documentation shows. Then delete the class.
  - Do not confuse it with FRAMEWORK configuration classes (`*EnvironmentConfiguration`, `*ServiceConfiguration` from documentation, package `config`, `MR-36`).
    These are required and remain. A framework class describes connected services and follows documentation.
    A custom class stores values (address, login, alias) or reads them from a file.
  Before deletion, check `grep -rn "<ИмяКласса>" <src>`. No references must remain.
  If references remain in files outside the unit, do not delete the class. Record it in «Входящие».
  Custom project parameters unrelated to connections (test data, identifiers) remain.
  Store and get them as the documentation shows (ask the agent: «как получить свой параметр проекта из
  настроек, ConfigurationService»). Do not use a custom reader.
- **MR-36 · Framework configuration classes are in the `config` package.**
  Put `ApiEnvironmentConfiguration` and all other framework configuration classes in `config`.
  These include `*EnvironmentConfiguration`, `*ServiceConfiguration` and `*Configuration` for framework services.
  If the project has a `config` package in `src/main/java` or `src/test/java`, use it:
  `find . -type d -name config -path "*src*" | grep -v
  "/target/\|/build/"`.
  Otherwise, create `<базовый пакет проекта>.config` where the documentation specifies configuration.
  If the documentation does not specify a location, use `src/main/java`.
  Do not put configuration at the root of `src/main/java` without a package, next to tests, or in `utils`/`helpers`.
  Do not spread it across multiple packages. If a unit file has a framework configuration class outside `config`, move it.

## Readability (standard Java conventions: simple, clear, one task)

- **MR-37 · A method does one task and fits on a screen.** Use at most 40 lines and 3 nesting levels (`if`/`for`/`try` inside each other).
  If longer or deeper, extract parts into private methods of the same class with clear names.
  Do not mix sending, waiting, parsing and checking in one method if they read as separate steps.
- **MR-38 · A class does one task.** Do not put different technologies (REST, DB, Kafka) in one class.
  Do not create `Utils`/`Helper`/`Common` classes with unrelated methods. Do not make a class longer than 500 lines.
  Do not write new code this way. Do not split an existing class like this in the migration unit.
  This is work for an `arch` unit. Record it in «Входящие».
- **MR-39 · No duplicates or dead code.** If the same block of 5 or more lines occurs in two places, extract a private method.
  Delete unused private methods, fields, parameters and variables.
- **MR-40 · Names identify the item.** Do not use `tmp`, `data1`, `obj` or single-letter names (except a loop counter).
  Name a method for what it does.
- **MR-45 · Use Java naming conventions, without underscores.** This is Java, not JavaScript or Python.
  Use English words for names. Do not transliterate Russian words.
  Do not use `PprbDepozitarnyyOtchetVypiska1906Test`, `proverkaStatusa()`. Use `Depoefs1906Test`, `checkStatus()`:
  | Item | Form | Correct | Incorrect |
  |-----|------------|-----------|-------------|
  | method (including test method) | lowercase first letter, uppercase first letter of each following word | `createOrder`, `whenOrderCreatedExpectStatusNew` | `create_order`, `Create_Order`, `when_order_created_expect_status_new`, `test_create_order` |
  | variable, parameter, field | same, lowercase first letter | `orderId`, `responseWrapper` | `order_id`, `response_wrapper`, `OrderId` |
  | class, interface, enum | uppercase first letter of each word | `OrderFlow`, `OrderRequest` | `order_flow`, `Order_Flow`, `orderFlow` |
  | constant (`static final`) | uppercase letters, words separated by `_` | `DEFAULT_TIMEOUT` | `defaultTimeout`, `Default_Timeout` |
  | package | lowercase letters, no `_` | `ru.sber.qa.orders` | `ru.sber.qa.order_steps` |
  An underscore is permitted ONLY in constants. This rule applies to everything you create or rewrite in the unit, including test method names.
  Apply it even if old project code used a different form. Do not rename an unchanged test method.
  If you rename a method, update all its calls (`grep -rn "<старое имя>(" <src>`).

## Quick self-check with grep (run on unit files in Step 6)

```
grep -nE "(^|[^A-Za-z0-9_])var +[A-Za-z_][A-Za-z0-9_]* *(=|:)" <файлы юнита>          # MR-33: должно быть пусто
grep -cE "\.set[A-Z][A-Za-z0-9]*\(" <файл>                                          # MR-34: 4 и больше подряд на один объект - переделай на билдер
grep -c "getForCurrentThread()" <файл>                                               # MR-35: больше, чем разных сервисов в файле, - вынеси в один метод
grep -nE "Assertions\.|assert(Equals|True|False|NotNull|Null|That|All)\(|SoftAssertions" <файлы юнита>   # MR-29: в usage-юните каждая строка либо заменена, либо записана во «Входящие»
grep -nE "\.as\([A-Z][A-Za-z0-9_]*\.class\)|readValue\(|fromJson\(|\.getObject\(|\.extract\(\)" <файлы юнита>   # MR-41: ответ превращают в объект - замени на проверку через .should(), если это ради проверки
grep -nE "^[^/*]*[^A-Za-z0-9_.\"](org|com|ru|io|java)\.[a-z0-9_]+\.[a-z0-9_.]+\.[A-Z]" <файлы юнита> | grep -v "^[0-9]*:\(import\|package\)" | grep -v "@ru.sber.qa.allure.system.System"   # MR-4: полное имя класса в коде
grep -nE "\b(log|logger|LOG|LOGGER)\.(info|debug|trace|warn|error)\(|System\.(out|err)\.print|\.log\(\)\.(all|body|headers|ifValidationFails)|(Request|Response)LoggingFilter|\.prettyPrint\(|\.prettyPeek\(|\.peek\(" <файлы юнита>   # MR-43: строка логирует запрос, ответ, SQL или сообщение - удали; остаётся только сообщение о ходе сценария
```
Check `MR-48` (custom constructs around checks). Rewrite each output line:
```
grep -nE "implements [A-Za-z.]*(Matcher|Condition)\b|List<[A-Za-z.]*Matcher>|matchers\.add\(|\.toArray\(new [A-Za-z.]*Matcher|static [A-Za-z.<>]*(Matcher|Condition) [a-z][A-Za-z0-9]*\(" <файлы юнита>   # свои matchers, обёртки над matcher, списки matchers
grep -nE "getRestHistory\(\)\.getLast\(\)|JacksonHelper|JsonNode|\.path\(\"|textOrNull|intOrNull|longOrNull|boolOrNull|compareNumbers|assertDatesEqual|bigDecimalsEqual" <файлы юнита>   # ответ разбирают руками или сравнивают своими хелперами
grep -nE "equalToText\(String\.valueOf|equalToText\([^)]*\.toString\(\)" <файлы юнита>   # число или дата проверяются как текст - возьми условие по типу
grep -nE "assertAll\(" <файлы юнита>   # assertAll не используется: группа проверок - .shouldSoft(...), именованный шаг - Allure.step("...", () -> ...)
```
Check `MR-49` (extra layers):
```
grep -nE "^\s+(public |private |protected )?(static )?(final )?class [A-Z]" <файлы юнита>   # вложенный класс: должно быть пусто
grep -nE "^\s+return [A-Z][A-Za-z0-9]*\.[a-z][A-Za-z0-9]*\([a-zA-Z, ]*\);" <файлы юнита>   # метод-делегат: тело - вызов метода другого класса с теми же параметрами; уберите метод, вызывающих переведите на настоящий
```
Check `MR-47` (custom settings read code):
```
grep -nE "ConfigFactory\.create|new Properties\(\)|getResourceAsStream\(|ResourceBundle\.getBundle|System\.(getProperty|getenv)\(|@Value\(|PropertiesLoader|ConfigReader|PropertyReader" <файлы юнита>   # своё чтение настроек или сборка подключения руками: значения - в файлы настроек фрейма, код чтения удалить
```
Check names for `MR-45` with a separate command. Examine only lines you wrote:
```
grep -nE "(^|[ .(])[a-z][A-Za-z0-9]*_[A-Za-z0-9_]*( *\(| *=| *;|,|\))" <файлы юнита>   # метод, переменная или параметр с нижним подчёркиванием: переименуй в стиле createOrder / orderId
```
For each unit file with `@Test` (test class), also check `MR-46`:
```
grep -nE "@ExtendWith\(PerfeccionistaExtension|@SetEnvironmentConfiguration" <тест-класс>   # аннотации фрейма на самом тест-классе: должно быть пусто, если есть базовый тест-класс - наследуйся от него
```
and `MR-42`:
```
grep -nE "^\s*(private|protected|static) .*\(.*\)\s*(throws [A-Za-z, ]+)?\{" <тест-класс>                 # вспомогательные методы в тест-классе: должно быть пусто (кроме @BeforeEach/@AfterEach и подобных); не пусто - вынеси в класс шагов
grep -cE "getForCurrentThread\(\)|restClient\(\)|dataBaseClient\(|executeSelect\(|consumerClient\(|producerClient\(" <тест-класс>   # обращения к фрейму в тест-классе: в теле теста разовое обращение допустимо; если одно и то же действие встречается в 2 и более тестах - вынеси в шаг
```
Record results in the card «Проверки» next to `правила кода MR`.

## Clean changes

- **MR-17 · Delete old code; do not comment it out.** Do not keep commented old code «на всякий случай»; it is in git.
  Delete old comments and Javadoc that describe the old implementation (old classes, old call method) with it.
- **MR-18 · Do not reformat untouched code.** Do not change indentation, line breaks or order in lines unrelated to migration.
  The diff must contain only migration and fixes for `MR-33`..`MR-36`, `MR-4` violations in unit files.
- **MR-19 · Project code style.** Use indentation, line length and braces as in this file and checkstyle.
  `MR-33` is a separate strict rule for `var`.
  Do not add `final` to parameters or variables if the project does not do so, and vice versa.
- **MR-20 · Use project style for Javadoc and comments.** If a method had Javadoc, keep it.
  Update it if meaning or parameters changed. Use the file's language for comments.
  Do not write comments like «мигрировано на PVATF», «было так - стало так».
- **MR-21 · Do not silently leave `TODO`.** Do not leave `TODO`/`FIXME` in code.
  Record unfinished work in the card («Где остановился») or map «Входящие».
- **MR-22 · Do not suppress errors.** Do not add `@SuppressWarnings`, empty `catch`, or `throws
  Exception` «чтобы скомпилировалось».

## Legacy removal

- **MR-23 · Do not keep two implementations.** After migration of a location to PVATF, delete its old implementation completely.
  Do not keep an old class beside the new one, mark it `@Deprecated`, or keep it «на переходный период».
  The map specifies the only exception: the old technology core remains until `usage` units rewrite its callers.
  In `new` mode it remains untouched; in `in-place` mode it keeps old public methods with the framework inside.
  Then `cleanup` deletes it. Do not arrange this yourself.
- **MR-24 · No bridges.** Do not write new adapters, converters or wrappers that connect old code to PVATF or make PVATF «похожим на старое».
  Convert calling code directly to the framework mechanism, as in the documentation.
- **MR-25 · Do not migrate the old architecture.** Do not reproduce old layers, base classes, factories and utilities on PVATF «как было, только на новом фрейме».
  Use the structure in target state `T-<tech>`, framework documentation and card steps.
  Each of these signs is a violation: a new class has the old name or methods;
  a framework client or service is hidden in a custom class field and tests use that class;
  a static helper «отправить запрос и проверить код» remains in new code;
  a test inherits a custom base class for client access; a custom `assertXxx`/`checkXxx` checks instead of a framework matcher.
- **MR-32 · Take data from old code, not mechanics.** Move what is called (address, method, topic, query),
  what is sent (body, parameters, headers), and what is expected (code, fields, values).
  Do not move how calls, response parsing or comparisons worked. The framework does this.
- **MR-26 · Delete only items with no references.** Before deletion of a class, package, dependency or configuration, grep the project.
  If references remain outside unit files, do not delete the item or change those files. Record it in «Входящие».
- **MR-27 · Delete completely.** If you delete a class, delete its imports, configurations and resources.
  Delete its build references (dependency, plugin, version property) and any package left empty.

---

## Правила: добавлено человеком

<!-- Этот блок пишет команда руками. Сюда добавляются правила, специфичные для вашего фрейма
     и проектов (формат: MR-H<n> · название. Правило. Исключения.). Эти правила приоритетнее
     правил MR выше. Пусто = дополнительных правил пока нет. -->

(пусто)

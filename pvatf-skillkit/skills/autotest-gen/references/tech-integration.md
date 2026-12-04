# Reference: integration (REST, gRPC, GraphQL, WebSocket)

For the agent `pvatf-generator`. The names below show what to find in the doc notes.
Use only items confirmed by a `D-<tech>-<n>` record or project code in the code.

## What to find in the doc notes

| What is needed | Names from the kit examples |
|-----------|--------------------------|
| REST service | `RestService`, `Environment.getForCurrentThread().getService(RestService.class)` |
| Request | `restService.restClient().post(spec -> spec.header(...).body(...), "<путь>")`, `.get(...)`, `.put(...)`, `.delete(...)` |
| Response checks | `.should(haveStatusCode(<код>), haveBodyJsonValueEqualTo("<путь>", <значение>))` |
| WebSocket | `WebSocketService` |
| gRPC / GraphQL | Not in the kit examples - use only the doc notes |

## How to write

1. Use `<Предметная область>Steps` for the steps class, or use the class from the task. Make the service a class field.
2. Make each step method contain one request and its checks. If subsequent steps need a response value, return the framework's validatable response. Use the type from the doc notes.
3. Use the `PATH_*` constant from the plan for the request path. Get the base address from the framework settings with the key from the doc notes. Do not write the address as a string in the code.
4. Use the file `src/test/resources/<значение>` for the request body from the test case (TC) (`BODY_*`, source `TESTDATA_FILE_REF`). Replace its `__имя__` fields with variables by the method in the doc notes (body template). If the doc notes have no method, use `blocked`.
5. For the step «Проверить значение поля» on the previous step's response, call `.should(...)` on the response from the variable. Do not send a new request.
6. For schema validation (JSON Schema), use the matcher from the doc notes. Put the schema in a file in `src/test/resources/schemas/`. Do not write the validation service address from the TC in the code.

## Do not -> do

- do not: `assertEquals(200, response.statusCode())` -> do: `.should(haveStatusCode(EXPECTED_STATUS_200))`.
- do not: `restService.getRestHistory().getLast().response().jsonPath()` (MR-48) -> do: get one value from the validatable response by the method in the doc notes.
- do not: `.header("Authorization", "Bearer eyJ...")` -> do: use a variable from the authorization step for the token.

## Fragment example (names are placeholders, check them against the doc notes)

```java
// Шаг 1: Отправить запрос POST /productList
ValidatableResponse productList = productSteps.requestProductList(BODY_1);
// Шаг 2: Проверить значение поля status.statusCode
productList.should(haveBodyJsonValueEqualTo(JSON_PATH_STATUS_STATUSCODE, 0));
```

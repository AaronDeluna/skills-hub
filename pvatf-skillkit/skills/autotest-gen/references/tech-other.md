# Reference: other (ValueService, sessions, Invocation)

For the agent `pvatf-generator`. Use framework names only from the doc notes (`D-value-`, `D-session-`,
`D-invocation-`) or the project code.

## What to find in the doc notes

| What you need | Names from kit examples |
|-----------|--------------------------|
| values from settings and value generation | `ValueService`, `valueService.stringProcess("<ключ>", <таймаут>)` |
| session | `<...>SessionOpen`, `.withReUseSessionSettings(ReUseSessionSettings.builder()...build())`, `.get()` |
| call with retry | `runInvocation(actionInvocation("<имя>"), () -> ...)` |

## How to write

1. Use a session step for the precondition «the user is authorized».
   Use the account from settings or test data. Do not write the password in the code.
2. Generate the values `__traceId__`, `__rqUID__` from the test case (TC) before the step.
   These values are in section «Переменные» of the plan. Use the method from the doc notes (`ValueService`).
   If the doc notes do not have the method, use Java with the rule from the TC
   (`UUID.randomUUID().toString().replace("-", "")` for `^[0-9a-f]{32}$`).
   Use one private method in the steps class, not in the test.
3. Use one variable with an explicit type for a session or call result used in subsequent steps.
4. Use a framework matcher to check the result. Do not use `assertTrue(result.getStatus().isSuccess())`.

## Do not -> do

- do not: `Session sessionResult = null; // TODO` -> do: use the session from the step or `blocked`.

## Fragment example (names are examples, check the doc notes)

```java
// Шаг 0.1: Пользователь авторизован
Session session = sessionSteps.openSession(USER_ROLE_ADMIN);
```

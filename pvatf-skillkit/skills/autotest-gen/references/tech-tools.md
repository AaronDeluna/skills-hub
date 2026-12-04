# Reference: tools (Fixtures, Timeouts, TestContainers, SberMock, OpenShift, DataConverter, Toggler, Launcher)

For the agent `pvatf-generator`. Use framework names only from the doc notes (`D-fixtures-`, `D-sbermock-`,
`D-toggler-`, `D-timeouts-`, `D-testcontainers-`, `D-openshift-`, `D-dataconverter-`, `D-launcher-`) or the project code.

## What to find in the doc notes

| Service | Names from kit examples |
|--------|--------------------------|
| Fixtures | `FixtureService`, `executeFixture("<имя фикстуры>")`, `FixtureSetUpResult<T>`, `getNotNullResult()` |
| SberMock | `SberMockService`, `sberMockClient("<клиент>")`, `enableRestEmulation(<id>)` |
| TestContainers / OpenShift | `ContainerService`, `containerServiceClient("<клиент>")`, `checkPodsStatus("<сервис>")` |
| Toggler | `TogglerService`, `togglerClientWithRestore()`, `changeActivityFeature(...)` |
| Launcher | `LauncherService`, `launcherClient()`, `changeActivityForVersion(...)` |
| DataConverter | `DataConverterService` |
| Timeouts | not in kit examples - use only the doc notes |

## How to write

1. Use step type SETUP for preparation (fixture, emulation activation, feature switch).
   If the test case (TC) requires restoration, use a client with restore (`...WithRestore`).
   Alternatively, use a TEARDOWN step from the doc notes.
2. Use the fixture name, client name and emulation id from the TC or project settings. Do not invent them.
3. Use one variable with an explicit type from the doc notes for a fixture result used in subsequent steps.
4. Use a framework matcher or check method from the doc notes for checks (pods ready, emulation enabled).
   If there is no matcher or method, set `blocked`. Do not use `assertTrue(... .isEnabled())`.
5. Do not use `var`. Use the client type from the doc notes (`LauncherClient`, `TogglerClient`).

## Do not -> do

- do not: `var launcherClient = launcherService.launcherClient();` -> do: use `LauncherClient launcherClient = ...` (type from the doc notes).
- do not: `assertNotNull(user)` after a fixture -> do: use `getNotNullResult()`. It fails on an empty result. No separate check is necessary.

## Fragment example (names are examples, check the doc notes)

```java
// Шаг 1: Подготовить пользователя фикстурой «Создание пользователя»
User user = fixtureSteps.createUser(FIXTURE_CREATE_USER);
```

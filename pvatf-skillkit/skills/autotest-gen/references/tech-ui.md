# Reference: ui (Playwright, Selenide)

For the agent `pvatf-generator`. Use the library from the task («библиотека UI»).
If the task specifies `-` or both libraries, use Playwright if the project has no Selenide page classes.
Use framework names only from the doc notes `D-ui-<n>` or the project code.

## Where to get locators - use this order

1. If the project has a page class (PageObject) with the necessary element, call its method.
2. If the agent has Frap MCP (`frap_snapshot_script`, `frap_build_element_map`, `frap_generate_page_object`) and a browser MCP (chrome-devtools: `new_page`, `navigate_page`, `evaluate_script`), check the page address. If the test case (TC) or settings have the address, use Frap to build the page class. See “Page class with Frap” below. If this fails, use item 3.
3. Open the page and capture the DOM if both conditions are true: the agent has a browser MCP (for example, chrome-devtools); the TC or settings have a page address. The timeout for each call is 120 seconds. If a timeout or error occurs, retry once. If it occurs again, set the step to `blocked` with the reason «браузер не открыл <адрес>». Use locators in this order: `data-testid` > `id` > `name` > `aria-label` / role with a name > text. Do not use XPath by position.
4. If none of these options apply, set the step to `blocked`, «Нужно из документации: -», with the reason «нет локатора для <элемент>: нужен адрес страницы или PageObject».

## Page class with Frap

The timeout for each MCP call is 120 seconds. If a timeout or error occurs, retry once.
If it occurs again, use item 3 of “Where to get locators”.
In «Причина» of the fragment, write «Frap: <вызов> - <ошибка>».

1. Open the page: use `new_page` with the address. If the page is open, use `navigate_page`.
2. Use `frap_snapshot_script` to get a snapshot script. If the script has `async` or `await`, wrap it in a synchronous function `() => { ... }` without `async/await`. `evaluate_script` waits for synchronous code.
3. Use `evaluate_script` with the script to capture the DOM.
4. If the G steps include a transition to another screen (a click or a form submission), do the action in the browser. Use `click` / `fill` from the `take_snapshot` snapshot. Wait 500 ms. Capture the DOM again (items 2-3). Do not take more than 10 snapshots per G. If a snapshot matches the previous one, do not use it.
5. For each snapshot, use `frap_build_element_map` (snapshot) to get the element map path. Use `frap_generate_page_object` (map path, language `java_playwright` or `java_selenide` per the UI library in the task, name `<Экран>Page`, package `<пакет теста без последней части>.pages`).
6. Move the files from the response to `src/test/java/<путь пакета pages>/`, not `src/main`. If a class with this name exists, do not overwrite it. Add only the missing elements to it.
7. For each text check in the expected result of a step («отображается заголовок "..."», «содержит текст "..."»), the page class has a `get<Элемент>Text()` method with protection against an empty element (rule 3 of “How to write”). If Frap did not provide this method, add it.
8. Close the page. List the page classes in «Файлы шагов» of the fragment.

## How to write

1. Use one page class `<Экран>Page` in the package `<пакет теста без последней части>.pages` for each screen. Elements are private fields. Actions are public methods that return the page (chain).
2. Use button and field text from the TC («Восстановить доступ») as a locator argument inside the page class, not as a test constant.
3. Protect the method that reads element text against an empty element. If there is no text, return an empty string, not `NullPointerException`.
4. To check visibility and text, use framework matchers/conditions from the doc notes, not JUnit. Examples: `should` checks of the element, `assertIsDisplayed` of the framework element.
5. A transition to a new screen is a new G (the plan does this). The first G step waits for the page to load with a page method.

## Do not -> do

- do not: `page.locator("//div[3]/button[2]").click()` -> do: `loginPage.clickSubmit()`, with a locator by `data-testid` inside.
- do not: `assertEquals("Добро пожаловать", page.textContent("h1"))` -> do: check the element with a framework matcher from the doc notes.

## Example fragment (names are examples; check the doc notes and project)

```java
// Шаг 1: Открыть страницу входа
LoginPage loginPage = loginSteps.openLoginPage();
// Шаг 2: Ввести логин и пароль пользователя из данных теста
loginPage.enterLogin(userLogin).enterPassword(userPassword).clickSubmit();
```

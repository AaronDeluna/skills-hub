# Reference: mobile (Appium Android, iOS)

For the agent `pvatf-generator`. Use framework names only from the doc notes `D-mobile-<n>` or the project code.

## What to find in the doc notes

| What you need | Names from kit examples |
|-----------|--------------------------|
| screen | `@Page(pageName = "...")`, `AndroidPage<T>` / `IosPage<T>` |
| element | `@PageElement(elementName = "...")`, `AndroidElement` / `IosElement`, `AppiumBy.accessibilityId("...")` |
| action | `@PageAction(actionName = "...")`, `.click()`, `.sendKeys(...)` |
| check | `element.assertIsDisplayed()`, screen method `isPageDisplayed()` |

## How to write

1. Use the platform from the technology in the plan: «Работа с Appium Android» -> `AndroidPage` / `AndroidElement`,
   iOS - `IosPage` / `IosElement`. Flutter and other platforms are not in the kit: `blocked`.
2. Use one class `<Экран>Page` for each screen in the package `<пакет теста без последней части>.pages`.
   Use private fields with `@PageElement` for elements. Use methods with `@PageAction` for actions.
3. Use an `accessibilityId` locator from existing project screens or the test case (TC).
   If there is no locator, set `blocked` with the reason «no accessibilityId for <element>».
4. Use variables or constants from the plan for TC values entered in fields (email, phone).
   Use element text as locator arguments inside the screen class.

## Do not -> do

- do not: `// TODO: testEmail - DECLARED_ONLY` -> do: use a variable from the plan or `blocked`.
- do not: `assertTrue(element.isDisplayed())` -> do: use `element.assertIsDisplayed()` if it is in the doc notes.

## Fragment example (names are examples, check the doc notes)

```java
// Шаг 3: Нажать кнопку «Оформить заказ»
OrderConfirmationPage confirmation = orderMobileSteps.openConfirmation().clickOrderButton();
// Шаг 4: Проверить экран подтверждения
confirmation.isPageDisplayed();
```

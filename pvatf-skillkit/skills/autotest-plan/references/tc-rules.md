# Rules to check a test case

This file is part of the skill `autotest-plan`. `scripts/tc_check.py` calculates the score.
This file explains each finding and what to tell the user. Do not recalculate the scores.

## Scores and verdict

There are five scores, each with 100 points: `determinism`, `independence`, `reproducibility`,
`objective_verifiability`, `parametrizability`. The mean is the average of the five scores.
- **FAIL** (`blocking: true`) - a finding has «БЛОКИРУЕТ» or `determinism` / `objective_verifiability` is below 60.
- **PASS** - there are no blocking findings, the mean is at least 80, and all required and recommended fields are present.
- **WARNING** - all other cases. Generation continues. Findings go into the result.

## Rules

| ID | What the script finds | Deduction | Blocks | How to fix the TC (tell the user) |
|----|-----------------|-------|-----------|-----------------------------------|
| TC-0 | no steps or the table cannot be read | - | yes | Добавьте таблицу «Шаги выполнения»: № / действие / тестовые данные / ожидаемый результат |
| TC-1 | a missing field: required - Название, Ключ, Цель; recommended - КЭ, Приоритет, Требования к тестовым данным | - | required - yes | Заполните поле «<имя>» в TMS |
| TC-2 | a title of 1-2 words | - | no | Название - что проверяется: «Авторизация пользователя с верным логином и паролем», а не «Авторизация» |
| TC-3 | two actions in the title joined by «и» | - | no | Разделите на два тест-кейса, если это два бизнес-сценария |
| TC-4 | multiple actions in one step | 30 reproducibility | no | Один шаг - одно действие (план разобьёт шаг сам) |
| TC-5 | vague words: «валидные данные», «корректный формат», «тестовые данные», «все поля»... | 15 objective | no | Замените на конкретное значение: «логин user_admin» |
| TC-6 | an expected result without a value to check: «работает», «отображается корректно» | 20 objective | no | Укажите, что именно проверить: «код ответа 200», «поле status = ACTIVE» |
| TC-7 | random values without a rule | 30 determinism | no | Укажите формат или правило генерации: «UUID, pattern ^[0-9a-f]{32}$» |
| TC-8 | current time without a format | 20 determinism | no | Укажите формат: «yyyy-MM-dd'T'HH:mm:ss, сейчас минус 1 день» |
| TC-9 | a wait without a time limit | 20 determinism | no | Укажите предел: «запись появляется не позже 30 секунд» |
| TC-10 | a request without an address (path, topic, table) | - | yes | Укажите адрес: путь `/api/v1/orders`, топик, таблицу |
| TC-11 | a login or password directly in the step | 10 parametrizability | no | Укажите учётную запись по роли: «пользователь с ролью ADMIN из тестовых данных» |
| TC-12 | a reference to a step that does not precede it; reliance on «созданное ранее» without preconditions | 30 independence | yes | Добавьте шаг или предусловие, которое создаёт нужное состояние |
| TC-13 | `determinism` or `objective_verifiability` below 60 | - | yes | Исправьте находки TC-5..TC-9 |
| TC-14 | missing tags `@TestLayer` (or `@ApiTest`, `@DbTest`, `@MqTest`, `@UiTest`...) and `@System`; Allure TestOps tags are present (`@Regress`, `@CriticalRegress`, `@Story`, `@Issue`), but the pair is missing: regression without an issue or an issue without regression | - | no | Добавьте в ТК тэги: `@TestLayer("api")`, `@System("<КЭ>")`; для Allure TestOps - `@Regress` и `@Story("<задача>")` |
| TC-15 | conflicting tags: two different values of `@TestLayer`, `@TestStage` or `@System`; environment is not one of code, dev, st, ift, psi, prom; layer is a technology (`@TestLayer("rest")`, `"kafka"`); `@Regress` and `@CriticalRegress` together | - | no | Оставьте одно значение; слой - уровень: api, db, mq, ui, unit (правила разметки, раздел 3) |

The script checks TC tags (TC-14, TC-15) against the same annotations as code markup (`markup-rules.md`).
They do not block generation. They only change the verdict to WARNING.
For a TC recovered from a log, code, or Allure, «Цель» is recommended, not required.

The script uses verbs to detect atomicity of the whole TC (TC-3) and of a step (TC-4).
This is a suggestion, not a decision. Generate a TC with TC-3 as one test unless the user requests otherwise.

## TC format

`tc_convert.py` reads:
- Markdown: fields `**Название:**`, `**Ключ:**`, `**КЭ:**`, `**Приоритет:**`, section `### Цель`,
  table `### Шаги выполнения` with columns for number, step description, test data, and expected result
  (in any order);
- XML and JSON exports from Zephyr Scale and TestOps: `testCase` / `name` / `key` / `objective` /
  `precondition` / `testScript.steps[]` (`description`, `testData`, `expectedResult`);
- Allure result: file `*-result.json` or directory `allure-results/` (if there are multiple tests, use `--name` or
  `--key`): `name`, `steps[].name`, `steps[].parameters` - test data, label `layer` - tag
  `@TestLayer`, key - from `links`;
- run log `.log`, `.txt`: steps - lines `Step:` / `@Step` / `Allure.step`, HTTP requests
  (`POST /api/...`), SQL, sending and reading a Kafka topic; expected result - response code and
  `expected: <x> but was: <y>`; title - from `Running <класс>`;
- automated test code `.java`, `.kt` on any framework (JUnit, TestNG, RestAssured, Selenide...): one
  test method (`--method`, if there are multiple methods); steps - `Allure.step("...")`, method calls with
  `@Step("...")`, `.post("/path")`, SQL in strings, `send("topic")`; expected result -
  `statusCode(200)`, `assert...`, `.should...`; `@BeforeEach` / `@BeforeAll` - preconditions,
  `@AfterEach` / `@AfterAll` - steps «Очистить после теста»; key - `@TmsLink` or `@DisplayName`;
  imports (`io.restassured`, `java.sql`, `kafka`, `selenide`...) - the row «Технологии источника».
  Recovered steps are suggestions from the script. The user checks them (step 1 of SKILL.md).

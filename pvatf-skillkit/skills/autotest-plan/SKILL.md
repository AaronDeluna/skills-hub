---
name: autotest-plan
description: 'Analyze a test case (TC) to generate an autotest on the framework (PVATF). Load a TC from Zephyr by key through Jira MCP. Convert a TC from TMS (md, xml, json) or another artifact (Allure, run log, autotest code on any framework) to a common format. Check TC tags and the environment for TC technologies. Check TC suitability for automation (PASS / WARNING / FAIL). Classify steps by type and technology. Build the generation plan PLAN.md (generation steps, constants, variables, project classes for reuse). Use when orchestrator gives ДЕЙСТВИЕ autotest-plan: «сгенерируй автотест по ТК», «проверь тест-кейс», «разбери ТК <ключ>», «построй план автотеста». Do NOT use to write code (autotest-gen), review existing test code (migration-review), or do markup (orchestrator, «разметь тесты»). The entry point is /orchestrator.'
---

# Autotest plan from a test case (TC)

`orchestrator` starts this skill. Do not write test code. Convert the TC to a checked plan at `.gigacode/data/autotest/<ключ>/PLAN.md`. The skill `autotest-gen` writes code from this plan. Scripts do almost all the work. Check only the lines that the script marks. First, read `references/autotest-rules.md` for the common environment and generation rules.

## When to use / when not to use

| Request | Action |
|---------|--------|
| «сгенерируй автотест по ТК <файл>», «разбери ТК» | Steps 1-7 |
| «проверь тест-кейс» (assessment only) | Steps 1-3; do not build a plan |
| The plan is already `planned` and the user asks for code | Use `autotest-gen`, not this skill |

## Preconditions

- The artifact from the user is one of:
  - a TC file from TMS: `.md`, `.xml`, `.json`;
  - a TC key in Zephyr (`CODE-T123`) - this requires the Jira MCP tool `zephyr_get_testcase`;
  - Allure: a `*-result.json` file or an `allure-results/` directory;
  - a run log: `.log`, `.txt`;
  - autotest code on any framework: `.java`, `.kt`.
- The environment is checked: `.gigacode/data/autotest/ENV.json` has status `ok` or `warning`.
  (`orchestrator` checks this before it starts this skill.)
- Python 3.8+ (commands `python3 ...`; on Windows without `python3`, use `python ...` or `py -3 ...`).

**The scripts are in `.gigacode/skills/autotest-plan/scripts/`.** If the script is not at this path, find it once: `find . ~/.gigacode -path "*autotest-plan/scripts/tc_plan.py" 2>/dev/null | head -1`.

## Steps

1. If the orchestrator passed a key and `.gigacode/data/autotest/<ключ>/TC.md` exists, skip this step.
   If a TC key (`CODE-T123`) was passed but the TC file is absent, load the TC from Zephyr:
   - Call the Jira MCP tool `zephyr_get_testcase` with this key. Get the parameter name from the tool description. Use a timeout of 120 seconds.
   - Use the file write tool to write the tool response without changes or cuts to `.gigacode/data/autotest/<ключ>/zephyr.json`. If the response is not JSON, write it to `zephyr.md`.
   - From this point, `<файл ТК>` is this file. Add `--key <ключ>` to the command below.

   Convert to a common format. If the file has no key, ask the user for the key in one line. Add `--key <ключ>`:
   ```
   python3 .gigacode/skills/autotest-plan/scripts/tc_convert.py <файл ТК, лог, тест или каталог allure-results> [--key <ключ>] [--method <тест-метод>] [--name <имя теста>]
   ```
   Remember the key from the `ТК:` line. From this point, `<ключ>` is this key. If the script prints `ТЕСТОВ НЕСКОЛЬКО:`, show the list. Ask in one line: «Какой тест взять?». Run again with `--method <имя>` (code) or `--name <имя>` (Allure).
   If the script prints `ИСТОЧНИК: log` or `ИСТОЧНИК: code`, the script restored the steps. Show the step table from `TC.md`. Ask: «Шаги восстановлены верно? Да / номер шага и как исправить». Correct only the specified lines in `TC.md`. Continue.
2. Check the TC:
   ```
   python3 .gigacode/skills/autotest-plan/scripts/tc_check.py <ключ>
   ```
   For the assessment rules and the meaning of each finding, see `references/tc-rules.md`.
3. If the script prints `СТАТУС: FAIL`, show the user all `НАХОДКА ... БЛОКИРУЕТ` lines. Show the recommendations from `references/tc-rules.md` (column «Как исправить ТК»). Do not build a plan. Stop. If the user asked only for an assessment, show the result from the template. Stop. Findings TC-14 and TC-15 (TC tags) do not block the work. Show them in the «Тэги ТК» line of the answer with the recommendation from `references/tc-rules.md`. Continue.
4. Build a draft plan:
   ```
   python3 .gigacode/skills/autotest-plan/scripts/tc_plan.py build <ключ>
   ```
   The line `ОКРУЖЕНИЕ: нет в сборке: ...` means the project has no framework module for the TC technology (section 8 of the plan). In this skill, do not add it or ask the user to do so. Before generation, the orchestrator will start `env-check` (ДЕЙСТВИЕ `env-setup <ключ>`). That skill will add modules, the driver, services and connections from the documentation. Fill the «Окружение под ТК» line of the answer from the template.
5. The `ПРОВЕРИТЬ:` line names steps with LOW or UNKNOWN confidence. Open `references/classify.md`. In `PLAN.md`, correct only these lines of section 2 (type, group, technology, label, G). If a step changed group, also correct its G line in section 3. Write the reason in the «Основание» column: `выбрано по <маркер>`. Do not change the other lines.
6. If `package` is `-` in the plan header (no ENV.json or package), get the package from the nearest project test class (`grep -rh "^package" --include=*Test.java src/test | sort | uniq -c | sort -rn | head -3`). Write it in `package`. Insert the package path in `test_file` before the class name. If the project has no tests, ask the user for the package in one line. For constants with source `UNKNOWN`, select the source from `references/classify.md`, section «Константы».
7. Validate the plan:
   ```
   python3 .gigacode/skills/autotest-plan/scripts/tc_plan.py validate <ключ>
   ```
   Correct each `ПРОБЛЕМА` line in `PLAN.md`. Run again. If problems remain after 3 runs, show them to the user. Stop. If the script prints `ИТОГ: план сошёлся`, show the result from the template.

## Contract input -> output

Input: artifact path (TC file, Allure, log, autotest code) or TC key in Zephyr; optional key, test method, test name.

Key without a file -> `zephyr.json` (or `zephyr.md`) - the `zephyr_get_testcase` response without changes.

Output in `.gigacode/data/autotest/<ключ>/`:
- `TC.md` - TC in a common format (written by tc_convert.py);
- `TC-CHECK.md` - TC assessment (written by tc_check.py);
- `PLAN.md` - plan, `plan_status: planned` (written by tc_plan.py; manually correct only the lines from steps 5-6);
  section 8 «Окружение под ТК» - TC technologies (EXPLICIT - named in a step or import, IMPLIED - follows from the step meaning, RECOMMENDED - basic setup) and whether their modules are in the build.

Use the exact template for the chat answer:
```
Тест-кейс: <ключ> · <название> · шагов <n>
Источник: <tms | allure | log | code>
Проверка ТК: <PASS | WARNING | FAIL> · средняя оценка <n> · блокирующих находок <n>
Тэги ТК: <находки TC-14, TC-15 и что добавить; нет - «в порядке»>
План: <planned | не сошёлся> · шагов генерации <n> · технологии: <группы через запятую> · констант <n>
Тест-класс: <test_file из шапки>
Окружение под ТК: <нет в сборке: метки из строки ОКРУЖЕНИЕ - настроит env-check перед генерацией, без участия человека; иначе «в порядке»>
Исправлено вручную: <шаг - что - основание; нет - «нет»>
Дальше: «Напишите: /orchestrator продолжи генерацию <ключ>»
```

## Error handling

| Condition | Action |
|---------------|-------------|
| A skill script without compilation and without an MCP call does not finish in 120 seconds | Interrupt the call. Show the output verbatim. Stop. Do not run it again. |
| tc_convert.py: `ФОРМАТ НЕ РАСПОЗНАН` / `ШАГОВ НЕТ` | Show the line verbatim. Ask for a TC in the format in `references/tc-rules.md`, section «Формат ТК». Stop. |
| tc_convert.py from a log or code: `ШАГОВ НЕТ` | The script cannot restore steps from the artifact. Ask for the source TC or the Allure result of this test. Stop. |
| tc_convert.py: `ФАЙЛ НЕ ЧИТАЕТСЯ` | Show the line verbatim. Ask for the TC file path from the project root. Stop. |
| The tool `zephyr_get_testcase` is not available | Say: «Jira MCP не подключён: нет инструмента zephyr_get_testcase. Подключите Jira MCP или дайте путь к файлу ТК (md, xml или json)» and stop. |
| `zephyr_get_testcase`: timeout of 120 seconds or error | Retry once. If it happens again, show the error verbatim. Ask for the TC file path (md, xml or json). Stop. |
| `zephyr_get_testcase`: TC not found or empty response | Show the response verbatim. Ask the user to check the key or give the TC file path. Stop. Do not write `zephyr.*`. |
| tc_plan.py build: `ПЛАН УЖЕ ЕСТЬ` | The plan is already approved. Do not rebuild it. If the user explicitly asks to rebuild it, use `--force`. |
| Exit code 2 from any script | Show the output. Check that you run from the project root. Run again. If the code is 2 again, stop. |
| A step does not fit any group in `classify.md` | Use group `other` and technology `ValueService`. In «Решения и блокеры», write `шаг <n>: группа не определена, проверить человеку`. |

## Checklist

- [ ] For a key without a file, the `zephyr_get_testcase` response was written to `zephyr.json` or `zephyr.md` before tc_convert.py.
- [ ] tc_convert.py, tc_check.py, tc_plan.py build and validate ran in this chat in order.
- [ ] For FAIL, no plan was built.
- [ ] For source log or code, the steps were shown to the user and confirmed before tc_check.py.
- [ ] The «Тэги ТК» and «Окружение под ТК» lines in the answer use script output.
- [ ] In `PLAN.md`, only the lines from `ПРОВЕРИТЬ`, the header and `UNKNOWN` constants were changed manually.
- [ ] The last `tc_plan.py validate` printed `ИТОГ: план сошёлся`.
- [ ] The chat answer follows the template.

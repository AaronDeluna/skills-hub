---
name: autotest-gen
description: 'Generate autotest code on the framework PVATF from a completed PLAN.md plan. Use one G step at a time through agent pvatf-generator for step classes and fragments. Ask documentation questions through pvatf-docs. A script assembles the test class, checks code rules and TC step coverage, and compiles. Agent pvatf-reviewer reviews the code. Run the completed test class and analyze failures (test stand, check, code). Use when orchestrator gives ДЕЙСТВИЕ autotest-gen: «продолжи генерацию <ключ>», «сгенерируй код автотеста», «собери автотест», «проверь сгенерированный тест», «запусти автотест <ключ>». Do NOT use without a planned plan (first use autotest-plan), to edit existing tests (use autotest-review), or for migration. The entry point is /orchestrator.'
---

# Generate an autotest from a plan

`orchestrator` starts this skill. Agent `pvatf-generator` writes step code. A script assembles and checks the test class. Agent `pvatf-reviewer` then reviews the code. Manage the cycle of G steps and obtain documentation.
The state is in `PLAN.md` (section 3 «Статус» column and `plan_status`). An interrupted chat continues from the first G with status `todo`. First read `references/autotest-rules.md`.

## When to use / when not to use

| `plan_status` in `PLAN.md` | Action |
|---------------------------|-------------|
| `planned`, `generating` | Steps 1-6 |
| `assembled` | Steps 5-7 |
| `checked` | Steps 6-7 (review) |
| `reviewed`, ДЕЙСТВИЕ `autotest-gen <ключ> запуск` | Steps 8-10 (run) |
| `reviewed` | Only the result from the template |
| `draft` or no file | Use `autotest-plan`, not this skill |

## Preconditions

- `.gigacode/data/autotest/<ключ>/PLAN.md` with `plan_status` from the table above.
- `.gigacode/data/autotest/ENV.json` (compilation command) from `env-check`.
- `.gigacode/data/autotest/<ключ>/ENV-TC.md` with `env_tc: ready` - the environment for the test case (TC) is ready (`env-check`, setup mode with a key). If the file is absent or has `env_tc: missing`, do not generate. End with «Окружение под ТК не готово - /orchestrator продолжи генерацию <ключ>». The orchestrator will first set up the environment. Do not edit modules or configuration yourself.
- Agents `pvatf-generator`, `pvatf-reviewer`, `pvatf-docs` in `.gigacode/agents/` (from the kit's `agents/` folder).
- Python 3.8+ (commands `python3 ...`; on Windows without `python3`, use `python ...` or `py -3 ...`).

**The script is `.gigacode/skills/autotest-gen/scripts/at_tools.py`.** If absent at this path, find it once: `find . ~/.gigacode -path "*autotest-gen/scripts/at_tools.py" 2>/dev/null | head -1`.

## Steps

1. Get rules and doc notes for the generator. Run at the start of each chat and after each addition to doc notes:
   ```
   python3 .gigacode/skills/autotest-gen/scripts/at_tools.py rules <ключ>
   ```
2. Get the assignment for the next G:
   ```
   python3 .gigacode/skills/autotest-gen/scripts/at_tools.py next <ключ>
   ```
   If the output is `ВСЕ G ГОТОВЫ`, go to step 4.
3. Complete one G per `references/generation.md`. Give agent `pvatf-generator` the exact assignment from the output. Based on its status, use `mark` or ask documentation questions. Return to step 2. Use no more than 2 documentation rounds per G. Then use `mark ... stub`.
4. Assemble the test class:
   ```
   python3 .gigacode/skills/autotest-gen/scripts/at_tools.py assemble <ключ>
   ```
5. Check (command timeout: 600 seconds; the script limits compilation to 540 seconds):
   ```
   python3 .gigacode/skills/autotest-gen/scripts/at_tools.py check <ключ>
   ```
   Correct findings per `references/generation.md`, section «Исправление находок». Run check again. Use no more than 3 rounds. Do not correct `STUB` lines. Include them in the result.
6. Review the code only after `ИТОГ: находок 0` and `plan_status: checked`. If findings remain after 3 check rounds, do not review. Report the remaining findings.
   ```
   python3 .gigacode/skills/autotest-gen/scripts/at_tools.py review <ключ>
   ```
   Follow `references/generation.md`, section «Ревью». Give agent `pvatf-reviewer` the exact prompt from the output. Then run `review-merge`.
7. If `plan_status: reviewed`, report the result with the template. Use steps 8-10 only for ДЕЙСТВИЕ `autotest-gen <ключ> запуск`.
8. Run. The test accesses the test stand. First ask the user. Show the command:
   ```
   python3 .gigacode/skills/autotest-gen/scripts/at_tools.py run <ключ> --dry-run
   ```
   Ask in one line: «Запустить тест этой командой? да / нет / уже запускал сам».
   - If «да», run the command (timeout: 600 seconds; the script limits the run to 540 seconds):
     ```
     python3 .gigacode/skills/autotest-gen/scripts/at_tools.py run <ключ>
     ```
   - If «уже запускал сам», analyze the user's run report with the same command and `--report-only`.
   - If «нет», report the run result as `не запускался`.
9. Analyze each `ПАДЕНИЕ <метод> <вид>: <сообщение>` line by type:
   - `СТЕНД` (no connection, no access, 401/403/5xx): do not edit code. In «Осталось человеку», write `<метод>: стенд - <сообщение дословно>`.
   - `ПРОВЕРКА` (assertion mismatch): do not change expected values from the TC. Find the step with this assertion in the test method (comment `// Шаг <n>:`). In «Осталось человеку», write `шаг <n>: ТК ждёт <ожидаемое>, стенд вернул <фактическое> - уточнить ТК или стенд`.
     - do not: change expected `200` to `400` to pass the test ->
       do: keep `200` and give the discrepancy to the user.
   - `КОД` (exception in test or step code: `NullPointerException`, `ClassCastException`, `NoSuchElementException` and others): correct per `references/generation.md`, section «Исправление находок». Edit only the files from fragment «Файлы шагов» lines and the test class. Then run `check` (step 5) and review (step 6). Run `run` again. Use no more than 2 rounds. Then report in «Осталось человеку».
10. Report the result with the run template.

## Contract input -> output

Input: test case key.

Output:
- test class at `test_file` from the plan header; step and page classes and data files from fragment «Файлы шагов» lines;
- `.gigacode/data/autotest/<ключ>/fragments/G-<n>.md` - fragments (agent writes them);
- `.gigacode/data/autotest/<ключ>/CHECK.md` - check result (script writes it);
- `.gigacode/data/autotest/<ключ>/REVIEW.md` - review findings and status (script `review-merge` writes it);
- `PLAN.md`: G statuses, `plan_status: reviewed`, and `run_status` after the run (script writes them);
- `.gigacode/data/autotest/<ключ>/RUN.md` and `run.log` - run result and output (script `run` writes them).

Use this exact template for the chat answer:
```
Автотест: <ключ> · <test_file>
Шаги генерации: ok <n> · stub <n> (<G-n: причина>) · blocked <n>
Создано и изменено: <файлы через запятую>
Конспект пополнен: <D-id через запятую; нет - «нет»>
Проверка: находок <n> · компиляция <ok | failed | skipped>
Ревью: <ok | принято человеком | не нужно | не делалось> · находок <n> (исправлено <n>)
Осталось человеку: <заглушки и находки; нет - «нет»>
Дальше: «Напишите: /orchestrator запусти автотест <ключ>» (прогон на стенде), «/orchestrator разметь тесты» (проверка разметки нового класса) и «/orchestrator проверь автотест <test_file>» (дубли и константы)
```

After the run (steps 8-10), use this exact answer template:
```
Запуск: <ключ> · <test_file>
Команда: <строка ЗАПУСК из вывода; не запускался - «-»>
Результат: <passed | failed | no-tests | no-report | timeout | error | не запускался> · тестов <n> · упало <n>
Падения: <метод - СТЕНД | ПРОВЕРКА | КОД - сообщение; нет - «нет»>
Исправлено: <файл - что; нет - «нет»>
Осталось человеку: <строки из шага 8; нет - «нет»>
Дальше: <passed - «Напишите: /orchestrator разметь тесты»; иначе - «После исправления: /orchestrator запусти автотест <ключ>»>
```

## Error handling

| Event | Action |
|---------------|-------------|
| The skill script without compilation or MCP call does not finish in 120 seconds | Interrupt the call. Show the exact output. Stop. Do not run again |
| `next`: `plan_status draft` | Say the plan is not approved. Suggest `/orchestrator разбери ТК <ключ>`. Stop |
| Agent answer does not follow the template or agent did not write the fragment | Restart the agent once with the same assignment. If repeated, use `mark <ключ> <G> stub`. Put the reason in plan «Решения и блокеры» |
| `pvatf-docs`: `MCP НЕДОСТУПЕН` | Use `mark <ключ> <G> stub`; report «документация недоступна» |
| `assemble`: `ФАЙЛ ЕСТЬ` | The user wrote a test class with this name. Change `class` and `test_file` in the plan header (add `Gen` to the name). Run assemble again |
| `check`: `КОМПИЛЯЦИЯ таймаут` | Run check again. If timeout repeats, use `--no-compile`. Report «компиляция не проверена» |
| `check`: compilation error in a file absent from fragments | Do not edit it. In «Осталось человеку», report that the project did not compile without the new test |
| `run`: `СНАЧАЛА check и review` | Do steps 5-7, then run `run` again |
| `review-merge`: `ОТВЕТ НЕ ПРИНЯТ` and `НУЖНО` | Give agent `pvatf-reviewer` the same `ПРОМПТ` line one more time. Run `review-merge` again |
| `review-merge` or `review`: `СТОП:` | Ask the exact question from the line and stop. Do not invent an answer |
| Agent `pvatf-reviewer` does not answer in 600 seconds | Interrupt it. Start it once more with the same prompt. If timeout repeats, report «ревью не сделано: агент не ответил» in «Осталось человеку». Do not run `run` |
| `run`: `НЕЛЬЗЯ ЗАПУСТИТЬ` | Show the exact line. Report the run result as `не запускался` |
| `run`: `РЕЗУЛЬТАТ: timeout` | Do not repeat. In «Осталось человеку», report that the test exceeded 540 seconds. Ask the user to run it manually and write «уже запускал сам» |
| `run`: `РЕЗУЛЬТАТ: no-report` or `error` without `ПАДЕНИЕ` lines | The build failed before tests. Show the exact lines under `РЕЗУЛЬТАТ`. For a compilation error, go to step 5. Otherwise report in «Осталось человеку» |

## Checklist

- [ ] Each G passed through agent `pvatf-generator`; you did not write step code.
- [ ] After each `pvatf-docs` answer, `notes.py merge <метка> doc-notes` returned code 0 and `rules` ran again.
- [ ] Script `assemble` created the test class, not you manually.
- [ ] The last `check` followed all edits; its result is in the answer.
- [ ] Agent `pvatf-reviewer` did the review; agent `pvatf-generator` corrected review findings, not you; `plan_status: reviewed`.
- [ ] Run only after review and the user's «да»; `ПРОВЕРКА` did not change TC expected values.
- [ ] The chat answer follows the template; no commit was made.

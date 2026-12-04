---
name: autotest-review
description: 'Review and optimize an existing autotest on the framework (PVATF). The script finds code rule violations, SQL with string concatenation, empty catch blocks, literals for constants, duplicate code and dependent tests. After the user approves changes, the script and agent pvatf-generator make them. The script compiles before and after changes, rolls back all changes on error, and writes REVIEW.md. Use when orchestrator gives ДЕЙСТВИЕ autotest-review: «проверь автотест <файл>», «оптимизируй тест», «вынеси константы из теста», «приведи тест к правилам», «продолжи проверку автотеста», «откати правки теста». Do NOT use to generate a test from a test case (autotest-gen), for migration, or for markup. The entry point is /orchestrator.'
---

# Review and optimize an existing autotest

`orchestrator` starts this skill. The script finds findings and extracts literals into constants. The agent `pvatf-generator` makes the other changes. The script compiles and rolls back changes. You control the change cycle. The state is in `REVIEW-PLAN.md` (`review_status` and column «Статус»). An interrupted chat thus continues from the same point. First, read `references/autotest-rules.md`.

## When to use / when not to use

| `review_status` in `.gigacode/data/autotest-review/<класс>/REVIEW-PLAN.md` | Action |
|-------------------------------------------------------------------------|-------------|
| No file | Steps 1-8 |
| `found` | Steps 2-8 |
| `approved` | Steps 3-8 |
| `fixing` | Steps 4-8 |
| `checked`, `rolled-back` | Result only: if `REVIEW.md` exists, use its template. If `REVIEW.md` is absent (changes were not approved in step 2), use the two answer lines from step 2 with `REVIEW-PLAN.md`. If the user requests a new review, use step 1. |

If the test for a test case is not written yet, use `autotest-plan` instead of this skill.

## Preconditions

- Path to the `.java` test class from the project root (the class contains `@Test`).
- `.gigacode/data/autotest/ENV.json` with status `ok` or `warning` from `env-check`.
- Agents `pvatf-generator`, `pvatf-docs` in `.gigacode/agents/` (from the kit folder `agents/`).
- Python 3.8+ (commands `python3 ...`; on Windows without `python3`, use `python ...` or `py -3 ...`).

**The script is `.gigacode/skills/autotest-review/scripts/review.py`.** If it is not at this path, find it once: `find . ~/.gigacode -path "*autotest-review/scripts/review.py" 2>/dev/null | head -1`.

## Steps

1. Find findings and build the plan:
   ```
   python3 .gigacode/skills/autotest-review/scripts/review.py find <файл>
   ```
   If the exit code is 1 and the script prints `НАХОДОК: 0`, give the result «находок нет». Stop.
2. Show the user the finding lines from the output (R, type, location, action, who, dependent tests). Ask exactly one question:
   «Какие правки делать: все / никакие / номера через запятую (R-1,R-4)? Зависимые тесты
   менять: да / нет?». Use the answer in this command:
   ```
   python3 .gigacode/skills/autotest-review/scripts/review.py approve <файл> <all | none | R-1,R-4> [--target-only]
   ```
   If the answer to the second question is «нет», use `--target-only`. The script never approves lines with «Кто» `human`. These lines go to the result. If the output is `ОДОБРЕНО: нет` (answer `none` or all findings have «Кто» `human`), do not run step 3. The script does not create `REVIEW.md`. Give two lines in the chat: `Автотест: <файл> · правки не одобрены` and `Находки: <R-n через запятую> -
   в .gigacode/data/autotest-review/<класс>/REVIEW-PLAN.md`. Stop.
3. Compile before changes, copy source files, and make script changes. Use a command timeout of 600 seconds. The script limits compilation to 540 seconds:
   ```
   python3 .gigacode/skills/autotest-review/scripts/review.py start <файл>
   ```
4. Get the task for the next change:
   ```
   python3 .gigacode/skills/autotest-review/scripts/review.py next <файл>
   ```
   If the script prints `ВСЕ ПРАВКИ СДЕЛАНЫ`, go to step 6.
5. For one change, pass the output after «ПРАВКА для агента pvatf-generator» verbatim to agent `pvatf-generator`. The agent answer has a `Статус:` line:

   | Status | Command |
   |--------|---------|
   | `ok` | `review.py mark <файл> <R-n> done` |
   | `failed` | `review.py mark <файл> <R-n> failed` |
   | `blocked` | Ask documentation questions per `references/autotest-rules.md`, rules 2-3. Select the label from the change technology. Write the answer to `.gigacode/data/doc-notes/<метка>.md`. Then return to step 4: `next` gives the same change with new doc notes. For a second `blocked` on the same change, run `review.py mark <файл> <R-n> blocked`. |

   Then return to step 4.
6. Check the changes. Use a command timeout of 600 seconds. The script limits compilation to 540 seconds:
   ```
   python3 .gigacode/skills/autotest-review/scripts/review.py check <файл>
   ```
7. If the exit code is 1:
   - If the script prints `ИТОГ: ошибок <n> · круг <k> из 3`, `review.py next <файл>` will give a `FIX` task. Pass it verbatim to agent `pvatf-generator`. No `mark` is required for `FIX`. Return to step 6.
   - If the script prints `ИТОГ: круг 3 из 3`, roll back:
     ```
     python3 .gigacode/skills/autotest-review/scripts/review.py rollback <файл>
     ```
8. Give the result from the template. Use data from `.gigacode/data/autotest-review/<класс>/REVIEW.md`.

## Contract input -> output

Input: path to the test class.

Output:
- changed test class, step and constant classes, dependent tests (approved changes only);
- `.gigacode/data/autotest-review/<класс>/REVIEW-PLAN.md` - plan and statuses (written by the script);
- `.gigacode/data/autotest-review/<класс>/REVIEW.md` - report (written by the script);
- `.gigacode/data/autotest-review/<класс>/backup/` - source files copied before changes.

Use the exact template for the chat answer:
```
Автотест: <файл> · review_status <checked | rolled-back>
Правки: сделано <n> · не сделано <n> (<R-n: причина>) · пропущено <n>
Компиляция: до <ok | skipped> · после <ok | failed | skipped>
Изменено: <файлы через запятую; нет - «нет»>
Осталось человеку: <строки раздела «Осталось человеку» отчёта; нет - «нет»>
Дальше: «Напишите: /orchestrator разметь тесты», если в «Осталось человеку» есть MARKUP; иначе «нет»
```

## Error handling

| Condition | Action |
|---------------|-------------|
| A skill script without compilation and without an MCP call does not finish in 120 seconds | Interrupt the call. Show the output verbatim. Stop. Do not run it again. |
| `find`: `НЕТ ФАЙЛА` or `НЕ ТЕСТ` | Tell the user the output verbatim. Ask for the test class path. Stop. |
| `find`: `ПРАВКИ ИДУТ` | The previous review is incomplete. Go to step 4 to continue. If the user asked to start again, run `rollback` and return to step 1. |
| `start`: `ПРОЕКТ НЕ КОМПИЛИРУЕТСЯ ДО ПРАВОК`, no `КОМПИЛЯЦИЯ таймаут` line in output | Do not change anything. Give the result «проект не компилируется и без правок» and the `КОМПИЛЯЦИЯ` lines from output. Suggest `/orchestrator настрой окружение`. |
| `start` or `check`: output contains `КОМПИЛЯЦИЯ таймаут` | Run again. If it times out again, use `--no-compile`. Give «компиляция не проверена» in the result. |
| The agent answer does not follow the template | Restart the agent once with the same task. If it happens again, run `mark <файл> <R-n> failed`. |
| `pvatf-docs`: `MCP НЕДОСТУПЕН` | Run `mark <файл> <R-n> blocked`. Give «документация недоступна» in the result. |
| The user asks to roll back | Run `review.py rollback <файл>`. Give the result from the template. |

## Checklist

- [ ] Findings came from `find` output; no findings were added independently.
- [ ] Changes started only after the user answered and `approve` ran.
- [ ] Each agent change went through `next` -> agent -> `mark`; no code was written independently.
- [ ] The last `check` followed all changes, or `rollback` ran.
- [ ] The chat answer follows the template; no commit was made.

# Check the substep (unit): Step 6

This file is part of the skill `migration-step`. For the main rules and the reading order, see `SKILL.md`.
For «Если упёрся» and «Таблица решений по умолчанию», see `references/stuck.md`.

**Manager mode (default): From this file, use only the task for agent
`pvatf-checker` (item 9, `references/manager.md`, item 6).** The executor compiles and checks its own work.
In this mode, each instruction here to correct or fix means another run of the executor (`references/manager.md`, item 8). Do not edit the code yourself.

## Step 6 - Check (all checks are mandatory; put the result in the card)

Use the compile and test commands from the map passport.

1. **Compile.** Run the command with a timeout of 600 seconds. If it times out, stop the command.
   Set the substep to `blocked` with the reason «таймаут компиляции». Stop the chat.
   If compilation fails:
   - If the error is in your code, fix it. Run the command again.
   - For `cannot find symbol` or a wrong type for a PVATF item, run the documentation agent again.
     Ask an exact question about this name (general rule 1: not jar). If this does not help, use «Если упёрся».
   - If a file OUTSIDE the unit fails because it depended on a changed file, use «Если упёрся».
     See the item about an extra file.
2. **Representative test.** If the unit is `env` or `core`-`new`, do not run tests.
   The card has no test, `-`. Write `тесты не запускались: проверка компиляцией` and go to item 3.
   Otherwise, run EXACTLY the command in the card section «Показательный тест» with the same 10-minute limit (`timeout 600 ...`).
   Write the command, result (numbers passed and failed), and elapsed seconds in «Проверки».
   - **Green** -> continue.
   - **Red** -> read the error. If your migration caused it, fix the code, not the test or its checks.
     See `MR-9`..`MR-11`. Run the test again. Make no more than 3 attempts.
     If it still fails, use «Если упёрся».
   - **Red with the same error as BEFORE the changes** (Step 4) -> the migration did not break the test.
     The test does not prove the migration. Use the row about a test red before migration in «Если упёрся».
   - **Cannot run because of the environment** (no test stand, network, or access) -> use «Если упёрся».
   Do not run the whole class, module, or all tests instead of one method.
   Do not replace the representative test with an easier test, except for cases in «Если упёрся».
   Do not skip tests (`-DskipTests`, `-x test`). Do not write «зелёный» without a real run.
   If the card has `-` with a reason instead of a test, write `показательного теста нет: <причина>`.
   Close the unit after the other checks.
3. **Old remnants.** Run the grep template from «Критериев готовности» on the unit files.
   The result must be empty. If it is not empty, complete the work.
   For each item in «Legacy под удаление в этом юните», confirm that the file or dependency is gone.
   Confirm that grep by name returns an empty result. In «Проверки», write what was deleted and that 0 references remain.
   For a `cleanup` unit, run grep on the WHOLE project: source files, resources, and build files.
   Do not limit grep to the unit files. After cleanup, no old technology implementation must remain.
   If a remnant is not from a `keep` technology, delete it if it has no references.
   Otherwise, add an item to «Входящие».
4. **Test count after changes** (the same command as in Step 4). The count must not be lower than before.
5. **Compare with the target state (for `core` and `usage`).** Answer for each changed and created file.
   Write each answer on one line in «Проверки»:
   - Are calls or imports of classes from «Чего НЕ будет» in block `T` left? The answer must be no.
   - Did you create a class absent from «Что будет» and the card file table? The answer must be no.
   - Do steps call the framework through the technology base layer (`MR-49`) with the mechanisms in «Что вызывается и кем»?
     Do checks use the matchers named there? The answer must be yes.
   - Does the test class (a file with `@Test`) have private helper methods that make requests, read files, build SQL, or map objects (`MR-42`)?
     The answer must be no. This logic belongs in step classes.
     One short call to the framework in the test body is permitted.
   For any other answer, fix the code. In `in-place` mode, `core` checks only the second item.
6. **Code rules.** Run the self-check:
   ```
   python3 .gigacode/skills/migration-step/scripts/unit.py check M-<nnn> S-<nn>
   ```
   The script checks mechanical rules in the substep files and shows changed files outside the card (item 8).
   The rules cover `var`, setters, `getForCurrentThread()`, asserts, DTO, custom matchers, nested classes, delegates, settings reads, names, logging, `sleep`, `TODO`, and test classes.
   Fix every output line, including lines that you did not write. Run the check again until it reports `находок 0`.
   The only permitted exception is an assert under `MR-29` when documentation has no matcher.
   Write `исключение MR-29: <файл>:<строка>` in «Сделано» for the substep. Add a line to «Входящие».
   The script then skips the assert. If the fix is unclear, open the rule in `rules-now.md`.
   Alternatively, use `unit.py rules` with this number in the card.
   Then check each changed file against the rules in `.gigacode/data/migration/tmp/rules-now.md`. Fix each violation.
   Write `MR: все пройдены` or the list of exceptions with reasons.
7. **Thread.** Check with commands:
   - If you CREATED a class or method (`core`), count its callers:
     `grep -rl "\b<ИмяКласса>\b" --include=*.java --include=*.kt <src> | grep -v "<ИмяКласса>.java"`.
     No callers yet is normal only if later `usage` substeps in the card migrate callers to it.
     Check with `grep -n "<ИмяКласса>"
     .gigacode/data/migration/units/M-<nnn>.md`.
     If there are no such substeps, find who does the same work directly (commands from «Разбор технологии»).
     Add `usage` substeps for these files. For a normal unit (not `tech`), add this item to «Входящие» in the map:
     `класс <Имя> создан в
     M-<nnn>, но не подключён; то же делают сами: <файлы>`;
   - If you MIGRATE files to a step class (`usage`), check that each file calls the step class.
     The result of `grep -c "<ИмяКласса>" <файл>` must be greater than 0.
     Check that no replaced calls remain (the command from «Чекпоинта» returns an empty result).
     If calls remain, return to Step 5.
   Write the result on one line: `нить: <класс> вызывают <n> файлов`.
8. **Unit boundaries.** Run `git status --short`. The changed files list must contain only files from the card.
   If there are extra files, restore them (`git checkout -- <файл>`) or use «Если упёрся».
   The service folder `.gigacode/data/migration/tmp/` does not count. Do not commit it.
9. **Fresh review - the «проверяющий» agent.** You wrote this code and cannot see your own errors.
   An agent with a clean context can see them. Run this check after EVERY substep (unit) before the commit.
   Exceptions are `разбор` (no code changes) and `review` (it has its own review).
   1) List the substep files from `git status --short` without `.gigacode/`.
   2) Run agent `pvatf-checker` with the task below. If there are more than 8 files, divide them into groups of up to 8.
      Assign one agent per group. Run no more than 3 agents at the same time.
      The agent is mandatory. Do not review your own work.
      Only if the agent call returns an error, show the error in the chat. A long run or ease of self-review is not an error.
      Write `сабагент не запустился: <ошибка>` in the map log.
      Follow `.gigacode/agents/pvatf-checker.md` yourself, one file at a time. Write `проверка: сам - <ошибка>`.
   3) For each finding, open the line yourself. Confirm that the finding is real:
      - False -> do not change it. Write `ложная: <почему>` in «Сделано».
      - Real, `просто` -> fix it now.
      - Real, `крупно`, unit `tech` -> add a `fix` or `usage` substep.
        See «Дописывание подшагов» in `references/tech-flow.md`.
        For another unit type, add a line to «Входящие» in the map.
   4) If you made fixes, compile and run the agent ONE more time on only the fixed files.
      If it finds the same issue again, do not repeat. Add `решить человеку: <файл>:<строка> -
      <правило>` to «Входящие». Continue. Do not run the agent more than twice per substep.
   5) Write `проверка: находок <n>,
      исправлено <n>, ложных <n>, в подшаги или Входящие <n>` in «Сделано» for the substep.
      For a normal unit, write it in «Проверки». Do not close the substep without this line.

   **Task for agent `pvatf-checker`** (replace `<...>`, add nothing else).
   The agent explains how to check and answer in `.gigacode/agents/pvatf-checker.md`.
   The agent reads the rules itself from `tmp/rules-now.md`.
   For how to run the agent by name, see `references/core-rules.md`, rule 7.
   ```
   Проект: <абсолютный путь к корню проекта>
   Что шаг должен был сделать: <«Итоговый результат» подшага дословно>
   Чего в коде быть не должно: <старые классы и пакеты из «Чего НЕ будет» блока T и grep-шаблон из карточки; нет - "-">
   Файлы шага:
   - <путь> - <изменён / создан / удалён>
   База: <только юнит markup: хэш из references/markup.md, п.3; в остальных юнитах этой строки нет>
   ```
   If the answer lacks the headings `## Находки`, `## Файлы без находок`, or `## Не удалось прочитать`, it does not follow the template.
   Run the agent again with the same task.
10. Mark completed «Критерии готовности» in the card with `[x]`.

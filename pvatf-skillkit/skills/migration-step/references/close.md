# Record the result and summary: Steps 7-8

This file is part of the `migration-step` skill. For the main rules and reading order, see `SKILL.md`.
For «Если упёрся» and «Таблица решений по умолчанию», see `references/stuck.md`.

## Step 7 - Record the result and commit

**Unit `tech`:** Close and commit the substep as specified in «Юнит технологии» (`references/tech-flow.md`, п.4).
Record the result in the map at the end of the chat as specified in п.6.
Close the unit as specified in п.7.
Do the steps below once, when all checkpoints of the unit agree.

1. **Record what changed.** Add one line for each replacement in this unit at the end of section «8. Что уже изменилось» of the map.
   Include the unit, technology, previous state, new state, and how to call it now (a short example or a path to an example file).
   Write so that a user who did not see this chat can understand the current practice.
   Do not close the unit without this record.
2. If all readiness criteria are `[x]`, set `status: done` in the card and `done` in the table in section 4 of the map.
   If not all criteria are `[x]`, leave `in-progress`.
   Fill in «Где остановился» with the last completed card step, remaining work, and error.
3. Commit ONLY the files of the unit (not `git add .`). Do not ask for permission.
   You are in the migration branch.
   Check that `git branch --show-current` matches the branch in the passport.
   If it does not match, do not commit. СТОП. Tell the user.
   ```
   git add <файлы юнита>
   git commit -m "<сообщение по конвенции проекта, с ID юнита M-nnn>"
   ```
   Write the commit hash in the card. If the project compiles, also commit an unfinished unit.
   If the project does not compile, do not commit. Leave the changes in the worktree.
   Describe the state in «Где остановился».
4. Add one line to the end of section «7. Журнал сессий» of the map. Update `updated` in the header.

## Step 8 - СТОП and summary

Do not take the next unit. For a batch, do not take units outside the supplied list.
Show the user the following for each unit in a batch:
- unit `M-<nnn>`, name, and final status (`done` / `in-progress` / `blocked`);
- changed files;
- checks: compilation, **representative test** (which test, command, and actual result), remnants of the old implementation, `MR`;
- legacy items removed (classes, dependencies, configurations);
- items added to «Входящие», with all `решить человеку` lines separate (the user will review them on return);
- progress: `done` X of N;
- next action: **«Откройте новый чат и напишите: `/orchestrator Продолжи миграцию`»**.

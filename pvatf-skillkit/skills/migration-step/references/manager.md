# Manager mode: an executor agent does the substep

This file is part of the `migration-step` skill. **This is the default mode.**
Use this mode if the map passport has `- Режим исполнения: менеджер` or no such line (an older map).
If the passport has `- Режим исполнения: сам`, do not read this file.
Do the substeps yourself (`references/work.md`, `references/check.md`).

In a long `tech` unit, your context collects code from all substeps.
By the tenth substep, you forget the rules of the first substeps.
In manager mode, do not write code or read project files.
A new agent with a clean context does each substep, gets only its package, and returns a short report.
You maintain the card, check the work, and commit it.

This mode works if GigaCode agents can change project files and run commands (build, tests, `java`).
Check this on the first substep - see "First executor in the map".

## First executor in the map

If the map passport has no `проверено` next to the mode, check the work yourself after the FIRST executor reports:
```
git status --short
```
- If the output has the substep files and the report has the compilation output, agents can do all necessary work.
  Add `· проверено M-<nnn> S-<nn>` to the passport line. Continue in this mode.
- If the output has no substep files, or the executor cannot change files or run commands, switch modes.
  Also switch if the agent call returns an error. Show the error in the chat.
  Set the passport line to `- Режим исполнения: сам · основание: сабагент не смог менять файлы (M-<nnn>
  S-<nn>, <что случилось одной строкой>)`. Do this and all subsequent substeps yourself
  (`references/work.md`, `references/check.md`). Do not ask the user.
  In the final answer to the user, write one line: «Исполнитель не смог менять файлы. Частая причина - GigaCode
  запущен в режиме plan: из него сабагенту нельзя дать права на правки. Чтобы вернуть
  режим менеджера, перезапустите GigaCode в обычном режиме и напишите `/orchestrator
  Подшаги делай сабагентами`».

## Manager rules

1. **One substep - one executor, strictly in sequence.** Start the next executor only after the previous substep is closed and committed.
   Never run executors in parallel: they edit the same files and build the same project.
2. **Do not write or edit code at all.** Do not change a file outside `.gigacode/`.
   Do not change a line, an import, a finding, or a compilation error.
   If you find something to fix, repeat the executor (item 8), even for a one-line change.
   Do not read whole project files. Read the card, map, agent reports, and script output.
   All «исправь» and «почини» instructions in `references/work.md` and `references/check.md` apply to self mode and the executor.
3. **Only you write the card and map.** The executor changes only its substep files and does not touch `rules-now.md`.
4. **Only you commit**, after the checker and checkpoint.
5. **Documentation comes before the executor.** The executor cannot start a documentation agent (an agent cannot start agents).
   Get all documentation the executor needs in advance. Pass it in «Таблице подтверждений».

## Substep cycle

For each substep in order, follow `references/tech-flow.md`, item 2.
Do the `разбор` and `review` substeps yourself, as before.

1. **Package.** Run `unit.py recite M-<nnn> S-<nn>` and `unit.py rules M-<nnn> S-<nn>`.
   Set the substep status to `in-progress`.
2. **Documentation.** Do step 3 from `references/work.md`. Put the substep notes in `tmp/docs-now.md`.
   First use `notes.py find` to find each framework name absent from the notes.
   Use the documentation agent only for names also absent there. Write the results in «Таблицу подтверждений» in the card.
   If the documentation also lacks the item, add a `решить человеку` line to «Входящие».
   Add «это место не трогать» to the executor package.
3. **Executor.** Save the base: `git rev-parse HEAD`. Start the `pvatf-executor` agent with the task below. Wait for the report.
4. **Your report check.** If `git rev-parse HEAD` differs from the base, the executor committed against the rules.
   Run `git reset --soft <база>`. The changes stay in the worktree. Continue as usual.
   If the report does not match the template, start the executor again once.
   For `Статус: не сделан`, use «Если упёрся» (`references/stuck.md`) with the reason from the report.
5. **Script.** Run `unit.py check M-<nnn> S-<nn>`. If it returns `находок 0`, continue.
   If there are findings, repeat the executor with these findings (item 8).
6. **Checker.** Start the `pvatf-checker` agent with the task from `references/check.md`, item 9.
   For `просто` findings, repeat the executor (item 8).
   For `крупно` findings, add a substep as in `references/tech-flow.md`, «Дописывание подшагов».
7. **Substep checkpoint.** Run the command from the «Чекпоинт» field yourself.
   If it fails, repeat the executor with the checkpoint output (item 8).
8. **Repeat the executor.** Use the same task. Add «Подшаг уже начат. Исправь ТОЛЬКО
   это, остальное не трогай:» and the list of findings at the end.
   Repeat no more than twice per substep. If findings remain after the second repeat, add lines to «Входящие»:
   `решить человеку: <файл>:<строка> - <что>`. Close the substep if the project compiles and `unit.py check` returns `находок 0`.
   Otherwise set the substep to `blocked` and stop the chat.
9. **Close.** Put the executor report in «Сделано» of the substep (the «Сделано» and «Проверки» lines).
   Add the `проверка: ...` line and the checkpoint output. Set the status to `done`.
   Commit the substep files and the card (`references/tech-flow.md`, item 4). Continue with the next substep.

## Task for the `pvatf-executor` agent (substitute `<...>`, add nothing else)

The agent file (`.gigacode/agents/pvatf-executor.md`) describes its work, permissions, and report.
Pass only the substep package. Do not copy the code rules into the task.
The agent reads `tmp/rules-now.md` itself. For agent start by name, see `references/core-rules.md`, rule 7.

```
Проект: <абсолютный путь к корню>
Подшаг: M-<nnn> S-<nn> · <вид> · <название>
Файлы (менять можно ТОЛЬКО их):
- <путь> - <изменить / создать / удалить>
Что сделать (по порядку):
<пункты «Что сделать» подшага дословно; юнит `fix` - строки таблицы «Находки (что исправить)» карточки дословно>
Критерии по файлам:
<таблица «Критерии по файлам» дословно; нет - "-">
Итоговый результат: <дословно>
Таблица подтверждений (имена фрейма, которые можно писать):
<строки таблицы подтверждений: имя - запись конспекта - как использовать (1 строка)>
Не трогать (нет в документации): <места; нет - "-">
Образец в проекте (как уже сделано в прошлых подшагах): <1-2 пути из «Что уже изменилось»; нет - "-">
Компиляция: <команда из паспорта>
Показательный тест: <команда с timeout 600; для env и core-new - "-">
```

The agent answer must start with `- Статус:` and contain the lines `Сделано`, `Файлы`,
`Проверки`, and `Не сделано и почему`. If they are absent, the answer does not match the template (cycle item 4).

# Framework update stages

This file is part of the `env-update` skill. Open it only when SKILL.md directs you here.

Paths: `E=.gigacode/skills/env-update/scripts/env_update.py`,
`C=.gigacode/skills/env-check/scripts/env_check.py`, work directory
`W=.gigacode/data/autotest/env-update`. The commands below are complete. Copy them.

## Stage 1 - check before the update

```
python3 .gigacode/skills/env-check/scripts/env_check.py
```
The command timeout is 600 seconds. Write the `СТАТУС` value as `before_status` in the `ENV-UPDATE.md` header.
If the `E6 · компиляция тестов` line is not `ok`, go to error handling, «компиляция failed до обновления».

## Stage 2 - current version

```
python3 .gigacode/skills/env-update/scripts/env_update.py versions
```
Write the `ТЕКУЩАЯ` value as `from` in the header. Copy the declarations table verbatim to section «Объявления версии».
If `ВЕРСИЯ: не найдена`, set `update_status: failed` with reason «в сборке нет фрейма».

## Stage 3 - release notes

1. Read the description and parameters of the MCP tool `get_pvat_release_notes`.
2. Call the tool with a timeout of 120 seconds. If a timeout or error occurs, retry once.
   If it occurs again, go to the «MCP-инструмент не найден или ошибка» line in the «Обработка ошибок» section of SKILL.md.
   If parameter «версия» or «с какой версии» exists, pass `from` from the header.
3. Write only release heading lines to `.gigacode/data/autotest/env-update/release-notes.md`.
   These lines contain a version number (`## <версия>`, «Версия <версия> от <дата>»).
   Copy them verbatim, one line per release, with a maximum of 30 lines.
   Do not copy the change descriptions. The script takes only version numbers from the file.
   Do not copy the whole response. Do not make up a version number. Use only lines from the response.
   In stage 5, `get_pvat_changelog` gives the changes between versions for the range `from` -> `to` only, not the whole history.

## Stage 4 - target version

If the user specified a version, use it. Otherwise, run:
```
python3 .gigacode/skills/env-update/scripts/env_update.py latest .gigacode/data/autotest/env-update/release-notes.md
```
Write the `САМАЯ НОВАЯ` value as `to` in the header.
If `to` equals `from` or is older, set `update_status: done` with «уже последняя версия». Skip stages 5-9.

## Stage 5 - changes between versions

1. Read the description and parameters of the MCP tool `get_pvat_changelog`.
   Call it for the range `from` -> `to`. If it has no range parameters, call it for version `to`.
   Save the response verbatim in `.gigacode/data/autotest/env-update/changelog.md`.
2. From the changelog, write only changes that can break project code or settings to section «Изменения» of the report.
   These are: removal, rename, signature change, deprecated, a new required settings key, or a new required dependency. Line:
   `| <имя как в changelog> | <удалено / переименовано в X / сигнатура / deprecated / ключ / зависимость> | <версия> |`.
   Do not: «улучшена работа Kafka». Do: «`KafkaService.consumerClient()` | переименовано в
   `kafkaConsumerClient()` | <версия из changelog>».
3. Write the names from the first column to `.gigacode/data/autotest/env-update/names.txt`, one per line.
4. Find their locations in the project:
   ```
   python3 .gigacode/skills/env-update/scripts/env_update.py usages .gigacode/data/autotest/env-update/names.txt
   ```
   Add the number of locations for each name to the «Изменения» table, column «Мест в проекте».

## Stage 6 - replace the version

```
python3 .gigacode/skills/env-update/scripts/env_update.py bump <to>
```
Copy the `ИЗМЕНЕНО` lines to section «Файлы сборки».
Change a declaration marked «другая версия» (a second version line, for example perfeccionista) only if the changelog specifies its new version:
`bump <версия> --only <номер строки из этапа 2>`.

## Stage 7 - compile after the update

```
python3 .gigacode/skills/env-check/scripts/env_check.py
```
The command timeout is 600 seconds. If `E6` is ok and there are no locations from stage 5, go to stage 9.
Otherwise, go to stage 8.

## Stage 8 - fixes (maximum 3 rounds)

One round:
1. Find compile errors by file:
   ```
   python3 .gigacode/skills/env-update/scripts/env_update.py errors
   ```
2. Find a replacement for each `СИМВОЛ` and each location from stage 5. Use this exact order:
   - table «Изменения»: if the changelog specifies the new name, take it from the table;
   - doc notes: `python3 .gigacode/skills/env-check/scripts/notes.py find <tech> <имя>`;
   - agent `pvatf-docs`: use the task template in `references/autotest-rules.md`, rule 3 (maximum 5 questions).
     Ask: «Чем заменить `<имя>` в версии <to>: класс, метод, пример
     вызова».
     `notes.py merge
     <tech> doc-notes` transfers the answer to doc notes `.gigacode/data/doc-notes/<tech>.md`.
     For the order, see `references/autotest-rules.md`, rule 2.
3. If no source has a replacement, do not change the location. Add a line to «Осталось человеку».
4. Edit only files from the `errors` and `usages` output.
   Change only what the source specifies: name, import, argument order. Do not change the test logic.
5. Add each edit as a line to section «Исправления»: `| <файл:строка> | <было> | <стало> | <основание> |`.
6. Run stage 7. If `E6` is ok, go to stage 9. Otherwise, if this is the third round, go to stage 9, «откат» branch.

## Stage 9 - result

**Success** (`E6` ok): set `update_status: done`. Run
`python3 .gigacode/skills/env-update/scripts/env_update.py versions` again.
All lines of the former current version are now `to`. Show the result using the SKILL.md template.

**Rollback** (the update did not converge in 3 rounds or the user asked):
1. `python3 .gigacode/skills/env-update/scripts/env_update.py rollback`
2. Revert code edits from section «Исправления»: run `git checkout -- <файл>` for each file.
3. Run `python3 .gigacode/skills/env-check/scripts/env_check.py`. Compilation is `ok` again.
4. Set `update_status: rolled-back`. Add errors that could not be fixed to «Осталось человеку».

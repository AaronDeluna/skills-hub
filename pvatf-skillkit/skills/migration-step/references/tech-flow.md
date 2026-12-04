# Technology unit (`tech`): substep order

This is part of the `migration-step` skill. For the main rules and reading order, see `SKILL.md`.
«Если упёрся» and «Таблица решений по умолчанию» - `references/stuck.md`.

## Technology unit (type `tech`) - work by substep

A `tech` unit covers the whole migration of one technology. Its card has section «Разбор технологии» (who uses it and how), table «Подшаги» (`S-01`, `S-02`, ...) with statuses, and a section for each substep (files, work, final result, checkpoint). The card ends with table «Чекпоинты юнита».
Do all substeps in sequence in one chat until all checkpoints match.
The context compresses automatically when full. Then read SKILL.md and the card again. Continue with the first unfinished substep.

**Work order in the chat:**

1. **Step 2 - once at the start** (and again after context compression). Read the card up to the first substep section. Read tables «Подшаги», «Чекпоинты юнита» and «Таблицу подтверждений». Do not read sections of substeps with status `done`. Save the context.
2. **Take the FIRST substep from the top that does not have status `done`.** Do not skip or select substeps. Set it to `in-progress` in table «Подшаги». Read its section.
3. **Do the substep: Steps 3-5 (`references/work.md`) and Step 6 (`references/check.md`)** - or, in manager mode (map passport), follow the cycle in `references/manager.md`. There, «файлы юнита» means the files of this substep, and «тип юнита» means the substep type. BEFORE changes to EACH substep, extract and read its rules (`references/work.md`, Step 5, п.1). Do this each time: rules are forgotten first in a long chat, and each substep type has its own rules. For a `core`, `usage` or `fix` substep, also read `references/matchers.md`, sections «Как писать проверку» and «Запрещённые приёмы». For type `разбор`, see below. For type `review`, follow `references/review-subagent.md`.
4. **Close the substep:**
   - Complete all of Step 6, including the checker (п.9).
   - Run the command from the substep field «Чекпоинт». Compare the output with the expected output. If they do not match, the substep is not closed: «Итоговый результат» is not achieved. Return to Step 5.
   - In the substep field «Сделано», write 1-3 lines: work done; checkpoint output; compilation and representative test result; `MR`; checker line (`проверка: ...`, Step 6 п.9). Do not maintain a separate «Проверки» section for the substep.
   - Set the substep status to `done` in the table.
   - Commit the substep files and the card: `git commit -m "<по конвенции проекта> M-<nnn>
     S-<nn>"`. Put the hash in column «Коммит».
   Do not write to the map after the substep. Do this once at the end of the chat.
5. **Decide whether to continue.** Check after EACH closed substep. Use the first matching row:

   | What you see | What you do |
   |------------|-------------|
   | The substep is not closed or is `blocked` | Stop the chat. |
   | All substeps are `done` | Go to «Конец юнита» below. |
   | `scope: core`, and the next substep is not `разбор`, `env` or `core` | Stop the chat. The other substeps wait for the full migration. |
   | Otherwise | Return to п.2 for the next substep in this chat. Do not move to a new chat. «контекст кончается» is not a reason: the context compresses automatically. |

   «Подшаг не закрыт» applies only when work is physically impossible (no compilation after 3 attempts, test fails because of migration after 3 attempts). Uncertainty, insufficient documentation or no matcher is not a reason. Defer that location («Если упёрся») and close the substep.

6. **Stop the chat (unit is unfinished - only for a reason in the table above).** The unit stays `in-progress` in the card and map table. Add a row to table «Чаты» in the card (date, completed substeps, next substep). Add one line per replacement from this chat to section «8. Что уже изменилось» of the map. Add one line to the map log. Commit the map and card. Then do Step 8: include completed substeps, the next substep and the number of remaining substeps in the summary.
7. **End of unit.** Run ALL rows of table «Чекпоинты юнита». For each row, record the command output and `сошлось` / `не сошлось` in column «Итог».
   - If all match, set `status: done` in the card and map. Update section 8 of the map and the log. Commit (Step 7).
   - If one or more do not match, the unit is NOT `done`. Add and do a substep for each checkpoint that does not match (rules below). Do it in this chat if the stop condition has not yet occurred. Otherwise, do it in the next chat. After the added substeps, run all checkpoints again. If a checkpoint still does not match after its added substep (second run), do not add more substeps for it. The same applies if its command cannot run because of the environment (no test stand, network or access). Write `не сошлось: <причина>` in column «Итог». Add `решить человеку: чекпоинт <C-n> юнита M-<nnn> - <причина>` to «Входящие» in the map. If `C1` matches, set the unit to `done`. If `C1` does not match, set the unit to `blocked` and stop the chat.

**Substep `разбор` (always `S-01`).** Do not change code. Documentation is not required. Run both search commands from section «Разбор технологии». Compare the output with the consumer table:
- If a file is in the output but not in the table, add a row and a `usage` substep for it. Do not do this for a steps class from the plan or a deferred file.
- If a file is in the table but not in the output (deleted or already migrated), mark the row `уже нет`. Remove the file from its substep list. If no files remain in the substep, set its status to `done` with `не нужен`.
- For 2-3 consumers of each access method, examine their actions. Use grep on the file; do not read the whole file. If an action is absent from column «Какие действия делает» or has no method in `core` substeps, add it to the table. Add the method to «Что сделать» of the `core` substep.
In «Сделано», record the number of consumers in the card before and after, and what you added.

**Add substeps.** Add substeps to the card only in four cases: during substep `разбор`; for findings from substep `review`; for a unit checkpoint that does not match; for the «Нить» check (`references/check.md`, point 7: no caller for a created class). Rules:
- Use type `usage` (migrate a file to a steps class), `fix` (fix a finding) or `cleanup` (delete remaining old items).
- Add a row to table «Подшаги» and a substep section in the same format as the others. Include files (up to 3) and numbered actions with class and method names. Make «Итоговый результат» a verifiable fact. Make «Чекпоинт» one command and its expected output. Do not write «доработать», «привести в порядок» or «при необходимости».
- Use the next free number `S-<nn>`. Put substeps from `разбора` before the first `cleanup` in the table. Put the others at the end.
- Include only files and findings for THIS technology. For another technology or project layer restructuring, add an item to «Входящие» in the map instead of a substep.

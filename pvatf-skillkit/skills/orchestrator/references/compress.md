# Compress the map

This is part of the `orchestrator` skill. Open it only when SKILL.md directs you here.

The map grows with each migration unit and uses context. If the user asks, move completed content to the archive folder `.gigacode/data/migration/archive/`. Nothing is erased: append all content to `archive/MAP-ARCHIVE.md` with the date. Do not change project code or unit cards.

If a unit is `in-progress`, do not compress the map. Complete the unit first.

Move these items to the archive verbatim, as they were in the map:

| Map section | Move to the archive | Keep in the map |
|--------------|--------------------|----------------------|
| 4. Юниты работ | rows of units with status `done` | rows with `todo`, `in-progress`, `blocked`; in the «В архиве» row above the table, ranges of removed units (`M-001..M-040, M-043`) |
| 5. Входящие | items already converted into units or questions | items not yet processed |
| 6. Открытые вопросы | questions with answers | questions without answers |
| 7. Журнал сессий | all records except the last 5 | the last 5 records |
| report `MIGRATION-REVIEW.md` | all review rounds except the last | the last round |

Never move these items: the header, sections 0-3 (passport, `G` matrix, target picture `T`, `L`, architecture), section 8 «Что уже изменилось», file `ARCHITECTURE.md`, doc notes `doc-notes/`, unit cards `units/`. The subsequent units and review use them.

Do these steps in order:

1. Run `mkdir -p .gigacode/data/migration/archive`.
2. Append the content to move to `archive/MAP-ARCHIVE.md` under heading `## Сжатие <ГГГГ-ММ-ДД>`. Use subheadings for the sections.
3. Only then remove the moved content from the map.
4. Add one line to the map log: «карта сжата, в архив ушло: юнитов <n>, вопросов <n>, записей журнала <n>».
5. Tell the user how many lines the map had before and after (`wc -l`).

**A unit in the «В архиве» row is `done`.** This applies to the «Зависит от» check and the progress count in the status. The number of a new unit must be greater than every number in the table and in the «В архиве» row.

If you need old content (an answer to a question, log content, or details of a completed unit), open `archive/MAP-ARCHIVE.md` or the unit card `units/M-<nnn>.md`. Find the content with `grep`. Do not read the whole archive.

Do not start compression yourself. If the map has more than 600 lines (`wc -l`), add one phrase to the final answer: «Карта выросла до <n> строк. Чтобы она занимала меньше контекста, напишите: сожми карту».

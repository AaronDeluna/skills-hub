# Source ladder: when documentation is insufficient (for migration-map)

This is part of the `migration-map` skill. Open it in Stages 3 and 4 when the documentation agent returns `НЕТ В ДОКЕ` or `найден частично` after 8 wordings. The full list of migration map agents is in `references/subagents.md`.

# Steps

MCP documentation is the first and main source. It can be incomplete: a process is not fully described, or a call or configuration is unclear. Do NOT invent an answer or abandon the work. Go down the ladder in order:

| Step | Action | User required |
|------|--------|---------------|
| 1 | Documentation agent, as usual (up to 8 wordings per question - rules above) | no |
| 2 | **Framework source code** (passport row). FIRST search its documentation: `grep -rln "<ключевые слова>" <папка docs из паспорта>`. Read the passages found yourself. If none are found, assign the source path to the examples agent (task below). Search the technology module tests and examples first, then the classes. | no |
| 3 | **Example project** (passport row) -> assign this path to the examples agent | no |
| 4 | If there is still no answer, politely ask the user a question with two options (text below). Do not do this part until the answer arrives. This is a last resort. A question is invalid without steps 2 and 3 if their paths are in the passport. | yes |

Skip steps 2 and 3 only if the passport row is empty (`-`).

**Where to get source code.** `migration-map` finds the paths in Stage 1 (point 6): git clones with source code on disk, updated with `git pull`. Source code is a folder with framework `.java` files. `~/.m2`, `.gradle`, extraction and decompilation of `.jar` are prohibited. Jar files do not count as source code.

## Question text for the user (step 4, copy and fill in <...>)

Write politely. Use «вы» and do not reproach the user.

```
В документации фрейма не удалось найти: <что именно непонятно, 1-2 строки> (технология <метка>).
Где это нужно в проекте: <путь к файлу>:<строка>.
Что уже сделано: <сколько формулировок запроса к документации; что искал в исходниках фрейма и в проекте-примере - пути и слова>.
Как поступим? Выберите вариант:
1) дам полный путь к драфт-проекту Platform V (проект-пример) - там можно посмотреть, как это сделано.
Или напишите в ответе, как это делается.
```

Record this question in section 6 of the migration map. Put this option in the «Варианты ответа» field. Use the answer as follows:

- `1` and a path -> enter the path in the migration map passport (row «Проект-пример»). It will also be useful in later chats. Start the examples agent. If the example has no answer, ask again without option 1: «Напишите, как это делается».
- An explanation of how to do it -> record the user's explanation as a doc notes entry with status `найден` and source `человек`. Work from it.
- The user writes «не мигрировать это» / «оставить как есть» -> mark this part in the migration map as «остаётся как есть». Do not include it in migration units.
- The user gives a path to framework source code -> enter it in the passport row «Исходники фрейма». Start the examples agent on that path.

## Task for agent `pvatf-examples` (fill in <...>, add nothing else)

The agent itself describes how to search and the answer format (`.gigacode/agents/pvatf-examples.md`). For how to start an agent by name, see `references/core-rules.md`, rule 7.

```
Путь: <полный путь из паспорта карты>
Что это: <проект-пример (драфт) | исходники фрейма>
Технология: <метка и обычное название>
Вопросы:
1. <вопрос>
2. <вопрос>
```

The agent answer contains `### Вопрос <номер>: ...` blocks with fields `Статус` (найден | найден частично | НЕТ В ПРИМЕРЕ), `Что использовать`, `Как подключить`, `Как настроить`, `Пример`, `Откуда`, `Чего не хватило`, `Какие слова искал`.

Record the examples agent answer in the same doc notes entry `D-<tech>-<n>` as the documentation answers. Add the line `- Источник: проект-пример <путь к файлу>:<строки>` (or `исходники фрейма ...`). This entry is a full documentation basis. If the documentation and example differ, the documentation is correct. Record the difference in the same entry.

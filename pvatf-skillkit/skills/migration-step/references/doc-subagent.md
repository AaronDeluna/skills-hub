# Documentation agent (for migration-step)

This agent is required in Step 3 and for compilation errors in Step 6.
This file describes only the «документация» and «примеры» agents.
They retrieve reference material and do not change code.
For the other executor agents and their authority, see `SKILL.md` (main rule 12) and their files.
These are «проверяющий» - `references/check.md`, «ревью» - `references/review-subagent.md`, and «исполнитель подшага» - `references/manager.md`.
All agents are mandatory where the skill names them.

## How the documentation works

The framework (PVATF) documentation is in a **vector database**.
The `get_pv_at_doc` tool accepts a text query and returns documentation excerpts that match it.
The database has no table of contents. The documentation section list is in `references/frame-topics.md`.
Therefore:
- The same question in different words returns DIFFERENT excerpts.
- One wording can return nothing even when the documentation has the answer.
- Ask each question with multiple wordings. Collect the answer from all excerpts.

The agent does this work. Give the agent specific questions and record the answer.

## Mandatory requirement

Use an agent for ALL access to the framework (PVATF) documentation (the `get_pv_at_doc` tool).
Do NOT call this tool in your own context. This is a **protocol violation**.
Each question needs multiple queries. The answers are large.
If you read them yourself, the context will end before the work is complete.
The agent makes the queries in its own context and returns only a short answer in the template.

This rule is often skipped («быстрее сам», «один вопрос»). Do not skip it.

The only exception is when the agent launch tool (Task/Agent) is physically absent from your environment.
An agent answer `MCP НЕДОСТУПЕН` is not an exception: it is СТОП.
Only in that case, call `get_pv_at_doc` yourself as instructed in `.gigacode/agents/pvatf-docs.md`.
Use multiple wordings for each question. Record the necessary information in the doc notes immediately.
Write «сабагенты недоступны, документация прочитана напрямую» in the map or card log.
There are no other exceptions.

## Doc notes first, then the agent

All information that the agent already retrieved is in the doc notes:
`.gigacode/data/migration/doc-notes/<технология>.md` (general framework information is in `doc-notes/common.md`).
One doc notes entry contains one question and its answer. Its ID has the form `D-<tech>-<n>` (`D-rest-3`).

Always use this order. **Never launch the documentation agent without step 1.**
Otherwise the agent studies information that is already known again.
1. For EACH question, search the doc notes with the script and two sets of words.
   Use the words of the question and the words from the documentation.
   These include the framework class or service name, section, and keywords from the second line of the doc notes.
   Searches with Latin characters are more reliable:
   ```
   python3 .gigacode/skills/migration-step/scripts/notes.py find <tech> <слова>
   python3 .gigacode/skills/migration-step/scripts/notes.py show <D-id>
   ```
   (`notes.py list <tech>` gives the table of contents of all doc notes, with one line per entry.)
   If an entry has status `найден` and answers the same question, use it. Do NOT launch the agent.
2. If no entry is found, or the status is `найден частично` or `НЕТ В ДОКЕ`, launch the agent with this question.
   Put the output of `notes.py find` in the task line «Уже есть в конспекте».
   Include what is known and which wordings returned nothing.
   The agent must ask in DIFFERENT words and not repeat the findings.
3. Transfer the agent answer to the doc notes IMMEDIATELY with `notes.py merge`.
   Follow the order in «Задание агенту `pvatf-docs`» below. Include all query wordings.
   Then use the entry for the work.
4. If an entry has status `НЕТ В ДОКЕ` and fewer than 8 wordings, launch the agent again.
   Give the agent the wordings already tried.
   If 8 or more wordings still give `НЕТ В ДОКЕ`, the documentation does not have the answer.
   Do not invent the answer or inspect a jar.
   Follow the source ladder (section 2 of this file): framework source, example project, then defer the location.
   The executor does not ask the user a question.
   If the documentation says nothing about a technology, do not include it in units.
   The map sets its decision to `keep`, and it stays on the old implementation.

## How to formulate questions

- **Make each question specific and about one thing.** Use «как отправить сообщение в топик», «как прочитать сообщение из топика и проверить его», «какая зависимость нужна для модуля Kafka», or «как настроить подключение к брокеру (адрес, сертификаты)». Do not use «как работает Kafka».
- **Ask about an action, not an old class.** The documentation does not know your old classes.
  Use «как <то, что делает KafkaHelper>», for example «как дождаться сообщения в топике по ключу».
  Do not use «чем заменить KafkaHelper».
- **Ask a separate question about configuration:** «как сконфигурировать ...», «какие параметры ...», or «в каком файле задаётся ...».
- **Give an anchor and keywords.** Each technology in the framework has its own service (`RestService`, `DatabaseService`, `KafkaService` ...).
  The service name is the best first query.
  The database returns excerpts that show the words used in the documentation.
  Put «Якорь технологии» from `references/frame-topics.md` in the task.
  If the technology doc notes have a «Ключевые слова» line, put it in the task.
  The agent then skips the anchor query.
- **Use the words from the documentation in questions.** If the doc notes have keywords (class and method names), use them in the question.
  Use «как через `KafkaConsumerClient` прочитать запись из топика», not «как прочитать сообщение из очереди».
- **Name the documentation section.** Before you launch the agent, open `references/frame-topics.md`.
  Find the section for the technology. Copy its name exactly into the task line «Раздел документации».
  If the section is absent, write `нет в списке`.
- Name the technology as it is named in the project AND with a general term.
  Examples: «Kafka, брокер сообщений»; «PostgreSQL, база данных»; «OpenShift, контейнерная платформа».

One agent launch has a limit of 5 questions. For more questions, launch the agent multiple times in sequence.

## Task for agent `pvatf-docs` (replace <...>, add nothing else)

The agent instructions describe how to search the documentation and format the answer (`.gigacode/agents/pvatf-docs.md`).
Supply only the task. For how to launch an agent by name, see `references/core-rules.md`, rule 7.

```
Технология: <метка и обычное название, напр. kafka - Kafka, брокер сообщений>
Раздел документации: <название из frame-topics.md, напр. Работа с Kafka; или: нет в списке>
Вопросы:
1. <вопрос>
2. <вопрос>
Якорь технологии: <слово-якорь из frame-topics.md, напр. KafkaService; или: нет>
Ключевые слова из прошлых ответов документации: <слова из строки «Ключевые слова» конспекта; или: нет>
Формулировки, которые уже пробовали и они НИЧЕГО не дали (не повторяй их): <список или: нет>
Уже есть в конспекте (это не ищи заново, ищи только недостающее): <вывод notes.py find по этим вопросам; или: нет>
- Записать в: <первая строка вывода notes.py task>
- Номер первой записи: <вторая строка вывода notes.py task>
```

**The agent writes the answer to a file. It does not send the answer to you.**
This prevents the answer text from entering your context twice. Use this order for each agent launch:
1. Before launch, run `python3 .gigacode/skills/migration-step/scripts/notes.py task <tech> migration/doc-notes`.
   Copy both output lines exactly to the end of the task.
2. Launch the agent. Run no more than one agent per technology at a time (each technology has one answer file).
   Agents for different technologies can run in parallel.
3. If the agent returns `ЗАПИСАНО: ...`, run
   `python3 .gigacode/skills/migration-step/scripts/notes.py merge <tech> migration/doc-notes <этап карты или юнит M-nnn>`
   with a timeout of 60 seconds.
   - For code 0 and line `ОК: ...`, the entries are in the doc notes. The line contains their IDs and statuses.
     Use `notes.py show <ID>` for the text of the required entry. Do not read the answer file or the full doc notes.
   - For code 1, launch the agent again with the same task and the line
     `- Прошлый файл не прошёл проверку: <строки ошибок из вывода>`. Then run `merge` again.
     If the code is 1 again, write «конспект <tech> не записан: <ошибки>» in the map log.
     Treat the questions as `НЕТ В ДОКЕ`.
4. If the agent returns text blocks instead of `ЗАПИСАНО`, do not copy them yourself.
   Launch the agent again with the same task and «Ответ - в файл из строки «Записать в», в ответе одна строка ЗАПИСАНО».
   Do not copy blocks from the agent answer into the doc notes by editing the file. Use `notes.py merge`.

## Doc notes format

Only `notes.py merge` writes `.gigacode/data/migration/doc-notes/<технология>.md`. Do not edit it yourself.
The first line is `# Конспект документации PVATF: <технология>`.
The second line is `Ключевые слова: <слова через запятую>`.
It contains the documentation vocabulary for the technology (class names, method names, settings, and headings).
`merge` adds new words from the agent answer to this line.
Entries are only appended, and their numbers are sequential.

```markdown
### D-<tech>-<n> · <вопрос>
- Статус: найден | найден частично | НЕТ В ДОКЕ
- Что использовать: <...>
- Как подключить: <...>
- Как настроить: <...>
- Пример:
- Условия и ограничения: <...>
- Чего не хватило: <...>
- Формулировки запросов: «<...>» - дала ответ; «<...>» - пусто
- Записано: <ГГГГ-ММ-ДД> · <этап карты или юнит M-nnn>
```

## What to do with the answer

The `ОК: ...` line in the `merge` output contains the entry statuses.
- `найден` -> use the entry. The entry ID is the documentation basis.
- `найден частично` -> ask the agent a separate, narrower question about the missing information (`notes.py show <ID>`, field «Чего не хватило»).
- `НЕТ В ДОКЕ` -> follow step 4 of «Сначала конспект» (the entry contains the wordings).
- `MCP НЕДОСТУПЕН` -> СТОП, tell the user.

# 2. When the documentation is insufficient (source ladder)

The MCP documentation is the first and primary source. It can be incomplete.
For example, a process can be incomplete or a call or configuration can be unclear.
Do NOT invent an answer or abandon the work. Follow the ladder from top to bottom:

| Level | Action | User required |
|---------|-------------|---------------|
| 1 | Use the documentation agent as above (up to 8 wordings per question). | no |
| 2 | If «Исходники фрейма» in the passport has a value, start with documentation in the source: `find <исходники> -path "*docs*" -name "*.md"`. Then run `grep -rln "<ключевые слова>" <исходники>/docs` and read the excerpts yourself (this is the same documentation in files). If nothing is found, launch the examples agent on this path: tests and examples of the technology module, then `.java` classes. | no |
| 3 | If «Проект-пример» in the map passport has a value, launch the examples agent on this path (task below). | no |
| 3а | If the user gives a path to a documentation file or folder in chat, read it yourself (`grep`, then the necessary excerpts). Record the finding in a doc notes entry with source `файл <путь>`. Write the path to the source `docs` folder in the passport next to «Исходники фрейма». | no |
| 4 | If there is still no answer, the executor (`migration-step`) does NOT ask. Defer the location (`references/stuck.md`, «Если упёрся», method 2) and continue work. The question below is only for the map stage (`migration-map`), when questions are still asked. | no |

Skip levels 2 and 3 if the corresponding passport line is empty (`-`).

**Get paths from the map passport.** `migration-map` finds the framework source and example project in Stage 1.
Do not search the disk for them yourself. `~/.m2`, `.gradle`, extraction and decompilation of `.jar` are prohibited.
If «Исходники фрейма» is empty and the map predates this rule, do step 6 of Stage 1 of `migration-map` once.
This step searches for git clones and runs `git pull`. Write the path in the passport.

## Question to the user (level 4, copy and replace <...>)

Write politely in the formal «вы» form, without blame.

```
В документации фрейма не удалось найти: <что именно непонятно, 1-2 строки> (технология <метка>).
Где это нужно в проекте: <путь к файлу>:<строка>.
Что уже сделано: <сколько формулировок запроса; какие ключевые слова; смотрел ли проект-пример>.
Как поступим? Выберите вариант:
1) дам полный путь к драфт-проекту Platform V (проект-пример) - там можно посмотреть, как это сделано.
Или напишите в ответе, как это делается.
```

Record this question in section 6 of the map (put this option in the «Варианты ответа» field).
Use the answer as follows:
- For `1` and an explanation, record the user's explanation in a doc notes entry with status `найден` and source `человек`. Use the entry.
- For `2` and a path, write the path in the map passport (line «Проект-пример»). It will also be useful in later chats.
  Launch the examples agent. If the example has no answer, ask the question again with only option 1.
- If the user writes «не мигрировать это» / «оставить как есть», mark the location «остаётся как есть» in the map. Do not include it in units.
- If the user gives the framework source path, write it in «Исходники фрейма» in the passport. Launch the examples agent on that path.

## Task for agent `pvatf-examples` (replace <...>, add nothing else)

The agent instructions describe how to search and format the answer (`.gigacode/agents/pvatf-examples.md`).
For how to launch an agent by name, see `references/core-rules.md`, rule 7.

```
Путь: <полный путь из паспорта карты>
Что это: <проект-пример (драфт) | исходники фрейма>
Технология: <метка и обычное название>
Вопросы:
1. <вопрос>
2. <вопрос>
```

The agent answer contains `### Вопрос <номер>: ...` blocks with these fields:
`Статус` (найден | найден частично | НЕТ В ПРИМЕРЕ), `Что использовать`, `Как подключить`, `Как настроить`, `Пример`, `Откуда`, `Чего не хватило`, `Какие слова искал`.

Record the examples agent answer in the same doc notes entry `D-<tech>-<n>` as the documentation answers.
Add the line `- Источник: проект-пример <путь к файлу>:<строки>` (or `исходники фрейма ...`).
This entry is a full documentation basis. If the documentation and example disagree, the documentation is correct.
Record the discrepancy in the same entry.

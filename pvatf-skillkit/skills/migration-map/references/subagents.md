# Agents for map creation (for migration-map)

This is the complete list of map agents. Do not invent others. Where an agent is named, it is REQUIRED. Do not do its work yourself (`references/core-rules.md`, rule 7).

| Agent | When | Required | Prompt or agent |
|----------|-------|------------|--------|
| **Documentation** (answers to questions) | Stages 1, 3, 4 - every framework documentation request | always | agent `pvatf-docs`, task - section 1 of this file |
| **Project technologies** | Stage 2, item 0 - technologies used by the project | if the user did not name the technologies | `references/inventory-subagents.md`, section 2 |
| **Module inventory** | Stage 2 - counts from module source code | always | `references/inventory-subagents.md`, section 1 |
| **Examples** (framework source code or example project) | Stages 3, 4 - when documentation is insufficient | if paths are in the passport (Stage 1, item 6 finds them) | agent `pvatf-examples`, task - `references/sources-ladder.md` |
| **Card author** | Stage 5 - writes a `tech` migration unit card (exactly one file) | always | `references/card-subagents.md` |
| **Card checker** | Stage 5 - after `card.py` | always | `references/card-subagents.md` |

Do these yourself: passport, connection registry, matrix, architecture plan, migration unit table, technology analysis, and card draft. Use `analyze.py` and `card.py new` for the analysis and draft. Launch agents in order. The author writes `tech` cards, not you.

# 1. Documentation agent

## How the documentation works

The framework documentation is in a **vector database**. The `get_pv_at_doc` tool accepts a text query and returns documentation fragments similar to it. The database has no table of contents. The documentation section list is in `references/frame-topics.md`. Therefore:
- The same question in different words returns DIFFERENT fragments.
- One formulation can return nothing even when the documentation has the answer.
- Ask the question with multiple formulations. Collect the answer from all fragments.

The agent does this work. Give it specific questions and record the answer.

## Mandatory requirement

ALL requests to framework documentation through `get_pv_at_doc` go **ONLY through an agent**. Do NOT call this tool in your own context. This is a **protocol violation**. Each question needs multiple queries and the answers are large. If you read them yourself, the context will run out before the work is complete. The agent makes queries in its own context and returns only a short answer in the template.

Do not skip this rule for «быстрее сам» or «один вопрос».

The only exception is when the agent launch tool (Task/Agent) is physically absent from your environment. The agent answer `MCP НЕДОСТУПЕН` is not this exception: it is СТОП. Only then call `get_pv_at_doc` yourself. Follow `.gigacode/agents/pvatf-docs.md` and use multiple formulations per question. Immediately record the necessary information in the doc notes. Write «сабагенты недоступны, документация прочитана напрямую» in the map or card log. There are no other exceptions.

## Doc notes first, then the agent

**Never open the whole doc notes file.** Do not use a file read tool, `cat`, `sed`, `head`, or `grep` on `doc-notes/*.md`. The file has dozens of entries. You need one. Do not read `.gigacode/data/migration/doc-notes/db.md` to find a cell matcher. Use `notes.py find db cell value matcher` for one line per entry. Then use `notes.py show <ID>` for only that entry. Agents (author and checker) read the doc notes themselves. This is their work.

Everything the agent found is in the doc notes: `.gigacode/data/migration/doc-notes/<технология>.md`. General framework information is in `doc-notes/common.md`. One doc notes entry is one question and its answer. Its ID has the form `D-<tech>-<n>` (`D-rest-3`).

Always use this order. **Never launch the documentation agent without step 1.** Otherwise it researches what is already known again:
1. Search the doc notes with the script for EACH question. Use two word sets: words from the question and documentation words. Documentation words include the framework class or service name, section, and keywords from the second doc notes line. Latin letters give more reliable search results:
   ```
   python3 .gigacode/skills/migration-map/scripts/notes.py find <tech> <слова>
   python3 .gigacode/skills/migration-map/scripts/notes.py show <D-id>
   ```
   `notes.py list <tech>` gives the table of contents of all doc notes, one line per entry. If an entry has status `найден` and covers the same subject, use it. Do NOT launch the agent.
2. If nothing is found, or the entry is `найден частично` or `НЕТ В ДОКЕ`, launch the agent with this question. Put the `notes.py find` output in «Уже есть в конспекте» in the task. Include what is known and which formulations returned nothing. The agent must ask DIFFERENTLY and not repeat what is known.
3. IMMEDIATELY transfer the agent answer to the doc notes with `notes.py merge`. Follow «Задание агенту `pvatf-docs`» below. Include all query formulations. Then work from the entry.
4. If a `НЕТ В ДОКЕ` entry has fewer than 8 formulations, launch the agent again. Give it the formulations already tried. If 8 or more formulations still give `НЕТ В ДОКЕ`, the documentation does not have the answer. Do not invent an answer or inspect a jar. There are two cases:
   - The documentation says nothing about the WHOLE technology: no module and no section. Give the technology the `keep` decision. It is not migrated and keeps its old implementation. No question for the user is needed.
   - The framework has the technology but no answer to an individual question. Examples include replacement of a specific pattern, configuration, or an incomplete process description. Follow the source ladder (`references/sources-ladder.md`): framework source code, example project, then a question with options for the user. The matrix stays `НЕТ В ДОКЕ` for now.

## How to formulate questions

- **Be specific and ask about one subject.** Do not ask «как работает Kafka». Ask «как отправить сообщение в топик», «как прочитать сообщение из топика и проверить его», or «какая зависимость нужна для модуля Kafka». Ask «как настроить подключение к брокеру (адрес, сертификаты)».
- **Ask about an action, not an old class.** Documentation does not know your old classes. Do not ask «чем заменить KafkaHelper». Ask «как <то, что делает KafkaHelper>», for example «как дождаться сообщения в топике по ключу».
- **Ask a separate configuration question:** «как сконфигурировать ...», «какие параметры ...», or «в каком файле задаётся ...».
- **Give an anchor and keywords.** Each framework technology has its own service (`RestService`, `DatabaseService`, `KafkaService` ...). The service name is the best first query. It returns fragments that show the documentation vocabulary. Put «Якорь технологии» from `references/frame-topics.md` in the task. If the technology doc notes already have «Ключевые слова», put that line in the task. The agent then skips the anchor query.
- **Use documentation words in questions.** If the doc notes already have keywords such as class and method names, use them in the question. Do not ask «как прочитать сообщение из очереди». Ask «как через `KafkaConsumerClient` прочитать запись из топика».
- **Name the documentation section.** Before you launch the agent, open `references/frame-topics.md`. Find the technology section. Copy its name character by character into «Раздел документации» in the task. If there is no section, write `нет в списке`.
- Name the technology as the project names it AND with a general term. Examples: «Kafka, брокер сообщений»; «PostgreSQL, база данных»; «OpenShift, контейнерная платформа».

One agent run has a limit of 5 questions. For more, use consecutive runs.

## Task for agent `pvatf-docs` (replace <...>, add nothing else)

The agent file (`.gigacode/agents/pvatf-docs.md`) specifies how to search documentation and answer. Give only the task. For agent launch by name, see `references/core-rules.md`, rule 7.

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

**The agent writes its answer to a file. It does not return the answer to you.** This prevents the answer from entering your context twice. Follow this order for each agent run:
1. Before launch, run `python3 .gigacode/skills/migration-map/scripts/notes.py task <tech> migration/doc-notes`. Copy both output lines verbatim to the end of the task.
2. Launch the agent. Run at most one agent per technology at a time: the technology has one answer file. Agents for different technologies can run in parallel.
3. If the agent returns `ЗАПИСАНО: ...`, run `python3 .gigacode/skills/migration-map/scripts/notes.py merge <tech> migration/doc-notes <этап карты или юнит M-nnn>` (timeout 60 seconds).
   - If the exit code is 0 and the output has `ОК: ...`, the entries are in the doc notes. Below it, each entry has a line with ID, status, question, «Что использовать», and «Как подключить». Entries other than «найден» also have «Чего не хватило». These lines are sufficient for Stages 1-4. Do not run `notes.py show` or `notes.py list` after `merge`. Do not read the answer file.
     Do not call `notes.py show D-rest-1 D-rest-2 D-rest-3 ...` or `for id in D-rest-3 D-rest-9; do notes.py show $id; done` after `merge` to inspect the entries. Take ID, status, «Что использовать», and «Как подключить» from the `merge` output lines. Put them in the map. Use `notes.py show <ID>` only for one entry and only when you need «Пример» (Stage 5, migration unit card).
   - If the exit code is 1, launch the agent again with the same task and `- Прошлый файл не прошёл проверку: <строки ошибок из вывода>`. Run `merge` again. If it returns 1 again, write «конспект <tech> не записан: <ошибки>» in the map log. Treat the questions as `НЕТ В ДОКЕ`.
4. If the agent returns text blocks instead of `ЗАПИСАНО`, do not copy them yourself. Launch the agent again with the same task and «Ответ - в файл из строки «Записать в», в ответе одна строка ЗАПИСАНО». Do not copy answer blocks into the doc notes by editing the file. Use `notes.py merge`.

## Doc notes format

Only `notes.py merge` writes `.gigacode/data/migration/doc-notes/<технология>.md`. Do not edit it yourself. The first file line is `# Конспект документации PVATF: <технология>`. The second is `Ключевые слова: <слова через запятую>`. It is the technology documentation vocabulary: class, method, and configuration names and headings. `merge` adds new words from the agent answer to this line. Entries are appended only, and numbers follow in order.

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

Entry statuses are in the `ОК: ...` line of the `merge` output.
- `найден` -> use it. The entry ID is the documentation basis.
- `найден частично` -> ask the agent a separate, narrower question about missing information. Use «Чего не хватило» in the `merge` output line.
- `НЕТ В ДОКЕ` -> follow item 4 of «Сначала конспект». The formulations are already in the entry.
- `MCP НЕДОСТУПЕН` -> СТОП, tell the user.

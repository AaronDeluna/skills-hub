# Question filter - apply BEFORE you ask the user

This is part of the `migration-map` skill. General rules are in `references/core-rules.md`. Migration map rules and stage order are in `SKILL.md`.

A question to the user is a last resort: it stops the whole migration. Most possible questions already have answers in the documentation or project, or the problem does not exist. Before you record a question in section 6 of the migration map, do these checks in order. Keep the question only if it passes ALL checks.

| № | Check | If yes |
|---|-------|--------|
| 1 | **Is this project data?** Test stand addresses, hosts, ports, logins, passwords, tokens, clientId/clientSecret, certificates and their passwords (SSL, keystore, truststore), topics, groups, database schemas, OpenShift namespace and cluster, Сбермок addresses and credentials, file paths, and setting values. | This is NOT a question. The project already works, so it has this data. Open `CONNECTIONS.md`. If the data is there, use it. If not, repeat Stage 2 step 1а with the words from the question (all 7 points). Also search the git history (`git log --all -p -S "<слово>" \| head -60`). Add the findings to the registry. Ask the user only if a required value is absent everywhere and the project clearly uses it (Stage 3 step 5, points 1-5). |
| 2 | **Is this about a technology with a section in `frame-topics.md`?** (SberMock, Kafka, Rest API and so on.) | The section exists, so the documentation describes it. Your search was insufficient. Return to the documentation agent. Base the query on the section name («Работа с SberMock подключение к стенду»). Use at least 8 wordings. Then use the source ladder. A question is permitted only after the whole ladder. Include the list of attempted wordings in the question. |
| 3 | **Does the project NOT do this NOW?** You ask about a case absent from the project code («а как проверить заголовок записи Kafka» when no test checks headers). | This is NOT a question. Migrate only what is actually in the project. If it is absent from the inventory and has no example file, do not ask or plan it. |
| 4 | **Does the documentation do the same thing in a different way?** The documentation does not show «как раньше», but has its own way to get the same result. | This is NOT a question. Use the method in the documentation. If the documentation does not include the old method, it means «на фрейме так не делают», not «документация неполная». |
| 5 | **Will the answer change nothing in the migration map?** The `G`, `L`, `T` rows and migration units will stay the same regardless of the user's answer. | This is NOT a question. Do not ask out of caution or «на всякий случай». |
| 6 | **Can the rules of this skill resolve it?** (Technology absent from documentation -> `keep`; no matcher for a standard assertion -> keep the assertion; technology order; migration unit size.) | This is NOT a question. Apply the rule. |
| 7 | **Is the documentation simply silent?** This concerns a library, driver, annotations, file reads, logging, test stands, standard key names, or DTO in the project but absent from the documentation. | This is NOT a question. Use the solution in the Stage 3 tables «Документация молчит» and «DTO, Jackson, JAXB». The row «остаётся как есть» answers almost every question about «оставить ли X как есть». |

Record a question that passes the filter in section 6 EXACTLY in this format. Without it, the question is invalid:

```
- Q-<n> · <вопрос одной фразой, конкретно> · относится к: <G-n / T-tech / A-n / M-nnn>
  - Где это в проекте: <путь к файлу>:<строка> - <что там сейчас делается>
  - Что искал в документации: <формулировки запросов, сколько; что нашёл рядом>
  - Что искал в проекте: <grep-слова; результат>
  - Варианты ответа: <для вопросов про документацию - ровно один: 1) дам путь к драфт-проекту Platform V (свой ответ человек пишет в поле ввода). Для остальных вопросов - свои 2-3 варианта, без «Другое»>
  - ответ: -
```

If you cannot fill in «Где это в проекте» with a specific file, there is no question (check 3).
The normal number of questions per project is 0-2 (markup questions do not count). If there are more than 2, the search or use of decision tables is almost always insufficient. Apply the filter to each question again.
If you propose «оставить как есть» as the recommended option, it is not a question. Apply this option.

These are never questions. Decide them yourself:

- Which addresses, logins, passwords, tokens, certificates, topics, groups, and namespace connect to Kafka, БД, OpenShift, Сбермок, and REST: these are in the project - `CONNECTIONS.md`.
- Which certificates to connect: use those the project connects now.
- How to use a technology: use it as the project did before, with the framework mechanism.
- What to do with DTO, models, Jackson, JAXB, and custom wrappers: use the Stage 3 table «DTO, Jackson, JAXB».
- The documentation does not describe deserialization or retrieval of the response body as a string: this is expected. Check the response with `.should(...)`.
- Whether to keep a technology on the old implementation when documentation exists: no, migrate it.
- What to do if no matcher is found: use a standard assertion and add a row to «Входящие».
- Whether to keep Lombok and other general-purpose libraries, the database driver, custom Allure annotations, and custom test data file reads: keep them as they are.
- What to do with a module that tests do not use: remove it as dead code.
- How to set the log level: use `simplelogger.properties`.
- How to set test stands: use different keys in framework properties, per the doc notes.
- What the standard SSL and client keys are called: use the library names.
- Where to get what is absent from the project: use `снаружи: <ПЕРЕМЕННАЯ>` and «Входящие». Use the Stage 3 table «Документация молчит».

ALWAYS ask about Spring (Stage 2) and markup values absent from the project (Stage 2, step 1б).

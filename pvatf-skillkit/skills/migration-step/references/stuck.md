# If you are stuck: default decision table

This is part of the `migration-step` skill. For the main rules and reading order, see `SKILL.md`.
«Если упёрся» and «Таблица решений по умолчанию» - `references/stuck.md`.

**Manager mode (default):** The executor implements a decision that requires project code changes.
Repeat the work with this decision (`references/manager.md`, п.8).
Change only the card and the map yourself.

## If you are stuck

Work without the user. Do not ask questions (executor rule 2 in SKILL.md).
Use these three methods in order:

1. **Decide from the default decision table** below. Most choices already have a decision.
2. **Defer the location** if the table and the sources have no answer:
   - Leave the code unchanged (old code that compiles). Alternatively, use the closest option that the documentation confirms.
   - Add a line to section «5. Входящие» of the map: `решить человеку: <файл>:<строка> - <что
     не сделано> - <что искал: формулировки, источники> - <какое решение предлагаешь>`;
   - Add this to «Сделано» of the substep (or «Что сделано» of the unit): `отложено: <файл>:<строка> - <что>`;
   - Close the substep and continue. A deferred location does not prevent closure of the substep or unit.
3. **Stop** only if you physically cannot work: the project does not compile after 3 attempts; the representative test fails because of migration after 3 attempts; the documentation MCP is completely unavailable; git has another person's uncommitted changes. Set the unit to `in-progress` (or `blocked`). Write the exact description in «Где остановился» / «Блокер». Do Step 7 (п.3-4) and Step 8.

**Default decision table.** Find your situation and follow the table.
Write one line: «решено по умолчанию: <что> - <почему>».

| Situation | Decision |
|----------|---------|
| Which addresses, hosts, logins, passwords, tokens, clientId/clientSecret, certificates, topics, groups, namespaces and aliases to use for connections (Kafka, БД, OpenShift, Сбермок, REST) | Use the same ones that the project used before. Search in this order until you find them: 1) `CONNECTIONS.md`, technology section; 2) «Данные подключения» in the card; 3) old configurations and code: `grep -rniE "<слово1>\|<слово2>" --include=*.properties --include=*.yml --include=*.yaml --include=*.conf --include=*.java --include=*.kt --include=pom.xml --include=Jenkinsfile* . \| grep -v "/target/\|/build/\|\.gigacode"`; 4) if the old file is deleted, search the main branch history: `git show <основная ветка>:<путь к файлу>` or `git log --all -p -S "<слово>" \| head -60`. If you find them, add them to `CONNECTIONS.md`. If the value comes from outside (`${VAR}`, `System.getenv`, a Jenkinsfile variable), write the same variable in the framework settings. Use the method in the documentation. If the value is absent and the key is optional, do not write it. If the key is mandatory, use the same environment variable as before. Add `решить человеку: <ключ> - значения нет в проекте` to «Входящие». Do not ask the user. |
| Which certificates to connect and where their password is | Use the same files that the project connects now: `CONNECTIONS.md`, section «Сертификаты и хранилища ключей». Connect them as the technology doc notes instruct. Use the same path and password. |
| How to use the technology now (for example, Сбермок stubs: how to call stubbed endpoints) | Use it as the project did before: use the same calls, addresses and parameters. Change only the mechanism to the framework mechanism. Make a standard REST call to a stub with the framework REST client through the base layer `RestSteps`. Manage stubs with the framework service for this technology if the project used it. |
| The card asks for something that the framework cannot do | The documentation is correct. Get the same result with a method that the framework supports. Update the substep in the card yourself (work, final result, checkpoint). Record why. Do not leave the technology on the old implementation. Do not set `keep`. |
| The response was parsed into a DTO, passed through the code, then used in a getter and an assertion | Always rewrite the chain (`MR-41`): the request method returns a framework validatable object; checks use `.should(...)`; the code passes the validatable object or one required value; delete the response DTO. Add affected caller files to this substep or to the next `usage` substep. |
| DTOs, models, Jackson, JAXB, custom wrappers for them (`JacksonHelper`); the documentation does not describe deserialization or getting the body as a string | Use the table in `MR-41` (`references/code-rules.md`): delete response DTOs; use `.should(...)` for checks; keep request body models; delete wrapper methods that parse responses; keep body construction methods while they are in use. The absence of deserialization in the documentation is not a gap: the framework does not need it. |
| The documentation does not cover a library, driver, annotations, file reads, logging, test stands or standard key names | Use the decision from the map (table «Документация молчит» in section 2 / block `T`). If the map has no decision, keep general-purpose libraries (Lombok and similar), the DBMS driver, custom Allure annotations and custom data file reads unchanged. Delete code without callers. Use `simplelogger.properties` for logging. Use the library names for standard SSL and client keys. If the value is absent from the project, write `снаружи: <ПЕРЕМЕННАЯ>` and add a line to «Входящие». Do not ask the user. |
| No matcher for the check was found (doc notes, agent, framework source `docs` folder) | Use a standard JUnit assertion (`MR-29`) without `assertAll`. Add a line to «Входящие». Do not write a custom matcher, wrapper or condition class. |
| JSON array elements against database table rows, but no matcher for the whole array | Use a loop over the rows. In its body, use one `.shouldSoft(...)` call with matchers for element `[i]` directly inside it (`MR-48`). |
| A database cell value is compared with the expected value | Use a row or table matcher (`DatabaseMatchers`, «значение ячейки равно»). If none is found, use the matcher row above. |
| The documentation is insufficient and the sources ladder (`references/doc-subagent.md`, section 2) gave no answer | Defer the location (method 2). |
| The documentation contradicts the card | The documentation is correct. Follow it and record the difference in «Сделано». If the files or steps change, update the substep in the card yourself. |
| Files outside the substep must change for the project to compile | If the change is mechanical (import, type name, call), make it. Add the files to the substep with `добавлен по ходу`. If the change is not mechanical, add a new `usage` substep for these files immediately after this one. Do that substep. |
| The substep exceeds the limit | Split it yourself. Do one part. Put the rest in a new substep immediately after it, in the same chat. |
| The representative test failed before the migration and fails after it with the same error | Do not fix another person's cause. Select another test from the substep files that would pass. If none exists, close on compilation and add `решить человеку: тест <...> красный и до миграции`. |
| The representative test runs for more than 10 minutes | Stop it. Select another fast test (without waits, UI or containers). If none exists, close on compilation and add `решить человеку: нет быстрого теста для <...>`. |
| The representative test cannot start because of the environment (no test stand, network or access) | Do not falsify the result. Close on compilation. Write the exact command and error in «Проверки». Add `решить человеку: запустить <команда>`. |
| `cleanup`: files outside the substep still refer to legacy code | In a `tech` unit, add a `usage` substep for these files before `cleanup` and do it. In a phase 4 unit, delete items without references. Mark the rest `решить человеку`. |
| What name to give a class or method, and which package to use | Follow the architecture plan, `MR-40` and `MR-45`. If the plan has no answer, follow adjacent classes in the same layer. |
| Whether to delete an old class with no remaining references | Yes (Step 5, п.6). |
| This already has an answer | See section 6 of the map or the doc notes: `grep -n "<ключевое слово>" .gigacode/data/migration/MIGRATION-MAP.md .gigacode/data/migration/doc-notes/*.md`. |
| The user gave a documentation path before | Read it yourself: `grep -rn "<ключевые слова>" <путь>`, then read the relevant parts. |
| Other tests (not the representative test) failed before your changes | Do not fix them. Record them in «Проверки» and add a line to «Входящие». |
| You want to also change something nearby | Do not do it. Add a line to «Входящие» and continue with the card. |

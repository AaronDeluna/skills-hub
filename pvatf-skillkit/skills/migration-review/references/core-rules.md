# General rules for migration to PVATF

These rules apply to all migration skills: `orchestrator`, `migration-map`, `migration-step`,
`migration-review`. Read this whole file at the start of the skill.
Each SKILL.md contains only the rules for that skill. If rules differ, this file takes priority.

1. **Use only the information about the framework in the documentation.** Use the sources in this order:
   MCP documentation (`get_pv_at_doc`, server `...autotest-generation-remote`) -> framework source code -> example project (paths in the map passport) -> the user.
   An agent reads the documentation and source code with the skill's prepared prompt.
   Do not call `get_pv_at_doc` yourself.
   Call `get_pvat_release_notes` yourself for framework versions.
   Use a timeout of 120 seconds. If a timeout or error occurs, retry 1 time.
   If it occurs again, follow the procedure for an unavailable tool.
   **Before each documentation agent, search the doc notes with `scripts/notes.py find`.**
   Do not study information again if the doc notes already contain it.
   ЗАПРЕЩЕНО: Open or unpack `.jar` files, access `~/.m2`, `.gradle` or IDE caches,
   run `javap`, `jar` or `unzip`, search the internet, or write «по памяти» or «по аналогии».
   The only exception is the allure-annotations library jar in `markup-rules.md`, section 0.
   There are no other exceptions.
2. **If you do not find information, do not invent it.** During map creation, use the «Документация молчит» table or ask the user.
   During migration units, use the executor's decision table or add `решить человеку` to «Входящие» in the map.
   Continue the work.
3. **Files are the memory, not the chat.** All state is in `.gigacode/data/migration/`.
   Write each result to a file immediately, then do the next step. The chat can end unexpectedly.
   If you are unsure of your position, the map and migration unit card take priority over your memory.
4. **Do only your own work.** Change only the files for your task (migration unit card or substep).
   If you find another item to fix, add a line to «Входящие» in the map.
   Do not change that item.
5. **Change HOW, not WHAT.** The tests check the same items as before: the same steps, data and checks.
   Do not delete or disable tests. Do not weaken checks.
6. **The goal is a clean project on the framework.** Do not migrate old wrappers, custom asserts, response DTOs or base classes with clients.
   Delete them. Arrange code in the architecture plan layers: test -> domain steps -> base technology layer -> framework.
   If the documentation has no information about a technology, do not migrate it (`keep`).
7. **The active skill starts agents.** Use only prepared prompts or tasks from its `references/`.
   The agent must use the answer template. Do not use an answer that does not follow the template.
   The prompt or agent specifies whether the agent can only read files or can also change them.
   Do not give the agent other work.
   **Where the skill says «через сабагента», this is ОБЯЗАТЕЛЬНО.**
   Do not do this work yourself, even if it seems faster or easier.
   This applies to MCP documentation, module inventory, technology and card analysis, and the checker after a substep.
   It also applies to code review and the substep executor in manager mode.
   Do this work yourself only if the agent call returns an error.
   Show the error in the chat. Write `сабагент не запустился: <ошибка>` in the map log.
   **Kit agents** `pvatf-docs`, `pvatf-examples`, `pvatf-checker`, `pvatf-executor`,
   `pvatf-marker`, `pvatf-markup-analyst` (and `pvatf-generator`, `pvatf-reviewer` for test generation) are in
   `.gigacode/agents/` (the user copies them from the kit's `agents/` folder).
   The agent already contains its instruction. Pass only the task from the skill template.
   Start the agent by name: select the agent with this name in the agent tool.
   Never use `fork` mode. It carries all your context and does not return an answer.
   If the tool does not know the agent name, use a regular agent.
   Use this first line in the task: «Прочитай файл .gigacode/agents/<имя>.md (нет в проекте - ~/.gigacode/agents/<имя>.md) -
   текст после второй строки --- это твоя инструкция, выполняй её.»
   Follow it with the same task.
8. **Ask the user questions only during the map stage.**
   Do not execute migration units while section 6 of the map has a question with `ответ: -`.
   After map approval, the executor does not ask questions.
9. **Git.** During map creation (skill `migration-map`, stages 1-6), do not use git.
   Do not use `git commit`, `git add`, `git checkout`, `git stash` or `git branch`, including for `.gigacode/data/` files.
   Do not use the project commit history as a model.
   - do not: After a map stage, run `git add .gigacode/data && git commit -m "migration stage 3"` ->
     do: Write the stage files and tell the user what is ready and what comes next.
   Create the migration branch before the first migration unit (`migration-step`).
   Commit after each substep and migration unit without asking.
   Use `git push`, a PR or a merge only on a direct request from the user.
10. **Language.** Write in Russian. Use a short hyphen `-`.
    Use Latin characters for IDs (`M-001`, `S-03`, `D-rest-2`, `MR-41`) and statuses (`todo`, `in-progress`, `done`, `blocked`).
    Address the user with «вы». State what is done, what you need from the user, and what comes next.
11. **Do not read agent settings or secrets.** Your work is the project files and the kit files.
    ЗАПРЕЩЕНО: Open, print (`cat`, `head`, `grep`) or summarize agent settings
    (`~/.gigacode/`, `~/.qwen/`, `.gigacode/settings.json`, `.qwen/settings.json`, any
    `settings.json` outside the project), files with keys and passwords (`.env`, `*.env`,
    `secret*.properties`, `credentials*`, `~/.ssh/`, `~/.m2/settings*.xml`,
    `~/.gradle/gradle.properties`), or complete environment variables (`env`, `printenv`, `set`).
    This also applies to agent directories outside `.gigacode/agents/` and `~/.gigacode/agents/`.
    - do not: «MCP недоступен - посмотрю `cat ~/.qwen/settings.json`, как он подключён» ->
      do: «MCP недоступен» - follow the skill error table (stop or ask the user).
      The user configures the connection.
    - do not: `grep -rn password .` in the project -> do: Get the setting name from the file
      that the step specifies (`application.properties`, `ENV.json`). Do not print the secret value.
    - do not: `printenv | grep TOKEN` -> do: Check that the variable is set:
      `test -n "$ИМЯ" && echo задана || echo нет`.
    If you see a key, token or password by accident, do not repeat it in the chat, files or agent tasks.

# Stage 1 - Framework review from documentation (doc-notes/common.md)

This is part of the `migration-map` skill. For common rules, see `references/core-rules.md`. For map rules and the stage order, see `SKILL.md`.

Goal: Before you examine the project, learn from the documentation what modules and technologies the framework provides.

1. Read all of `references/subagents.md` (section 1). It contains the rules, agent task, and doc notes template.
2. Start the `pvatf-docs` agent with the task in `references/subagents.md`, section 1. Use technology `common - фрейм в целом`. The agent accepts at most 5 questions. Start it twice: first with questions 1-5, then with question 6. Use EXACTLY these questions:
   1. Какие модули есть во фрейме PVATF и за какую технологию отвечает каждый модуль?
   2. Как подключить фрейм к проекту автотестов: зависимости, BOM, плагины, минимальная
      конфигурация?
   3. Какую структуру проекта автотестов, какие слои и пакеты рекомендует фрейм?
   4. Как написать и запустить простой тест на фрейме: аннотации, базовые классы, раннер?
   5. Есть ли инструкция по миграции или переходу существующего проекта на PVATF?
   6. Как фрейм логирует запросы и ответы (REST, БД, Kafka) и как настроить уровень
      логирования?
   Do not call `get_pv_at_doc` yourself. If the answer is `MCP НЕДОСТУПЕН`, **СТОП**. Tell the user that migration cannot start without documentation from MCP.
3. The agent writes the answers to a file. `notes.py merge common
   migration/doc-notes "этап 1"` transfers them to the doc notes. For the order, see `references/subagents.md`, section 1. This creates entries `D-common-1` ... `D-common-6` in `.gigacode/data/migration/doc-notes/common.md`. Do not edit the doc notes yourself.
4. In section 1 of the map, list each module and its technology in the «Модули фрейма» row.
5. **Versions.** Call `get_pvat_release_notes` yourself without parameters. Use a timeout of 120 seconds. If it times out, retry once. If it times out again, treat it as unavailable below.
   If there is an answer, write only the release heading lines to `.gigacode/data/migration/release-notes.md`. These contain a version number: `## <версия>`, «Версия <версия> от <дата>». Copy at most 30 lines verbatim. Run:
   ```
   python3 .gigacode/skills/migration-map/scripts/frame_versions.py latest .gigacode/data/migration/release-notes.md
   ```
   In the «Версии фрейма» row of the passport, copy the framework (pvat) version from the `САМАЯ НОВАЯ` line verbatim. Copy the perfeccionista version from the tool answer character by character. Do not select or invent a version number. These versions go into the dependency `env` units.
   If the tool is unavailable or returns an error, first do step 6 (framework source code and example project). Then run:
   ```
   python3 .gigacode/skills/migration-map/scripts/frame_versions.py offline <путь исходников фрейма> <путь проекта-примера>
   ```
   Use the paths from step 6. If a path is unavailable, omit it. If both are unavailable, run the command without paths. It searches for git clones itself.
   From `ВЕРСИЯ БЕЗ MCP: <версия> · <источник>`, write framework version `<версия> (без MCP: <источник>)` in the passport. Take the perfeccionista version from `PERFECCIONISTA БЕЗ MCP: <версия> · ...`.
   If the output has `ВЕРСИЯ БЕЗ MCP: не найдена` or no perfeccionista version, write `не получены: <ошибка>` in the row. If neither version is available anywhere, ask the user which framework and perfeccionista versions to install.
6. **Find and update the framework source code and example project yourself. This is mandatory.** These are the second and third sources after the documentation. If the documentation does not answer a question, search the framework source code, its `docs/`, tests, and examples. For example, search there for how to get a REST request response body. Only if these sources do not have the answer, ask the user. Find them now, once for the entire migration. If a path is already on disk, the user does not need to provide it.
   1) If the user provided a path in the request or through the orchestrator, use it. Go to step 3.
   2) Search for git clones on disk. Use only directories with source code. `~/.m2`, `.gradle`, `.jar`, extraction, and decompilation are prohibited:
      ```
      find ~ /home /opt /work /data -maxdepth 6 -type d -name .git \( -path "*platform-v-at*" -o -path "*pvat*" -o -path "*perfeccionista*" \) -not -path "*/.m2/*" -not -path "*/node_modules/*" 2>/dev/null | sed 's#/\.git$##' | sort -u | head -20
      ```
      If the command finds directories, examine ONLY directories in its output. Do not open other folders on the computer: the home directory, projects folder, adjacent projects, or kit folder. They contain the user's personal files and other people's files that do not relate to the migration.
      Do not use: `ls ~/IdeaProjects/`, `ls ~/projects | head -40`, `ls <соседний проект>`, or a second `find ~` with other names. If the output is empty, go directly to substep 5.
      For each directory found, determine what it is:
      `ls <путь>; grep -m5 -nE "<module>|<artifactId>" <путь>/pom.xml 2>/dev/null`.
      If framework modules (`rest`, `kafka`, `database`, `websocket`... as in «Модули фрейма» in the passport) are subdirectories with their own `src/main/java`, it is **framework source code**. If its name contains `draft`, or the project only connects the framework as a dependency and contains tests, it is an **example project**. If neither condition applies, it is not suitable. If you find multiple framework source directories, use the one with the most recent commit (`git -C <путь> log -1 --format=%cd`).
   3) Update it: If `git -C <путь> status --short` is empty, run `git -C <путь> pull --ff-only` with a timeout of 120 seconds. If it times out, stop the command and treat it as a failed `pull`. Do not change the branch. If there are changes or `pull` failed, use the existing files and record the reason. Record the version: `git -C <путь> log -1 --format="%h %cd"`.
   4) Find the documentation folder in the source code: `find <путь> -maxdepth 3 -type d -name docs`.
   5) If you did not find the framework source code, ask the user one question in the chat now. This question is permitted in Stage 1. Wait for the answer:
      «Чтобы реже спрашивать вас по ходу миграции, мне нужны исходники фрейма PVATF. Укажите,
      пожалуйста, полный путь к ним на этой машине или адрес git-репозитория - склонирую
      сам. Если исходников нет - напишите «нет».»
      If the answer is an address, run `git clone --depth 1 <адрес> ~/pvatf-sources/<имя репозитория>` with a timeout of 600 seconds. If it times out or fails, write `-` in the passport and the reason in the map log. Then go to step 4. If the answer is a path, go to step 3. If the answer is «нет», write `-` in the passport.
   6) Write in the passport: for «Исходники фрейма», the path, version (`<хэш> <дата>`, `обновлено` / `не обновлено: <причина>`), and `docs` folder; for «Проект-пример», the path or `-`.

**Close the stage with the script** (timeout 60 seconds):
```
python3 .gigacode/skills/migration-map/scripts/map.py done 1
```
- If the exit code is 0 and the output contains `ОК: Этап 1 отмечен`, the stage is closed. If there is a `СТОП` line, tell the user its text and end the chat. The next stage starts in a new chat.
- If the exit code is 1, the script lists missing items. Complete each item and run it again.
Do not set `[x]` or `map_stage` by editing the map. Use `map.py done 1`. The script marks the stage only when it passes the gates.

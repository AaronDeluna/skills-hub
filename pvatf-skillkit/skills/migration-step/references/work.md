# Work on the substep (unit): Steps 3-5

This is part of the `migration-step` skill. For the main rules and reading order, see `SKILL.md`.
«Если упёрся» and «Таблица решений по умолчанию» - `references/stuck.md`.

**Manager mode (default): use only Step 3 from this file (documentation before the executor starts, `references/manager.md`, п.2).** The executor agent `pvatf-executor` does Steps 4 and 5 in this mode (read project files and change code).

## Step 3 - Get the documentation (doc notes first, then agent)

**Unit of type `review` and `review` substep of a technology unit:** Do not do Steps 3, 4 and 5. Read `references/review-subagent.md` instead. Follow section «Порядок работы в юните `review`». Find the text of the `MR` rule for the finding by its number: `grep -n "MR-<n> ·" .gigacode/skills/migration-step/references/code-rules.md`. Read only that rule. Then do Step 6 (`references/check.md`, п.1, 2, 6, 8, 10) and Step 7 (`references/close.md`).

1. Read all of `references/doc-subagent.md`. It contains rules, the agent task and the record template.
2. The substep doc notes are already in `.gigacode/data/migration/tmp/docs-now.md`. `unit.py rules` puts them there (Step 5, п.1). If you have not run it, run it now. Read the whole file. Do not read the whole doc notes file.
3. Go through the steps in «Что сделать» of the card. For each step, ask: «каждое имя из PVATF, которое мне тут нужно написать (класс, аннотация, метод, зависимость, параметр конфигурации), есть в прочитанных записях?»
   - If yes, add the exact name and record ID to «Таблицу подтверждений» in the card.
   - If no, first run `notes.py find <tech> <слова>` with two sets of words. See `references/doc-subagent.md`, «Сначала конспект». The doc notes often already contain an answer from map construction or earlier substeps. If you find it, add it and its ID to «Таблицу подтверждений». If not, this is a question for the agent. List these questions with the `notes.py find` output for each one.
4. If there are questions, start agent `pvatf-docs` (use the task template, no more than 5 questions per run). Do NOT call `get_pv_at_doc` yourself. Phrase questions about an action («как
   <сделать то-то> в <технология>»), not an old class name.
5. Add the answers as new records to the technology doc notes IMMEDIATELY. Add their IDs to «Док-основание» and «Таблицу подтверждений» in the card.
6. If the answer is `найден частично` or `НЕТ В ДОКЕ`, ask again under the rules in `references/doc-subagent.md` (different wording). If the final answer is `НЕТ В ДОКЕ` for a question required for the step, go to «Если упёрся».
7. If the agent answers `MCP НЕДОСТУПЕН`, **СТОП**. Do not execute the unit without documentation. Keep status `in-progress`. Record the reason in «Где остановился».

## Step 4 - Read the unit files (only these files)

1. Read the files in table «Файлы юнита». Do not open other project files. Exception: 1-2 files that the card directly refers to as examples.
2. Count the tests and record «число тестов до» in the card:
   ```
   grep -cE "^\s*@Test\b" <файлы юнита>
   ```
3. **Representative test - run BEFORE changes.** Do this only if the card has a test. Skip this item for `env` and `core`-`new`: they have no test. Run with a 10-minute limit: `timeout 600 <команда из карточки>`. If `timeout` is unavailable, run the command as is. Stop it yourself if it runs for more than 10 minutes. If it exceeds the limit, do not run it again. It is not a fast test; see «Если упёрся».
   Run the command from section «Показательный
   тест» of the card. Record the result in «Проверки» (`зелёный` / `красный: <ошибка в 1 строку>` / `не запускается: <причина>`). This is the baseline. If it fails or does not start before your changes, do not fix it. Record the result and compare it after migration. If the card has `-` with a reason instead of a test, skip this item.
4. Map each location in the files to a card step and a row in «Таблицы подтверждений». If a location has no row, return to Step 3. If the documentation has no answer, go to «Если упёрся».

## Step 5 - Migrate

1. **Rules for this substep (unit) - only these rules.** The script takes the numbers from «Правила подшага» in the card. For a regular unit, it uses «Правила юнита». If the field is empty, it uses the substep type. The script puts the rule text in a file:
   ```
   python3 .gigacode/skills/migration-step/scripts/unit.py rules M-<nnn> S-<nn>
   ```
   Read all of `.gigacode/data/migration/tmp/rules-now.md`. If the script prints `ОШИБКА: не найдены в code-rules.md`, a number in the card is incorrect. Correct the card and run the command again. Do not read all of `references/code-rules.md`. The checker also needs `rules-now.md` (Step 6, п.9). Do not delete or commit it. For a regular unit (not `tech`), do not write the substep number.
2. Do the steps in «Что сделать» in the card in order. For a `fix` unit, do the rows in «Находки (что исправить)» from top to bottom. After each card step, add one line to «Что сделано».
   **Where to put code (architecture plan).** Before you create a file or add a method:
   - If a file with action `создать` in the card is in section 3 of the plan, create it. Write only what matches its «За что отвечает» in the file.
   - If you need a method (a new action or common logic), find a class with the applicable responsibility in sections 3 and 5 of the plan. Add the method there. If the same method already exists, call it. Do not write a second method.
   - If the plan has no applicable class, you can create ONE new class per unit. For a technology unit, this limit applies to each substep. Give the class one responsibility in one sentence and a descriptive name (not `Utils`/`Helper`/`Common`). The class must have a caller. Immediately add a line to «Добавлено по ходу миграции» in section 5 of the plan. Add a line to «Что сделано» in the card. If you need a second such class, the plan is incomplete. Create that class and add it to section 5 of the plan. Add a line to «Входящие»: `решить человеку: план неполный, добавлены классы <...>`.
   - If code does not match the responsibility of the class where you want to add it, do not add it there as an extra change. Follow the items above.
3. **Checks - use framework matchers.** Read `references/matchers.md`. It explains framework checks and the words to use in documentation questions about a matcher. List all DIFFERENT types of checks in the unit files. For each type not yet in the doc notes, ask the documentation agent (Step 3). In a `usage` unit, replace each old check (`Assertions`, `assertEquals`, `assertThat`, a custom assert class, a custom response wrapper, manual JSON parsing for comparison) with a framework matcher/condition. Check the same thing as before (`MR-9`, `MR-11`). Change only the method. **Do not change an assert mechanically.** If the code extracts the checked value manually from a response, database row or message (DTO getter, `jsonPath().get`, custom check method), trace the chain back. Rewrite the whole chain: the method returns the object for validation, the check uses `.should(...)`, and you delete unnecessary DTOs and check methods (`MR-41`, «разбери всю цепочку»). If the required matcher is not in the doc notes, ask the documentation agent (Step 3). If it is not in the documentation, see «Если упёрся».
4. Write only what the table confirms. Replace old code. Do not leave it in comments. Delete old comments that described the previous implementation with that implementation.
5. **Delete the unit legacy.** Go through «Legacy под удаление в этом юните» in the card. Before you delete each class/package, check that no references to it remain:
   ```
   grep -rln "<ИмяКласса>" --include=*.java --include=*.kt --include=*.xml --include=*.properties --include=*.yml --include=*.yaml . | grep -v "/target/\|/build/"
   ```
   - If the output is empty or contains only the file to delete, delete it (`git rm <файл>`).
   - If references are in files of this unit, first complete migration of those locations.
   - If references are in files OUTSIDE the unit, do NOT delete or change those files. Record who still references it in «Входящие» in the map. For `cleanup`, see the legacy row in «Если упёрся».
   Delete a build dependency/plugin in the same way. First use grep to make sure the project has no imports of its packages. Delete it from ALL build locations at once, not only from the module:
   ```
   grep -rn "<artifactId или имя библиотеки>" --include=pom.xml --include=*.gradle --include=*.kts --include=*.toml --include=gradle.properties .
   ```
   Maven: `<dependency>`/`<plugin>` in modules, `<dependencyManagement>`/`<pluginManagement>` in the parent, version property in `<properties>`, `<exclusions>` for it. Gradle: `dependencies`/`plugins` blocks, lines in `gradle/libs.versions.toml` (`[versions]`, `[libraries]`, `[bundles]`, `[plugins]`), `gradle.properties`, `buildSrc/`. If a location is in grep output but not in the card, it is the «лишний файл» case in «Если упёрся». The change is mechanical. Add the file to the card with the note `добавлен по ходу`.
6. If an old class is NOT in the card and your changes leave it unused in the project (grep shows zero references), delete it too. Add it to the card with the note `удалён - больше не используется`. This is the only permitted extension of the file list.
7. Do not reformat lines that you do not change. Do not rename or move classes unless the card steps specify this.

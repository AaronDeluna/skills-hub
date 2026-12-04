# Stage 4 - Architecture problems (section 3 of the map) and the architecture plan

This is part of the `migration-map` skill. For general rules, see `references/core-rules.md`. For map rules and stage order, see `SKILL.md`.

The target architecture is **the architecture in the framework documentation** (the sections about project structure and layers). First, read entry `D-common-3` in `doc-notes/common.md`. If it is incomplete, start a documentation agent (technology `common`) with these questions: «какие слои и пакеты должны быть в проекте автотестов», «где должна лежать логика шагов - отправка запросов, запросы в БД - в тест-классе или в отдельном слое (Flow, steps), пример», «что в каком слое лежит», «кто кого может вызывать», «что фрейм запрещает в структуре проекта». `notes.py merge common migration/doc-notes "этап 4"` moves the answers to `doc-notes/common.md` (for the order, see `references/subagents.md`, section 1). Write the target architecture in 5-10 lines at the start of section 3 of the map. Compare the project with it and record the differences. For what to find and the commands, see `references/inventory-guide.md`, section «Архитектура».

For each problem, write one line `A-<n>`: what is wrong -> where (modules, number of files, 1-2 examples) -> what is correct -> basis (`D-<tech>-<n>` or `нет в доке - на решение человека`) -> when to fix it: `вместе` (it disappears when the code is moved to PVATF per the documentation) or `после` (separate work after migration). Fix the architecture AFTER migration. The deadline `до` is not permitted. If you think a problem prevents migration, add a question for the user in section 6.

Bad architecture is also migration work: each `A-<n>` must be in a migration unit at Stage 5. Do NOT make a migration unit for a problem without a basis in the documentation. Add a question in section 6. The user makes the decision.

**Architecture plan - file `.gigacode/data/migration/ARCHITECTURE.md`.** This is the planned project architecture AFTER migration: layers, package tree, and a table of classes and their responsibilities. The agent that executes migration units uses it to decide where code belongs and to prevent unnecessary classes. Build it here, after the `T` blocks for all technologies:
1. Read `references/architecture-template.md` for the template and rules.
2. Build section 1 (layers) and section 2 (package tree) from the target architecture at the start of section 3 of the map. If the step style in the passport is `flow`, the step layer in the plan uses flow classes. Build section 3 with the template part «Если стиль шагов - flow». Decide which flows are necessary from the test scenarios (which steps occur consecutively in one test), not from the old classes. Keep the names of existing packages that fit. Create a new package only if there is no place for the layer.
3. Build section 3 (classes) from the `T` blocks («Что будет», «Слой шагов», «Данные проекта») and the `A` problems. Include all new classes, all classes that stay, test classes, and data, with one line per package. Apply the 10 template rules to EACH line: one responsibility, no duplicates, a caller, a clear name, one technology, not one class for everything, no unnecessary classes, a base test class, agreement with the `T` block, and no unnecessary items in layers (one base class per technology, no facades or nested classes).
4. If the plan differs from the `T` block, correct the `T` block and the plan to make them agree. Examples of a difference: an unnecessary class, two classes for one task.
5. If you cannot decide how to divide step classes (by API, entity, or service), first examine the current project and entry `D-common-3`. Ask the user only after the question filter.

**Size stop** - `map.py done 4` announces it with the line `СТОП`.

Check that `ARCHITECTURE.md` exists. Check that each line in section 3 has «За что отвечает» and «Кто вызывает». Close the stage:

**Close the stage with the script** (timeout 60 seconds):
```
python3 .gigacode/skills/migration-map/scripts/map.py done 4
```
- Exit code 0 and line `ОК: Этап 4 отмечен` -> the stage is closed. If there is a `СТОП` line, tell the user its text and end the chat. The next stage starts in a new chat.
- Exit code 1 -> the script lists missing items. Complete each item and run it again.
Do not set `[x]` and `map_stage` by an edit to the map. Use `map.py done 4`. It marks the stage only when the gates pass.

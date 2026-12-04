# Stage 5 - Divide the work into migration units (section 4 of the map + cards)

This is part of the `migration-map` skill. For general rules, see `references/core-rules.md`. For map rules and stage order, see `SKILL.md`.

**Resolve all questions now, before the work.** After approval of the map, the agent does not ask questions. The user can start a batch of migration units and leave. Before you write cards, examine each `migrate` technology. Resolve each decision yourself from the project and documentation, or add a question in section 6 now:
1. Fill «Данные подключения» and «Как проект пользуется технологией сейчас» in the `T` block. Fill the technology's «Перенос в фрейм» table in `CONNECTIONS.md`. Each key has a value or an entry in «Чего фрейму не хватает». Each action from «Что вызывается и кем» is in the doc notes (the framework can do it).
2. For each TYPE of check in the technology inventory, find a matcher in the doc notes. The types include field equality, number, date, null, size, database cell, and array against table. Alternatively, record the decision «стандартный ассерт» / «цикл с `.shouldSoft` по элементам». Search with `notes.py find <tech> <слова>`. Do not open the doc notes file (`references/subagents.md`, «Файл конспекта целиком не открываешь никогда»).
3. Put each method that parses a response into a DTO in a `usage` substep. Include the step «метод возвращает валидируемый объект, DTO <имя> удалить, вызывающие <файлы> перевести на `.should(...)`» (`MR-41`).
4. Select a representative test command and a fast test. If tests cannot run locally, record this in the passport. The agent will close the substeps by compilation.
5. Put remaining questions in section 6 now, as one list.

**Gate before Stage 5: answers first, then migration units.** Do not create migration units while section 6 of the map has a question with `ответ: -`. Otherwise, the cards need changes after the answers.
1. Read section 6 again. Apply the «Фильтр вопросов» again to each unanswered question. If a question fails the filter, resolve it as the filter instructs. Remove it from section 6.
2. If no unanswered questions remain, continue and create migration units.
3. If questions remain, **СТОП, do not create migration units.** Leave `map_stage` at `5`. Do not mark the stage. Show the user a list of these questions, each with the answer options from the map. Omit «Другое» and «Укажу своё значение»: the question window always has a field for a custom answer. Politely say: «Чтобы продолжить, нужны ваши ответы на вопросы ниже. После этого разобью работу на
   юниты». If the user answers in the same chat, enter the answers in section 6. Update rows `G`, `L`, `T` and the technology table from the answers. Return to item 1. If the user does not answer, end the chat.























A migration unit is a complete piece of work. Keep the number of migration units small. With small migration units, the agent writes more than it does and loses the thread between units.

- **A `migrate` technology is ONE `tech` migration unit.** All REST work is one migration unit. Database work is another. Each migration unit has **substeps** `S-<nn>`: разбор -> `env` -> `core` -> `usage` -> `cleanup` -> `review`. Execute the substeps in strict order, consecutively in one chat. If the chat ends early, the migration unit stays `in-progress`. Continue from the first incomplete substep in the next chat.
- Other migration units are small and fit in one chat: phase 1 `env` (Java 17, dependencies), `arch` (phase 3), and phase 4 `cleanup`.

A substep is a piece of work after which the project compiles.

**How to read this stage.** Phase 2 `env`, `core`, `usage`, `cleanup`, and `review` are SUBSTEP TYPES within a `tech` migration unit. Phase 2 has no separate migration units of these types. Where the text below says «файлы юнита» for a technology, read «файлы подшага».

**Size (strict limits):**

| Migration unit type or substep type | Limit |
|-----------|-------|
| `env`, `core`, `arch` | At most 6 files to change AND at most 1000 source lines in total |
| `review` | At most 15 files (agents read them, not the agent that executes the unit); for more files, use consecutive `review` substeps |
| `usage` | At most 3 files AND at most 600 lines in total - the substep is smaller because it rewrites code |
| `cleanup` | Its own limit - see below (do not read files for deletion) |

If you are not sure that a substep fits, divide it. A technology migration unit can have any number of substeps: 30 small substeps are better than 8 large ones. Put a file longer than 600 lines in a separate substep with only that file. The `usage` line limit does not apply to that substep. If a substep does not fit, divide it by package, subpackage, or class name alphabetically. Use exactly one migration unit per technology. Do not divide a technology into multiple migration units.

**Layers.** Each file with old code belongs to one of two layers. Use these criteria:

| File criterion | Layer |
|---------------|------|
| Imports an old technology package (from the `G` matrix) and has NO `@Test` - clients, base classes, helpers, utilities, wrappers, custom assertions, configuration | old core |
| Has `@Test`; OR does not import the old technology but calls old core classes (steps, scenarios, tests) | upper level |

**What happens to each layer (`core_mode` in the `core` substep card).** Select one mode for the whole map from `scope` in the map header:

| `scope` | `core_mode` | Old core | Upper level |
|---------|-------------|----------|-------------|
| `full` (standard migration) | `new` | **Do NOT migrate or change it.** It stays as is until tests no longer use it. Delete it in `cleanup`. | `usage` substeps rewrite steps and tests to the target picture `T-<tech>`: directly to framework mechanisms, checks to matchers. They no longer reference the old core. |
| `core` (core only, do not change tests) | `in-place` | Replace the internals of core classes with framework calls. Keep public methods (names, parameters, return types). | Do not change it. It continues to call the core. |

A `core` substep in `new` mode creates **the new technology foundation from the target picture**. This must exist BEFORE the first test is rewritten: configuration and setup classes for the framework service, and **technology step classes**. The step layer in `T-<tech>` has action methods that call the framework and return an object that can be validated. The substep also moves project data (endpoints, request body DTOs, requests) to their locations in `T-<tech>`. It creates new files and does NOT change the old core. The documentation may require no new items except the configuration from `env`, and step classes may already exist. In this case, the technology has no `core` substeps. Record this. If a step class is large, use multiple `core` substeps, one group of actions per substep. Each subsequent substep adds methods to the same class.

In `new` mode, these steps are forbidden (check each card): «перевести `RestHelper` на
PVATF», «заменить в `BaseApiTest` RestAssured на клиент фрейма», «создать класс-обёртку над
сервисом фрейма с прежними методами». Old intermediary classes belong only in `cleanup`.






















**Phases and order (top to bottom, in execution order). Do not change the order.**

Create migration units only for technologies with the `migrate` decision. Technologies marked `keep` do not participate in phases 1-2 and 4 (map rule 4).

| Phase | Migration unit type | Contents |
|------|-----------|------------------|
| 1 | `env` | **Java 17 - the first migration unit (`M-001`) if the passport version is below 17.** The technology is `common`. Change the Java version to 17 in ALL build locations from the passport (compiler properties, `maven-compiler-plugin`, `sourceCompatibility`/`targetCompatibility`, toolchain, `jvmTarget`). Fix compilation failures caused by this change. Do nothing else in this migration unit: no framework dependencies or framework code. If the version is already 17+, omit this migration unit. Do not change CI files (Jenkinsfile, `.gitlab-ci.yml`) that specify a JDK. Record a question for the user. |
| 1 | `env` | **Dependencies.** Connect PVATF and its modules for EACH `migrate` technology. Use dependencies and plugins strictly from the documentation. Use framework and perfeccionista versions from the passport row «Версии фрейма» (`get_pvat_release_notes`). Write explicit versions in the migration unit card. A passport version marked `(без MCP: ...)` is not verified as the latest. Put `не подтверждена (без MCP)` next to the version in the card. Add a question to section 6 of the map: «Ставить версию <версия> из <источник> или назовёте другую?». Use ONE migration unit for all technologies. If there are more than 6 build locations, use multiple migration units by module. Do not change old dependencies here. |
| 2 | `tech` | **Complete each technology in sequence - one `tech` migration unit per technology.** Follow the «Порядок» column in the passport: `common` first (the framework base environment), then `rest`, then `db`, and so on. Order the substeps in the migration unit: (1) `разбор` - who uses the technology and how; (2) `env` - its configuration and environment; (3) `core` - its new foundation: step classes; (4) `usage` - move consumers to step classes and checks to matchers: steps and intermediate classes first, then tests; (5) `cleanup` - delete its legacy from table `L`; (6) `review` - agents review THIS technology's code and the executor fixes findings. Each technology migration unit depends on the previous technology migration unit. |
| 3 | `arch` | **Architecture.** Use small migration units for `A-<n>` problems with the deadline `после`. Put one problem or part of it in each migration unit. Include architecture code changes for `keep` technologies here. |
| 4 | `cleanup` | **Final cleanup.** Include shared legacy that does not belong to one technology (shared old dependencies, empty packages). |
| 5 | `markup` | **Test markup** with allure-annotations is the last migration unit, when the code uses the framework. Create it only if the passport has `Разметка: нужна`. Use one migration unit. If more than 15 test classes need annotations, use multiple migration units by package. For details, see «Юнит разметки» below. |

Each substep type in a technology migration unit does this in `new` mode (standard migration):
- `core`: creates the new technology foundation from `T-<tech>` (see above). It does not change the old core.
- `usage`: rewrites steps and tests to match `T-<tech>`. Steps call the framework through the technology base layer (`MR-49`), not the old core. Tests call steps and stay clean. A test class contains only the scenario, with no helper (private) methods for requests, SQL, file reads, or mapping (`MR-42`). If a test needs an action that the step classes do not have, include the step class file in this substep (action `изменить`). Add the step «добавить метод <имя> в <КлассШагов>». **Work from the bottom up, one level at a time.** Level 1 contains classes that call the old core themselves (usually steps). Level 2 contains classes that call level 1, and so on up to tests. Put all level N+1 substeps after all level N substeps in the substep table. Keep public methods during the rewrite of the lower level. Thus upper levels compile. Identify the level with `grep -rl "<ИмяКласса нижнего
  уровня>" --include=*.java --include=*.kt <src>`. Put the level in the substep name («rest, уровень 1: шаги заказа»). The `usage` substep also replaces old assertions and custom checks with framework matchers (map rule 5). The test meaning stays the same: the same actions, data, and checks. Do not keep an intermediate step class that only passed calls to the old core and became an empty layer after the rewrite. Put it in `L`.
- `cleanup`: deletes all technology legacy: the old core, wrappers, custom assertions, old dependencies, and configurations. No old implementation remains after it.
- `review`: ALWAYS create it as the last substep in the technology migration unit. The exception is `common`: the `review` of the first technology after it checks its classes. Agents check technology code against `MR` rules (`var`, full names instead of imports, remaining assertions, intermediary layers, logic in test classes, long methods, duplicates). The executor fixes findings. The next technology follows the previous one as an example. Find errors before they recur. Include all files created or changed in this migration unit's `core` and `usage` substeps that are not deleted. Include framework configuration classes (`common`) in the `review` of the first technology after `common`. The final review of the whole project is not a map migration unit. The `migration-review` skill does it when all migration units are `done`.

**Technology chain: connect what you create.** A technology migration unit is one chain. Each substep continues the previous one. First find who uses the technology and how. Then create step classes for these uses. Then move EACH consumer to them. Then delete the old items. Then review.

A **technology consumer** is a file that uses the technology itself in one of three ways: through the old library; through an old core class; or **directly through a framework service, bypassing the step layer**. In the third case, the project already partly uses the framework. A test directly calls a framework service and builds a request, or multiple step classes repeat this logic. Old imports do not reveal the third case. Search for it separately with framework service call names from the technology doc notes:
```
grep -rlE "<старые пакеты технологии>|<классы старого ядра>" --include=*.java --include=*.kt <src>
grep -rlE "<обращение к сервису фрейма из D-<tech>-n>" --include=*.java --include=*.kt <src>
```
Remove the step classes from the plan from the second list. The other files are consumers. They repeat the same logic, which belongs in a step class. Record both commands and the consumer list with their actions in «Разбор технологии» in the card.
































Chain rules (check each `migrate` technology before you write its card):
1. **Do not create a class for future use.** A `core` substep creates a step class only if it has consumers. The class methods are actions that consumers do themselves now. If there are no consumers, omit the class from the plan and card.
2. **Connect each created class in the same card.** After the `core` substep that creates the class, add `usage` substeps that move consumers to it. Include this step: «заменить в <файл> обращения <какие> на вызовы `<КлассШагов>.<метод>`; свой код запроса
   из файла убрать».
3. **Put each consumer in exactly one `usage` substep.** Put a file for multiple technologies in the migration unit of the last technology. If there are 40 consumers, there will be many `usage` substeps. This is correct. Do not omit consumers.
4. **End the migration unit with checkpoints** that prove the chain is complete: no old code remains, only step classes call the framework, and each created class has a caller.

In `in-place` mode (`scope: core`), there are no new step classes. Rules 1-3 do not apply.

**Defer files for multiple technologies.** An upper-level file uses a technology if it imports its old package, calls an old core class, or calls another deferred file. Do NOT split a file that uses TWO or more `migrate` technologies (a test uses REST and a database). Do not change it twice:
- Put the whole file in the migration unit of the LAST of its technologies in the «Порядок» column (REST + database -> `db` migration unit). Omit it from all substeps of earlier migration units.
- Rewrite it once for all its technologies there. The new foundation of earlier technologies already exists by then. In «Что сделать» for that `usage` substep, name the `T` blocks of all technologies in the file. Put «(rest + db)» in the substep name.
- Do not count `keep` technologies.
- **Delete old items needed by deferred files with those files.** Do not delete an old core class, dependency, or configuration of an earlier technology in its `cleanup` if a deferred file uses it. Mark its `L` row in «Технология» with the technology where the LAST file that uses it migrates. Delete it in that migration unit's `cleanup`. Delete all other old items in their own migration unit. Run this check: `grep -rl "<ИмяСтарогоКласса или старый пакет>" --include=*.java --include=*.kt <src>`. If the output contains a deferred file, move the `L` row.
- After the last technology migration unit, no old items remain anywhere. Deferral does not mean retention.
During an earlier migration unit, deferred files compile against the old code as before.

In `in-place` mode (`scope: core`), `core` substeps replace the internals of the old core and keep public methods. The map has `usage` and `cleanup`, but they wait for the move to `full`. When the user moves to `full`, `usage` substeps still rewrite tests directly to the framework per `T-<tech>`. The `cleanup` substeps delete old core wrappers.

Order rules:
- Put migration unit table rows in EXACT execution order: all phase 1, then each technology in turn. Use one `tech` migration unit per technology. Its substeps are `разбор` -> `env` -> `core` -> `usage` -> `cleanup` -> `review`. Then put phase 3, phase 4, and phase 5.
- If the «Java 17» migration unit exists, put it first in the table. All other phase 1 migration units depend on it. The framework cannot connect to a project on old Java.
- In «Зависит от», make the `common` technology `tech` migration unit depend on the phase 1 dependency migration unit. Make each subsequent technology `tech` migration unit depend on the previous technology's `tech` migration unit. The card's «Подшаги» table sets substep order. Substeps have no dependencies.
- For `review`, include all files created or changed by this migration unit's `core` and `usage` substeps that are not deleted. The target picture is the `T-<tech>` block. The representative test is a fast test of this technology. The review checks only this technology, not the whole project.
- Do architecture AFTER migration. First move everything to PVATF. Then change the project structure.
- **Only for `in-place` mode: if a public core method cannot stay unchanged**, its parameters or return type expose an old technology type. Put that core class in one `core` substep WITH its callers. Write «сигнатура меняется,
  вызывающие файлы включены» in the card. If callers exceed the substep limit, do not decide yourself. Add a question for the user in section 6.

**Delete legacy immediately, not «когда-нибудь потом».** After a technology migrates, put its `cleanup` as the next substep in the same migration unit. Each next chat starts with empty memory and limited context. Old code left in the project appears in search and reads. It consumes context and suggests the old method to the executor instead of the framework. After a technology's `cleanup`, NOTHING of its old implementation may remain: classes, dependencies, build versions, or configurations. One exception is old items used by deferred files (see «Файлы на несколько технологий - откладываются»). Their `L` row is marked with the technology of the last such file. Delete them in that migration unit's `cleanup`.

**Divide technology cleanup into multiple small `cleanup` substeps.** Use this division:

| `cleanup` substep | What it deletes | Limit |
|----------------|-------------|-------|
| code | classes and packages from table `L`: old core, wrappers, helpers, custom assertions | at most 15 files to delete per substep; for more, use multiple substeps by package |
| build | dependencies, plugins, versions, exclusions from ALL build locations (`L` rows of type «зависимость»/«плагин») | one substep; AFTER the «код» substeps |
| configurations and resources | old properties, yml, templates, test resources | one substep; if fewer than 5 `L` rows have this type, combine with the «сборка» substep |

Order cleanup as follows: code -> build -> configurations. Do not delete a dependency before deletion of the last class that imports it. Include these completion criteria for EACH `cleanup` substep: the project compiles, the representative test passes, and grep finds no old packages or names from its `L` rows in the whole project.

**Migration scope (`scope` in the map header).** ALWAYS create migration units and cards for the whole migration and all phases, regardless of scope. Scope only specifies what to execute now:

| `scope` | When | What to execute |
|---------|-------|-----------------|
| `full` | default; «мигрируй проект» | all phases |
| `core` | the user requests migration of the core only, with no test changes | phase 1 `env` migration units; only `разбор`, `env`, and `core` substeps in `tech` migration units. The `usage`, `cleanup`, and `review` substeps and `arch` migration units stay `todo` and wait. |











































**Markup migration unit (`markup`, phase 5).** Create it only if the passport has `Разметка: нужна`. It depends on the last phase 4 migration unit. If there is no phase 4, it depends on the last preceding migration unit. Use `references/unit-card-template.md`, `tech: common`, `phase: 5` for the card:
- In «Файлы юнита», include the base test class from `ARCHITECTURE.md` and test classes that need their own layer annotation (`references/markup-rules.md`, sections 2-3). Include test classes without a base class that lack at least one kit annotation. Put shared annotations above those classes (rules section 2, item 1). Also include build files if the `allure-annotations` dependency is absent. If the passport has `версия: поднять`, include the file that specifies the version. If the project does not specify it, include the build file of the module with tests. If the passport has `версия: не определена`, include build files of modules with tests. The agent will build the tree before changes and decide. Use action `изменить`. Take test classes from the plan, not the old code. Old classes no longer exist by phase 5. Do not list test classes that only need `@TmsLink` from a test method annotation key (`@DisplayName`, `@Zephyr` and others) in advance. The agent's recheck finds and marks them in all test directories (markup rules section 6).
- In «Что сделать», add one item per file with annotations and values from the passport row «Разметка». Put shared annotations (`@System`, `@Team`, `@TestStage`, shared `@Regress` and `@Story`) only above the base class, not its descendants. If `system` has multiple КЭ, each test class has its own `@System` (subsection «КЭ» of markup rules section 4). The recheck adds `@TmsLink` from test method annotation keys (last item). If `версия: поднять`, put `поднять
  allure-annotations <версия> -> 2.0.2` in the build file as the first item. If the value is `-`, do not add that annotation. Record this in the card.
- For «Показательный тест», write `-`. Check markup by compilation and grep.
- Always put `перепроверка: раздел 6 правил разметки -
  ключи тест-кейсов без @TmsLink, набор агента, импорты, @DisplayName не изменён` as the last item in «Что сделать».
- For «Критерии готовности», require a clean recheck (rules section 6) and project compilation. The check commands in rules section 5 must find markup in each test class, directly or through a base class.

**Migration units create only what the architecture plan contains.** Each file with action `создать` in a card is a class from section 3 of `ARCHITECTURE.md`. After you write a card, enter the migration unit and substep number (`M-003 S-03`) in the «Юнит» column of the class row in the plan. If a class is absent from the plan, add it to the plan first under the template's 10 rules. Then add it to the card.

For each migration unit:
1. Add a row to the table in map section 4: `M-<nnn>`, phase, type, technology, name, dependency, file count, status `todo`.
2. **Create a `tech` migration unit card with scripts and agents, from files, not memory.** Read `references/card-subagents.md`. Follow it for each technology: technology analysis with `analyze.py` (5.1) -> `card.py new` draft and card author (5.2) -> `card.py` (5.3) -> card checker (5.4) -> correction (5.5). Do not write the `tech` card yourself. Prepare inputs for the agents and accept the result. Write the other small migration units (phase 1 `env`, `arch`, phase 4 `cleanup`) yourself, STRICTLY per `references/unit-card-template.md`. Check them with the same script (`python3 .gigacode/skills/migration-map/scripts/card.py M-<nnn>`). Include the exact file list, «что сделать» steps with references to `G-<n>`/`A-<n>`/`L-<n>`, documentation basis `D-<tech>-<n>`, completion criteria, and code rule numbers. Use «Правила подшага» / «Правила юнита» per the table in `references/tech-unit-template.md`, rule 16.
3. **«Показательный тест»** is a required card field. In a `tech` migration unit, each substep has this field, plus one technology test in checkpoint `C7`. It is ONE fast test that proves successful migration of the migration unit. Run tests only where logic changed:

   | Migration unit type | Check |
   |-----------|-----------------|
   | `env` (Java 17, dependencies, configuration, environment) | ONLY compilation. Do not run tests. Write `-` in the test field and the reason `env - проверяется компиляцией`. |
   | `core` in `new` mode | compilation only (`-`, reason below) |
   | `core` in `in-place` mode, `usage`, `cleanup`, `arch`, `review` | compilation + one fast representative test |

   **The test must be fast.** A 40-minute test is not suitable as a representative test. Select it as follows:
   - If reports of earlier runs exist (`find . -path "*surefire-reports*" -name "*.xml" -o -path
     "*test-results*" -name "*.xml" | head`), take the duration from the `time` attribute. Select a test faster than 60 seconds. Record the duration in the card.
   - If there are no reports, select by code. The test and its calls must have no waits or polls (`sleep`, `await`, `Awaitility`, `waitFor`, `poll`, `timeout` in minutes). They must have no UI or browser and no container startup. Use at most 5 actions, one request, and one check. Write `время неизвестно, выбран по коду` in the card.
   - Do not select tests with tags or names `slow`, `long`, `e2e`, `load`, `performance`, `regress`, `smoke-full`.
   - From suitable fast tests, select the one that covers the most places to migrate.
   If no fast test covers the places to migrate, write `-` and the reason `быстрого теста нет`. Do NOT create this migration unit's card. Add a question for the user in section 6 about which test to run. After you create the other migration units, stop at the same gate. Complete the card after the answer.

   Select a test that fits the purpose:
   - `core` substep in `in-place` mode: an EXISTING test that calls this migration unit's core classes and covers the most of their methods. Do not change the test. It proves that the core works on PVATF as before.
   - `core` substep in `new` mode: no caller uses the new foundation yet. Write `-` and the reason `новое основание, тестов на нём пока нет`. Close the migration unit by compilation. The technology's first `usage` substep proves it.
   - `usage` substep: a test from the migration unit files or a test that calls classes to migrate. Select the test that covers the most places to migrate. If coverage is equal, select the shortest.
   - `cleanup` substep: a test of this technology already moved to PVATF. It must remain green after legacy deletion.
   - `arch` migration unit: a test that uses the classes to restructure.
   - `env` substep: no test, `-` (see the table above).
   Record the full class path, method name, exact command to run ONE method alone, and expected duration. Do not use a command for the class or whole module.
























































Check coverage and record the result in section 0 of the map. Run the script first. It checks mechanical items across all cards: fields, limits, empty words, consumers, `L`, doc notes, and «создал - подключи»:
```
python3 .gigacode/skills/migration-map/scripts/card.py all
```
If the result is `находок 0`, check the items below that the script cannot see: phase order, dependencies, `G` and `A` coverage, deferred files, and representative tests:
- Section 6 has no unanswered questions except questions about representative tests.
- Check the 5 items in «Все вопросы - сейчас» for each technology. The executor must not face a decision that the map stage could resolve.
- Each `G-<n>` row except `уже PVATF` and `НЕТ В ДОКЕ` is covered by at least one migration unit.
- Each `A-<n>` with a basis is covered by a migration unit.
- Each `L-<n>` is covered by a `cleanup` substep. Each `migrate` technology has complete cleanup: code, build, and configurations. If there are no `L` rows of a type, record this.
- For each old technology library, `L` rows cover ALL build locations that mention it: module, parent, versions, and version catalog.
- Each `usage`, `cleanup`, and `in-place` `core` substep and each `arch` migration unit has a fast representative test. Alternatively, it has `-` with a reason and a question for the user. `env` substeps have no test.
- Each source file with old imports is in a substep: upper-level files in `usage`; old core files in `cleanup` for `new` mode or `core` for `in-place` mode.
- Each `migrate` technology has a `T-<tech>` block. The «Целевая картина» field of its `tech` migration unit card identifies this block.
- In `new` mode, no `core` or `usage` substep changes or reproduces a class from «Чего НЕ будет» in the `T` block.
- A phase 1 migration unit connects dependencies for each `migrate` technology.
- If the passport Java version is below 17, «Java 17» is the first migration unit in the table. Other phase 1 migration units depend on it.
- The `tech` migration units follow the technology order from the passport in the migration unit table.
- No `keep` technology has a `tech` migration unit.
- Each `usage` substep with checks in its files has the step «заменить проверки на matchers фрейма». The step references the doc notes entry about matchers.
- Each `migrate` technology has a completed «Слой шагов» in its `T` block. Each step class absent from the project has a `core` substep that creates it.
- No card has a step that adds a helper method with request, SQL, or mapping logic to a test class.
- Each `migrate` technology migration unit except `common` ends with a `review` substep. That substep includes each file from its `core` and `usage` substeps except files for deletion.
- Each file for multiple technologies is in exactly one migration unit, for its last technology. No `L` row is deleted before migration of the last file that uses it.
- Exactly one substep creates each new class from section 3 of `ARCHITECTURE.md`. The «Юнит» column is complete. No card creates a file absent from the plan.
- Each `migrate` technology card has a «Данные подключения» table that matches its «Перенос в фрейм» table in `CONNECTIONS.md`. The `env` substep's «Итоговый результат» lists framework files and keys with their values from that table. There are no empty values, `TODO`, or `<...>`.
- Each `tech` card substep except `разбор` and `review` has «Правила подшага». Each card of another type has «Правила юнита». The numbers strictly follow `references/substep-rules.md`: the type row plus additions. `card.py` checks this.
- The phase 2 `common` `env` substep has a step for `simplelogger.properties` and dependencies `slf4j-simple` + `slf4j-api` with version `${log.version}`. Each old logger configuration and dependency has an `L` row covered by a phase 4 `cleanup` migration unit.
- For `flow` step style, the doc notes have entries `D-common-7` and `D-common-8`. Each `usage` test with steps has the step «записать тест цепочкой FlowRunner». An earlier `core` substep creates its flow class.
- The `common` technology migration unit creates the base test class with framework annotations or removes old items from it. Each `usage` substep with test classes has the step «унаследовать тест-класс от базового, аннотации фрейма с тест-класса убрать».
- Each `migrate` technology has exactly ONE `tech` migration unit. Its card has substeps of all types in order: `разбор`, `env`, `core`, `usage`, `cleanup`, `review`. If a type is absent, the card gives the reason.
- **The chain of each technology is complete.** Read the migration unit substep names in order, from top to bottom. They tell a connected story: «разобрали, кто обращается -> настроили -> создали шаги -> перевели на них всех, кто обращался -> удалили старое -> проверили». Two commands collect the consumer list: old imports and direct framework service calls. Each consumer is in exactly one `usage` substep. Each class from `core` substeps has `usage` substeps that move consumers to it.
- Each substep has «Что сделать» with named actions, «Итоговый результат», and «Чекпоинт» with a command. Substeps do not contain «мигрировать», «адаптировать», «при необходимости», or «и так далее».
- Each `tech` card has a completed «Чекпоинты юнита» table. Each row has an exact command.
- No migration unit or substep exceeds its type limit.
- The `usage` substeps of each technology go from the bottom up by level, with tests last.
- No migration unit depends on a migration unit below it.

Do not turn `НЕТ В ДОКЕ` rows into migration units. These rows identify individual patterns in a `migrate` technology with no replacement. They wait for the user's answer in section 6.

**Close the stage with the script** (timeout 60 seconds):
```
python3 .gigacode/skills/migration-map/scripts/map.py done 5
```
- If the exit code is 0 and the output has `ОК: Этап 5 отмечен`, the stage is closed. If the output has `СТОП`, tell the user its text and end the chat. The next stage is in a new chat.
- If the exit code is 1, the script lists missing items. Complete each item and run it again.
Do not set `[x]` and `map_stage` by editing the map. Run `map.py done 5`. It marks the stage only when the gate passes.
The script checks that each section 4 migration unit has a card, `card.py all` is clean, «Проверка покрытия» is complete, and no questions are unanswered.

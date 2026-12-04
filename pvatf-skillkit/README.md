# PVATF Skillkit

A kit of skills for an agent (GigaCode CLI) that works with automated test projects on
Platform V AT Framework (PVATF). The kit migrates an existing automated test project to
the framework and checks the result. It adds allure-annotations markup to tests, checks,
sets up and updates the environment, and generates automated tests from test cases (TCs).

The skills serve an agent with limited context. The agent divides large work into small
tasks (units). The project files hold all state. The agent does each task in a separate
chat.

## Capabilities

**Migration to PVATF**

| Task | How to request it |
|--------|---------------|
| Migrate the whole automated test project to PVATF | `/orchestrator Мигрируй проект на PVATF` |
| Do the same with project technologies and an example project | `/orchestrator Мигрируй проект на PVATF. Технологии: REST, Kafka, БД. Проект-пример: /home/user/pvatf-draft` |
| Migrate only the core and leave tests unchanged | `/orchestrator Переведи только ядро, тесты не трогай` |
| Migrate tests after the core | `/orchestrator Теперь переводи тесты` |
| Continue from the last position | `/orchestrator Продолжи миграцию` |
| Complete one unit | `/orchestrator Сделай юнит M-012` |
| Complete multiple small units in one chat | `/orchestrator Сделай с M-001 по M-003` or `/orchestrator Сделай M-001, M-002, M-005` |
| Show completed work and the next work | `/orchestrator Покажи статус миграции` |
| Answer map questions | answer in chat: question number and option, for example `Q-1: вариант 2, путь /home/user/pvatf-draft` |
| Use agents for substeps (manager mode), or do them in the main chat | `/orchestrator Подшаги делай сабагентами` / `/orchestrator Подшаги делай сам` |
| Update the map after major project changes | `/orchestrator Обнови карту миграции` |
| Compress a large map: completed work goes to the archive | `/orchestrator Сожми карту` |
| Check the migration result and create correction tasks | `/orchestrator Проверь миграцию` |
| Check migration when the map no longer exists | `/orchestrator Проверь миграцию. Старые библиотеки: io.restassured, org.assertj` |

**Test markup (without migration)**

| Task | How to request it |
|--------|---------------|
| Check markup against the rules and get a report of problems without edits | `/orchestrator Проверь разметку в проекте` |
| Correct the markup check findings | `/orchestrator Поправь разметку по отчёту` |
| Add missing markup immediately | `/orchestrator Разметь тесты` or `/orchestrator Настрой разметку` |
| Continue markup from the last position | `/orchestrator Продолжи разметку` |

**Environment**

| Task | How to request it |
|--------|---------------|
| Check the environment: build, framework dependencies, configuration, plugins, compilation | `/orchestrator Проверь окружение` |
| Find why the project does not compile | `/orchestrator Почему не компилируется` |
| Add missing environment components from the framework documentation | `/orchestrator Настрой окружение` |
| Connect the framework to an existing project | `/orchestrator Подключи фрейм` |
| Create an automated test project from scratch: pom.xml, directories, dependencies and configuration from documentation, and a base test class | `/orchestrator Создай проект автотестов` |
| Do the same with custom coordinates (otherwise use the directory name) | `/orchestrator Создай проект автотестов. groupId: ru.sber.demo, artifactId: demo-tests, пакет: ru.sber.demo.tests` |
| Do the same from an example project | `/orchestrator Настрой окружение. Проект-пример: /home/user/pvatf-draft` |
| Find whether the framework version is older than the latest version | `/orchestrator Проверь окружение` - the answer includes «самая новая» and a suggestion to update |
| Update the framework to the latest version and correct the code after the update | `/orchestrator Обнови окружение` |
| Update the framework to a specified version | `/orchestrator Обнови фрейм до 3.5.0` |
| Continue an interrupted update | `/orchestrator Продолжи обновление` |
| Restore the framework version and edits to their state before the update | `/orchestrator Откати обновление` |

**Automated test generation from a test case**

| Task | How to request it |
|--------|---------------|
| Generate an automated test from a TMS test case (md, xml or json Zephyr / TestOps / Allure) | `/orchestrator Сгенерируй автотест по ТК tc/CMN-T120.xml` |
| Do the same by key: load the test case from Zephyr through Jira MCP | `/orchestrator Сгенерируй автотест по ТК CMN-T120` |
| Generate an automated test from Allure results | `/orchestrator Сгенерируй автотест по Allure target/allure-results` - if there are multiple tests -> the agent shows a list and asks which test to use |
| Generate an automated test from a run log | `/orchestrator Сгенерируй автотест по логу logs/run.log` |
| Generate an automated test from a test on another framework (JUnit, TestNG, RestAssured) | `/orchestrator Сгенерируй автотест по тесту old/PayTest.java`; if the class has multiple tests -> `/orchestrator Сгенерируй автотест по тесту old/PayTest.java, метод payByCard` |
| Only assess a test case: PASS / WARNING / FAIL, tags, corrections | `/orchestrator Проверь тест-кейс tc/CMN-T120.md` or `/orchestrator Проверь тест-кейс CMN-T120` |
| Continue generation from the last position | `/orchestrator Продолжи генерацию CMN-T120` |
| Assemble and check the test class after generation of all steps | `/orchestrator Собери автотест CMN-T120` |
| Run the completed test class on the test stand and analyze failures | `/orchestrator Запусти автотест CMN-T120` |
| Analyze a report from a run without the agent | `/orchestrator Запусти автотест CMN-T120, уже запускал сам` |
| Generate automated tests for all test cases in a directory (a separate pair of chats for each test case) | `/orchestrator Сгенерируй автотесты по каталогу tc/` |
| Do the same from a list of Zephyr keys or a `.txt` file of keys | `/orchestrator Сгенерируй автотесты по ключам CMN-T120 CMN-T121` / `/orchestrator Сгенерируй автотесты по списку tc/keys.txt` |
| Take the next test case from the queue | `/orchestrator Продолжи очередь` |
| Show the number of completed test cases and the blocked test cases | `/orchestrator Статус очереди` |
| Skip a test case in the queue | `/orchestrator Пропусти CMN-T121 в очереди` |

**Check an existing automated test**

| Task | How to request it |
|--------|---------------|
| Check an automated test against the rules: violations, constants, duplicates, dependent tests | `/orchestrator Проверь автотест src/test/java/ru/demo/tests/PayTest.java` |
| Optimize a test: duplicates, constants, SQL with concatenation | `/orchestrator Оптимизируй тест src/test/java/ru/demo/tests/PayTest.java` |
| Move test literals to constants | `/orchestrator Вынеси константы из теста src/test/java/ru/demo/tests/PayTest.java` |
| Continue an interrupted check | `/orchestrator Продолжи проверку автотеста` |
| Restore the test and related files to their state before edits | `/orchestrator Откати правки теста src/test/java/ru/demo/tests/PayTest.java` |

**Dependency review**

| Task | How to request it |
|--------|---------------|
| Check dependency setup: versions, BOM, conflicts, module cycles, framework versions | `/orchestrator Проверь зависимости` |
| Do the same without Maven / Gradle (build files only) | `/orchestrator Проверь зависимости, сборку не запускай` |
| Continue an interrupted review | `/orchestrator Продолжи ревью зависимостей` |

The kit cannot transfer tests from an old project to a separate new project. For this request,
the agent will answer that the operation is not supported.

## Skills

| Skill | Function | Code changes |
|-------|------------|------------|
| `orchestrator` | Single entry point. Checks migration status and starts the applicable skill. Performs a separate markup check | Markup only, with approval |
| `migration-map` | Builds a migration map: project technologies, replacements, target state, list of units | No |
| `migration-step` | Completes one unit: edits and checks code, commits to the migration branch | Yes |
| `migration-review` | Checks the full migration result and creates correction units | No |
| `env-check` | Checks the project environment (E1-E6). On request, adds missing components from documentation | Build and configuration only, setup mode |
| `env-update` | Updates the framework to the latest version: release notes, version replacement, compilation, changelog edits, rollback | Build and code related to the update |
| `autotest-plan` | Analyzes a test case: common format, suitability assessment, generation plan | No |
| `autotest-gen` | Generates an automated test from a plan: step classes, test class, check and compilation | Yes (new files and methods) |
| `dependency-review` | Reviews dependency management: dynamic versions, library versions across modules, families without BOM, module cycles, framework versions, transitive conflicts from the tree. Report: `DEPENDENCY-ANALYSIS.md` | No |
| `autotest-review` | Checks an existing automated test: code rule violations, SQL with concatenation, literals for constants, duplicates, dependent tests. Applies approved edits, compiles before and after, rolls back on error | Yes (approved edits only) |

Call only `orchestrator` directly. It starts the other skills.

### Kit structure

- **Short SKILL.md and parts on request.** Each skill has navigation and its rules in SKILL.md.
  Details are in `references/`. The model opens them only at the applicable stage.
  This reduces context size and omissions.
- **Shared rules - one text for all skills:** `references/core-rules.md` (migration and
  markup) and `references/autotest-rules.md` (environment and generation). They are the same in each skill.
- **Deterministic operations are in scripts.** The scripts use Python 3.8+ and only its standard library.
  They run on Windows, macOS and Linux. On Windows without `python3`, use `python` or `py -3`:

  | Script | Function |
  |--------|------------|
  | `orchestrator/scripts/next_action.py` | Reads process files and prints one next action: migration (unit, batch), `env check/setup/update/init`, `autotest [ключ или файл ТК]`, `review`, `deps`. Installs the kit agents |
  | `migration-step/scripts/unit.py recite` | Reminder before each substep: substep, files, result, checkpoint, rules |
  | `migration-step/scripts/unit.py rules` | Writes the current substep rules to `tmp/rules-now.md` and referenced doc notes to `tmp/docs-now.md` |
  | `migration-step/scripts/unit.py check` | Checks code rules for substep files and changed files outside the card |
  | `migration-step/scripts/markup_keys.py` | Test case keys in test methods and test class markup: `missing`, `dup`, `count`, `classes` |
  | `migration-map/scripts/map.py` | Map: project size (`size`), stage gates (`check`, `done` - only the script marks a stage), technology label (`tech-done`), log (`log`), framework name comparison in `G` lines (`names`) |
  | `migration-map/scripts/analyze.py` | Technology analysis for a `tech` unit card: consumers, levels, actions, checks, DTOs. One run, without model file reads |
  | `migration-map/scripts/card.py` | Mechanical card check (fields, limits, empty words, consumer coverage, `L`, doc notes, unit without a card) and card draft `new` |
  | `scripts/notes.py` (in migration, environment and generation skills) | Searches doc notes: `list`, `find`, `show`, `next` (next free ID). Runs before each documentation agent |
  | `env-check/scripts/env_check.py` | Environment check E1-E6: build, test directory, framework dependencies, configuration, plugins, compilation. Writes `ENV.json`. `--notes-fresh` - release notes were requested today; do not call MCP |
  | `env-check/scripts/env_tc.py` | Environment for a test case before generation: framework modules, JDBC driver, allure-junit5, framework services in `getServiceConfigurations()`, test case connection values in settings, compilation. Writes `<ключ>/ENV-TC.md` (`env_tc: ready` - generation can start) |
  | `*/scripts/frame_versions.py` | Shared framework version module. `latest <файл>` - latest version from release notes headings. `offline` - version without MCP: downloaded framework source tags, then example project build (env-check, migration-map) |
  | `env-update/scripts/env_update.py` | `versions` - framework version declarations; `latest` - latest version from release notes; `bump` - version replacement with file backup; `rollback`; `usages` - changelog names in code; `errors` - compilation errors by file |
  | `autotest-plan/scripts/tc_convert.py` | Test case from TMS (md, xml, json Zephyr / TestOps / Allure) -> common `TC.md` |
  | `autotest-plan/scripts/tc_check.py` | Test case assessment against TC-0..TC-13: PASS / WARNING / FAIL |
  | `autotest-plan/scripts/tc_plan.py` | `build` - generation plan: steps, types, technologies, G steps, constants, project classes; `validate` - plan check |
  | `autotest-gen/scripts/at_tools.py` | `rules`, `next` (generator task), `mark`, `assemble` (test class from fragments), `check` (code rules, test case step coverage, compilation), `run` (test class run, failures: СТЕНД / ПРОВЕРКА / КОД) |
  | `orchestrator/scripts/autotest_queue.py` | Test case queue `QUEUE.md`: `add` (directory, keys, key file), `status`, `skip`, `block`, `clear`. Derives statuses from generation files |
  | `autotest-review/scripts/review.py` | `find` (findings and plan), `approve`, `start` (compilation before edits, source backup, constants), `next` (generator task), `mark`, `check` (new violations and compilation, up to 3 rounds), `rollback` |
  | `dependency-review/scripts/deps.py` | `scan` - D-* checks on build files; `tree` - dependency tree and `dependency:analyze`, transitive conflicts; `next` / `mark` / `add` - model check of disputed lines; `report` - report `DEPENDENCY-ANALYSIS.md` |
  | `scripts/java_checks.py` (in `autotest-gen` and `autotest-review`) | Shared code rule checks and compilation with the command from `ENV.json` |

- **Kit agents are files.** GigaCode agents in `agents/` define the most frequently used agents.
  Each agent contains its instructions. The main chat supplies only the task.
  GigaCode itself restricts tools (`disallowedTools`):

  | Agent | Function | Restrictions |
  |-------|------------|----------------|
  | `pvatf-docs` | Answers questions from MCP documentation. For a log, code or test case steps, also uses `retrieve_doc_by_*` | Cannot change files or run commands |
  | `pvatf-examples` | Shows how the example project or framework sources implement a feature | Cannot change files |
  | `pvatf-checker` | Checks after each substep | Cannot change files |
  | `pvatf-executor` | Executes a substep in manager mode | - (edits are permitted, `approvalMode: auto-edit`) |
  | `pvatf-generator` | Code for one automated test G step (step class methods and test method fragment), or one edit to an existing test | Cannot change the plan or `.gigacode/` (code edits are permitted, `approvalMode: auto-edit`) |
  | `pvatf-reviewer` | Reviews generated automated test code after `check`: compares it with the test case, plan and code rules | Cannot change files (writes only its answer file) |
  | `pvatf-markup-analyst` | Analyzes markup and builds a markup map in parts (separate markup check) | Cannot change project code; writes only to `.gigacode/data/markup/` |
  | `pvatf-marker` | Marks up tests with allure-annotations (unit `markup` and separate markup, part by part from the markup map) | - (edits are permitted, `approvalMode: auto-edit`) |

  The user copies these agents with the skills to `.gigacode/agents/` (section «Установка»).
  If the agents are absent, `next_action.py` stops and prints what to copy.
- **Agents build technology cards from files.** The main chat does not build them from memory.
  Technology analysis (`analyze.py`) -> draft (`card.py new`) and card author -> `card.py` -> card checker.


## Preconditions

- GigaCode CLI with the connected MCP server `ai-pdlc-autotest-generation-remote`
  (framework documentation - `get_pv_at_doc`, versions - `get_pvat_release_notes`, changes between
  versions - `get_pvat_changelog`).
- For generation from a test case (TC) key, Jira MCP with `zephyr_get_testcase`.
  Without it, provide the test case as a file.
- Python 3.8 or later for skill scripts.
- The kit is copied to `.gigacode/` in the project (section «Установка»).
  The `/skills` command shows the skills.
- The automated test project is a git repository. JDK 17 or later and Maven or Gradle are installed locally
  (or the project has the `mvnw` / `gradlew` wrapper).
- Recommended: local git clones of the framework sources and the Platform V draft project
  (`platform-v-at-maven-draft`). The agent finds them on disk and updates them (`git pull`) during
  map construction. If the agent cannot find them, it asks once for the path or repository address.
  If the documentation has no answer, the agent searches in this order: documentation -> framework sources
  (their `docs`, tests, examples) -> draft project -> the user.

## Installation

The kit has the structure that GigaCode expects:

```
pvatf-skillkit/
  agents/   - агенты набора pvatf-*.md
  skills/   - скиллы
```

Copy all contents of the kit folder to `.gigacode/` in the automated test project.
This creates `.gigacode/agents/` and `.gigacode/skills/`. No other installation is necessary.
Open GigaCode in the project root and enter `/orchestrator <задача>`.
To update the kit, copy it over the existing files in the same way.
Do not edit the agents and skills in `.gigacode/` by hand. An update overwrites them.

## Quick start

Use a new chat in the root of the project to migrate for each step.

1. **Start.**
   ```
   /orchestrator Мигрируй проект на PVATF
   ```
   The agent starts to build the map. It identifies the project technologies.
   To specify them explicitly:
   ```
   /orchestrator Мигрируй проект на PVATF. Технологии: REST, PostgreSQL, Kafka. Начни с REST.
   ```
   You can provide the path to the draft project at the start:
   ```
   /orchestrator Мигрируй проект на PVATF. Драфт-проект лежит в /home/user/platform-v-at-maven-draft
   ```

2. **Build the map.** For a large project, this takes multiple chats.
   The agent tells you when to open a new chat:
   ```
   /orchestrator Продолжи миграцию
   ```

3. **Questions.** If the agent lacks information, it shows a list of questions with answer options.
   Work does not continue until the questions have answers. If tests have no markup, the agent asks
   for missing markup values one at a time at the start of the map: test model location, system КЭ,
   environment, team, and, for Allure TestOps, regression and task.
   ```
   Q-1: вариант 2, путь /home/user/platform-v-at-maven-draft
   Q-2: вариант 1 - таймаут задаётся в perfeccionista.properties, ключ ...
   ```

4. **Approve the map.** The agent shows a summary and asks «Карту утверждаем?».
   Before you answer, open `.gigacode/data/migration/MIGRATION-MAP.md` and examine the `T-<технология>`
   blocks («целевая картина»). They must contain specific class names and matchers from the documentation,
   not general terms. Also examine `ARCHITECTURE.md`, the architecture plan. It shows which classes will
   exist and what each class does. You can edit it before approval. If all is correct:
   ```
   Да
   ```

5. **Execute units.** Use one chat for one unit:
   ```
   /orchestrator Продолжи миграцию
   ```
   A technology (REST, БД, Kafka) is one large unit with substeps.
   The agent executes all substeps in sequence in one chat. The context is compressed automatically.
   The agent asks no questions during execution. All questions occur during the map stage, before approval.
   The agent defers disputed points as «решить человеку» lines in the map and continues.
   You can schedule a batch of up to 5 units in sequence and do other work:
   ```
   /orchestrator Сделай с M-001 по M-004
   ```

6. **Check.** When all units are complete, the agent starts the migration check.
   If it finds problems, it creates correction units. Then continue:
   ```
   /orchestrator Продолжи миграцию
   ```
   The check repeats after corrections, for up to three rounds.

7. **Finish.** After a clean check, the agent proposes to delete the migration support folder.
   The user pushes and merges the branch.

## Test markup without migration

You can check and add markup separately, without a migration map:
```
/orchestrator Проверь разметку в проекте
```
The agent finds test classes and checks five main annotations: environment (`@TestStage`), layer
(`@TestLayer`), КЭ (`@System`), team (`@Team`), and TMS-link (`@TmsLink`). For an Allure TestOps
model, it also checks regression and task. Then it checks markup against the rules (15 items):
`@Team` (`<команда> (<ФОС>)` for any number of teams), КЭ, environment, layer not technology,
test class contradictions, `@TmsLink` above the method, duplicate keys, imports, and other items.
It makes no changes.

The report is `.gigacode/data/markup/MARKUP-REPORT.md`. In section «Проблемы», each finding is one
`MK-<n>` line: rule, file and line, problem, correction, and who corrects it (agent or user).
You can use the report to check your work, then request:
```
/orchestrator Поправь разметку по отчёту
```
The agent checks the project again, asks for missing values one at a time, and shows a plan.
After «да», agent `pvatf-marker` corrects the «агент» lines, with one commit per part of the plan.
The agent checks again. The «человек» lines (duplicate keys, contradictions, Allure setup) remain for
the user. Test logic does not change.

`/orchestrator Разметь тесты` (or `Настрой разметку`) adds missing markup through a map, as in migration:
1. **Questions - immediately, before analysis**, one at a time: one team or multiple teams, team, ФОС,
   КЭ, environment, test model location, and, for Allure TestOps, regression and task.
   The agent always asks, even if the project already has markup.
   Answers go in the «Значения разметки» section of the report.
2. **Analysis** - agent `pvatf-markup-analyst`. The `markup_keys.py classes` script lists each test class:
   its own or inherited annotations and missing annotations (`НЕТ`). The agent compares answers with the project.
   It writes a markup map: test classes without markup, differences, rule problems, and a plan.
   The plan has one line per file, each complete annotation with its value, and parts of 15 files.
3. **Differences** - if answers differ from the project, the agent asks separately. For example, you specified
   one КЭ, but the project has three. The agent asks whether to use one for all tests or use each КЭ
   for its tests. After the answers, the agent rebuilds the plan.
4. **Markup** - agent `pvatf-marker` follows the plan. Each part has one run and one commit.
   For each plan line, it gives «сделано» or a reason. The main chat checks each annotation in the file.
   At the end, it runs `classes` on all test classes. The final answer lists each remaining `НЕТ` with a reason.
   If interrupted, use `/orchestrator Продолжи разметку`.

For questions with options, the last item in the question window always has a field for a custom answer.
The agent does not add «укажу своё значение» options. Enter your answer in the input field.

- `@Team`: the agent first asks whether the project has one team or multiple teams. For one team, use its
  name and ФОС in parentheses, strictly in this format: `@Team("uwptext (00CG0000)")`.
  The system takes ФОС from the parentheses. For multiple teams, each team has its own ФОС in the same
  format: `@Team("payments (00CG0000)")` above its tests. The agent asks for the teams, their ФОС,
  and which tests belong to each team. Use the official name from the directory.
- The agent adds `@TmsLink` only if the test case key is already in a test method annotation
  (`@DisplayName`, `@Zephyr` or another). It copies the key to `@TmsLink` and does not change the annotation.
  A test case key has the letter `T` before the digits (`SBOLCRM-T1234`). A key without it (`PVATF-4567`)
  is a task, and the agent does not use it. Other keys exist only in TMS. The agent shows which tests
  lack them, and the user adds them.
- If migration is in progress in the project, its step adds markup. The agent only checks and reports
  which unit does it.
- Before edits, the agent checks three conditions. It does not start without them:
  - The project has no uncommitted changes. Otherwise, the agent asks the user to commit them.
  - allure-annotations is version 2.x. If lower, the agent proposes an update to 2.0.2.
    If the user refuses, the agent says that markup cannot follow the rules.
  - The project compiles. Otherwise, the agent shows the error and asks the user to fix the build first.

## Migration process

The migration map defines the work order:

1. **Java 17** - if the project uses an earlier version, this is the first migration unit.
2. **Dependencies** - connect the framework and its modules for all technologies in one migration unit.
3. **Technologies one by one, from simple to complex** (for example, REST, then databases, then Kafka).
   Each technology has one migration unit. Complete it before the next one starts.
   The substeps in the migration unit follow this order:
   - analysis: who uses the technology now and how;
   - environment and configuration;
   - new foundation: framework configuration and step classes;
   - migrate steps and tests to these classes, and checks to matchers, from the bottom up;
   - remove all old items for this technology: classes, dependencies and configuration files;
   - agents review the code for this technology, not the whole project.
     For findings, the agent adds new substeps to the card and completes them.
   The card specifies the task, expected result and checkpoint command for each substep.
   At the end of the migration unit, common checkpoints verify that no old code remains.
   They verify that only step classes access the framework, each created class has a caller, and no tests are lost.
   The migration unit stays open until all checkpoints pass.
4. **Architecture** - changes to the project structure after migration.
5. **Final cleanup** - common old items that do not belong to one technology.
6. **Test markup** - allure-annotations annotations (contour, layer, system КЭ, team and,
   for Allure TestOps, regression and task). The agent `pvatf-marker` applies them in a cascade:
   common annotations go above the base test class. There is no migration unit if the project already
   has markup or the user selected «только ядро» mode.
7. **Final check** - when all migration units are complete, the agent checks the whole project.
   The agent creates correction units for findings.

The agent migrates files that use multiple technologies once, with the last of those technologies.
For example, a test can use REST and a database. The agent removes the old classes those files need
at the same time.

Before work starts, the agent designs the target project and records it in the architecture plan
(`ARCHITECTURE.md`): layers, package tree and class table, with each class responsibility and caller.
Migration units create only classes from the plan. The agent puts code in the class with the applicable
responsibility. If a class is missing from the plan, the agent can add at most one per migration unit.
The agent records it in the plan.

If tests are for ИФТ or already have steps, the agent builds the architecture around the framework FlowRunner.
The test becomes a chain of named steps. Flow classes contain the actions and checks.
In other cases, the agent uses regular step classes. The user can specify the method:
`/orchestrator Мигрируй через FlowRunner` or `/orchestrator Мигрируй без флоу`.

If the framework documentation has no information about a technology, the agent does not migrate it.
For example, a specific database system stays on the old implementation.

## Modes

| Mode | How to enable | Behavior |
|-------|--------------|----------------|
| Full migration | Default | All steps above |
| Core only | `/orchestrator Переведи только ядро, тесты не трогай` | The agent migrates the internals of core classes to the framework. Public methods stay the same, and tests do not change. Old item removal and test migration wait |
| Transition to full | «теперь переводи тесты» | Continue with the full process |
| Manager mode (default) | No action required; switch at any time: `/orchestrator Подшаги делай сам` or `/orchestrator Подшаги делай сабагентами` | A separate executor agent with clean context does each substep, one at a time. The main chat prepares the package, checks and commits. If agents cannot edit files on the first substep, the agent switches to «сам» mode and records the reason in the map profile |

### Agent check (optional)

Manager mode works only if GigaCode agents can edit files and run commands.
The agent checks this on the first substep. The command `/agents manage` shows the kit agents
(after the first orchestrator run in the project). To check permissions in advance, use this prompt
in any git project:
```
Запусти сабагента с таким заданием и покажи его ответ дословно:
«1) Создай файл subagent-check.txt с текстом ok. 2) Выполни команду java -version и
верни первую строку вывода. 3) Попробуй запустить ещё одного сабагента с заданием
"ответь ok" и напиши, получилось ли. Верни три строки: файл - создан/нет; java - <строка>;
вложенный сабагент - да/нет.»
Потом проверь сам, что файл subagent-check.txt есть, и удали его.
```
If the file exists and `java` responded, manager mode will work. A nested agent is not required:
the main chat gets documentation for the executor.

## Rules for agent code

The full list is in `migration-step/references/code-rules.md`. Main rules:

- Agents read documentation, search the project and check code. In manager mode, only the substep executor agent edits code.
  In «сам» mode, the main agent edits code.
- The only source of framework knowledge is MCP documentation. The agent does not inspect jars or `~/.m2`.
  It does not write from memory.
- The agent removes the old architecture: library wrappers, custom assertions and base classes with clients and methods.
  It does not adapt them.
- Use framework matchers (`.should(...)`) for checks, not `Assertions`. Do not convert a response to a DTO to compare fields.
  If code extracts and then compares a value, rewrite the whole chain and remove the unnecessary DTO.
- A test class contains only the scenario. Step classes contain requests, SQL and mapping.
- Use existing framework matchers for checks. Select a matcher for the value type: text, number, date, boolean, null or size.
  Call it directly in `.should(...)`. Custom matcher wrappers, custom matcher classes, matcher lists in a loop,
  response parsing into `JsonNode` and `assertAll` are prohibited. For a group of checks, use `.shouldSoft(...)`.
  For a named step, use `Allure.step(...)`. The final check searches for these violations separately (`P13`).
- The layers are fixed: test -> domain steps -> base technology layer -> framework.
  The base layer has one class per technology with common `get`/`post`/`put`/`delete` and SQL execution.
  There are no delegate facades, nested classes or duplicate methods (`P14`).
- Framework settings use the same addresses, credentials and certificates as the project. There are no empty keys or stubs (`P15`).
- The agent uses existing project addresses and credentials from the map and uses technologies as before.
  It has a default decision table for common choices. It asks only if the answer changes test behavior.
- If the project uses Spring, the agent asks whether to remove it or keep it.
  Removal uses JUnit 5 tests and is recommended. To keep Spring, connect the framework through its Spring starter.
- A technology follows one chain within one migration unit: find all consumers -> create step classes -> migrate each consumer -> remove old items -> review.
  Do not create a class in advance. The agent checks this after each substep, at review and at migration unit checkpoints.
- Create classes according to the architecture plan. A class has one responsibility, and each action has one location.
  There are no `Utils`, `Helper`, or `Common` classes.
- Do not log requests or responses manually. The framework logs them. Configure logs in `simplelogger.properties`.
  Remove old logger configurations (logback, log4j) and their dependencies.
- The framework reads connection settings (addresses, database aliases, Kafka brokers) from its settings files.
  Move values there. During migration, remove old configuration reader code and custom configuration classes such as `DbConfig` and `KafkaConfig`.
- Framework connection annotations occur once, in the base test class. Tests inherit from it.
  The base class has no clients or methods.
- Use Java name conventions: `createOrder`, `orderId`. Use underscores only in constants.
- `var` is prohibited. Import classes with `import`. Use a builder for objects with multiple fields.
  Get a framework service in one location in the class.
- Framework configuration classes are in the `config` package.
- Methods have at most 40 lines. Classes have one responsibility. There is no duplicate or dead code.

Add custom team rules to the end of `code-rules.md`, in the «Правила: добавлено человеком» block.

## How the kit checks the result

- The agent checks units with dependencies and configuration by compilation. It does not run tests.
- For units with logic changes, the agent compiles and runs one fast test with one method and a 10-minute limit.
  The agent does not run the full test suite.
- After each unit and substep, the agent checks code rules with grep commands and the card checkpoint.
  The «проверяющий» agent uses fresh context to check the substep changes against its code rules and result.
  The agent corrects findings before the commit: substep - check - substep - check.
- The agent reads only the current substep's code rules (5-15 rules, with numbers in the card).
  This prevents their loss in a long context.
- After each technology, agents review its code. At the end, they check the whole migration.

## Environment and automated test generation

Environment and generation use a separate process without a migration map. The state is in
`.gigacode/data/autotest/`, so an interrupted chat continues from the same point.

**Environment.**
- `/orchestrator Создай проект автотестов` - in an empty directory, the script `env_init.py` writes a skeleton
  (Maven, Java 17, test directories). Then it sets up the environment from documentation and creates the base test class
  `BaseTest`. The user can request a REST test example and specify groupId, artifactId and package.
  If a build file exists, the script skips the skeleton and starts setup.
- `/orchestrator Проверь окружение` - the agent compares the framework version with the latest release notes version
  (`get_pvat_release_notes`; if older, it suggests «обнови окружение»).
  The script `env_check.py` checks E1-E6 and writes `ENV.json`. It changes nothing.
  The checks cover the build file, test directory, framework dependencies, environment configuration,
  `perfeccionista.properties`, plugins and test compilation.
- `/orchestrator Настрой окружение` - the same check also adds missing dependencies, configuration class and settings keys.
  It uses framework documentation (agent `pvatf-docs`) or the example project. The script checks again after edits.
- `/orchestrator Обнови окружение` - the framework update uses stages 1-9: check before update
  -> current version -> release notes from MCP -> latest version (script, not model) -> changelog between versions
  and affected code locations -> version replacement in build files (with backup) -> compilation
  -> up to 3 rounds of corrections from changelog and documentation -> result.
  If the update fails, the script rolls back the version and edits automatically.
  The user can specify a version: `/orchestrator Обнови фрейм до 3.5.0`.
  After an interrupted chat, use `/orchestrator Продолжи обновление`.
  To restore the previous state, use `/orchestrator Откати обновление`.

**Generate an automated test from a test case.**
1. `/orchestrator Сгенерируй автотест по ТК <файл или ключ>` - first the environment check runs.
   Generation cannot start without it. Then the skill `autotest-plan` runs:
   - **test case sources:**
     - an md, xml or json file (Zephyr, TestOps, Allure);
     - a key (`CMN-T120`): Jira MCP loads the test case from Zephyr with `zephyr_get_testcase`.
       The answer goes to `<ключ>/zephyr.json`;
     - another artifact: an `allure-results` directory, run log or test on any framework.
       The script reconstructs the steps and the agent shows them for confirmation.
       If the artifact has multiple tests, the agent shows a list and asks which test to use;
   - the test case is converted to a common format and assessed as PASS / WARNING / FAIL.
     For FAIL, the assessment specifies corrections to the test case;
   - the agent checks test case tags against markup rules (TC-14 - required tags absent, TC-15 - conflicting tags).
     These findings do not block generation;
   - the plan `PLAN.md` contains each step's type and technology, G steps, constants and their sources,
     and project step classes for reuse;
   - the plan section «Окружение под ТК» lists required framework modules and checks the build for them.
     If modules are absent, `/orchestrator Настрой окружение` adds them from documentation.
2. `/orchestrator Продолжи генерацию <ключ>` - the skill `autotest-gen`:
   - for each G, agent `pvatf-generator` writes step class methods and a test fragment;
   - for information absent from documentation, the main chat asks agent `pvatf-docs` and updates doc notes.
     For an artifact (log, code, test case), the agent also searches for its documentation
     (`retrieve_doc_by_log`, `retrieve_doc_by_code`, `retrieve_doc_by_test_case`);
   - UI: if Frap MCP and browser MCP are connected and the page address is known, Frap builds the page class from a snapshot.
     Otherwise, the agent takes locators from the test case and documentation;
   - the script assembles the test class as a subclass of the project's base test class.
     It adds `@Test`, `@TmsLink` and `@DisplayName` with the test case key.
     Setup steps go in `@BeforeEach`, cleanup in `@AfterEach`, and shared variables in class fields;
   - the script checks code rules, coverage of each test case step and compilation.
     If all steps are generated but the class is not assembled, use `/orchestrator Собери автотест <ключ>`;
   - after a clean check, agent `pvatf-reviewer` checks the whole test code against the test case, plan and code rules.
     The script returns findings to the `pvatf-generator` tasks for the G steps with those findings.
     Then assembly, check and review run again. After 3 rounds, the agent asks the user.
     The result is `<ключ>/REVIEW.md`; the plan header has `plan_status: reviewed`.
3. At the end, the agent suggests `/orchestrator Разметь тесты` for allure-annotations markup of the new class.
   It also suggests `/orchestrator Проверь автотест <файл>`.

**Run the generated test.** After a clean check and review (`plan_status: reviewed`),
`/orchestrator Запусти автотест <ключ>` starts the skill `autotest-gen`:
1. The script builds a command from the compilation command in `ENV.json`.
   For Maven, it uses `test -Dtest=<класс>` (with `-pl <модуль> -am` in a multi-module project).
   For Gradle, it uses `test --tests <класс>`. The test uses the test stand.
   The agent shows the command and asks «Запустить тест этой командой? да / нет / уже запускал сам»;
2. The script waits up to 1500 seconds and parses the JUnit report (`surefire-reports` or `test-results`).
   Each failure has one type:
   - `СТЕНД` - no connection, no access, 401/403/5xx. The code stays unchanged; the failure goes to the user;
   - `ПРОВЕРКА` - an assertion failed. The agent does not change expected test case values.
     The user gets «шаг n: ТК ждёт X, стенд вернул Y»;
   - `КОД` - an exception in test or step code. The agent corrects it, then repeats `check`, review and run.
     This continues for up to 2 rounds.
3. The result is `<ключ>/RUN.md`, the build output is `run.log`, and the plan header has `run_status`.

**Batch generation.** `/orchestrator Сгенерируй автотесты по каталогу tc/` (or keys, or a `.txt` key list)
starts the script `autotest_queue.py`. It writes the queue `.gigacode/data/autotest/QUEUE.md`:
1. Each test case file (`.md`, `.xml`, `.json`, `.log`, `.txt`, `.java`, `.kt`), Allure directory and key is a queue item.
   A repeated addition does not duplicate items.
2. `/orchestrator Продолжи очередь` takes the item in progress, or the first `todo` item.
   It starts the same `autotest-plan` or `autotest-gen` as for one test case.
   Each chat covers one step of one test case, so context stays small even for hundreds of test cases.
3. The script derives `todo`, `in-progress`, `done`, `blocked` statuses from generation files. Do not edit them manually.
   A test case with FAIL or a test case that cannot be parsed becomes `blocked`. The queue continues.
   `/orchestrator Статус очереди` shows a summary; `/orchestrator Пропусти <ключ> в очереди` skips an item.
4. Test runs are not part of the queue. The test stand is not always required, so request a run separately.

**Check an existing automated test.** `/orchestrator Проверь автотест <файл>` starts the skill
`autotest-review`:
1. The script finds code rule violations with the same checks as generation, SQL with string concatenation,
   empty `catch`, tests without `@TmsLink` / `@DisplayName`, and literals for constants
   (numbers other than 0 and 1, strings with digits, repetitions). It also finds repeated blocks of 5 or more lines
   and dependent tests with the same literal or block.
2. The agent shows the plan and asks which edits to make (all / none / numbers) and whether to change dependent tests.
3. The script compiles the project before edits. If compilation fails, it makes no edits.
   It backs up source files and extracts constants with clear names.
   Agent `pvatf-generator` makes the other edits one at a time. For gaps in documentation, the agent asks `pvatf-docs`.
4. The script finds new violations and compiles. After up to 3 correction rounds, it rolls back all edits to the backup.
   The result is `REVIEW.md`.

**Dependency review.** `/orchestrator Проверь зависимости` starts the skill `dependency-review`.
It only reads project files:
1. The script `deps.py scan` finds dynamic versions and SNAPSHOT, local file dependencies, library version differences
   across modules, versions hard-coded in modules, families without BOM, duplicates, module cycles and different PVATF versions.
2. `deps.py tree` builds the dependency tree (`dependency:tree`, `dependency:analyze` or `gradle dependencies`).
   It selects only dangerous transitive substitutions: a version downgrade or major version change.
   If the build cannot run, it skips the tree and records this in the report.
3. The agent checks disputed items against the rules one line at a time: scope, exclusion, two libraries for one purpose,
   module direction and undeclared dependencies. Disputes go in «Требует внимания человека».
   The agent asks `pvatf-docs` how to connect the framework in one place.
4. The report `.gigacode/data/dependency/DEPENDENCY-ANALYSIS.md` contains a conclusion, traffic lights,
   «Пересечения и конфликты», and findings by severity with risks and corrections.
   If framework versions differ, the agent suggests `/orchestrator Обнови окружение`.

The agent also suggests the review after a framework update and at the end of migration.

Supported technologies: REST, gRPC, GraphQL, WebSocket, databases and OpenSearch, Kafka,
UI (Playwright, Selenide), mobile (Appium Android, iOS), audit, logs, PVM-ABYSS,
metrics, Fixtures, TestContainers, SberMock, OpenShift, Toggler, Launcher, ValueService and sessions.

## Files created in the project

The kit agents `pvatf-*.md` are in `.gigacode/agents/`. The user copies them during installation.
Do not edit them manually. Other service files are in `.gigacode/data/migration/`:

| File | Contents |
|------|----------|
| `MIGRATION-MAP.md` | Migration map: project profile, technologies, replacements, target state, units and statuses, open questions, log |
| `ARCHITECTURE.md` | Architecture plan: project packages and classes after migration, class responsibilities |
| `units/M-<nnn>.md` | Unit card: files, steps, completion criteria, execution log. A technology unit has analysis, substeps with statuses and checkpoints |
| `CONNECTIONS.md` | Connection registry: addresses, credentials, certificates, topics, environment variables - current values and their destination in framework settings |
| `doc-notes/<технология>.md` | Framework doc notes: questions, answers, keywords |
| `inventory/` | Project analysis results |
| `review/M-<nnn>.md` | Code review reports |
| `archive/MAP-ARCHIVE.md` | Map archive: completed units, closed questions, old log |
| `MIGRATION-REVIEW.md` | Migration check report |

Environment and automated test generation files are in `.gigacode/data/autotest/`.
Their doc notes are in `.gigacode/data/doc-notes/<метка>.md`:

| File | Contents |
|------|----------|
| `ENV.json` | Latest environment check: E1-E6, framework versions, test profile, compilation command |
| `ENV-SETUP.md` / `ENV-UPDATE.md` | Environment setup and update log |
| `env-update/` | Release notes, changelog, list of names, build file backups before update |
| `<ключ ТК>/TC.md`, `TC-CHECK.md` | Test case in common format and its assessment |
| `<ключ ТК>/PLAN.md` | Generation plan: steps, technologies, G, constants, statuses |
| `<ключ ТК>/fragments/G-<n>.md`, `CHECK.md` | Generator fragments and test class check result |
| `<ключ ТК>/RUN.md`, `run.log` | Test class run result: failures by type, build output |
| `QUEUE.md` | Test case queue for batch generation: source, key, status |

Dependency review files are in `.gigacode/data/dependency/`: `FINDINGS.md` (rule lines and statuses),
`tree.txt` (build tool output), `DEPENDENCY-ANALYSIS.md` (report).

Existing automated test check files are in `.gigacode/data/autotest-review/<класс>/`:
`REVIEW-PLAN.md` (findings, selection, edit statuses), `backup/` (source backup before edits),
`REVIEW.md` (report).

The agent changes code in a separate migration branch (default `pvatf-migration`).
It commits to that branch after each unit and substep without questions. It does not `git push` or merge.

## Request examples

```
/orchestrator Покажи статус миграции
```
```
/orchestrator Сделай юнит M-012
```
```
/orchestrator Сделай M-001, M-002, M-005
```
```
/orchestrator Проверь миграцию
```
```
/orchestrator Проверь миграцию. Старые библиотеки: io.restassured, org.assertj
```
The last example is for a project without the migration service directory.
The check works without a map but checks less, because it does not know what was to be removed.

Environment, automated test generation and check:

```
/orchestrator Создай проект автотестов
```
```
/orchestrator Проверь окружение
```
```
/orchestrator Обнови фрейм до 3.5.0
```
```
/orchestrator Сгенерируй автотест по ТК CMN-T120
```
```
/orchestrator Сгенерируй автотест по Allure target/allure-results
```
```
/orchestrator Продолжи генерацию CMN-T120
```
```
/orchestrator Запусти автотест CMN-T120
```
```
/orchestrator Сгенерируй автотесты по каталогу tc/
```
```
/orchestrator Продолжи очередь
```
```
/orchestrator Проверь автотест src/test/java/ru/demo/tests/PayTest.java
```
```
/orchestrator Проверь зависимости
```

## Troubleshooting

| Situation | Action |
|----------|--------|
| The agent reports open questions | Answer each question with its number and an option. Work cannot continue without answers |
| A unit has status `blocked` | The unit card section «Блокер» describes the missing item. Answer the question in the map and write `/orchestrator Продолжи миграцию` |
| A unit remains `in-progress` | The chat ended or work became physically impossible (compilation fails, or a test fails because of migration). Write `/orchestrator Продолжи миграцию`. The agent continues from the first incomplete substep |
| The map has «решить человеку» lines | The agent deferred these items to continue work. Review them and write a decision when convenient. The agent creates work for them |
| The agent cannot find information in documentation | Give the path to the draft project or explain it yourself. The agent offers these two options |
| MCP is unavailable | Migration cannot continue without documentation. Check the MCP server connection |
| The agent reports «Нет агентов набора» | `.gigacode/agents/` has no `pvatf-*.md` files. Copy all kit contents (`agents/` and `skills/`) to the project's `.gigacode/`. Restart GigaCode: exit and start it again. Enter the command the agent shows. It is your request, and work continues from the same point |
| The mode changed to «сам»: the executor could not edit files | A frequent cause is GigaCode plan mode, which cannot give an agent edit permissions. Restart in normal mode and write `/orchestrator Подшаги делай сабагентами` |
| The project changed significantly and the map is outdated | `/orchestrator Обнови карту миграции` |
| The agent migrated part of the project and the result is poor | `/orchestrator Проверь миграцию` works without a map. It finds custom wrappers around checks, extra layers and old remnants, and creates correction units. To start again, delete the migration branch and `.gigacode/data/migration`, return to the main branch and write `/orchestrator Мигрируй проект на PVATF` |
| The map is large and consumes context | `/orchestrator Сожми карту` moves completed units, closed questions and the old log to the archive. Nothing is lost |
| A check finds problems in three consecutive rounds | The agent stops and shows repeated findings. The user must review them |
| An old skill version built the map | Rename `.gigacode/data/migration/` and build the map again. The map format changed |
| Generation reports «окружение не проверено» or «failed» | Run `/orchestrator Проверь окружение`, then `/orchestrator Настрой окружение`. Generation requires status ok or warning |
| A test case received FAIL | Correct the test case from the findings in `TC-CHECK.md`. The agent's answer specifies the corrections. Provide the file again |
| A generated test has `// STUB` | The agent could not write the step. The reason is in section 7 of `PLAN.md`. Answer the question or complete the step manually |
| A framework update failed | The agent rolls back the version and edits (`update_status: rolled-back`). See the failures in `ENV-UPDATE.md`, section «Осталось человеку» |
| An automated test check reports «проект не компилируется до правок» | First run `/orchestrator Настрой окружение` or repair the build. The agent does not edit a project that does not work |
| Something broke after an automated test check | `/orchestrator Откати правки теста <файл>` restores all files from the backup before edits and deletes new files |
| Dependency review reports «дерево не построено» | Maven or Gradle did not start (no repository network connection, 900-second timeout). The report still uses build files. Check transitive conflicts with the command in «Требует внимания человека» |
| Scripts require Python but Windows has no `python3` | Install Python 3.8+. The agent runs `python` or `py -3` |

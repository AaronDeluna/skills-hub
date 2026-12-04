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

## Как проверяется результат

- Юниты с зависимостями и конфигурацией проверяются компиляцией, тесты не запускаются.
- Юниты, где менялась логика, - компиляция и один быстрый тест (одним методом, с
  ограничением 10 минут). Весь набор тестов агент не запускает.
- После каждого юнита и каждого подшага - самопроверка grep-командами по правилам кода,
  чекпоинт из карточки и сабагент «проверяющий» со свежим контекстом: он смотрит изменения
  этого подшага по его правилам кода и итоговому результату. Находки агент исправляет сразу,
  до коммита: подшаг - проверка - подшаг - проверка.
- Правила кода агент читает не все сразу, а только правила текущего подшага (5-15 штук, их
  номера записаны в карточке): так они не теряются в длинном контексте.
- После каждой технологии - ревью её кода сабагентами; в конце - проверка миграции целиком.

## Окружение и генерация автотестов

Окружение и генерация - отдельный процесс, без карты миграции. Состояние - в
`.gigacode/data/autotest/`, поэтому оборванный чат продолжается с того же места.

**Окружение.**
- `/orchestrator Создай проект автотестов` - в пустом каталоге: скрипт `env_init.py` пишет каркас
  (Maven, Java 17, каталоги тестов), дальше настройка по документации и базовый тест-класс
  `BaseTest`, по желанию - пример теста REST. Свои координаты можно назвать в просьбе: groupId, artifactId, пакет. Файл
  сборки уже есть - каркас не создаётся, сразу идёт настройка.
- `/orchestrator Проверь окружение` - версия фрейма сравнивается с самой новой из release notes
  (`get_pvat_release_notes`; отстаёт - подсказка «обнови окружение»); скрипт `env_check.py` проверяет E1-E6 (файл сборки,
  каталог тестов, зависимости фрейма, конфигурация окружения и `perfeccionista.properties`,
  плагины, компиляция тестов) и пишет `ENV.json`. Ничего не меняет.
- `/orchestrator Настрой окружение` - то же, плюс недостающее доставляется по документации
  фрейма (агент `pvatf-docs`) или проекту-примеру: зависимости, класс конфигурации, ключи
  настроек. После правок проверка повторяется.
- `/orchestrator Обнови окружение` - обновление фрейма по этапам 1-9: проверка до обновления
  -> текущая версия -> release notes из MCP -> самая новая версия (скрипт, не модель) ->
  changelog между версиями и места в коде, которые он затрагивает -> замена версии в файлах
  сборки (с копией) -> компиляция -> до 3 кругов исправлений по changelog и документации ->
  итог. Не сошлось - автоматический откат версии и правок. Версию можно назвать:
  `/orchestrator Обнови фрейм до 3.5.0`.
  Оборвался чат - `/orchestrator Продолжи обновление`, вернуть как было - `/orchestrator Откати обновление`.

**Генерация автотеста по тест-кейсу.**
1. `/orchestrator Сгенерируй автотест по ТК <файл или ключ>` - сначала проверка окружения (без неё
   генерация не начнётся), потом скилл `autotest-plan`:
   - **откуда берётся ТК:**
     - файл md, xml или json (Zephyr, TestOps, Allure);
     - ключ (`CMN-T120`): ТК загружается из Zephyr через Jira MCP (`zephyr_get_testcase`), ответ - в `<ключ>/zephyr.json`;
     - другой артефакт: каталог `allure-results`, лог прогона или тест на любом фреймворке -
       шаги восстанавливает скрипт, агент показывает их на подтверждение. В артефакте несколько тестов - агент покажет список и спросит, какой взять;
   - ТК приводится к единому виду и получает оценку PASS / WARNING / FAIL (при FAIL - что исправить в ТК);
   - тэги ТК проверяются по правилам разметки (TC-14 - нет обязательных, TC-15 - противоречат друг
     другу); генерацию они не блокируют;
   - в плане `PLAN.md`: тип и технология каждого шага, шаги генерации G, константы и откуда их
     брать, классы шагов проекта для переиспользования;
   - раздел плана «Окружение под ТК»: какие модули фрейма нужны этому ТК и есть ли они в сборке.
     Нет - `/orchestrator Настрой окружение` подключит их по документации.
2. `/orchestrator Продолжи генерацию <ключ>` - скилл `autotest-gen`:
   - по каждому G агент `pvatf-generator` пишет методы классов шагов и фрагмент теста;
   - чего нет в документации - основной чат спрашивает агента `pvatf-docs` и пополняет конспект.
     Для артефакта (лог, код, ТК) агент ищет справку ещё и по нему (`retrieve_doc_by_log`,
     `retrieve_doc_by_code`, `retrieve_doc_by_test_case`);
   - UI: если подключены Frap MCP и браузерный MCP и известен адрес страницы, класс страницы
     строит Frap по снимку страницы; иначе локаторы берутся из ТК и документации;
   - тест-класс собирает скрипт: `@Test`, `@TmsLink`, `@DisplayName` с ключом ТК, наследник
     базового тест-класса проекта; шаги подготовки - в `@BeforeEach`, очистки - в `@AfterEach`,
     общие переменные - поля класса;
   - скрипт проверяет правила кода, покрытие каждого шага ТК и компиляцию. Если сгенерированы
     все шаги, а класс не собран: `/orchestrator Собери автотест <ключ>`;
   - после чистой проверки код всего теста проверяет агент `pvatf-reviewer`: сверяет его с ТК,
     планом и правилами кода. Находки скрипт возвращает в задание `pvatf-generator` тех G, в чьём
     коде они найдены, потом сборка, проверка и ревью снова. До 3 кругов, дальше - вопрос
     человеку. Итог - `<ключ>/REVIEW.md`, в шапке плана - `plan_status: reviewed`.
3. В конце агент предложит `/orchestrator Разметь тесты` - разметка нового класса по
   правилам allure-annotations - и `/orchestrator Проверь автотест <файл>`.

**Запуск сгенерированного теста.** `/orchestrator Запусти автотест <ключ>` - после чистой
проверки и ревью (`plan_status: reviewed`), скилл `autotest-gen`:
1. Скрипт собирает команду из команды компиляции `ENV.json`: Maven - `test -Dtest=<класс>`
   (в многомодульном проекте с `-pl <модуль> -am`), Gradle - `test --tests <класс>`. Тест ходит на стенд:
   агент показывает команду и спрашивает «Запустить тест этой командой? да / нет / уже запускал сам»;
2. Скрипт ждёт до 1500 секунд и разбирает отчёт JUnit (`surefire-reports` или `test-results`).
   Каждое падение относится к одному из видов:
   - `СТЕНД` - нет связи, нет доступа, 401/403/5xx. Код не правится, падение уходит человеку;
   - `ПРОВЕРКА` - не сошёлся ассерт. Ожидаемые значения из ТК агент не меняет: человек получает строку
     «шаг n: ТК ждёт X, стенд вернул Y»;
   - `КОД` - исключение в коде теста или шагов. Агент исправляет, потом `check`, ревью и запуск снова, до 2 кругов.
3. Итог - `<ключ>/RUN.md`, вывод сборки - `run.log`, в шапке плана - `run_status`.

**Генерация пачкой.** `/orchestrator Сгенерируй автотесты по каталогу tc/` (или по ключам, или по
файлу `.txt` со списком ключей) - скрипт `autotest_queue.py` пишет очередь
`.gigacode/data/autotest/QUEUE.md`:
1. Пункт очереди - каждый файл ТК (`.md`, `.xml`, `.json`, `.log`, `.txt`, `.java`, `.kt`), каждый каталог Allure
   и каждый ключ. Повторное добавление не дублирует пункты.
2. `/orchestrator Продолжи очередь` берёт пункт, который уже в работе, иначе - первый `todo`, и запускает
   тот же `autotest-plan` или `autotest-gen`, что и для одного ТК. Один чат - один шаг одного ТК,
   поэтому контекст не разрастается и на сотнях ТК.
3. Статусы `todo`, `in-progress`, `done`, `blocked` скрипт выводит из файлов генерации, руками их не
   правят. ТК с FAIL или ТК, который не удалось разобрать, становится `blocked`, и очередь идёт дальше.
   `/orchestrator Статус очереди` - сводка, `/orchestrator Пропусти <ключ> в очереди` - пропуск.
4. Запуск тестов в очередь не входит: стенд нужен не всегда, поэтому запуск - отдельной просьбой.

**Проверка существующего автотеста.** `/orchestrator Проверь автотест <файл>` - скилл
`autotest-review`:
1. Скрипт находит нарушения правил кода (те же проверки, что у генерации), SQL со склейкой
   строк, пустые `catch`, тест без `@TmsLink` / `@DisplayName`, литералы для констант
   (числа кроме 0 и 1, строки с цифрами, повторы), блоки из 5 и более строк, которые
   повторяются, и зависимые тесты - где тот же литерал или блок.
2. Агент показывает план и спрашивает: какие правки делать (все / никакие / номера) и
   менять ли зависимые тесты.
3. Скрипт компилирует проект до правок (не компилируется - правок нет), снимает копию
   исходников и сам выносит константы с понятным именем. Остальное по одной правке делает
   агент `pvatf-generator`; чего нет в документации - вопрос `pvatf-docs`.
4. Скрипт ищет новые нарушения и компилирует. До 3 кругов исправлений, потом откат всех
   правок к копии. Итог - `REVIEW.md`.

**Ревью зависимостей.** `/orchestrator Проверь зависимости` - скилл `dependency-review`, файлы
проекта только читаются:
1. Скрипт `deps.py scan` находит по файлам сборки: динамические версии и SNAPSHOT,
   зависимости из локальных файлов, одну библиотеку в разных версиях по модулям, версии,
   зашитые в модулях, семейства без BOM, дубли, циклы модулей, разные версии фрейма PVATF.
2. `deps.py tree` строит дерево зависимостей (`dependency:tree`, `dependency:analyze` или
   `gradle dependencies`) и выбирает из вывода только опасные транзитивные подмены: версия
   понижена или сменилась мажорная. Нельзя запускать сборку - дерево пропускается, это видно в отчёте.
3. Спорные места (scope, exclusion, две библиотеки для одного, направление модулей,
   необъявленные зависимости) агент проверяет по правилам по одной строке; спорное - в раздел «Требует внимания человека».
   Как подключать фрейм в одном месте - вопрос агенту `pvatf-docs`.
4. Отчёт `.gigacode/data/dependency/DEPENDENCY-ANALYSIS.md`: вывод, светофор, раздел
   «Пересечения и конфликты», находки по важности с тем, чем грозит и как исправить.
   Версии фрейма расходятся - агент предложит `/orchestrator Обнови окружение`.

Ревью предлагается само после обновления фрейма и в конце миграции.

Поддерживаются технологии: REST, gRPC, GraphQL, WebSocket, базы данных и OpenSearch, Kafka,
UI (Playwright, Selenide), мобильные (Appium Android, iOS), аудит, журналы, PVM-ABYSS,
метрики, Fixtures, TestContainers, SberMock, OpenShift, Toggler, Launcher, ValueService, сессии.

## Что появляется в проекте

Агенты набора `pvatf-*.md` лежат в `.gigacode/agents/` (их копируете вы при установке, руками не
правьте). Всё остальное служебное лежит в `.gigacode/data/migration/`:

| Файл | Что в нём |
|------|-----------|
| `MIGRATION-MAP.md` | Карта: паспорт проекта, технологии, что на что меняется, целевая картина, юниты и их статусы, открытые вопросы, журнал |
| `ARCHITECTURE.md` | Архитектурный план: пакеты и классы проекта после миграции, какой класс за что отвечает |
| `units/M-<nnn>.md` | Карточка юнита: файлы, шаги, критерии готовности, журнал выполнения. У юнита технологии - разбор, подшаги со статусами и чекпоинты |
| `CONNECTIONS.md` | Реестр подключений: адреса, учётные данные, сертификаты, топики, переменные окружения - как в проекте сейчас, и куда они переезжают в настройках фрейма |
| `doc-notes/<технология>.md` | Конспект документации фрейма: вопросы, ответы, ключевые слова |
| `inventory/` | Результаты анализа проекта |
| `review/M-<nnn>.md` | Отчёты ревью кода |
| `archive/MAP-ARCHIVE.md` | Архив карты: выполненные юниты, закрытые вопросы, старый журнал |
| `MIGRATION-REVIEW.md` | Отчёт проверки миграции |

Окружение и генерация автотестов - в `.gigacode/data/autotest/`, конспект документации для
них - в `.gigacode/data/doc-notes/<метка>.md`:

| Файл | Что в нём |
|------|-----------|
| `ENV.json` | Последняя проверка окружения: E1-E6, версии фрейма, паспорт тестов, команда компиляции |
| `ENV-SETUP.md` / `ENV-UPDATE.md` | Журнал настройки и обновления окружения |
| `env-update/` | Release notes, changelog, список имён, копии файлов сборки до обновления |
| `<ключ ТК>/TC.md`, `TC-CHECK.md` | Тест-кейс в едином виде и его оценка |
| `<ключ ТК>/PLAN.md` | План генерации: шаги, технологии, G, константы, статусы |
| `<ключ ТК>/fragments/G-<n>.md`, `CHECK.md` | Фрагменты от генератора и итог проверки тест-класса |
| `<ключ ТК>/RUN.md`, `run.log` | Итог запуска тест-класса: падения по видам, вывод сборки |
| `QUEUE.md` | Очередь ТК для генерации пачкой: источник, ключ, статус |

Ревью зависимостей - в `.gigacode/data/dependency/`: `FINDINGS.md` (строки по правилам и
статусы), `tree.txt` (вывод сборщика), `DEPENDENCY-ANALYSIS.md` (отчёт).

Проверка существующих автотестов - в `.gigacode/data/autotest-review/<класс>/`:
`REVIEW-PLAN.md` (находки, выбор, статусы правок), `backup/` (копия исходников до правок),
`REVIEW.md` (отчёт).

Код меняется в отдельной ветке миграции (по умолчанию `pvatf-migration`). Агент коммитит в
неё после каждого юнита и подшага без вопросов. `git push` и слияние он не делает.

## Примеры запросов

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
Последний вариант - для проекта, где служебной папки миграции уже нет: проверка работает и
без карты, но проверяет меньше (неизвестно, что именно должно было быть удалено).

Окружение, генерация и проверка автотестов:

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

## Если что-то пошло не так

| Ситуация | Что делать |
|----------|------------|
| Агент пишет, что есть открытые вопросы | Ответьте на каждый: номер вопроса и вариант. Без ответов работа не идёт |
| Юнит в статусе `blocked` | В карточке юнита, в разделе «Блокер», написано, чего не хватило. Ответьте на вопрос в карте и напишите `/orchestrator Продолжи миграцию` |
| Юнит остался `in-progress` | Чат оборвался или работать стало физически нельзя (не компилируется, тест красный из-за миграции). Напишите `/orchestrator Продолжи миграцию` - агент продолжит с первого несделанного подшага |
| В карте есть строки «решить человеку» | Это места, которые агент отложил, чтобы не останавливать работу. Посмотрите их, когда удобно, и напишите решение - агент заведёт по ним работу |
| Агент не находит что-то в документации | Дайте путь к драфт-проекту или объясните сами - он предложит эти два варианта |
| MCP недоступен | Миграция без документации не идёт. Проверьте подключение MCP-сервера |
| Агент пишет «Нет агентов набора» | В `.gigacode/agents/` нет файлов `pvatf-*.md`. Скопируйте всё содержимое папки набора (`agents/` и `skills/`) в `.gigacode/` проекта, перезапустите GigaCode (выйдите и запустите заново) и введите команду, которую покажет агент, - это ваш же запрос, работа продолжится с того же места |
| Режим сам переключился на «сам»: исполнитель не смог менять файлы | Частая причина - GigaCode запущен в режиме plan: из него сабагенту нельзя дать права на правки. Перезапустите в обычном режиме и напишите `/orchestrator Подшаги делай сабагентами` |
| Проект сильно изменился, карта устарела | `/orchestrator Обнови карту миграции` |
| Агент уже что-то намигрировал, и результат плохой | `/orchestrator Проверь миграцию` - проверка работает и без карты, находит свои конструкции вокруг проверок, лишние слои, остатки старого и заводит юниты исправления. Начать заново: удалите ветку миграции и папку `.gigacode/data/migration`, вернитесь на основную ветку и напишите `/orchestrator Мигрируй проект на PVATF` |
| Карта разрослась и съедает контекст | `/orchestrator Сожми карту` - выполненные юниты, закрытые вопросы и старый журнал уйдут в архив, ничего не теряется |
| Проверка три круга подряд находит проблемы | Агент остановится и покажет повторяющиеся находки - их нужно посмотреть человеку |
| Карта построена старой версией скиллов | Переименуйте `.gigacode/data/migration/` и постройте карту заново: формат карты менялся |
| Генерация пишет «окружение не проверено» или «failed» | `/orchestrator Проверь окружение`, потом `/orchestrator Настрой окружение`; генерация идёт только при статусе ok или warning |
| Тест-кейс получил FAIL | Исправьте ТК по находкам из `TC-CHECK.md` (в ответе агента - что именно) и дайте файл заново |
| В сгенерированном тесте есть `// STUB` | Шаг не удалось написать: причина - в разделе 7 `PLAN.md`. Ответьте на вопрос или допишите вручную |
| Обновление фрейма не сошлось | Агент сам откатит версию и правки (`update_status: rolled-back`); что не удалось - в `ENV-UPDATE.md`, раздел «Осталось человеку» |
| Проверка автотеста пишет «проект не компилируется до правок» | Сначала `/orchestrator Настрой окружение` или почините сборку; правки на неработающем проекте не делаются |
| После проверки автотеста что-то сломалось | `/orchestrator Откати правки теста <файл>` - все файлы вернутся к копии до правок, новые файлы удалятся |
| Ревью зависимостей пишет «дерево не построено» | Maven или Gradle не запустился (нет сети к репозиторию, таймаут 900 секунд). Отчёт всё равно готов по файлам сборки; транзитивные конфликты проверьте командой из раздела «Требует внимания человека» |
| Скриптам нужен Python, а `python3` нет (Windows) | Установите Python 3.8+; агент запускает `python` или `py -3` |

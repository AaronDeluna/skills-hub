---
name: migration-step
description: 'Executes EXACTLY ONE migration unit to the framework PVATF from an approved map. Reads the migration unit card, gets framework documentation from MCP, and changes only card files. Checks compilation, tests, old code remains, code rules, and a checker agent after each substep. Records the result in the card and map, commits, and stops. Use when an approved migration map exists and the user requests the next migration step or unit, continuation, or unit M-nnn; orchestrator normally calls it. Use when orchestrator gives ДЕЙСТВИЕ migration-step M-<nnn> or a batch. Do NOT use without an approved map (migration-map), for a complete migration review (migration-review), environment, or autotest generation. Entry point - /orchestrator.'
---

# Migration unit executor (migration-step)

Execute one small part of migration: a **migration unit**. The card already specifies the work.
Do exactly that work from the framework documentation. Check and record the result.
Do not plan migration or improve the project «заодно».

The project under migration is a SEPARATE autotest project (AQA).
It tests a service from outside through REST, Kafka, databases, OpenShift, and other technologies.
The framework PVATF is a set of modules for these autotests. Only the documentation describes their functions and use.

## When to use / when not to use

| Condition | Action |
|-----------|-------------|
| orchestrator names migration unit `M-<nnn>` or a batch | Execute it or them until `done` or `blocked` |
| A migration unit is `in-progress` | Continue from the first substep that is not `done` |
| The map is absent or not approved | Use `migration-map`, not this skill |

## Preconditions

- Map `.gigacode/data/migration/MIGRATION-MAP.md` with `map_status: approved` and card `units/M-<nnn>.md`.
- Run from the root of the project under migration, on its migration branch in git.
- Python 3.8+ for scripts `unit.py`, `notes.py`, `markup_keys.py`.
- Agents `pvatf-docs`, `pvatf-checker`, `pvatf-executor` in `.gigacode/agents/` (installed by orchestrator).

## Steps

1. Determine the execution mode below. It determines whether you edit code.
2. Read `references/start.md` and open the migration unit card.
3. For each substep, follow the work cycle below and the files in the parts table.
4. Before each substep commit, use the five questions at the end of this file.
5. When all substeps are `done`, use `references/close.md`.

## First determine the mode

```
grep -n "Режим исполнения" .gigacode/data/migration/MIGRATION-MAP.md
```

| Profile row | Who edits project code | Your path through the substep |
|-----------------|------------------------|----------------------|
| `менеджер` or no row (default) | ONLY the executor agent. You do not edit code | `references/manager.md`. Do not execute `work.md` or `check.md` yourself; the executor uses them |
| `сам` | You | `references/work.md` -> `references/check.md` |

## Этот скилл разбит на части - read only the part you need

Do not read the whole skill at once. Less text in context means less is forgotten.
Open each file at the time specified in the table.

| When | What to read |
|-------|---------------|
| At chat start and after context compression | This SKILL.md, then `references/start.md` (Steps 1-2, migration unit batch) |
| Before EVERY substep and after context compression | `python3 .gigacode/skills/migration-step/scripts/unit.py recite M-<nnn>` - current substep, files, result, checkpoint, rules |
| Migration unit type `tech` | `references/tech-flow.md` - substep order, `разбор` substep, and substep additions |
| Migration unit type `markup` | `references/markup.md` - test markup, agent `pvatf-marker` |
| Mode `менеджер` (default): each substep | `references/manager.md` - the executor agent does the substep; you maintain the card, check, and commit |
| Mode `сам`: before each substep edit | `references/work.md` (Steps 3-5); substep rules in Step 5 item 1 |
| Mode `сам`: edits complete | `references/check.md` (Step 6: checks and «проверяющий» agent) |
| Checks passed | `references/close.md` (Step 7 - record and commit, Step 8 - summary) |
| You want to ask, do not know how, cannot find documentation, or are stuck | `references/stuck.md` («Если упёрся», «Таблица решений по умолчанию») |
| Substep or migration unit `review` | `references/review-subagent.md` |
| Framework documentation needed | `references/doc-subagent.md` (documentation agent) |
| Checks (matchers) in `core`, `usage`, `fix` | `references/matchers.md`, «Как писать проверку» and «Запрещённые приёмы» |

Do NOT read all of `references/code-rules.md`. The script writes the current substep rules to a file (`references/work.md`, Step 5, item 1).

**The scripts for this skill are in `.gigacode/skills/migration-step/scripts/`.** Copy and run the commands below as given.
Run them from the root of the project under migration, where `.gigacode/` exists. Python 3.8+ is required.
Use `python3 ...`; on Windows without `python3`, use `python ...` or `py -3 ...`.
If the script is not at this path because skills are installed elsewhere, find it once:
`find . ~/.gigacode -path "*migration-step/scripts/*.py" 2>/dev/null | head -3`. Substitute the directory found.
If a script fails, show the error in the chat. Do the same work manually with commands from this skill.
Do not skip a script silently.

## Work cycle

```
Режим менеджер (по умолчанию):
Шаг 1-2 (start.md) -> для каждого подшага по порядку:
    пакет (recite, rules, документация) -> ИСПОЛНИТЕЛЬ правит код -> check -> проверяющий
    -> находки? ИСПОЛНИТЕЛЬ ещё раз -> чекпоинт -> коммит подшага      (manager.md)
-> чекпоинты юнита -> Шаг 7-8 (close.md) -> СТОП

Режим сам:
Шаг 1-2 (start.md) -> для каждого подшага по порядку:
    правила подшага -> Шаги 3-5 (work.md) -> Шаг 6 + проверяющий (check.md) -> коммит подшага
-> чекпоинты юнита -> Шаг 7-8 (close.md) -> СТОП
```

Do each substep, then check it. Do not start the next substep until the current one has a `проверка: ...` row and a commit.

## Executor rules

Read the common migration rules in `references/core-rules.md` at the start of the chat. The rules below apply to the executor.

0. **Manager mode - do not edit project code.** Edit only files in `.gigacode/` (card, map, log). Never edit a file outside `.gigacode/`. This includes one line, an import, a checker or `unit.py check` finding, and a compilation error. It also includes work that seems faster to do yourself. Run the executor again with the findings (`references/manager.md`, item 8). Before EVERY file edit, ask yourself if the path starts with `.gigacode/`. If not, stop. The executor does that work. Code accumulates in your context and displaces rules. This is why the mode exists.
1. **Confirmation rule.** First record each PVATF name (class, method, annotation, matcher, setting, dependency) in the card's «Таблицу подтверждений». Include a link to the doc notes entry. If there is no row, do not write the name. Even for `cannot find symbol`, find the answer in the documentation, not in `.jar`.
2. **Do not ask questions.** If you want to ask, use `references/stuck.md`. Use the decision table or add an item marked `решить человеку` to «Входящие». Then continue. Stop only when work is physically impossible: compilation fails after 3 attempts, MCP is absent, or git has other people's changes. If a question in map section 6 has `ответ: -`, СТОП at Step 1.
3. **One chat - one complete migration unit.** For a `tech` unit, do all substeps in order in this chat. When the context is compressed, run `unit.py recite`. Continue from the first incomplete substep. Execute multiple units only in a batch (`references/start.md`).
4. **One thread.** Do only the «Что сделать» steps of the current substep in order. If you recall another task, add a row to «Входящие». Then return to the current step.
5. **The substep type sets the boundaries.** `env` - build and configuration only; `core` - follow `core_mode` (`new` - new foundation, do not change the old one; `in-place` - internals, public methods stay the same); `usage` - framework steps and tests; `cleanup` - delete only; `fix` - card findings only; `arch` - card steps only; `markup` - markup annotations only (`references/markup.md`); `review` - follow `references/review-subagent.md`.
6. **Use the map as the model.** Use the `T-<tech>` block, architecture plan, and doc notes. Take only data from old code. Do not create a class absent from the plan and card. Remove legacy code completely. Do not use adapters or keep code for compatibility.
7. **Use only the substep code rules** (`unit.py rules`, `references/work.md`, Step 5, item 1). `unit.py check` catches mechanical errors. Frequent errors: convert a response to a DTO (`MR-41`); use custom checks instead of `.should(...)` with matchers (`MR-48`); add unnecessary layers, delegates, and nested classes (`MR-49`); read settings with custom code (`MR-47`).
8. **The checker agent checks each substep** with a clean context before the commit (`references/check.md`, Step 6, item 9).
9. **Run targeted tests only.** For `env` and `core` in `new` mode, compile only. For other substeps, run ONE representative test from the card with `timeout 600`. Never run the entire suite, module, or class.
10. **Take connection data only from `CONNECTIONS.md`.** Use the same values as the project used before in framework settings files. For multiple test stands, use different keys. Do not use empty values, `TODO`, or invented values.
11. **Connect what you create.** A created class has callers or substeps that move callers to it (`references/check.md`, item 7).
12. **Executor agents:** «документация» and «примеры» are agents `pvatf-docs` and `pvatf-examples` (`references/doc-subagent.md`). «проверяющий» is agent `pvatf-checker` (`references/check.md`). «ревью» (`references/review-subagent.md`) only reads and answers. The other agents above also only read and answer. Manager mode also has «исполнитель подшага», agent `pvatf-executor` (`references/manager.md`). This agent changes its substep files and runs the build and test. Only you update the card and map and make commits. For a `markup` unit, agent `pvatf-marker` does this work instead (`references/markup.md`). This agent commits its own files. You still maintain the card and map. Call agents by name and give only the task (`references/core-rules.md`, rule 7). All agents are MANDATORY where the skill names them (`references/core-rules.md`, rule 7).

## If you lose track

Signs: you do work absent from the card steps. You start a second task before you finish the first. You edit a file absent from the card. You cannot name the current step number. The context was just compressed and you cannot remember your place. Then stop and:

(1) Run `unit.py recite M-<nnn>`. The script prints the current substep, its files, result, and checkpoint. (2) Run `git status --short` to see the changes already made. (3) Open the file for the current point in the «Этот скилл разбит на части» table. Continue from the first incomplete step. If this does not help, read this SKILL.md and the migration unit card again. The card is the source of truth, not the chat. Revert the unrelated task you started (`git checkout -- <файл>`). Record it as a row in «Входящие».

## Five questions before each substep commit

0. Did you run `unit.py recite` before the substep, and is its output in the chat?
1. Did you get and read the substep rules with `unit.py rules`, and does `unit.py check` report `находок 0`? Did you copy the last output line to «Сделано»?
2. Does «Сделано» contain a `проверка: ...` row from the checker?
3. Are there no questions for the user, response DTOs, or empty settings keys?
4. In manager mode, did only the executor edit project files in this substep, while you edited only `.gigacode/` files?

If any answer is «нет», do not commit. Return to the applicable step.

## Contract input -> output

Input: migration unit ID (or batch) from orchestrator. Output: changed files only from the card; a commit for each substep; a card with «Сделано» filled in and status `done` / `blocked`; a unit row in map section 4; an entry in «7. Журнал сессий». Give the chat summary per `references/close.md`.

## Error handling

| Event | Action |
|---------------|-------------|
| A skill script without compilation or an MCP call does not finish in 120 seconds | Interrupt the call. Show the output verbatim. Do not continue. Do not run it again |
| A script fails with an error | Show the error in the chat. Do the same work manually with commands as described in the skill |
| Compilation or a test fails after 3 attempts | `references/stuck.md` |
| An agent does not start | Put the error in the chat and map log as `сабагент не запустился: <ошибка>`. Only in this case, do the agent's work yourself |
| The context is compressed | See "If you lose track" above |

## Checklist

- [ ] The chat has `unit.py recite` output for each substep. For all substep types except `разбор` and `review`, it also has `unit.py rules` and `unit.py check` with `находок 0`.
- [ ] «Сделано» of each substep has a `проверка: ...` row from the checker.
- [ ] Only card files changed (`unit.py check` has no `ГРАНИЦЫ` rows).
- [ ] Migration unit checkpoints match. The unit status in the map matches the card status.

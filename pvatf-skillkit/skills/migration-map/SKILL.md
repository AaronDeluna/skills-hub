---
name: migration-map
description: 'Builds a detailed migration map for an autotest project to the framework PVATF before code changes: framework overview and doc notes from MCP for each project technology (REST, Kafka, databases, etc.); project inventory; matrix "как сейчас -> как должно быть в PVATF"; architecture problems; and small migration units with order and dependencies. The result is files in .gigacode/data/migration/ for the agent in each subsequent chat. Does not change project code. Use when the user asks to create a migration map or plan, analyze a project before migration to PVATF, or update the map; orchestrator normally calls this skill. Use when orchestrator gives ДЕЙСТВИЕ migration-map: the map is absent, under construction, or needs an update. Do NOT use for migration unit work (migration-step), result checks (migration-review), environment, or autotest generation. Entry point - /orchestrator.'
---

# PVATF migration map (migration-map)

Prepare a **migration map** - files for migration of the project in small parts in subsequent chats.
The agent that works on migration units will not see this chat or examine the project again.
The map must let the agent work without assumptions.
**Do not migrate anything or change project code.** Only read the project and write migration map files.

The project to migrate is a separate autotest project (AQA).
It tests a service externally through REST, Kafka, databases, OpenShift, and other technologies.
The framework PVATF is a set of modules for these autotests.
Only the framework documentation gives their capabilities.

First, read `references/core-rules.md` for the general migration rules.

## When to use / when not to use

| Condition | Action |
|-----------|--------|
| The map `.gigacode/data/migration/MIGRATION-MAP.md` is absent | Build it from Stage 1 |
| `map_status: building` | Continue from stage `map_stage` |
| The user asks to update the map because the project changed | Stage 6, «Обновление карты» |
| The map is approved and the user asks to migrate | Use `migration-step` through orchestrator, not this skill |

## Preconditions

- Run from the root of the project to migrate, where `.gigacode/` is located, in a git work tree.
- Python 3.8+ for scripts `map.py`, `analyze.py`, `card.py`, and `notes.py`.
- Agents `pvatf-docs` and `pvatf-examples` in `.gigacode/agents/` (installed by orchestrator); framework documentation MCP.

## Steps

1. Read `references/core-rules.md`.
2. Follow the Start section below to create the map or find the stage to continue.
3. Open the current stage file from the stage table.
4. Do its steps in order.
5. When you finish a stage, mark it in section 0 of the map.
6. Update `map_stage` and go to the next stage.
7. At the end of the chat, follow the Contract input -> output section below.

## The skill has stages - read only the current stage

Do not read the whole skill at once: less text in context reduces omissions.

| Condition | What to read |
|-------|---------------|
| Start of chat | This SKILL.md, then the Start section below |
| Stage 1 - framework overview, versions, framework source | `references/stage-1.md` |
| Stage 2 - project profile, Spring, connections, inventory | `references/stage-2.md` |
| Stage 3 - technology documentation and current state to PVATF matrix | `references/stage-3.md` |
| Stage 4 - architecture problems and architecture plan | `references/stage-4.md` |
| Stage 5 - migration units and cards | `references/stage-5.md` |
| Stage 5 - `tech` migration unit card (analysis, author, check) | `references/card-subagents.md` |
| Stage 6 - show the map to the user, update the map | `references/stage-6.md` |
| You want to ask the user a question | First use the filter in `references/questions-filter.md` |
| You need a documentation agent; list of all map agents | `references/subagents.md` |
| Stage 2 - inventory and project technology agents | `references/inventory-subagents.md` |
| Documentation was insufficient (Stages 3-4) | `references/sources-ladder.md` |

**The scripts for this skill are in `.gigacode/skills/migration-map/scripts/`.**
Copy the commands below and run them unchanged from the project root, where `.gigacode/` is located.
Python 3.8+ is required (commands `python3 ...`; on Windows without `python3`, use `python ...` or `py -3 ...`).
If the script is absent at this path because skills are installed elsewhere, find it once:
`find . ~/.gigacode -path "*migration-map/scripts/*.py" 2>/dev/null | head -3`.
Use the directory that you find.
If a script fails, show the error in the chat.
Do the same work manually with commands as described in this skill.
Do not skip a script without notification.

When you finish a stage, immediately mark it `[x]` in section 0 of the map.
Update `map_stage` in the header.
Only then open the next file.
Write results to files during the stage.

## Map rules

1. **Do not change project code.** Do not make edits, commits, or branches. Write only to `.gigacode/data/migration/`.
2. **Do not read the whole project.** Count and search with commands (`find`, `grep`, `wc`).
   Open whole files only as samples, at most 3 per usage pattern (`references/inventory-guide.md`).
   Configuration and connection files in Stage 2 are exceptions.
3. **Each replacement in the map has a documentation basis** - doc notes entry `D-<tech>-<n>`.
   If there is no basis, use `НЕТ В ДОКЕ` and the table «Документация молчит» (Stage 3).
   Ask the user only if the table has no row and the question passed the filter.
4. **A technology absent from the documentation is not migrated (`keep`).**
   A technology or part of it (a specific DBMS or broker) absent from the documentation keeps its old implementation.
   Do not create a `tech` migration unit for it or record its code in legacy.
   Only `arch` migration units are permitted.
5. **Old wrappers and checks do not migrate.** Library wrappers, custom assertions, JSON comparators and parsers are legacy for removal.
   Response DTOs used to compare fields are also legacy for removal.
   Use framework mechanisms instead: the request returns a validatable object, with checks through `.should(...)` and matchers.
6. **Complete technologies one at a time, from simple to complex.** Set the order in Stage 2.
7. **Define the target state first.** In Stage 3, record a `T` block for each technology.
   It shows the final code from the documentation, not from old classes.
   All migration units lead to it.
8. **Map agents** are only those in `references/subagents.md`: documentation, project technologies, module inventory, examples, technology analysis, card author, and card checker.
   Documentation and examples use agents `pvatf-docs` and `pvatf-examples`.
   Call them by name and pass only the task (`references/core-rules.md`, rule 7).
   All agents except the author only read and reply with the template.
   The author writes exactly one file - its migration unit card.
   No agent changes project code.

## Start - create the map or find where to continue

```
mkdir -p .gigacode/data/migration/units .gigacode/data/migration/inventory .gigacode/data/migration/doc-notes
ls .gigacode/data/migration/
```

- If `MIGRATION-MAP.md` is absent, create it STRICTLY from `references/map-template.md`, with `map_status: building` and `map_stage: 1`.
  For field `scope`, use `core` if the user asks to migrate only the core or not to touch tests.
  Otherwise use `full`. Then use `references/stage-1.md`.
- If `MIGRATION-MAP.md` exists, read the header and section 0. Open the stage file from `map_stage`.
  Do not repeat completed stages.
- If the user asks to update the map because the project changed or user answers change the map, use `references/stage-6.md`, «Обновление карты».

## Contract input -> output

Before the final summary, write one map log line (section 7) with the script.
Do not edit the map yourself for the log.
```
python3 .gigacode/skills/migration-map/scripts/map.py log "Этап 3 для rest, db: конспекты, G-1..G-4, L-1..L-9"
```

Input: the user request and answers to questions (through orchestrator).
Output: map files in `.gigacode/data/migration/` (`MIGRATION-MAP.md`, `ARCHITECTURE.md`, `CONNECTIONS.md`, `doc-notes/`, `units/`, `inventory/`).
Give the final summary in the chat:

- stages completed in this chat, current `map_stage` and `map_status`;
- paths to files: `MIGRATION-MAP.md`, doc notes `doc-notes/*.md`, and the number of migration unit cards;
- open questions for the user;
- next action: «Откройте новый чат и напишите: `/orchestrator Продолжи миграцию`».

## If you lose track

Open the header and section 0 of `MIGRATION-MAP.md` to see which stage is complete.
Open the file for that stage and continue from the first incomplete step.
Do not repeat completed work.

## Error handling

| Condition | Action |
|---------------|-------------|
| A skill script without compilation or an MCP call does not finish in 120 seconds | Stop the call and show the output verbatim. Do not continue or run it again. |
| A script fails | Show the error in the chat. Do the same work manually with commands as described in the skill. Do not skip it without notification. |
| `pvatf-docs` returns `MCP НЕДОСТУПЕН` | Write `сабагент не запустился: <ошибка>` in the map log. Do not close the stage. Tell the user. |
| `card.py` finds findings | For a `tech` card, use `references/card-subagents.md`, 5.5: at most 2 author rounds, then fix it yourself and record it in the map log. For another card type, fix it yourself and run the script again; use at most 2 rounds, then add a line to «Входящие». |
| Context was compressed and you do not remember where you were | See If you lose track above |

## Checklist

- [ ] Each completed stage is closed by `map.py done <этап>` with exit code 0 (do not mark stages manually).
- [ ] Before the final summary, a log line: `map.py log "<что сделано в этом чате>"`.
- [ ] Each replacement in the map has `D-<tech>-<n>` or a row in «Документация молчит».
- [ ] Stage 5: `python3 .gigacode/skills/migration-map/scripts/card.py all` -> `ИТОГ: находок 0`.
- [ ] Project code was not changed (`git status --short` - only `.gigacode/`).

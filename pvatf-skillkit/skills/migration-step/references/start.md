# Start work: Steps 1-2 and a batch of migration units

This is part of the `migration-step` skill. See `SKILL.md` for the main rules and reading order.
See `references/stuck.md` for «Если упёрся» and «Таблица решений по умолчанию».

## Step 1 - Open the map and select one migration unit

1. Read ONLY these parts of `.gigacode/data/migration/MIGRATION-MAP.md`: the header, «1. Паспорт
   проекта» (commands, rules, technology table), «4. Юниты работ», and «6. Открытые вопросы
   к человеку».
2. Gates:
   - If `map_status` is not `approved`, **СТОП**: the map is not approved. Use `migration-map`.
   - If the map file is absent, **СТОП**: use `migration-map` first.
   - If section 6 has an unanswered question (`ответ: -`), **СТОП**. Show these questions.
     Tell the user migration cannot continue until the user answers them. Do not change anything.
3. Select a migration unit in this order:
   - If a batch is supplied («пачка: M-001, M-002, ...»), see the batch section below.
   - If the user or orchestrator named a migration unit, select it.
   - If a migration unit is `in-progress`, select it.
   - Otherwise, select the first `todo` migration unit whose «Зависит от» entries are all `done`.
     A migration unit absent from the table but present in «В архиве» above it counts as `done`.
   - If the map header has `scope: core`, select only `env` migration units.
     In `tech` migration units, select only `разбор`, `env`, and `core` substeps.
     Do not touch the rest, even if the user asks «продолжи».
   - If none qualifies, **СТОП**. Say why: all are done or all wait for `blocked`.

## Step 2 - Read the card and check the input

1. Read all of `.gigacode/data/migration/units/M-<nnn>.md`.
   For a `tech` migration unit, read it as specified in «Юнит технологии», item 1.
   Then read its technology target state block `T-<tech>` in section 2 of the map.
   The card field «Целевая картина» identifies it. This block describes the final code.
   Then read `.gigacode/data/migration/ARCHITECTURE.md`. Read sections 1, 2, and 4 in full.
   From sections 3 and 5, read the rows for this technology:
   `grep -n "| <tech> |" .gigacode/data/migration/ARCHITECTURE.md`.
   If the file is absent, the map was built without a plan. Work from the `T` block.
   Record this in the map log.
   Then read the rows for this migration unit's technology in «8. Что уже изменилось» in the map.
   The card field `tech` identifies the technology. These rows describe earlier replacements and their use.
   Use the same approach. Do not invent a second approach.
   For a `tech` migration unit before the `env` substep, and for an `env` migration unit, read `.gigacode/data/migration/CONNECTIONS.md`.
   Read the technology section and «Стенды», «Переменные окружения и системные свойства», and «Сертификаты и хранилища ключей».
   If the file is absent, the map predates the registry.
   Collect the technology section as specified in step 1а of Stage 2 of `migration-map`.
   That step contains the search commands. Write the file from its template.
2. Check git:
   ```
   git status --short
   git branch --show-current
   ```
   - If the migration branch in the passport is `-`, this is the first migration unit.
     Switch to the main branch from the passport. Create a migration branch (`git checkout -b <имя>`).
     Write its name in the map passport. Use the project branch convention from the passport.
     If there is no convention, use `pvatf-migration`. Do not ask permission to create the branch.
   - If the passport specifies a migration branch, you must be on it.
     If you are not on it and the tree is clean, run `git checkout <ветка миграции>`.
   - If there are uncommitted changes and the migration unit is NOT `in-progress`, **СТОП**.
     Tell the user. Do not revert or commit another person's changes.
3. If the migration unit was `in-progress`, read «Где остановился» in its card and continue from there.
   Do not redo completed work. For a `tech` migration unit, see the «Подшаги» table.
   Continue from the first substep whose status is not `done`.
   If the substep is `in-progress`, read its «Сделано» and `git status --short`. Complete the substep.
4. **Write immediately:** set `status: in-progress` in the card and in the map section 4 table.

## Batch of migration units (only if multiple IDs are supplied)

A batch is multiple consecutive migration units in one chat. The rules for each migration unit do NOT change.
Each has its own card, checks, map entry, and commit.

0. A batch can include `tech` migration units. Complete each one with all substeps before the next one.
   The context compresses automatically. See executor rule 3 in SKILL.md.
1. Write the batch IDs in todo in the order of the section 4 table.
   If there are more than 5 IDs, take the first 5. Name the rest as unfinished in the summary.
2. For the FIRST migration unit in the batch, complete Steps 2-7.
3. After Step 7, check its status:
   - `done` -> take the next batch ID and complete Steps 2-7 for it.
     Read the card again. You do not need to reread `references/`.
   - `in-progress` or `blocked` -> **СТОП пачки**. This applies if work is physically impossible:
     compilation fails or a representative test fails due to migration after 3 attempts.
     Do NOT start subsequent migration units, even if they do not depend on this one. Go to Step 8.
     Deferred items (`решить
     человеку`) do NOT stop the batch. Close a migration unit with these items as `done`.
4. Before each next migration unit, check that all its «Зависит от» entries are `done`.
   Check that the git tree is clean (`git status --short` is empty).
   Check that section 6 of the map has no new unanswered questions.
   If a check fails, СТОП пачки. Go to Step 8.
5. Do not combine batch migration units in one commit. Do not skip Step 6 checks «потому что
   юнит маленький». Do not edit the next migration unit until the current one is closed.
6. Do Step 8 ONCE at the end. Give each batch migration unit a separate summary line.

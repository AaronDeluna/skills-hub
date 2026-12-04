# Migration status

This file is part of the `orchestrator` skill. Open it only when SKILL.md directs you here.

Read the table «4. Юниты работ». Show:
- the total number of units and the numbers with status `done` / `in-progress` / `todo` / `blocked`;
- the current phase;
- the technology in migration and the technologies that follow it, in the map order;
- the technologies that stay on the old implementation (`keep`);
- if a technology unit is in progress (`tech`, status `in-progress`), its completed substeps and its next substep: `grep -E "^\| S-[0-9]+" .gigacode/data/migration/units/M-<nnn>.md`;
- read only the substep table, not the whole card;
- the next unit;
- open questions from section 6 of the map, if there are open questions;
- if there are open questions, show that migration stops until the user answers them;
- the number and content of lines with `решить человеку` from section «5. Входящие»: `grep -n "решить человеку" .gigacode/data/migration/MIGRATION-MAP.md`.

## File contents

All files are in one folder at the root of the project in migration: `.gigacode/data/migration/`

| File | Contents | Author |
|------|----------|--------|
| `MIGRATION-MAP.md` | Map: project passport, replacements, list of units and their statuses, session log, «что уже изменилось» | `migration-map`, `migration-step` |
| `ARCHITECTURE.md` | Architecture plan: project layers, packages and classes after migration, and the responsibility of each class | `migration-map`, `migration-step` |
| `CONNECTIONS.md` | Connection registry: addresses, credentials, certificates, topics, environment variables from the project, and their destinations in the framework settings | `migration-map`, `migration-step` |
| `doc-notes/<технология>.md` | Framework documentation notes from MCP by technology: questions, answers, and the words used for questions | `migration-map`, `migration-step` |
| `units/M-<nnn>.md` | Card for one unit: files, steps, documentation basis, execution log | `migration-map`, `migration-step` |
| `inventory/<модуль>.md` | Raw inventory results by module | `migration-map` |
| `MIGRATION-REVIEW.md` | Report of the full migration check: findings by round, verdict | `migration-review` |
| `archive/MAP-ARCHIVE.md` | Map archive: completed units, closed questions, old log - content removed from the map during compression | `orchestrator` |
| `review/M-<nnn>.md` | Review report for migrated code: agent findings and actions taken on them | `migration-step` |
| `inventory/technologies.md` | Agent report: technologies used by the project, if the user did not name them | `migration-map` |

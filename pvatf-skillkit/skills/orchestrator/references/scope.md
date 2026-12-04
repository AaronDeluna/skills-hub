# Migration scope (`scope`)

This file is part of skill `orchestrator`. Open it only when SKILL.md directs you here.

| `scope` | Meaning | Units that can run |
|---------|---------|--------------------|
| `full`  | full migration (default) | all |
| `core`  | core only, do not change tests | `env` units; in `tech` units, only substeps `разбор`, `env`, `core` (`migration-step` follows this rule); treat `arch`, `cleanup`, `review` units as unavailable |

Change `scope` only on a direct request from the user:
- «переведи только ядро», «тесты не трогай» -> write `scope: core` in the map header;
- «мигрируй всё», «продолжи полную миграцию», «теперь переводи тесты» -> `scope: full`.
Do not change `scope` yourself. If the map does not exist yet, pass the scope request to `migration-map`.
If the map is already built as `full` and the user asks for «только ядро», the `core` unit cards are for a different mode.
Start `migration-map` in update mode (Stage 6). Pass it the request. It will rewrite the `core` cards.
The change from `core` to `full` does not require a map update.

The map defines the work order. Do not discuss this order:
Java 17, if the project version is lower (the first unit) -> dependencies for all technologies -> technologies one at a time,
from simple to complex, each in one unit through completion (substeps: analysis -> environment -> step classes ->
translation of steps and tests -> legacy removal -> code review of the technology by agents and correction of findings) ->
architecture -> final cleanup. When all units are `done`, run the final check of the whole project (`migration-review`).

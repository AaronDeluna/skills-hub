# Substep rules - MR numbers for each substep

Use this table as follows:
- `migration-map` fills in «Правила подшага» in a `tech` card and «Правила юнита» in cards of other types.
  `scripts/card.py` checks the field against this table only in `tech` cards.
  In other cards, the script checks only that the field has an `MR` number.
  Check the set of numbers in those cards yourself.
- `migration-step` uses these numbers if the card field is empty (an old map):
  `scripts/unit.py rules`.

| Substep type / migration unit type | Rules |
|-------------------------|---------|
| `env` | `MR-12`, `MR-16`, `MR-31`, `MR-36`, `MR-47` |
| `core`, mode `new` | `MR-5`, `MR-12`, `MR-13`, `MR-15`, `MR-17`, `MR-22`, `MR-24`, `MR-30`, `MR-32`, `MR-41`, `MR-43`, `MR-49`, `MR-50` |
| `core`, mode `in-place` | The same as `core` `new`, plus `MR-7`, `MR-28` |
| `usage` | `MR-5`, `MR-6`, `MR-9`, `MR-10`, `MR-11`, `MR-12`, `MR-15`, `MR-17`, `MR-22`, `MR-29`, `MR-41`, `MR-42`, `MR-46`, `MR-48`, `MR-50` |
| `cleanup` | `MR-23`, `MR-26`, `MR-27`, `MR-31`, `MR-39` |
| `arch` | `MR-3`, `MR-25`, `MR-26`, `MR-37`, `MR-38`, `MR-39`, `MR-49`, `MR-50` |
| `markup` | `MR-51` |
| `fix` | `MR-9`, `MR-11` and the rules that the findings refer to |
| `review` | All - the review agent checklist (the card field is `-`) |

**Additions:**
- If the step style is `flow` (the map passport line «Стиль шагов»), add `MR-44` to `core` and `usage`.
- If the substep creates a test class or a base test class, add `MR-46` if it is absent.
- You can add rules from «добавлено человеком» (`MR-H<n>`) to any substep.

Do not write other numbers in the field.
The mechanical rules (`var`, full names, setters, names,
`TODO`, `sleep`: `MR-4`, `MR-14`, `MR-21`, `MR-33`, `MR-34`, `MR-35`, `MR-45`) are not in this field.
The self-check `unit.py check` finds them.
The script does not find `MR-5`, `MR-6`, `MR-15`, `MR-17`, `MR-22`.
These rules are in the `core` and `usage` rows of the table.

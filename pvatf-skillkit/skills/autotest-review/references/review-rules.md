# What the script finds and how to read the plan

This is part of the skill `autotest-review`.
Open it to explain a plan line to the user or to understand why a fix is in the plan or absent.
Only the script `review.py find` finds issues. Do not add findings by hand.

## Fix types

| Type | What the script found | Who does it |
|-----|------------------|------------|
| `MR-<n>` | A code rule violation (the same checks as in `autotest-gen check`) | agent; `MR-21` (TODO), `MR-49` and `STUB` - the user |
| `SQL` | A value is concatenated into the SQL text (`"... WHERE id = '" + id`) | agent |
| `MR-22` | An empty `catch (...) {}` | agent |
| `DISABLED` | `@Disabled` / `@Ignore` without a reason | the user (rule `MR-10`: do not disable or enable tests without a decision) |
| `STATIC-STATE` | A `static` field without `final` - state passes between tests | the user |
| `MARKUP` | An `@Test` method has no `@TmsLink` or `@DisplayName` | the user: test markup |
| `CONST` | A literal for a test class constant | the script, if the name exists; otherwise, an agent |
| `SHARED-CONST` | The same literal in 2 or more other tests | agent, with dependent tests |
| `DUP` | A block of 5 or more lines occurs more than once in the test class or in other tests | agent |

## Which literal becomes a constant

The script takes literals only from the class body. It does not take these items:
comments, annotations (`@TmsLink("...")` stays as it is), `static final` lines, step names `.step("...")`, `package`, `import`, and lines with a rule finding.
A rule fix rewrites the lines with a rule finding. From the other literals, the plan includes:
- any number except `0` and `1`;
- a string longer than 1 character that contains a digit (`"79991234567"`, `"PAY-001"`);
- any string that occurs 2 or more times in the file;
- a string that occurs in 2 or more other project tests -> `SHARED-CONST`.

Do not: move `"Проверить статус"` out of `.step(...)`. Do: use test data only.

## Constant name

Use the first applicable item in this order:
1. The literal is assigned to a variable: `String phone = "7999..."` -> `PHONE`.
2. The string contains Latin letters, digits, and `._/-`, and has at most 40 characters: `"payments-api"` -> `PAYMENTS_API`.
3. The literal is a call argument: `withAmount(1500)` -> `AMOUNT`.
   Remove the prefixes `with`, `set`, `get`, `by`, `for`, `send`, `add`, `put`, `select`, `check`, `should`.
4. If the name already exists in the file or the script cannot make a name, the plan uses `<ИМЯ>`. An agent makes the fix.

## Statuses

`review_status` in the plan header: `found` (the plan is ready) -> `approved` (the choice is made) -> `fixing`
(the backup is made, fixes are in progress) -> `checked` (compilation after fixes is ok, there are no new violations) or
`rolled-back` (everything is restored from the backup).

Fix status (the last column): `todo` -> `approved` or `skipped` -> `done`, `failed`
(the agent could not make the fix) or `blocked` (the documentation does not have the information).

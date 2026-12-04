# Cycle for one G, finding fixes and review

This file is part of the `autotest-gen` skill. Open it only when SKILL.md directs you here.

Script: `python3 .gigacode/skills/autotest-gen/scripts/at_tools.py` (called `at_tools.py` below).

## One G

1. The output of `at_tools.py next <ключ>` after «ЗАДАНИЕ для агента pvatf-generator» is the assignment.
   Pass it to the agent `pvatf-generator` word for word. Do not add anything.
2. The agent's answer has the line `Статус:`:

| Status | Action |
|--------|--------|
| `ok` | Run `at_tools.py mark <ключ> <G-n> ok`, then `next` |
| `stub` | Run `at_tools.py mark <ключ> <G-n> stub`. Write the reason from the answer in section 7 of the plan «Решения и блокеры»: `<G-n>: stub - <причина>`. Then run `next` |
| `blocked` | Go to the Documentation questions section below. Then give the agent the same assignment again |

3. If the same G has a third `blocked` result, the 2 documentation rounds did not help.
   Run `mark <ключ> <G-n> stub`. Write `<G-n>: stub - нет в документации: <вопросы>` as a line in section 7 of the plan.

## Documentation questions (status blocked)

1. Take no more than 5 questions from the line «Нужно из документации» in the agent's answer.
2. For each question, first search the doc notes:
   `python3 .gigacode/skills/autotest-gen/scripts/notes.py find <метка G> <2-4 слова>`.
   If an entry `найден` is found and the agent did not see it, go to point 5.
3. Pass the other questions to the agent `pvatf-docs` with the template in `references/autotest-rules.md`, rule 3.
   Take the tag and section from the table in that rule.
4. The agent writes the answer to a file. `notes.py merge <метка> doc-notes` moves it to the doc notes `.gigacode/data/doc-notes/<метка>.md`.
   For the order, see `references/autotest-rules.md`, rule 2. Do not edit the doc notes yourself.
5. Run `at_tools.py rules <ключ>`. It updates `docs-now.md` for the agent.

## Fix check findings

One `check` output line is one finding. Edit only the file and the location in that line.

| Finding | Fix |
|---------|-----|
| `MR-33` var | Use the explicit type from the declaration of the method that returned the value |
| `MR-29` assert | Use the matcher from the doc notes (`docs-now.md`). If there is no matcher, ask the documentation question «каким matcher проверить <что>». If there is no answer, keep the line and include it in the final result |
| `MR-4` full name | Add an `import` at the start of the file. Use the simple name in the code |
| `MR-15` address or secret | Use the settings key from the doc notes in place of the string |
| `MR-14` sleep | Use the framework wait from the doc notes |
| `MR-42` method in test class | Move the method to the step class for this technology. Call it in the test |
| `MR-21` TODO | Complete the location from the fragment or replace it with `// STUB <G-n>: <причина>`. Write a line in section 7 of the plan |
| `ПОКРЫТИЕ шаг <n>` | If the step is absent from the body, run `at_tools.py mark <ключ> <G шага> todo`, then `next`. Run the agent again (see «One G») |
| `КОМПИЛЯЦИЯ ...` | Use the file and line from the error. Edit the file if it is in «Файлах шагов» of the fragments or is the test class. Edit the test class through the fragment `fragments/G-<n>.md` (imports / fields / body blocks) and `assemble`. Do not edit the test file itself |

After edits to fragments, run `at_tools.py assemble <ключ>`, then `check`.

## Review

The agent `pvatf-reviewer` does the review. The agent compares the code of the whole test with the test case (TC), plan and code rules.
The review follows a clean `check` (`plan_status: checked`).

1. Run `at_tools.py review <ключ>`.
   If the command prints `РЕВЬЮ: ok` or `РЕВЬЮ НЕ НУЖНО`, do not run the agent. Go to step 7 of the skill.
2. Pass the text after the colon in the `ПРОМПТ` line to the agent `pvatf-reviewer` word for word.
3. Run `at_tools.py review-merge <ключ>`.

| Result | Action |
|--------|--------|
| `РЕВЬЮ: ok` | Go to step 7 of the skill |
| `НАХОДКИ РЕВЬЮ` | The script returned each G with code findings to `todo`. It wrote the findings in their assignments (section ИСПРАВЬ). Do not ask the user. Do these G steps by steps 2-3 of the skill. Then run `assemble`, `check` and the review again |
| `ОТВЕТ НЕ ПРИНЯТ` and `НУЖНО` | Pass the same `ПРОМПТ` line to the agent 1 more time. Then repeat point 3 |
| `СТОП:` | Ask the question from the line word for word and stop. Do not invent an answer |

If the user's answer to `СТОП` is «принять», run `at_tools.py review-accept <ключ>`.
If it is «исправил сам», run `check`, then repeat point 1. The script counts review rounds.
If a third review in a row has findings, the script prints `СТОП`.

- do not: fix a review finding yourself or ask the user «Исправить находки?» ->
  do: run `next <ключ>`. The findings are already in the assignment for the agent `pvatf-generator`.
- do not: run the test (`run`) after `НАХОДКИ РЕВЬЮ` ->
  do: fix the G steps, run `assemble`, `check`, and review again. The script will not run `run` without a review.

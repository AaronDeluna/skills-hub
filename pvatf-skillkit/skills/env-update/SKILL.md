---
name: env-update
description: 'Update the framework (PVATF) in an autotest project to the latest version: release notes from MCP, version replacement in build files, compilation, change analysis from the changelog and documentation, code fixes, and a repeat check. Use when orchestrator issues ДЕЙСТВИЕ env-update: «обнови окружение», «обнови фрейм», «подними версию PVATF», «продолжи обновление». Do NOT use for initial environment setup (env-check, setup mode), migration from an old framework (migration-map), or third-party library updates. Entry point - /orchestrator.'
---

# Update the framework (PVATF)

`orchestrator` starts this skill. The work follows stages 1-9. The state is in
`.gigacode/data/autotest/ENV-UPDATE.md`. If the chat ends, the next chat continues from the stage in the header.
First read `references/autotest-rules.md`. Then read `references/update.md` for the stages.

## When to use / when not to use

| Request | Action |
|---------|-------------|
| «обнови окружение», «обнови фрейм до последней версии», «продолжи обновление» | Use this skill and all stages. |
| «обнови фрейм до <версия>» (the version is specified) | Use this skill. At stage 4, use the specified version instead of the release notes version. |
| «откати обновление» | Use stage 9, branch «откат». |
| The project does not compile before the update | Do not use this skill. Use `env-check`, setup mode, or the user. |

## Preconditions

- Start from the project root. The git working tree has no uncommitted changes
  (`git status --porcelain -- . ':!.gigacode'` is empty). Rollback restores files with
  `git checkout`. It would erase other uncommitted changes.
- Python 3.8+ (commands `python3 ...`; on Windows without `python3`, use `python ...` or `py -3 ...`).
- MCP tools `get_pvat_release_notes` and `get_pvat_changelog` (the autotest generation server). Call them yourself. Call `get_pv_at_doc` only through agent `pvatf-docs`.
- The environment check script from skill `env-check` (stages 1, 7, 8).

**The scripts are in `.gigacode/skills/env-update/scripts/` and `.gigacode/skills/env-check/scripts/`.**
If a script is not at this path, find it once:
`find . ~/.gigacode -path "*env-*/scripts/env_*.py" 2>/dev/null | head -2`. Use the path found.

## Steps

1. Read the header of `.gigacode/data/autotest/ENV-UPDATE.md`. If the file does not exist, create it from
   `references/report-template.md`, with `update_stage: 1`. If it exists and has `update_status: in-progress`,
   continue from stage `update_stage`. If the user requests rollback and the status is `in-progress`, `done`, or
   `failed`, do not continue the stages. Go directly to stage 9, branch «откат». Do not run `reset`.
   Otherwise, if the status is different (`done`, `failed`, `rolled-back`), rename the file to
   `ENV-UPDATE-<from>-<to>.md`. Run
   `python3 .gigacode/skills/env-update/scripts/env_update.py reset`. This deletes the build file copies
   from the previous update. Wait for `СБРОШЕНО`. Create a new file from the template with `update_stage: 1`.
2. Do the stages in `references/update.md` in order, from the current stage to 9. After each stage,
   update `update_stage` in the header. Add a line to section «Журнал».
3. If a stage ends with an error from the Error handling table, follow the table. Do not continue.
4. After stage 9, show the result from the template in the Contract section.

## Contract input -> output

Input: the user's request; target version, if specified.

Output:
- changed build files (framework version) and corrected code in the working tree, without a commit;
- `.gigacode/data/autotest/ENV-UPDATE.md` from the template, with `update_status: done | failed | rolled-back`;
- `.gigacode/data/autotest/env-update/` - release titles from release notes, changelog for the range, name list, build file copies;
- chat response strictly from the template:

```
Обновление фрейма: <было> -> <стало> · <done | failed | rolled-back>
Файлы сборки: <файл:строка - свойство> (по строке)
Изменения из changelog, затронувшие проект: <имя - мест n - что сделано>; нет - «нет»
Компиляция после обновления: <ok | failed: первые 3 ошибки>
Исправлено в коде: <файл - что заменено - основание D-<tech>-<n> / changelog>; нет - «ничего»
Проверка окружения: <СТАТУС из env_check.py>
Дальше: <`done` -> «проверьте изменения: git diff; после обновления - /orchestrator проверь зависимости: новая версия фрейма могла подменить транзитивные версии»; иначе - что осталось на человеке>
```

## Error handling

| Event | Action |
|---------------|-------------|
| A skill script without compilation or an MCP call does not finish in 120 seconds | Interrupt the call. Show the output verbatim. Do not continue or run it again. |
| Stage 1: compilation failed before the update | Set `update_status: failed`, reason «проект не компилировался до обновления». Suggest `/orchestrator настрой окружение`. Do not change the version. |
| An MCP tool is absent or returns an error | Repeat the call 1 time. If it fails again, set `update_status: failed`. Use the error text verbatim as the reason. Do not change the version. |
| Release notes have no version numbers (`ВЕРСИЙ НЕТ`) | Ask the user for the version number in one line. If there is no answer, stop. Do not change `update_stage`. |
| The new version is not newer than the current version | Set `update_status: done`, «уже последняя версия <n>». |
| Before stage 1 (there is no `ENV-UPDATE.md` yet): `git status --porcelain -- . ':!.gigacode'` prints lines | Do not start the stages or create the file. Say: «В проекте есть незакоммиченные изменения: <файлы>. Закоммитьте их и повторите запрос». |
| Compilation fails after 3 rounds of fixes (stage 8) | Go to stage 9, branch «откат». |
| Stage 7: `COMPILE_TIMEOUT` (compilation exceeds 540 seconds) | Repeat stage 7 at most 2 times. If `COMPILE_TIMEOUT` occurs again, roll back. |
| The changelog and documentation have no replacement for a removed name | Do not change this location. Write the file, line, and name in «Осталось человеку». |
| Stage 6: `bump` prints `УЖЕ:` (code 1) | The previous run replaced the version. Go to stage 7. |
| Stage 6: `bump` prints `НЕ ЗАМЕНЕНО:` | Put this line in «Осталось человеку». Do not edit the build file by hand. If there are no `ИЗМЕНЕНО` lines, set `update_status: failed`. |

## Checklist

- [ ] `env_update.py latest` takes the version from the `get_pvat_release_notes` response, or the user specifies it. Do not use memory.
- [ ] `env_update.py bump` prints `ИЗМЕНЕНО` for each declaration of the current version.
- [ ] Each code change has a basis in the changelog or doc notes entry `D-<tech>-<n>`.
- [ ] The last `env_check.py` run occurs after all changes; compilation is `ok`.
- [ ] In the `ENV-UPDATE.md` header, `update_status` is not `in-progress`. The chat response follows the template.
- [ ] There is no commit. The user sees the changes.

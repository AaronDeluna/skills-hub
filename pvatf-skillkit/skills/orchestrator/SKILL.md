---
name: orchestrator
description: 'The single entry point for the PVATF kit: migration, test markup, environment checks and setup, updates, test generation and review, and dependency review. The skill checks the process state in .gigacode/data/ and calls ONE skill - migration-map, migration-step, migration-review, env-check, env-update, autotest-plan, autotest-gen, autotest-review, dependency-review. Use when at the START OF EACH chat about these tasks: "мигрируй проект на PVATF", "продолжи миграцию", "покажи статус миграции", "проверь миграцию", "проверь разметку", "разметь тесты", "поправь разметку по отчёту", "проверь окружение", "настрой окружение", "обнови окружение", "обнови фрейм", "сгенерируй автотест по ТК", "продолжи генерацию", "собери автотест", "сгенерируй автотесты по каталогу", "продолжи очередь", "статус очереди", "запусти автотест", "проверь тест-кейс", "проверь автотест", "оптимизируй тест", "вынеси константы из теста", "проверь зависимости", "конфликты версий". Do NOT use for questions unrelated to the PVATF test project.'
---

# PVATF kit orchestrator

The kit manages three processes. Their state is in `.gigacode/data/`: migration
(`migration/`), environment and test generation (`autotest/`), and test markup (`markup/`).
Do not migrate, write tests, or change the build yourself. Find what the user wants.
Get the next action from the script. Run ONE skill and report the result.

## When to use / when not to use

Use at the start of each chat about PVATF migration, markup, environment, and test generation.
Use it even if the user names a skill directly. Only the script in step 2 knows the process state.
Do not use for code questions unrelated to these processes.

## Preconditions

- Run from the test project root, where `.gigacode/` is located.
- Python 3.8+ is required for the script in step 2.
- The kit agents `pvatf-*` are in `.gigacode/agents/`. The user copies them with the skills from the kit `agents/` folder. If agents are missing, the script in step 2 prints `нет агентов`.

For migration and markup, first read `references/core-rules.md` for the common migration rules.
For environment and generation, the rules are in `references/autotest-rules.md`. The invoked skill reads them.

## Steps

**The scripts for this skill are in `.gigacode/skills/orchestrator/scripts/`.** Copy and run the commands below as written from the project root, where `.gigacode/` is located.
Python 3.8+ is required. Use `python3 ...`; on Windows without `python3`, use `python ...` or `py -3 ...`.
If the script is not at this path because the skills are installed elsewhere, find it once: `find . ~/.gigacode -path "*orchestrator/scripts/*.py" 2>/dev/null | head -3`. Use the directory found.
If the script fails, show the error in the chat. Then follow the Error handling table. Do not skip the script silently.

### Step 1 - Find what the user wants

Use the first applicable row from the top:

| Request | Action |
|---------|-------------|
| show status, «что сделано» | `references/status.md`. Do not run skills |
| compress the map, «карта разрослась» | `references/compress.md`. Do not run skills |
| transfer tests from another (old) project to this project | Say: «Перенос из старого проекта в новый пока не поддерживается. Эти скиллы мигрируют проект на месте: целиком или только ядро». Do nothing else |
| check or apply test markup («проверь разметку», «настрой разметку», «разметь тесты», «поставь разметку», «продолжи разметку», «поправь разметку по отчёту») | `references/markup.md`. Do not run migration skills. Step 2 is not required |
| check migration («как прошла миграция») | Step 2 with argument `check-migration`. The map is not required. Pass the named old libraries verbatim to `migration-review` |
| core only / full migration («тесты не трогай», «теперь переводи тесты») | `references/scope.md`, then Step 2 |
| the project changed substantially, the map is outdated | Step 2 with argument `update-map`. Pass update mode (Stage 6) to `migration-map` |
| who does the substeps: «подшаги делай сабагентами», «режим менеджера» / «подшаги делай сам», «без сабагентов» | If there is no map, go to Step 2 and pass the selected mode to `migration-map`. If there is a map, replace the line in section 1 of the map with `- Режим исполнения: менеджер · основание: попросил человек` (or `сам`). Tell the user that the mode changed. If the user requested more, go to Step 2 |
| answers to map questions | `references/questions.md`, item 2 |
| check the environment («проверь окружение», «готов ли проект», «почему не компилируется») | Step 2 with argument `env check` |
| set up the environment («настрой окружение», «подключи фрейм», «почини окружение») | Step 2 with argument `env setup` |
| create a test project from scratch («создай проект автотестов», «новый проект с нуля», «сделай каркас проекта») | Step 2 with argument `env init` |
| update the environment or the framework («обнови окружение», «обнови фрейм», «подними версию PVATF», «продолжи обновление», «откати обновление») | Step 2 with argument `env update`. Pass the named version and «откати» to `env-update` verbatim |
| generate tests for multiple test cases (TCs): a TC directory, a list of keys, or a `.txt` file with keys («сгенерируй автотесты по каталогу tc/», «по ключам CMN-T1, CMN-T2») | `python3 .gigacode/skills/orchestrator/scripts/autotest_queue.py add <каталоги, файлы и ключи через пробел>`, show the `ДОБАВЛЕНО` and `ФАЙЛ` lines verbatim, then Step 2 with argument `autotest queue` |
| generate a test from a test case or another artifact, check or analyze a TC («сгенерируй автотест по <файл, ключ ТК, лог, Allure, тест>», «проверь тест-кейс <файл или ключ>») | Step 2 with argument `autotest <путь к артефакту или ключ ТК>`; if the request has no path or key, use `autotest` |
| continue generation («продолжи генерацию», «продолжи генерацию <ключ>», «собери автотест <ключ>») | Step 2 with argument `autotest [<ключ>]` |
| continue the queue («продолжи очередь», «следующий тест-кейс») | Step 2 with argument `autotest queue` |
| queue status («статус очереди», «сколько осталось») | `python3 .gigacode/skills/orchestrator/scripts/autotest_queue.py status`, show the output verbatim. Do not run skills |
| skip a queue item («пропусти 3 в очереди», «пропусти CMN-T5») | `python3 .gigacode/skills/orchestrator/scripts/autotest_queue.py skip <№ или ключ> <причина из просьбе>`, then Step 2 with argument `autotest queue` |
| run a generated test («запусти автотест <ключ>», «прогони тест <ключ>», «разбери отчёт запуска <ключ>») | Step 2 with argument `autotest run <ключ>`. Pass «отчёт», «уже запускал сам» to `autotest-gen` verbatim |
| check or optimize an existing test («проверь автотест <файл>», «оптимизируй тест», «вынеси константы из теста», «продолжи проверку автотеста», «откати правки теста») | Step 2 with argument `review [<путь к файлу теста>]`. Pass «откати» to `autotest-review` verbatim |
| check project dependencies («проверь зависимости», «ревью зависимостей», «продолжи ревью зависимостей», «конфликты версий», «проверь pom.xml», «проверь build.gradle», «dependency review») | Step 2 with argument `deps`. Pass «сборку не запускай» to `dependency-review` verbatim |
| all other requests («мигрируй», «продолжи», «сделай M-012», «с M-001 по M-003») | Step 2 |

Extract the named technologies and paths to the example project or framework sources from the request. Pass them verbatim to `migration-map`. Extract the named unit, range, or list. Pass it verbatim to the script in Step 2.

### Step 2 - Ask the script for the action

```
python3 .gigacode/skills/orchestrator/scripts/next_action.py [M-012 | M-001..M-003 | M-001,M-004 | env <check|setup|update|init> | autotest [<ключ ТК> | <путь к файлу ТК> | queue | run <ключ ТК>] | review [<путь к файлу теста>] | check-migration | update-map]
```

Use the argument from the table in step 1. For migration, use it only if the user named a unit, range, or list.
The script reads the process files and prints `ДЕЙСТВИЕ:` and `ПОЧЕМУ:`. It also checks that the kit agents (`pvatf-*`) are in `.gigacode/agents/`.
**This step is mandatory in each chat.** Do not run skills without the script output. Show both output lines verbatim to the user. Follow the script exactly. Do not select a unit yourself.

| ДЕЙСТВИЕ | Action |
|----------|--------|
| `нет агентов` | The kit agents are not in `.gigacode/agents/`. Show both output lines and say: «Нет агентов набора. Скопируйте всё содержимое папки набора (`agents/` и `skills/`) в `.gigacode/` проекта, перезапустите GigaCode (выйдите и запустите заново) и введите, чтобы продолжить с того же места: `/orchestrator <запрос человека дословно>`». Replace `<запрос человека дословно>` with the unchanged text after `/orchestrator` in this message. Do not run skills. Do not copy or create agents yourself |
| `migration-map` | Run `migration-map`. Pass the technologies, paths, and answers to questions if provided |
| `одобрение карты` | Show the map summary and ask «Карту утверждаем? да/нет». For «Да», set `map_status: approved` in the map header. For changes, use `migration-map`, Stage 6 |
| `вопросы` | `references/questions.md`. Do not run units |
| `карта повреждена` | Show the user the reason from `ПОЧЕМУ` verbatim. Do not run skills. The damaged unit table cannot show what is done |
| `migration-step M-<nnn>` | Run `migration-step` for this unit |
| `migration-step пачка: ...` | Run `migration-step` ONCE. Pass «пачка: <ID через запятую>» |
| `нельзя`, `нечего делать` | Explain the reason from `ПОЧЕМУ` to the user. Do not run skills |
| `заблокировано` | If `ПОЧЕМУ` contains `TC-CHECK.md`, show the findings from that file and ask for a corrected TC. Otherwise, for migration, show the «Блокер» section of `blocked` cards and the `решить человеку` lines (`grep -n "решить человеку" .gigacode/data/migration/MIGRATION-MAP.md`) |
| `ядро готово` | Say that the core is migrated and the tests are unchanged. Continue when the user requests full migration |
| `migration-review` | Run `migration-review` |
| `проверка не сходится` | Show the summary of the last round from `MIGRATION-REVIEW.md`. Ask the user to examine repeated findings. Start a new round only on a direct request |
| `финал` | `references/final.md` |
| `нужна миграция` | Do not run skills. Say: «Проект не использует фрейм PVATF: <тест-классов и инструменты из `ПОЧЕМУ`>. Автотест на фрейме в такой проект не встанет - сначала его нужно перевести на фрейм: `/orchestrator мигрируй проект на PVATF`. Если нужен отдельный проект на фрейме - запустите генерацию в пустом каталоге: каркас и зависимости настроятся сами». Do not add framework dependencies to this project yourself |
| `env-check` | Run `env-check` in `check` mode |
| `env-setup` | Run `env-check` in `setup` mode. Pass the example project path if the user provided it |
| `env-init` | Run `env-check` in `init` mode. Pass groupId, artifactId, package, and example project path if the user provided them |
| `env-setup <ключ>` | Run `env-check` in `setup` mode with the TC key. Set up the environment for this test case: framework modules, driver, services, and connections from the TC. This is a generation step, not a user request. Do not ask if it is required |
| `env-update` | Run `env-update`. Pass the named version or «откат» if provided |
| `autotest-plan` | Run `autotest-plan`. Pass the artifact path: TC file, Allure, log, or test code. If there is no path, ask the user in one line: «Укажите путь к файлу тест-кейса (md, xml или json) или ключ тест-кейса в Zephyr (CODE-T123)» and finish |
| `autotest-plan <ключ>` or `autotest-plan <путь>` | Run `autotest-plan` for this key or artifact at this path. If `.gigacode/data/autotest/<ключ>/TC.md` is absent, the skill loads the TC from Zephyr by key in its step 1 |
| `autotest-gen <ключ>` | Run `autotest-gen` for this key |
| `autotest-gen <ключ> запуск` | Run `autotest-gen` for this key in run mode, its steps 7-9. Pass «отчёт», «уже запускал сам» verbatim |
| `очередь <каталог>` | Run `python3 .gigacode/skills/orchestrator/scripts/autotest_queue.py add <каталог>`. Show the `ДОБАВЛЕНО` and `ФАЙЛ` lines. Then repeat Step 2 once with argument `autotest queue` |
| `очередь пройдена` | Show `ПОЧЕМУ` verbatim. Do not run skills. Blocked items wait for a corrected TC. For each item, use «/orchestrator проверь тест-кейс <ключ>» after the correction |
| `финал <ключ>` | Show the result from `.gigacode/data/autotest/<ключ>/CHECK.md`: lines «Тест-класс», «Компиляция», «Находок». Suggest: «Напишите: `/orchestrator разметь тесты`» and «Напишите: `/orchestrator проверь автотест <путь из строки «Тест-класс»>`» |
| `autotest-review` | If there is no path, ask the user in one line: «Укажите путь к тест-классу (.java) от корня проекта» and finish |
| `autotest-review <файл>` | Run `autotest-review` for this file. Pass «откати» from the request verbatim |
| `dependency-review` | Run `dependency-review`. Pass «сборку не запускай» from the request verbatim |

Add the meaning of the `ЗАМЕТКА:` line to the final answer. If `ПОЧЕМУ` starts with «очередь» and `autotest-plan` finishes without a plan, block the item. These cases include a parse error, no TC in Zephyr, no key, or no user answer. Run `python3 .gigacode/skills/orchestrator/scripts/autotest_queue.py block <№ пункта из ПОЧЕМУ> <строка ошибки дословно>` to continue the queue. If the script fails or the map is unreadable, tell the user exactly what the script printed. Do not analyze the unit table yourself.

### Step 3 - Run one skill and wait for it to finish

Call the selected skill through the skill invocation mechanism. From this point, follow that skill's SKILL.md. Its rules take precedence over this file. When the skill finishes, do not run a second skill in this chat.

**Exception - environment before generation.** This exception applies when all these conditions are true:
- The Step 2 argument was `autotest ...` for generation from a TC, artifact, or queue.
- ДЕЙСТВИЕ was `env-init`, `env-setup`, or `env-setup <ключ>`.
- `env-check` finished with environment `ok` / `warning`. With a key, the line is `ОКРУЖЕНИЕ ТК: готово`.

Do not stop. Repeat Step 2 with the same argument. Run the skill from the new ДЕЙСТВИЕ. Repeat this no more than 2 times per chat. If setup failed (`failed`, `ОКРУЖЕНИЕ ТК: не готово`), show the `env-check` result and finish. Do not start generation with an unconfigured environment.

- do not: «Окружение не настроено, напишите /orchestrator настрой окружение» in response to a request to generate a test ->
- do: ДЕЙСТВИЕ `env-setup BNK-T101` -> `env-check` connects modules and services -> Step 2 -> ДЕЙСТВИЕ `autotest-gen BNK-T101` -> generation in the same chat.

## Contract input -> output

Input: the user's message after `/orchestrator`. Output: both script output lines verbatim, the result of one skill, and the final answer in the template below. The orchestrator does not change process files, except for the map header on approval, the execution mode line, and `QUEUE.md`. Change `QUEUE.md` only through `autotest_queue.py`.

## Error handling

| Event | Action |
|-------|--------|
| A skill script without compilation or an MCP call does not finish in 120 seconds | Stop the call. Show the output verbatim. Do not continue or run it again |
| The script in step 2 fails or does not print `ДЕЙСТВИЕ:` | Show the output verbatim. Do not run skills or analyze the state yourself |
| The script is not at the path | Use `find` from the start of this file. If it is not found, tell the user to reinstall the kit |
| The invoked skill ends with an error | Show its result. Do not run a second skill in this chat |

## Checklist

- [ ] The script in step 2 ran in this chat. Both output lines were shown to the user.
- [ ] Exactly one skill ran: the skill named by the script.
- [ ] The final answer follows the template.

## Final answer to the user

For migration, report:
- the input and the skill invoked;
- what the skill did: the map stage or unit and its status;
- progress: `done` X of N units;
- what is left for the user: questions, `решить человеку` lines, and push - do not push without permission;
- what is next: **«Откройте новый чат и напишите: `/orchestrator Продолжи миграцию`»**.

For environment and generation, give the invoked skill's result in its template and its «Дальше» line.

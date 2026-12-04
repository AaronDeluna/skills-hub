# Separate markup check

Open this file when the user asks to check or apply test markup, not to migrate a project:
«проверь разметку», «разметь тесты», «поставь разметку», «настрой разметку», «продолжи
разметку», «поправь разметку по отчёту».

The process follows the migration process for markup:
1. **Questions** - ask the user before any analysis (section 2).
2. **Analysis** - a separate agent `pvatf-markup-analyst` writes a markup map (section 3).
   The map shows what each test class has, what is missing, and what differs from the answers.
   It also contains a plan in parts.
3. **Differences** - ask about differences and repeat the analysis (section 4).
4. **Markup** - agent `pvatf-marker` uses the map, one part at a time (section 5).
5. **Check** - the script checks each test class (section 6).

Follow the request:
- «проверь разметку» - sections 1, 3 (mode `проверка`), 7. Do not ask questions or make changes;
- «разметь тесты», «поставь разметку», «настрой разметку» - sections 1-7;
- «продолжи разметку» - section 5 from the first part with `[ ]`, then sections 6-7;
- «поправь разметку по отчёту», «исправь разметку» - section 8.
Do not run migration skills. Do not create or change the migration map.
This is not a migration. Ask the user questions during the process.
Rule 8 of `references/core-rules.md` applies to migration.

The markup rules are in `references/markup-rules.md`. Read the whole file before the first command.
The markup map (report) is `.gigacode/data/markup/MARKUP-REPORT.md`.
The markup for each test class is in `.gigacode/data/markup/MARKUP-CLASSES.txt`.
The analysis agent writes both files. Change only these items in the report:
section «Значения разметки», `Ответ:` lines in «Расхождениях», the «Сделано» column of the plan, and section «Итог».

**Search only in the project** (section 0 of the markup rules). Do not go outside the project root.
Do not access the framework project or source, the example project, `~/.m2`, `~/.gradle`, .jar files, or the internet.
The only exception is the allure-annotations jar in section 0 of the markup rules.

## 1. Preparation

1. Agents: run `python3 .gigacode/skills/orchestrator/scripts/next_action.py`.
   If the script prints `ДЕЙСТВИЕ: нет агентов`, say «Нет агентов набора. Скопируйте всё содержимое папки
   набора (`agents/` и `skills/`) в `.gigacode/` проекта, перезапустите GigaCode (выйдите и
   запустите заново) и введите, чтобы продолжить с того же места:
   `/orchestrator <запрос человека дословно>`» and stop.
   Replace `<запрос человека дословно>` with the unchanged text the user wrote after `/orchestrator`.
   Any other action does not apply to this request. Do not perform or show it.
   Do not copy agents or check `.gigacode/agents/`. The script does this.
2. Check whether migration is in progress. If `.gigacode/data/migration/MIGRATION-MAP.md` exists and its unit table has a `markup` unit without status `done`, migration will apply the markup.
   If the user asked to apply markup, say «Разметку поставит шаг миграции M-<nnn>: `/orchestrator Продолжи миграцию`» and stop.
   If the user asked for a check, perform the check.
3. Check for tests:
   `find . -type d \( -path "*/src/test/java" -o -path "*/src/test/kotlin" \) | grep -v "/target/\|/build/\|\.gigacode"`,
   then run `grep -rlE "@(Test|ParameterizedTest)\b" --include='*.java' --include='*.kt' <каталог> | head -1` in these directories.
   If the result is empty, say «В проекте не нашлось тестов для разметки» and stop.
4. If the user asked to apply markup, check git before the questions.
   If `git status --porcelain -- . ':(exclude).gigacode'` is not empty, say «В проекте есть незакоммиченные изменения: <файлы из вывода>. Закоммитьте их, и я
   продолжу разметку» and stop. This prevents unnecessary answers from the user.
5. Run `mkdir -p .gigacode/data/markup`.

## 2. Questions - first, before analysis

Do not search or scan the project until you have all answers.
Ask even if the project already has annotations. The analysis will check differences from the project.

1. Say: «Для разметки нужны значения: команда, КЭ, контур и где хранится тестовая модель.
   Задам вопросы по одному».
2. Use the question text from the table in section 4 of the rules. Ask one question at a time, in this order:
   1. `teams` - one team or more;
   2. `team` - `одна`: the first text (name); `несколько`: the second text (teams, each team's FOS, and whose tests);
   3. `fos` - only for `teams: одна`, the first text. If the answer does not look like a FOS (`[0-9]{2}[a-zA-Z][a-zA-Z0-9][0-9]+`), repeat once;
   4. `system` - the first text. The user can name more than one КЭ. Record all of them;
   5. `stage`;
   6. `model`;
   7. `regress` and `story` - only for `model: testops`.
   Follow «Как задавать» in section 4 of the rules. Give only actual values as options.
   Do not add «укажу своё значение» or «другое». The question window always has a field for a custom answer.
   For a free answer (team, FOS, КЭ, task), give no options. End the text with «Укажите в поле ввода.».
3. **Check before analysis.** Each key must have a value: `teams`, `team`, `fos` (or
   `не нужно: ФОС в team (команд несколько)`), `system`, `stage`, `model`, `regress`, `story` (or `не
   нужно: модель не в Allure TestOps`). If a value is missing, ask that question now.
   Check `fos`, `system`, and `stage` first: these are most often missed.
4. Write the answers in the report. Create the report again with only this section.
   The analysis agent will write the rest:
   ```
   # Карта разметки

   ## Значения разметки
   - teams: <одна / несколько>
   - team: <команда (ФОС) - одна команда / <команда> (<ФОС>) - <тесты>; ... - несколько / ->
   - fos: <ФОС / не нужно: ФОС в team (команд несколько) / ->
   - system: <КЭ / КЭ, КЭ, ... / ->
   - stage: <code / dev / st / ift / psi / prom / ->
   - model: <testops / tms: <название>>
   - regress: <regress / critical / - / не нужно: модель не в Allure TestOps>
   - story: <задача / - / не нужно: модель не в Allure TestOps>
   - версия: <пусто до анализа>
   ```
   For one team, `team` must be exactly `<команда> (<ФОС>)`: name, space, FOS in parentheses.
   If the answer is `-`, do not apply this annotation.

## 3. Analysis - agent `pvatf-markup-analyst`

1. Start agent `pvatf-markup-analyst` by name (rule 7 of `references/core-rules.md`):
   ```
   Проект: <абсолютный путь>
   Режим: <разметка / проверка / исправление>
   Отчёт: .gigacode/data/markup/MARKUP-REPORT.md
   ```
   For «Проверь разметку», use mode `проверка`. Delete the report before the agent starts (`rm -f
   .gigacode/data/markup/MARKUP-REPORT.md`). No questions were asked and no values exist.
2. Check the agent response and the report yourself:
   - the block `=== ОТЧЁТ PVATF-MARKUP-ANALYST ===` ... `=== КОНЕЦ ОТЧЁТА ===` has all lines;
   - the report has all template sections in order: «Значения разметки», «Тест-классы без
     разметки», «Значения в проекте», «Расхождения», «TMS-link», «Проверка по правилам»,
     «Проблемы», «План разметки», «Итог»;
   - «Значения разметки» contains the values you recorded in section 2;
   - **plan coverage**: `grep -c ": НЕТ" .gigacode/data/markup/MARKUP-CLASSES.txt` and section
     «Тест-классы без разметки» show the same number of classes.
     Each such class is in the plan or in «Не войдёт в план и почему».
     The plan can contain a separate line or the line of its base class from column «База»;
   - column «Что поставить» has no `<`, `?`, «и т.д.», «аналогично», or «остальные»;
   - each part has at most 15 file lines.
   If a check fails, repeat the agent once: «Исправь отчёт: <что не так, по пунктам>».
   If a check fails again, tell the user what is wrong in the map and stop.
3. Add `версия` to «Значения разметки» from line «Зависимость allure-annotations»:
   `есть в сборке <версия>` / `2.0.2` (no dependency) / for 0.x or 1.x, use the answer to difference `upgrade`.
4. If called from section 8, return to its next item (after section 4, go to section 8, item 5, not section 5).
   Otherwise, for mode `проверка`, go to section 7. For mode `разметка`, go to section 4.

## 4. Differences

1. If section «Расхождения» in the report has blocks with `Ответ: -`, ask questions one at a time.
   Use the exact text from `Вопрос:` and options from `Варианты:`.
   Follow «Как задавать» in section 4 of the rules. Do not add options.
   Before the first question, say: «Ответы не во всём сходятся с проектом. Уточню
   по одному вопросу».
2. Write the answer in `Ответ:` of that block exactly. For an option number, write the option text.
3. If the answer to `upgrade` is `нет`, say «Разметить тесты по правилам не получится: в проекте
   allure-annotations <версия>, а нужна 2.x». Record it in «Итог» and stop.
4. When all answers are available, repeat the analysis (section 3, same mode).
   The agent will make a plan from the answers.
   If no new differences have no answer and «План разметки» has parts, go to section 5.
5. If «План разметки: не нужен: всё размечено», go to section 7.

## 5. Markup - agent `pvatf-marker`, by part

Each plan part uses one agent run and one commit. This prevents the agent from losing annotations in a large project.
Process parts in order. Start with the first part that has `[ ]` in column «Сделано».

For each part:
1. Git: if `git status --porcelain -- . ':(exclude).gigacode'` is not empty, say «В проекте есть
   незакоммиченные изменения: <файлы>. Закоммитьте их, и я продолжу разметку» and stop.
2. Base: record the hash from `git rev-parse HEAD`.
3. Compile command: if `pom.xml` exists, use `./mvnw -q test-compile` (if there is no `mvnw`, use `mvn -q
   test-compile`). If `build.gradle` or `build.gradle.kts` exists, use `./gradlew testClasses`
   (if there is no `gradlew`, use `gradle testClasses`).
4. Start `pvatf-marker` by name:
   ```
   Проект: <абсолютный путь>
   Юнит: без карты · markup · часть <k> из <N>
   Карта разметки: .gigacode/data/markup/MARKUP-REPORT.md, раздел «План разметки», часть <k>
   Файлы: <путь - изменить, по строке на каждую строку части>
   Значения разметки: <строки раздела «Значения разметки» отчёта и ответы «Расхождений», как есть>
   Что сделать: <строки части по порядку, целиком: # - файл - класс - что поставить>
   Нужно у тест-классов (--need): <ключи, как в строке «Разметка каждого тест-класса» отчёта>
   Компиляция: <команда>
   Коммит: markup: разметка тестов allure-annotations, часть <k> из <N>
   ```
   For «Что сделать», use the full plan lines exactly as in the report.
   If the agent returns «не сделан» for checks before changes (section 2б of the rules), do not apply markup yourself.
   Do not repeat the agent. Tell the user the reason in words.
   The reason can be uncommitted changes, a version below 2.x, a compile failure, or a dependency tree failure.
   For a failure, include the first lines of the error. Record the reason in «Итог» and stop.
   If the agent call returns an error (the agent did not start), show the error in chat.
   Complete the part lines yourself, per sections 2-3 of the rules. Start with the checks in section 2б.
5. **Check the part yourself**, not from the agent report:
   - the agent report contains the full block `=== ОТЧЁТ PVATF-MARKER ===`.
     For EACH line of the part, «Строки плана» has `сделано` or `не сделано: <причина>`.
     If a line has neither, repeat: «Верни отчёт по шаблону: по каждой строке плана - сделано или причина»;
   - for each line, use `grep -n` to check each annotation from «Что поставить» in its file;
   - `git diff --name-only <база> -- . ':(exclude).gigacode'` shows only files of the part and
     `добавлен по перепроверке`. `git diff <база>` shows only annotations, imports, and the dependency
     (and `исправить` from the plan). `@DisplayName` and test logic are unchanged;
   - compile with the command from item 3.
   If a line is complete, put `[x]` in «Сделано» in the report. If the agent gave a reason, put `[!] <причина>`.
   If an annotation and a reason are missing, repeat `pvatf-marker` once with those lines: «Поставь
   ТОЛЬКО это: <строки>». If it is still missing, put `[!] агент не поставил, причину не назвал`.
   Restore the part files to the base: `git reset -q <база> && git checkout -- <файлы части>`.
   Do not continue. Go to section 7.
6. The agent makes the commit. If `git status --porcelain` for the part files is not empty, run `git add <файлы
   части и «добавлен по перепроверке»> && git commit -m "<Коммит>"`. Do not commit the report in `.gigacode/`.
   Push only on a direct request.
7. Go to the next part. If there are more than 3 parts, tell the user the number complete after each third part.
   Continue without asking.

## 6. Final check - each test class

1. Run `python3 .gigacode/skills/migration-step/scripts/markup_keys.py classes --need <ключи> <все каталоги тестов>`.
   Each line with `НЕТ` is not marked up. If it is in «Не войдёт в план и почему» or a plan line with `[!]`, the user must do this work.
   Include it and the reason in the final response. If it is in neither place, a plan line is missing.
   Start `pvatf-marker` again (section 5, item 4) with one part of these classes.
   For «Что сделать», use what to apply per the plan rules (section «План» of the analysis agent).
   Then run this command again once. If the same class still has `НЕТ`, do not start `pvatf-marker` again.
   Include the class in the final response as `не размечен: <Класс> - <чего нет> - агент не поставил`.
2. Run `markup_keys.py missing` and `dup` (section 5 of the rules) for all directories.
   For a `missing` line without a reason in the plan, follow item 1.
   Include each key from `dup` and all its test methods in the final response.
3. For Allure setup, use the `решить человеку` lines from the agent reports (section 6, item 5 of the rules).
4. In section «Итог» of the report, record: had `НЕТ` <n> -> now <n>, commits, what remains, and why.

## 7. Final response

Give a short response:
- mode `проверка`: the number of fully marked up test classes, the number with `НЕТ`, and what is missing;
  errors and findings against the rules; what the agent will fix; what the user must decide (each `человек` line separately);
  the report path and this line: «Поставить недостающее:
  `/orchestrator Настрой разметку`; исправить ошибки: `/orchestrator Поправь разметку по
  отчёту`»;
- mode `разметка`: test classes with `НЕТ` before -> after; what was applied and where (base classes,
  test classes); the number of keys used in `@TmsLink`; commits (`git log --oneline <база первой
  части>..HEAD`); values - the user's answers and decisions on differences;
- what was not applied and why - each `[!]` line and «Не войдёт в план» separately;
- work for the user: test methods without `@TmsLink` and without a key; `не взят` keys with reasons;
  duplicate keys with all test methods, for example «SBOLCRM-T1234 - одинаковый в двух тестах:
  A.create, B.create - @TmsLink не поставлен, решите, какому тесту он принадлежит»;
  Allure and Cucumber setup (`решить человеку`);
- report: `.gigacode/data/markup/MARKUP-REPORT.md`.

## 8. Fix from the report

Open this section for «поправь разметку по отчёту» or «исправь разметку».
Fix only `MK-<n>` lines with `агент` from section «Проблемы» (section 7 of the rules).
Do not change `человек` lines.

1. Follow section 1 (preparation).
2. Run analysis per section 3 in mode `проверка`. Do not delete the report if it contains «Значения
   разметки»: the project can have changed and the `MK-<n>` numbers are new.
   If no lines have `агент`, say «Агенту исправлять нечего», show the `человек` lines, and stop.
3. For `агент` lines, an answer can be missing from «Значениях разметки» (П-3 -> `fos`,
   П-4 -> `system`, П-5 -> `stage`, П-2 -> section 2 questions for missing annotations).
   Ask these questions per section 2 and record the answers.
   For П-13, ask «Вынести общие аннотации в базовый класс и убрать дубли? да/нет».
   Write the answer in «Значения разметки» as `П-13: <да /
   нет>`. If the answer is `-`, do not fix this line.
4. Run analysis per section 3 in mode `исправление`. Follow section 4 for differences.
5. Show the plan (parts and lines). Ask «Исправить разметку по плану? да/нет». If the answer is «нет», stop.
6. Apply markup per section 5. For «Юнит», use `без карты · markup · исправление по отчёту, часть <k> из
   <N>`. Commit: `markup: исправление разметки по отчёту, часть <k> из <N>`.
7. Check per section 6. Then run analysis in mode `проверка` again.
   If the corrected `MK` line no longer appears, it is closed.
8. Final response: errors before <n> -> after <n>, what was fixed, what the user must still decide, commits, and the report path.

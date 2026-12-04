# Markup unit (`markup`)

This file is part of the `migration-step` skill. Open it when the card unit type is `markup`.

The unit adds allure-annotations to migrated tests. For rules and values, see `references/markup-rules.md` and «Разметка» in the map passport.
Framework documentation is not necessary here. Do not start a documentation agent. Set «Таблица подтверждений» to `-`.
There are no questions: the values were collected in Stage 2 of the map.
If a value is absent (`-`), do not add the annotation.

**Search only in the project** (section 0 of the markup rules). Do not go outside the project root
(`find /`, `find ~`, other projects). Do not search the framework project or sources, the example project,
`~/.m2`, `~/.gradle`, .jar files, or the internet. The only exception is the allure-annotations jar itself, version 2.x.
Use it only for an annotation absent from the import table (section 0 of the rules).
If the project has no package, version, or value, stop the search. Apply the rule for that case.

1. Read `references/markup-rules.md` and «Разметка» in the passport:
   `grep -n "^- Разметка" .gigacode/data/migration/MIGRATION-MAP.md`.
   If the line still has angle brackets (a value was not collected), the map has an open question.
   СТОП, as in Step 1 (`references/start.md`).
2. Run `unit.py rules M-<nnn>` - rule `MR-51`.
3. Base: `git rev-parse HEAD` - save the hash before changes.
4. Who adds annotations:
   - In `менеджер` mode, start the `pvatf-marker` agent by name (`references/core-rules.md`, rule 7) with this task:
     ```
     Проект: <абсолютный путь>
     Юнит: M-<nnn> · markup · <название>
     Файлы: <таблица «Файлы юнита»: путь - изменить>
     Значения разметки: <строка «Разметка» паспорта целиком>
     Что сделать: <«Что сделать» карточки дословно>
     Нужно у тест-классов (--need): <ключи по строке «Разметка», раздел 5 правил, «Разметка каждого тест-класса»>
     Компиляция: <команда из паспорта>
     Коммит: <сообщение по конвенции проекта, с ID юнита M-<nnn>>
     ```
     The agent commits its files. Before changes, the agent does three checks (section 2б of the rules).
     There must be no uncommitted changes. The library version must be 2.x or the values must specify an upgrade.
     The project must compile. If the agent returns «не сделан» for one of these checks, do not add markup yourself.
     Do not repeat the agent. This is a stop (`references/stuck.md`, «Если упёрся», method 3).
     Put the reason from the agent report in «Где остановился».
     Add the action for the user: commit changes / upgrade to 2.x / fix the build or dependency tree.
     Then follow the substep executor process (`references/manager.md`, items 4-8).
     In item 4, do NOT undo the agent commit. Do not run `git reset --soft` here.
     The markup agent can commit. Check the report, run `unit.py check`, use the checker, and repeat as required.
     Use `pvatf-marker` for repeats too. Get unit files for the checker from `git diff --name-only <база>` (without `.gigacode/`).
     Add `База: <база>` to the checker task;
   - In `сам` mode, first do the three checks in section 2б of `references/markup-rules.md`.
     If a check fails, stop as above. Then do the «Что сделать» items yourself, per sections 2-3.
     Then do the checks from `references/check.md`. Do not run tests.
5. Check markup with the script. Run the «Разметка каждого тест-класса» command (section 5 of `references/markup-rules.md`) on all test directories:
   `python3 .gigacode/skills/migration-step/scripts/markup_keys.py classes --need <ключи> <каталоги тестов>`.
   Set `--need` from «Разметка» (annotations with a value other than `-`).
   Check the unit test classes: «Файлы юнита» and the subclasses of their base classes.
   If such a class has a `НЕТ` line, repeat the executor with this list: «Поставь: <Класс> - <чего нет>».
   If the agent report has a reason, add it to «Входящие» of the map: `решить человеку: <Класс> - нет <чего> - <причина>`.
   Test classes of other markup units are not included. Put command output in «Журнал выполнения» of the card.
   «Что сделать» can require a test case key from a test method annotation (`@DisplayName`, `@Zephyr`, and others, section 2а).
   Each such key is now in that test method's `@TmsLink`. The annotation with the key is unchanged.
   Then repeat the check from section 6 of `references/markup-rules.md` yourself. Do not rely on the agent report.
   The «Ключи тест-кейсов без `@TmsLink`» command output must be empty.
   Otherwise, each output line must be in the report with an unmet condition from section 2а.
   Run the command on all project test directories, not only «Файлам юнита».
   If a line has no reason, repeat the agent with this list.
   The agent report is the block `=== ОТЧЁТ PVATF-MARKER ===` ... `=== КОНЕЦ ОТЧЁТА ===`.
   If the block or a line is absent, repeat the agent: «Верни отчёт по шаблону».
   Check identical keys yourself. Run «Одинаковые ключи тест-кейсов» (section 5 of the rules) on all test directories.
   Put each key in its output into «Входящие» of the map, even if the agent did not report it:
   `решить человеку: <ключ> - одинаковый в <Класс.метод>, <Класс.метод>, новый @TmsLink
   не поставлен`. Add «Ключи не взяты по другим причинам» lines there too.
   Add `решить человеку` lines from «Не сделано и почему» there too (Allure, Cucumber setup - section 6, item 5 and section 0).
   Files marked `добавлен по перепроверке` (only `@TmsLink` and its import) do not violate unit boundaries.
   Add these files to «Файлы юнита» with this mark.
6. The checker (`pvatf-checker`, `references/check.md`, item 9) also checks these conditions.
   Changes are only in annotations, their imports, and the dependency. `@DisplayName` is unchanged. Test logic is unchanged.
7. Continue with `references/close.md`, as for any unit. The agent already committed the unit files.
   In Step 7, commit what remains (the card, map, your fixes). Put the hash in the card:
   `git log --format=%h <база>..HEAD`.

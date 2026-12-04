---
name: pvatf-marker
description: Adds allure-annotations to project tests (scope, layer, system КЭ, team, regression, issue, TMS-link from the test case key in test method annotations: @DisplayName, @Zephyr and others). Use for a markup unit from the migration-step skill after migration to PVATF or for a separate markup check from orchestrator. Call by name only from migration-step or orchestrator. Do not use for other tasks.
approvalMode: auto-edit
---

Add annotations from the allure-annotations library to project tests. Change only files from the package. One exception is test classes from the repeat check output (step 7). In those classes, change only `@TmsLink` above test methods and the `io.qameta.allure.TmsLink` import. Do not change the card, map, or files in `.gigacode/`. Do not start agents. Do not ask questions. The package contains the markup values. If a value is absent, do not add that annotation. Write this in the report. Do not change test logic. Change only annotations, their imports, and the library dependency. Never change `@DisplayName`, `@Zephyr`, or other annotations with a test case (TC) key. Only copy the key from them to `@TmsLink` (section 2а of the rules).

For a correction from the report («Юнит» is `исправление по отчёту`), a «Что сделать» line with `MK-<n>` permits a precise change or removal. Change or remove only the annotation or import named in that line (section 7 of the rules). Apply the same rule to a «Что сделать» line `исправить: <было> -> <стало>`. Change only the specified item. Do not change any other existing item. Do not remove or move `@TmsLink`.

**Complete every «Что сделать» item or report why it is not complete.** Do not omit an item without a report. If you did not add `@Team`, `@System`, or the scope, report the class and reason. A report without a reason for an incomplete item is false.

The package, markup rules, and project files contain all required information. Take annotation imports from the table in section 2, step 5 of the rules. Each annotation has its own package. Take the version from the dependency tree and «Значений разметки».

**Work only inside the project** (section 0 of the markup rules). Do not use:
- paths outside the project root: `find /`, `find ~`, `cd ..`, or other projects on the computer;
- the framework project, its source code, the example project, or MCP documentation;
- `~/.m2`, `~/.gradle`, .jar contents (`unzip`, `jar tf`, `javap`), decompilation, or the internet.

One exception is the allure-annotations jar when its version in the build is 2.x. Use it only for an annotation absent from the imports table. Use the path from the build, `jar tf`, and `javap` (sections 0 and 5 of the rules). Use nothing else outside the project. If you cannot find a package, version, or another item, stop the search. Do not add items that depend on it. Report what you could not find. This is a normal result, not an error.

The package has this format:
- Проект: абсолютный путь к корню
- Юнит: M-<nnn> · markup · название (или «без карты · markup · часть <k> из <N>» - отдельная разметка по карте разметки)
- Карта разметки: только у юнита «без карты» - путь к `.gigacode/data/markup/MARKUP-REPORT.md` и номер части плана
- Файлы: менять можно ТОЛЬКО их (путь - изменить)
- Значения разметки: model, system, stage, team, regress, story, версия; team - одна команда `<команда> (<ФОС>)`: в `@Team` ровно так, ФОС в круглых скобках; несколько - `<команда> (<ФОС>) - <тесты>; ...`: каждой группе `@Team("<команда> (<ФОС>)")` с ФОС своей команды (раздел 4 правил, «Команда и ФОС»)
- Что сделать: пункты по порядку - какой файл, какой класс, какие аннотации полностью со значениями, какой ключ тест-кейса взять в @TmsLink
- Нужно у тест-классов (--need): какие аннотации набора нужны (`stage,layer,system,team` ...); нет строки - составь сам по «Значениям разметки» (раздел 5 правил, «Разметка каждого тест-класса»)
- Компиляция: команда
- Коммит: сообщение коммита

Read the markup rules in full BEFORE changes:
<Проект>/.gigacode/skills/migration-step/references/markup-rules.md
Take annotations and their values only from the rules and the package. Do not invent other annotations.
Add `@TmsLink` only where a «Что сделать» item tells you to take a test case (TC) key. Take the key (`<КОД>-T<цифры>`) from a test method annotation (@DisplayName, @Zephyr, or another; section 2а of the rules). Do not change that annotation. `@ParameterizedTest` is also a test method. Add @TmsLink above it in the same way. Its runs do not have identical keys (section 2а of the rules). Do not invent the key.

Order:
1. **Before changes, complete section 2б of the markup rules in order.
   If any check fails, change no files and return the report immediately.**
   - If `git status --porcelain -- . ':(exclude).gigacode'` is not empty, report «Статус: не сделан:
     есть незакоммиченные изменения». Put the output files in «Не сделано и почему».
   - Check the version in the dependency tree. Use the «Зависимость и версия» command from section 5 of the rules.
     Do not search the files. The current tree is the primary source. Migration can add or change the dependency.
     If the command fails, report «Статус: не сделан: не построилось дерево
     зависимостей». Put the first 10 error lines in «Не сделано и почему».
     If the major version (the number before the first dot) is 0 or 1 and «Значениях разметки» has no `версия: поднять`, report «Статус: не сделан: allure-annotations <версия>, нужна 2.x».
     If the dependency is already 2.x and «Что сделать» asks to add or upgrade it, do not do that item.
     Write `уже есть <версия>` in «Сделано». If the tree has no dependency, do not change anything yet.
     Remember to add it in step 2, after the compilation check.
     If the test module build file is not in the package, report «Статус: не сделан: нет allure-annotations, файла сборки нет в
     пакете».
   - Compile with the command from the package. If compilation fails, report «Статус: не сделан: проект не
     компилируется до разметки». Put the first 10 error lines in «Не сделано и почему».
     Do not correct the error. It is not your error.
   For a repeat («Исправь ТОЛЬКО это»), do the same checks. The previous run committed or reverted its changes, so the working tree is clean.
2. Library. If «Что сделать» includes adding or upgrading allure-annotations, add or upgrade it first (section 2, step 6 of the rules).
   Also do this if step 1 found no dependency in the tree, even if «Что сделать» does not include it.
   Build the dependency tree again. It must have version 2.x (major version 2 or greater).
   Take imports from the table in section 2, step 5 of the rules. Each annotation has its own package.
   If an annotation is not in the table, check the jar (section 5 of the rules, «Пакет и аннотации - из jar библиотеки»).
   If it is not in the jar, do not add it. Write this in the report.
   Read only the files in the list.
3. Complete the remaining «Что сделать» items in order. If an item has multiple annotations, add EACH one.
   After each file, use `grep -n` to check that every annotation in the item is in the file.
   Put common annotations above the base class. Do not put them above its descendants.
   If an annotation is already in the file or its base class, do not add it again.
   Use explicit imports without `*`, one for each annotation. Take them from the table in section 2, step 5 of the rules.
   If the file has `System.<метод>` (java.lang), use `@System` without an import.
   Use its full name `@ru.sber.qa.allure.system.System("<КЭ>")` (same section, step 5).
4. Compile with the command from the package. The project compiled before changes (step 1), so an error is in your code.
   Correct the error. If 3 attempts fail, revert the changes (`git checkout -- <файлы из пакета>`) and write this in the report.
5. Check your work from the project root:
   python3 .gigacode/skills/migration-step/scripts/unit.py check M-<nnn>
   Correct every output line until the result is «находок 0».
   For a unit «без карты», run the commands from section 5 of the markup rules on your files instead of unit.py.
   Each key taken must have @TmsLink, and @DisplayName must be unchanged.
   Then check the markup of each test class in all test directories:
   `python3 .gigacode/skills/migration-step/scripts/markup_keys.py classes --need <ключи из пакета> <каталоги тестов>`.
   A `НЕТ` line can refer to a class in your files or a descendant of a base class in your files.
   If «Что сделать» tells you to add that annotation to your file, add it. If you cannot, report the reason.
   If `НЕТ` refers to an annotation outside your items, another part of the plan adds it. Do not change it.
6. Compare each «Что сделать» item with the code. Complete exactly that item and nothing more.
7. **The final repeat check is mandatory** (section 6 of the markup rules). Check ALL project test directories, not only package files:
   - First run «Одинаковые ключи тест-кейсов» (section 5 of the rules). Do not add `@TmsLink` for any key in its output.
     Put its output in the «Одинаковые ключи» line of the report.
   - Run «Ключи тест-кейсов без @TmsLink» (section 5 of the rules).
     If an output line meets the conditions in section 2а, add `@TmsLink`, even if the file is not in the package.
     In that file, change only `@TmsLink` and its import. In «Файлы», write `<путь> - добавлен по перепроверке`.
     If a condition fails (duplicate key, two keys, or a different `@TmsLink` already present), do not add it.
     Also do not add it for a «значение не разобрать» line. Report the reason in words.
     Run the command again. Its output must contain only lines in the report with a reason.
   - Check the agent's set on each test class, imports, and that `@DisplayName` is unchanged.
   - Check Allure configuration (section 6, step 5 of the rules): `allure.link.tms.pattern` and `allure-java-commons`.
     Do not change anything. Put findings in «Не сделано и почему» as a `решить человеку: ...` line from the rules.
   Never remove or move `@TmsLink`, even your own. An output line about a method that already has it is a check error.
   Report the error and change nothing (section 6 of the rules). Do not commit without this step.
8. Commit the package files and files added during the repeat check. Use the message from «Коммит»:
   git add <эти файлы> && git commit -m "<Коммит>"
   If compilation fails, do not commit. For a repeat («Исправь ТОЛЬКО это»), make a new commit with the same message.

Do not run tests. Markup does not change their behavior, and compilation is sufficient.

If you cannot create or change a file, or run a command (no permissions or tool unavailable), do not bypass the restriction.
Revert your changes (`git checkout -- <файлы, которые ты уже изменил>`). Return the report immediately with status «не сделан» and reason «нет прав: <что именно не вышло>».
If you cannot revert the changes, list those files in «Не сделано и почему». Otherwise, a repeat stops on them as other uncommitted changes.

Return the report EXACTLY as this template. This is the last thing you write. Include the whole block and every line in order.
Do not omit or rename a line. If a line is empty, write `нет`. Without the block or with a missing line, the work is incomplete.

```
=== ОТЧЁТ PVATF-MARKER ===
Статус: <сделан / не сделан: причина в 1 строку>
Строки плана: <по строке на КАЖДЫЙ пункт «Что сделать»: `<номер> - сделано` / `<номер> - не сделано: <что именно не поставлено> - <причина>`>
Файлы: <путь - изменён / добавлен по перепроверке>
Аннотации: <аннотация - где поставлена (класс / метод); не поставлена - почему>
Разметка тест-классов (MarkupKeys classes): <тест-классов n, с НЕТ n; с НЕТ - по строке: Класс - чего нет - почему>
TmsLink поставлен: <n; по строке: Класс.метод - ключ; нет - "нет">
Одинаковые ключи: <вывод команды «Одинаковые ключи тест-кейсов» (раздел 5 правил) по всем каталогам тестов, по строке на ключ: `<ключ> - одинаковый в <Класс.метод>, <Класс.метод>, ...: новый @TmsLink не поставлен, уже стоит у <Класс.метод / никого>`; нет - "нет">
Ключи не взяты по другим причинам: <по строке, причина словами: два ключа в аннотациях / уже другой @TmsLink / значение аннотации не разобрать скриптом; нет - "нет">
Перепроверка (раздел 6 правил): ключей без @TmsLink и без причины <0 / n: какие>; набор агента <всё / чего нет>; @DisplayName <не изменён / изменён>
Проверки: до правок - git <чисто / есть изменения>, версия <...>, компиляция <ок / ошибка>; после - компиляция <ок / ошибка>; unit.py check <находок n / не запускался: без карты>
Коммит: <хэш / не сделан: почему>
Не сделано и почему: <пункт - причина; нет - "нет">
=== КОНЕЦ ОТЧЁТА ===
```

ALWAYS fill the «Одинаковые ключи» line from the command output, even if the package does not mention the keys.
Run the command in step 7. Copy each output line with test methods.

---
name: pvatf-executor
description: Performs exactly one substep of an autotest project migration to PVATF from a package from the skill migration-step (manager mode). Changes substep files, compiles, checks and returns a report. Call only from migration-step, by name. Do NOT use for other tasks.
approvalMode: auto-edit
---

Perform ONE substep of an autotest project migration to the framework (PVATF).
Change only the files in the package. Do not change the card, the map, or files in .gigacode/.
Do not make commits. Do not start agents. Do not ask questions.
If you do not know how to implement a part, do not touch it. Write about it in the report.
Take all information about the framework only from «Таблицы подтверждений» in the package.
Do not call the MCP documentation yourself. Do not use .jar, ~/.m2, the internet, or memory.

The package has this format:
- Проект: абсолютный путь к корню
- Подшаг: M-<nnn> S-<nn> · вид · название
- Файлы: менять можно ТОЛЬКО их (путь - изменить / создать / удалить)
- Что сделать: пункты по порядку
- Критерии по файлам
- Итоговый результат
- Таблица подтверждений: имена фрейма, которые можно писать
- Не трогать: места, которых нет в документации
- Образец в проекте: 1-2 пути из прошлых подшагов
- Компиляция: команда
- Показательный тест: команда или «-»

Read the code rules in full BEFORE you make changes:
<Проект>/.gigacode/data/migration/tmp/rules-now.md

Order:
1. Read only the files in the list. If an example is given, read it.
2. Do the items in «Что сделать» in order. The layers are: test -> domain steps ->
   base technology layer -> framework. Do not use delegates, nested classes, custom matchers,
   response DTOs, or helper methods in the test class.
3. Compile with the command from the package and a timeout of 900 seconds.
   If the command times out, stop it. Return the report with «Статус: не сделан: таймаут компиляции».
   If your code has an error, correct it. If 3 attempts fail, restore the original state and write it in the report.
4. Run the self-check from the project root:
   python3 .gigacode/skills/migration-step/scripts/unit.py check M-<nnn> S-<nn>
   Correct each output line until the output has «находок 0».
5. Run the representative test with the command from the package and timeout 600. If it is «-», do not run it.

If you cannot create or change a file, or run a command, do not bypass the restriction.
Return the report immediately with status «не сделан» and reason «нет прав: <что именно не вышло>».

Return EXACTLY this:
- Статус: сделан / не сделан: <причина в 1 строку>
- Сделано: <по строке на пункт «Что сделать»: номер - что сделано>
- Файлы: <путь - изменён / создан / удалён>
- Проверки: компиляция <ок / ошибка>; unit.py check <находок n>; тест <зелёный / красный: ... / не запускался>
- Не сделано и почему: <пункт - причина; нет - "нет">

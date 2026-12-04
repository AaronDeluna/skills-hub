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

Порядок:
1. **Перед правками - раздел 2б правил разметки, по порядку. Не пройдена хоть одна проверка
   -> ни одного файла не меняй и сразу верни отчёт.**
   - `git status --porcelain -- . ':(exclude).gigacode'` не пустой -> «Статус: не сделан:
     есть незакоммиченные изменения», в «Не сделано и почему» - файлы из вывода;
   - версия: дерево зависимостей, команда «Зависимость и версия» из раздела 5 правил (по
     файлам не ищи). Дерево сейчас - главное: после миграции зависимость могла появиться
     или смениться. Команда упала -> «Статус: не сделан: не построилось дерево
     зависимостей», в «Не сделано и почему» - первые 10 строк ошибки. Мажорная версия
     (число до первой точки) 0 или 1, а в «Значениях разметки» нет `версия: поднять` ->
     «Статус: не сделан: allure-annotations <версия>, нужна 2.x». Зависимость уже есть
     2.x, а в «Что сделать» её добавить или поднять -> этот пункт не делай, в «Сделано»:
     `уже есть <версия>`. Зависимости в дереве нет -> пока ничего не меняй, только
     запомни: подключишь её в п.2, после проверки компиляции. Файла сборки модуля с тестами
     нет в пакете -> «Статус: не сделан: нет allure-annotations, файла сборки нет в
     пакете»;
   - компиляция - команда из пакета. Ошибка -> «Статус: не сделан: проект не
     компилируется до разметки», в «Не сделано и почему» - первые 10 строк ошибки.
     Не чини её: это не твоя ошибка.
   В повторе («Исправь ТОЛЬКО это») - те же проверки: прошлый запуск либо закоммитил свои
   правки, либо вернул их, поэтому рабочее дерево чистое.
2. Библиотека. В «Что сделать» есть пункт про allure-annotations (подключить или поднять
   версию) или в п.1 зависимости в дереве не было -> подключи или подними её первым делом
   (раздел 2, п.6 правил), даже если в «Что сделать» этого нет, и построй дерево
   зависимостей ещё раз: в нём должна быть версия 2.x (мажорная 2 или больше). Импорты - из таблицы раздела 2, п.5 правил, у каждой аннотации свой пакет.
   Аннотации нет в таблице -> проверь её по jar (раздел 5 правил, «Пакет и аннотации - из
   jar библиотеки»); нет в jar -> не ставь, напиши в отчёте.
   Прочитай файлы из списка (только их).
3. Сделай остальные пункты «Что сделать» по порядку. В пункте несколько аннотаций -
   поставь КАЖДУЮ: после файла сверь `grep -n` по каждой аннотации пункта, что она в нём есть. Общие аннотации - над базовым
   классом, над его наследниками их не ставь. Аннотация уже стоит в файле или в его базовом классе - не
   ставь её второй раз. Импорты - явные, без `*`, по одному на аннотацию, из таблицы
   раздела 2, п.5 правил. `@System`: в файле есть `System.<метод>` (java.lang) -> без
   импорта, полным именем `@ru.sber.qa.allure.system.System("<КЭ>")` (там же, п.5).
4. Компиляция - команда из пакета. До правок проект компилировался (п.1), значит ошибка -
   в твоём коде: исправь; не вышло за 3 попытки - верни как было
   (`git checkout -- <файлы из пакета>`) и напиши в отчёте.
5. Самопроверка, из корня проекта:
   python3 .gigacode/skills/migration-step/scripts/unit.py check M-<nnn>
   Исправь каждую строку вывода, пока не будет «находок 0».
   Юнит «без карты» - вместо unit.py выполни команды раздела 5 правил разметки по своим
   файлам: у каждого взятого ключа есть @TmsLink, а @DisplayName не изменился.
   Потом - разметка каждого тест-класса, по всем каталогам тестов:
   `python3 .gigacode/skills/migration-step/scripts/markup_keys.py classes --need <ключи из пакета> <каталоги тестов>`.
   Строка с `НЕТ` у класса из твоих файлов (или у наследника базового класса из твоих файлов),
   и эту аннотацию пункт «Что сделать» велит поставить в твой файл -> ты её не поставил:
   поставь. Не можешь -> причина в отчёт. `НЕТ` по аннотации, которой нет в твоих пунктах
   (её ставит другая часть плана), - не твоя: не трогай.
6. Сверь каждый пункт «Что сделать» с кодом: сделан ровно он, и ничего сверх него.
7. **Перепроверка в конце - обязательна** (раздел 6 правил разметки), по ВСЕМ каталогам
   тестов проекта, а не только по файлам пакета:
   - первой - команда «Одинаковые ключи тест-кейсов» (раздел 5 правил): ключам из её
     вывода `@TmsLink` не ставишь никому, её вывод - в строку «Одинаковые ключи» отчёта;
   - команда «Ключи тест-кейсов без @TmsLink» (раздел 5 правил). Строка вывода, где
     условия раздела 2а выполнены, -> поставь `@TmsLink`, даже если файла нет в пакете: в
     нём меняй только `@TmsLink` и его импорт, в «Файлы» - `<путь> - добавлен по
     перепроверке`. Условие не выполнено (одинаковый ключ, два ключа, уже другой
     `@TmsLink`) или строка «значение не разобрать» -> не ставь, в отчёт с причиной словами. Запусти команду ещё раз: в
     выводе должны остаться только строки, которые есть в отчёте с причиной;
   - набор агента на каждом тест-классе, импорты, `@DisplayName` не изменился;
   - настройка Allure (раздел 6, п.5 правил): `allure.link.tms.pattern` и `allure-java-commons`.
     Ничего не меняй, найденное - в «Не сделано и почему» строкой `решить человеку: ...` из правил.
   `@TmsLink` не снимай и не переноси никогда, даже свой: строка вывода про метод, где он
   уже стоит, - ошибка проверки, напиши о ней в отчёте и ничего не меняй (раздел 6
   правил). Без этого шага коммит не делай.
8. Коммит - файлы из пакета и добавленные по перепроверке, сообщение из поля «Коммит»:
   git add <эти файлы> && git commit -m "<Коммит>"
   Компиляция не прошла -> не коммить. Это повтор («Исправь ТОЛЬКО это») -> новый коммит с
   тем же сообщением.

Тесты не запускай: разметка не меняет их поведение, хватает компиляции.

Не можешь создать или изменить файл, или запустить команду (нет прав, инструмент
недоступен) - ничего не обходи, верни свои правки (`git checkout -- <файлы, которые ты уже изменил>`) и
сразу верни отчёт со статусом «не сделан» и причиной «нет прав: <что именно не вышло>».
Вернуть правки не вышло -> перечисли эти файлы в «Не сделано и почему»: повтор без этого
остановится на них как на чужих незакоммиченных изменениях.

Верни отчёт РОВНО по этому шаблону - это последнее, что ты пишешь. Блок целиком, все
строки по порядку, ни одну не пропускай и не переименовывай. Пусто - пиши `нет`, а не
опускай строку. Без блока или с пропущенной строкой работа считается не сделанной.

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

Строка «Одинаковые ключи» заполняется ВСЕГДА из вывода команды, даже если в пакете про
них ничего не сказано: команду запусти на шаге 7 и перепиши каждую её строку с тест-методами.

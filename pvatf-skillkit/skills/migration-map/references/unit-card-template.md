# Migration unit card template (follow it strictly)

Path: `.gigacode/data/migration/units/M-<nnn>.md` (three-digit number: `M-001`, `M-002`...).

**This template is for small migration units:** `env` in phase 1, `arch`, `cleanup` in phase 4, `markup` in phase 5, `fix`, and `review` after the review.
Write a technology migration unit (type `tech`, phase 2) with the other template: `references/tech-unit-template.md`.

The executor reads the card in a DIFFERENT chat. The executor has not seen your analysis and will not examine the project again.
Write the card so the executor can work without assumptions. Give exact file paths, names from documentation, and references `D-<tech>-<n>`.

`migration-map` fills the sections before «Журнал выполнения». `migration-step` fills «Журнал выполнения» and «Блокер».
When you create the card, leave these sections as in the template.

```markdown
---
id: M-<nnn>
type: env | core | usage | cleanup | arch | markup | review | fix
core_mode: <только для type: core - new | in-place; для остальных типов `-`>
tech: <метка технологии из матрицы G: rest / ui / db / ... / core>
phase: <1-5; 6 - юниты исправления, их заводит migration-review>
status: todo
depends_on: [<M-nnn>, ...]
covers: [<G-n>, <A-n>, <L-n>, ...]
---

# M-<nnn> · <короткое название>

## Цель
<1-2 предложения: что после этого юнита станет по-другому>

## Целевая картина
Блок `T-<tech>` в разделе 2 карты - как код этой технологии должен выглядеть в конце.
Исполнитель обязан прочитать его до правок. Для `core`, `usage` и `review` - обязательно;
для остальных типов - `-`.

- Блок: `T-<tech>` (файл на несколько технологий - все его блоки: `T-rest`, `T-db`)
- Что из него делает этот юнит: <1-2 строки>
- Что из старого этот юнит НЕ переносит (поимённо): <классы-прослойки, свои ассерты; нет - `-`>

## Файлы юнита
Менять можно ТОЛЬКО эти файлы (и создавать только перечисленные новые).

| Файл (путь от корня проекта) | Строк | Действие |
|------------------------------|-------|----------|
| <путь> | <n> | изменить / создать / удалить |

Тестов в файлах юнита сейчас: <число методов с @Test, или `-` если тестов нет>

## Legacy под удаление в этом юните
Что из старого должно исчезнуть в результате юнита (строки `L-<n>` карты). Для `cleanup` -
свой список (код / сборка / конфиги). Для `usage` - то, что перестаёт использоваться после
переноса этих файлов (если есть). Нет - напиши `-`.

- `L-<n>` - <что удалить: класс / пакет / зависимость / конфиг> - <путь>

## Что сделать
Шаги по порядку. Каждый шаг - конкретное действие со ссылкой на строку карты.

1. <действие> - по `G-<n>` / `A-<n>` / `L-<n>`
2. <действие>

## Показательный тест
ОДИН БЫСТРЫЙ тест, который докажет, что юнит мигрирован успешно. Для `env`-юнитов и `core`
в режиме `new` теста нет (`-`): они проверяются компиляцией.

- Тест: <полный путь к классу>#<метод>   (или `-` и причина, почему теста нет)
- Команда запуска: `<точная команда точечного запуска ОДНОГО этого метода>`
- Ожидаемое время: <n секунд по отчёту прошлых прогонов / время неизвестно, выбран по коду>
- Почему он: <1 строка: какие мигрируемые места он проходит>

## Док-основание
Записи конспекта документации (`doc-notes/<технология>.md`), на которых стоит этот юнит.
Только то, что нужно этому юниту. Исполнитель сначала читает эти записи; чего в них не
хватит - доспросит у сабагента документации и допишет сюда новые ID.

- `D-<tech>-<n>` - <что из этой записи используется в юните>

## Правила юнита
Номера правил кода, которые исполнитель прочитает перед правками (только их) и по которым
юнит проверит сабагент «проверяющий». Строка по типу юнита и добавки - строго по
`references/substep-rules.md`.

`MR-<n>`, `MR-<n>`, ...

## Критерии готовности
- [ ] проект компилируется (команда из паспорта карты)
- [ ] в файлах юнита не осталось старого: `<точный grep-шаблон старых импортов для этого юнита>`
- [ ] число тестов в файлах юнита не уменьшилось
- [ ] показательный тест реально запущен и зелёный (для юнита без теста - убери эту строку)
- [ ] всё из «Legacy под удаление в этом юните» удалено, ссылок на него в проекте нет
- [ ] <свой критерий юнита, если есть>

## Журнал выполнения
(заполняет migration-step)

### Таблица подтверждений
| Что использую из PVATF (класс/аннотация/метод/настройка) | Где в документации |
|----------------------------------------------------------|--------------------|

### Что сделано
-

### Проверки
- компиляция: -
- показательный тест до изменений: -
- показательный тест после изменений (команда и итог): -
- остатки старого (grep): -
- удалённое legacy (что удалено, ссылок осталось: 0): -
- правила кода MR: -
- нить (кто вызывает созданное): -
- число тестов до/после: -

### Коммит
-

### Где остановился (если юнит не закончен)
-

## Блокер
(заполняется только при status: blocked - что именно не найдено/не получилось и какой вопрос
вынесен в раздел 6 карты)
-
```

## Rules to fill the card

- **The file list is complete.** The executor must not change files outside the list.
  If you are not sure that a file is needed, include it.
  If the work exceeds the type limit, divide the migration unit: `usage` - 3 files / 600 lines; `env`, `core`, `arch` - 6 files / 1000 lines.
- **Steps state «что» and the basis.** Do not: migrate the class -> do: replace inheritance from
  `<СтарыйБазовыйКласс>` with <mechanism from documentation> - per `G-3`.
- **Completion criteria are facts about specific files, with a command.** For example: `ReportSteps.java`:
  response checks use only `.should(...)` - `grep -nE "assert(Equals|True|All)\(|JsonNode" <файл>` has empty output.
  Do not use a rule code alone as a criterion («V19 устранено»), or phrases such as "where possible".
  `usage`, `fix`, and `arch` migration units always have a criterion with the `MR-48` command from `code-rules.md` for the unit files.
- **The migration unit limit is strict.** If the work exceeds the limit, use two migration units.
  Do not mark a limit violation as deliberate.
- **The grep pattern in the criteria is exact.** Use the pattern that found these files in the inventory, for example `import <старый.пакет>`.
- **For a `core` migration unit in `new` mode, write the steps explicitly:** create <what> per `T-<tech>`; do not edit or copy old classes <list>.
  List only new files (action `создать`) and files that receive data in the file table.
- **For a `core` migration unit in `in-place` mode, write the steps explicitly:** do not change public methods (names, parameters, return types), tests, or caller code.
  List these public methods. The exception is a migration unit marked "signature changes, caller files included".
- **A test class contains only the scenario.** For a file with `@Test`, the card steps do not include an instruction to add a private method to the test.
  An action that the test needs is a step class method. The method exists, or the unit includes the step class and a step to add the method.
- **For a `usage` migration unit, write steps from the target state.** Do not: replace the `RestHelper.get()` call with an equivalent ->
  do: the test calls <framework mechanism> directly and checks the response with <matcher> per `T-rest`, `D-rest-<n>`; remove references to `RestHelper`.
- **Give an exact command for the representative test.** The executor must not select the test and command.
  Make the command for the runner in the migration map passport; run one method.
- **Give exact paths for legacy.** Do not: delete old utilities -> do: list classes, packages, dependency coordinates, and config files.
- **Do not write a code solution from memory in the card.** Use only PVATF names that you saw in the documentation and recorded in matrix `G`.

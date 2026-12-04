# Technology migration unit card template (type `tech`)

Path: `.gigacode/data/migration/units/M-<nnn>.md`. One `tech` migration unit covers the complete migration of ONE technology, from analysis to review.
The work has substeps `S-<nn>`. The executor does all substeps in order in one chat.
The context compresses automatically during the work. If the chat ends, the migration unit stays `in-progress`.
The next chat opens the card and takes the first unfinished substep.

The executor reads the card in a DIFFERENT chat. The executor has not seen your analysis.
Write the card so the executor can work without assumptions.

```markdown
---
id: M-<nnn>
type: tech
core_mode: new | in-place
tech: <метка технологии: common / rest / db / kafka / ...>
phase: 2
status: todo
depends_on: [<M-nnn>, ...]
covers: [<G-n>, <L-n>, ...]
---

# M-<nnn> · Миграция технологии <tech>

## Цель
<2-3 предложения с именами: «Все обращения к REST идут через `OrderSteps` и `ClientSteps`.
Проверки ответов - через matchers фрейма. RestAssured и классы `RestHelper`, `BaseApiTest`
удалены».>

## Целевая картина
- Блок: `T-<tech>` в разделе 2 карты (исполнитель читает его до правок)
- Классы, которые появятся (из `ARCHITECTURE.md`): <имена и пакеты>
- Что из старого исчезнет (поимённо): <классы, зависимости, конфиги>

## Разбор технологии
Кто и как обращается к технологии сейчас. Заполняет `migration-map`; подшаг `S-01`
перепроверяет по текущему коду.

Как проект пользуется технологией сейчас (так же будет и после миграции): <1-3 строки из блока `T`>

Данные подключения - копия таблицы «Перенос в фрейм» технологии из `CONNECTIONS.md`
(значения берутся отсюда, у человека не спрашиваются; удалённый старый файл - из истории
основной ветки `git show <ветка>:<файл>`):

| Файл фрейма | Ключ фрейма (со стендом, если стендов несколько) | Значение | Откуда (стенд, старый файл: ключ) |
|-------------|--------------------------------------------------|----------|-----------------------------------|
| <src/test/resources/...properties> | <...> | <адрес заглушек как в проекте / снаружи: SBERMOCK_TOKEN> | <ift, rest.properties: sbermock.host> |

Команды поиска потребителей:
- старая библиотека и старое ядро: `<точная команда grep>`
- прямые обращения к сервису фрейма в обход шагов: `<точная команда grep; обращений нет - "-">`

| Потребитель (файл) | Строк | Как обращается | Какие действия делает | Метод класса шагов, на который переходит | Подшаг |
|--------------------|-------|----------------|-----------------------|-------------------------------------------|--------|
| <путь> | <n> | старая библиотека / старое ядро `<Класс>` / фрейм напрямую | <POST /orders, GET /orders/{id}> | `<OrderSteps.createOrder>`, `<OrderSteps.getOrder>` | S-<nn> |

Отложены в другую технологию (файлы на несколько технологий): <файл - в каком юните; нет - `-`>

## Подшаги
Выполняются строго сверху вниз, по одному. Порядок строк - порядок выполнения.

| ID   | Вид    | Название | Файлов | Статус | Коммит |
|------|--------|----------|--------|--------|--------|
| S-01 | разбор | Перепроверить список потребителей | 0 | todo | - |
| S-02 | env    | <...> | <n> | todo | - |
| S-03 | core   | <...> | <n> | todo | - |
| S-04 | usage  | <...> | <n> | todo | - |
| S-<nn> | cleanup | <...> | <n> | todo | - |
| S-<nn> | review | Ревью кода технологии <tech> | <n> | todo | - |

Статусы подшага: `todo` / `in-progress` / `done` / `blocked`.

## S-01 · разбор · Перепроверить список потребителей
- Файлы: - (код не меняется)
- Что сделать:
  1. Выполнить обе команды из «Разбор технологии».
  2. Сравнить вывод с таблицей потребителей; на каждый новый файл дописать строку и подшаг.
  3. Проверить, что на каждое действие из колонки «Какие действия делает» есть метод в
     подшагах вида `core`.
- Итоговый результат: в таблице потребителей есть каждый файл из вывода команд, у каждого
  заполнены колонки «Метод класса шагов» и «Подшаг».
- Чекпоинт: число строк таблицы потребителей плюс число отложенных файлов = число файлов в
  выводе двух команд (без самих классов шагов).
- Сделано: -

## S-<nn> · <вид> · <название>
- Файлы (менять можно ТОЛЬКО их):

  | Файл (путь от корня проекта) | Строк | Действие |
  |------------------------------|-------|----------|
  | <путь> | <n> | изменить / создать / удалить |

- Что сделать:
  1. <конкретное действие с именами классов и методов и ссылкой на `G-<n>` / `L-<n>` / `D-<tech>-<n>`>
  2. <...>
- Критерии по файлам (только `usage` и `fix`; «Было» - числа из `inventory/analysis-<tech>.md`):

  | Файл | Было | Должно стать | Проверка |
  |------|------|--------------|----------|
  | <путь> | <ассертов 12, разбор в объект 2, обращений к старому 3, DTO `OrderDto`> | <запросы через `OrderSteps.createOrder`; проверки - `.should(...)`: код ответа - `D-rest-2`, поле-строка - `D-rest-3`> | `<grep -cE "assert|RestHelper|OrderDto" <файл>>` -> 0 |

- Итоговый результат: <что будет в проекте после подшага - проверяемый факт с именами>
- Чекпоинт: `<одна команда>` -> <что она должна вывести>
- Показательный тест: <путь к классу>#<метод>, команда `<...>`, ожидаемое время <...>
  (для видов `разбор`, `env`, `core` режима `new` - `-`)
- Док-основание: `D-<tech>-<n>` - <что из записи используется>
- Legacy под удаление: `L-<n>` - <что удалить и путь>; нет - `-`
- Правила подшага: `MR-<n>`, `MR-<n>`, ... (по `references/substep-rules.md`)
- Сделано: -

## Чекпоинты юнита
Выполняются в самом конце, когда все подшаги `done`. Юнит закрывается, только когда сошлись
все. Не сошёлся - исполнитель дописывает подшаг и выполняет его.

| №  | Что проверяется | Команда | Что должно получиться | Итог |
|----|-----------------|---------|-----------------------|------|
| C1 | проект компилируется | `<команда из паспорта>` | успешно | - |
| C2 | старого кода технологии нет | `<grep старых пакетов и классов старого ядра по всему проекту>` | пусто (кроме отложенных файлов: <список или "-">) | - |
| C3 | к фрейму обращаются только классы шагов | `<grep прямых обращений к сервису фрейма>` | только файлы: <классы шагов из плана> | - |
| C4 | каждый созданный класс кто-то вызывает | команда `C4` под таблицей - по каждому классу: <имена> | больше 0 у каждого | - |
| C5 | legacy технологии удалено | `<find / grep по строкам L этого юнита>` | пусто | - |
| C6 | тесты не пропали | `<команда подсчёта @Test>` | не меньше <n> | - |
| C7 | показательный тест технологии | `<команда запуска одного метода>` | зелёный | - |
| C8 | ревью пройдено | отчёт `.gigacode/data/migration/review/M-<nnn>.md` | неисправленных находок нет | - |

Команда `C4`: grep -rl "\b<Имя>\b" --include=*.java --include=*.kt <src> | grep -v "<Имя>.java" | wc -l

## Журнал выполнения
(заполняет migration-step)

### Таблица подтверждений
| Что использую из PVATF (класс/аннотация/метод/настройка) | Где в документации |
|----------------------------------------------------------|--------------------|

### Чаты
| Дата | Сделаны подшаги | Следующий подшаг |
|------|-----------------|------------------|

### Число тестов до начала юнита
-

## Блокер
(заполняется только при status: blocked)
-
```

## Substep types and order

The order of types is fixed. Each type sets the substep limits.
These limits are the same as in the executor's SKILL.md for `env`, `core`, `usage`, `cleanup`, and `review` migration units.

| № | Type | Action | Number of substeps | Limit for one substep |
|---|-----|------------|------------------|----------------------|
| 1 | `разбор` | Check the consumer list against the current code again; do not change code | One, always `S-01` | - |
| 2 | `env` | Configure the technology; move values to the framework configuration files | 1-2 | 6 files |
| 3 | `core` | Create technology step classes (mode `new`) or change core internals (`in-place`) | One per step class or action group | 6 files, 1000 lines |
| 4 | `usage` | Move consumers to step classes and their checks to matchers | As many as needed: each consumer in exactly one substep; bottom-up by level, tests last | 3 files, 600 lines |
| 5 | `cleanup` | Remove technology legacy: code -> build -> configs | «код» - 1 per 15 deleted files, «сборка» - 1, «конфиги» - 1 or with «сборкой» (`stage-5.md`, `cleanup` substep table) | 15 deleted files |
| 6 | `review` | Agents review technology code and fix simple findings | One per 15 files | 15 files |

After `review`, the executor adds `fix` or `usage` substeps for review findings and failed migration unit checkpoints.
Do not plan these substeps.

For technology `common`, use `env` substeps for framework configuration and `simplelogger.properties`, and `core` substeps for the base test class.
There are usually no `usage`, `cleanup`, or `review` substeps: the next technology's `review` includes these classes.
Remove checkpoints that do not apply from the table.

## How to write a substep (strict)

The substep must be clear without the migration map or this chat. Check each substep:

1. **Name - the result, with names.** Do not: migrate order tests -> do: `OrderTests`,
   `OrderCancelTests`: requests through `OrderSteps`, checks with matchers.
2. **«Что сделать» - numbered actions, each with a name.** Use a file, class, method, or doc notes entry name.
   Example: Replace `RestHelper.post(...)` calls in `OrderTests` with `OrderSteps.createOrder(...)` per `G-4`, `D-rest-3`.
   Do not use empty words: migrate, adapt, put in order, if necessary, and so on, applicable, or refine.
3. **«Итоговый результат» - a fact that a person or command can check.**
   Do not: tests moved to the framework -> do: `OrderTests` has no `io.restassured` imports;
   all requests go through `OrderSteps`; checks use `.should(...)`.
4. **«Чекпоинт» - one command and its expected output.** This is usually grep with empty output, or a counter above zero.
   The checkpoint checks the substep's «Итоговый результат».
5. **`core` substep: name the methods.** Create `OrderSteps` with methods `createOrder`, `getOrder`, `cancelOrder`;
   each returns a validatable object. The method list contains the actions in the consumer table column «Какие действия делает».
   Do not list methods that no consumer needs.
6. **`usage` substep: make the connection step explicit.** Replace calls `<какие>` in `<файл>` with `<КлассШагов>.<метод>` calls.
   Remove the file's own request code. Replace checks `<какие>` with matchers per `D-<tech>-<n>`.
   The checkpoint grep for old and direct calls in substep files has empty output.
7. **Each consumer in «Разбор технологии» is in exactly one `usage` substep.**
   Write its substep number in the «Подшаг» column.
8. **Connect each created class in the same card.** After the `core` substep that creates the class, include at least one `usage` substep that moves files to it.
   If no files can use the class, do not create it.
9. **Give exact commands for migration unit checkpoints.** Use the search commands from «Разбор технологии» and the migration unit's `L` lines.
   The executor does not invent commands.
10. Do not write a code solution from memory in the card. Use PVATF names only from the doc notes.
11. **Write «Итоговый результат» on a separate line for each substep file.** Give the class name and the result:
    - `OrderSteps.java`: requests through `RestSteps.post(...)`; each method returns a validatable object;
    - `OrderTests.java`: response checks use only framework matchers `.should(...)` / `.shouldSoft(...)`;
      no `assertEquals`, `JsonNode`, or custom matcher wrappers;
    - `OrderDto.java`: deleted.
    Do not write a rule code instead of a fact («V19 устранено», «по MR-41»).
    The executor cannot check what is not visible.
12. **`usage` and `fix` substeps have «Критерии по файлам».** Add a row for each file with action `изменить`.
    Use numbers from the technology analysis (`inventory/analysis-<tech>.md`) for «Было», not estimates.
    The executor sees the scope and cannot report completion after moving 3 of 12 checks.
    For «Должно стать», name step classes and a doc notes entry for EACH type of check in the file.
    For «Проверка», give a command and its expected output.
13. **For `usage` and `fix`, «Чекпоинте» always includes the `MR-48` command** for the substep files.
    This checks custom matchers, matcher lists, `JsonNode`, and assertions. The expected output is «пусто».
14. **`env` substep: give each key a value.** In «Что сделать», create or extend `<файл фрейма>` with keys from «Данные подключения».
    Connect certificates `<файлы>` as `D-<tech>-<n>` specifies. In «Итоговый результат», list `ключ = значение` for each framework file.
    The checkpoint grep for empty values and placeholders in framework files has empty output: `grep -nE "=\s*$|TODO|changeme|<[^>]+>" <файлы фрейма>`.
15. **The substep limit is strict.** If the work exceeds the limit, divide it into two substeps.
    Do not mark a limit violation as deliberate. One exception: a `usage` substep with one file longer than 600 lines (`stage-5.md`, «Размер (жёстко)»).
16. **«Правила подшага» lists code rule numbers that the executor reads before edits.**
    The executor reads ONLY these rules, and the «проверяющий» agent checks the substep against them.
    Select the row for the substep type from the table below. Select additions per the conditions below the table.
    For `разбор` and `review`, use `-` in the field.

    The table and additions are in `references/substep-rules.md`, one for the entire kit.
    `scripts/card.py` checks the field against this table. A missing required number or an extra number is a finding.

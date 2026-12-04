# Fix migration unit card template (fix)

Path: `.gigacode/data/migration/units/M-<nnn>.md`. The executor (`migration-step`) reads the card in another chat.
The executor has not seen the review. Write the card so the executor can work without assumptions.
Give exact paths, line numbers, and what to fix.

Write `arch` and `review` migration units that the review creates with the general card template from `migration-map`
(`.gigacode/skills/migration-map/references/unit-card-template.md`). Put the report findings in the steps.

```markdown
---
id: M-<nnn>
type: fix
core_mode: -
tech: <метка технологии>
phase: 6
status: todo
depends_on: [<M-nnn>, ...]
covers: [review-round-<n>]
---

# M-<nnn> · Исправления после проверки, круг <n>: <технология, пакет>

## Цель
Исправить находки проверки миграции в перечисленных файлах. Ничего сверх находок не менять.

## Целевая картина
- Блок: `T-<tech>`
- Что из него делает этот юнит: приводит файлы к правилам кода и целевой картине
- Что из старого этот юнит НЕ переносит (поимённо): <классы из находок; нет - `-`>

## Файлы юнита
Менять можно ТОЛЬКО эти файлы.

| Файл (путь от корня проекта) | Строк | Действие |
|------------------------------|-------|----------|
| <путь> | <n> | изменить / удалить |

Тестов в файлах юнита сейчас: <число методов с @Test, или `-`>

## Находки (что исправить)
Каждая строка - одна находка из `MIGRATION-REVIEW.md`. Исполнитель перед правкой сам
открывает строку и убеждается, что находка настоящая.

| № находки | Файл | Строка | Правило | Что не так | Как исправить |
|-----------|------|--------|---------|------------|---------------|
| <n> | <путь> | <n> | <V-n / P-n> (<MR-n>) | <...> | <...> |

## Legacy под удаление в этом юните
- <из находок P2 / P3: что удалить и где; нет - `-`>

## Показательный тест
ОДИН БЫСТРЫЙ тест, который проходит через исправляемые файлы.

- Тест: <полный путь к классу>#<метод>   (или `-` и причина)
- Команда запуска: `<точная команда точечного запуска ОДНОГО этого метода>`
- Ожидаемое время: <n секунд / время неизвестно, выбран по коду>

## Док-основание
- <D-tech-n, если исправление требует имени из фрейма (matcher, механизм); иначе `-`>

## Критерии готовности
- [ ] проект компилируется
- [ ] каждая находка из таблицы: исправлена ИЛИ помечена «ложная» с причиной
- [ ] команды «Быстрая самопроверка grep-ом» по файлам юнита чистые, включая `MR-48` и `MR-49`
- [ ] <по каждому файлу юнита - что в нём стало, с командой проверки: «`<Файл>.java`: <факт> - `<grep>` пусто»>
- [ ] показательный тест реально запущен и зелёный
- [ ] число тестов в файлах юнита не уменьшилось

## Журнал выполнения
(заполняет migration-step)

### Таблица подтверждений
| Что использую из PVATF (класс/аннотация/метод/настройка) | Где в документации |
|----------------------------------------------------------|--------------------|

### Что сделано
(по одной строке на находку: № - исправлено / ложная: причина)
-

### Проверки
- компиляция: -
- показательный тест до изменений: -
- показательный тест после изменений (команда и итог): -
- самопроверка grep-ом: -
- правила кода MR: -
- число тестов до/после: -

### Коммит
-

### Где остановился (если юнит не закончен)
-

## Блокер
-
```

## Rules to fill the card

- **Size:** Up to 10 files and up to 30 findings per migration unit. If there are more, divide by package.
- **Rule correspondence:** Write the `MR` rule next to the `V`/`P` code.
  Use the correspondence table in `references/review-subagent.md`. The executor can then find how to fix it.
- **Findings about assertions and response DTOs (`V4`, `V19`):** In «Как исправить», write: replace with a `.should()` check;
  take the matcher from doc notes `D-<tech>-<n>`. Give the doc notes entry for this technology's matchers.
  If there is no entry, write: ask the documentation agent for the matcher.
- **The representative test is fast** and uses one method. Use the same selection rules as in `migration-map`.
  It has no waits, UI, or containers. Past run reports show a time below 60 seconds.

## Minimal migration map (only for the "без карты" mode)

If the review runs without a migration map and finds problems, create `.gigacode/data/migration/MIGRATION-MAP.md` in exactly this form.
This is sufficient for `orchestrator` and `migration-step` to execute the fix migration units.
Do not change the headings or section numbers.

```markdown
---
project: <имя проекта>
map_status: approved
scope: full
map_stage: 6
review_status: findings
review_round: <номер круга>
created: <ГГГГ-ММ-ДД>
updated: <ГГГГ-ММ-ДД>
---

# Карта миграции на PVATF · <имя проекта>

Карта создана проверкой миграции (`migration-review`) в режиме «без карты»: в ней только
паспорт и юниты исправления.

## 0. Состояние карты

- [x] Этапы 1-6 - не выполнялись: карта создана проверкой миграции

## 1. Паспорт проекта

- Тип проекта: отдельный проект автотестов (AQA)
- Версия Java: <из сборки>
- Версии фрейма (из `get_pvat_release_notes`, дата запроса): -
- Проект-пример (драфт-проект фрейма), полный путь: -
- Исходники фрейма, полный путь: -
- Сборка и раннер: <Maven/Gradle; команда раннера>
- Основная ветка: <...>
- Ветка миграции: <текущая ветка; если это основная - `-`, ветку создаст migration-step>
- Компиляция: `<точная команда>`
- Запуск тестов: `<точная команда>` · локально запускаются: <да / нет / неизвестно>
- Кодстайл: <checkstyle/spotless/нет>
- Конвенция коммитов: <как в git log>

### Технологии проекта

| Порядок | Метка | Технология | Раздел документации | Решение | Причина / откуда |
|---------|-------|------------|---------------------|---------|------------------|
| - | - | неизвестно: карта создана проверкой | - | migrate | - |

## 2. Что мигрируем (как сейчас -> как в PVATF)

-

## 3. Проблемы архитектуры

-

## 4. Юниты работ

Выполняются сверху вниз. Статус меняет только `migration-step`.

| ID    | Фаза | Тип   | Технология | Название | Зависит от | Файлов | Статус |
|-------|------|-------|------------|----------|------------|--------|--------|
| M-001 | 6    | fix   | <метка>    | <что исправляем> | -   | <n>    | todo   |

## 5. Входящие (найдено по ходу, ещё не разложено по юнитам)

-

## 6. Открытые вопросы к человеку

-

## 7. Журнал сессий

- <ГГГГ-ММ-ДД> · migration-review · круг <n>, режим без карты, заведено юнитов: <n>

## 8. Что уже изменилось (было -> стало)

| Юнит  | Технология | Было | Стало | Как теперь вызывать / где лежит |
|-------|------------|------|-------|---------------------------------|
```

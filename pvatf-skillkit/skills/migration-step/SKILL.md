---
name: migration-step
description: 'Executes EXACTLY ONE migration unit to the framework PVATF from an approved map. Reads the migration unit card, gets framework documentation from MCP, and changes only card files. Checks compilation, tests, old code remains, code rules, and a checker agent after each substep. Records the result in the card and map, commits, and stops. Use when an approved migration map exists and the user requests the next migration step or unit, continuation, or unit M-nnn; orchestrator normally calls it. Use when orchestrator gives ДЕЙСТВИЕ migration-step M-<nnn> or a batch. Do NOT use without an approved map (migration-map), for a complete migration review (migration-review), environment, or autotest generation. Entry point - /orchestrator.'
---

# Migration unit executor (migration-step)

Execute one small part of migration: a **migration unit**. The card already specifies the work.
Do exactly that work from the framework documentation. Check and record the result.
Do not plan migration or improve the project «заодно».

The project under migration is a SEPARATE autotest project (AQA).
It tests a service from outside through REST, Kafka, databases, OpenShift, and other technologies.
The framework PVATF is a set of modules for these autotests. Only the documentation describes their functions and use.

## When to use / when not to use

| Condition | Action |
|-----------|-------------|
| orchestrator names migration unit `M-<nnn>` or a batch | Execute it or them until `done` or `blocked` |
| A migration unit is `in-progress` | Continue from the first substep that is not `done` |
| The map is absent or not approved | Use `migration-map`, not this skill |

## Preconditions

- Map `.gigacode/data/migration/MIGRATION-MAP.md` with `map_status: approved` and card `units/M-<nnn>.md`.
- Run from the root of the project under migration, on its migration branch in git.
- Python 3.8+ for scripts `unit.py`, `notes.py`, `markup_keys.py`.
- Agents `pvatf-docs`, `pvatf-checker`, `pvatf-executor` in `.gigacode/agents/` (installed by orchestrator).

## Steps

1. Determine the execution mode below. It determines whether you edit code.
2. Read `references/start.md` and open the migration unit card.
3. For each substep, follow «Цикл работы» below and the files in the parts table.
4. Before each substep commit, use «пять вопросов» at the end of this file.
5. When all substeps are `done`, use `references/close.md`.

## First determine the mode

```
grep -n "Режим исполнения" .gigacode/data/migration/MIGRATION-MAP.md
```

| Profile row | Who edits project code | Your path through the substep |
|-----------------|------------------------|----------------------|
| `менеджер` or no row (default) | ONLY the executor agent. You do not edit code | `references/manager.md`. Do not execute `work.md` or `check.md` yourself; the executor uses them |
| `сам` | You | `references/work.md` -> `references/check.md` |

## Этот скилл разбит на части - read only the part you need

Do not read the whole skill at once. Less text in context means less is forgotten.
Open each file at the time specified in the table.

| When | What to read |
|-------|---------------|
| At chat start and after context compression | This SKILL.md, then `references/start.md` (Steps 1-2, migration unit batch) |
| Before EVERY substep and after context compression | `python3 .gigacode/skills/migration-step/scripts/unit.py recite M-<nnn>` - current substep, files, result, checkpoint, rules |
| Migration unit type `tech` | `references/tech-flow.md` - substep order, `разбор` substep, and substep additions |
| Migration unit type `markup` | `references/markup.md` - test markup, agent `pvatf-marker` |
| Mode `менеджер` (default): each substep | `references/manager.md` - the executor agent does the substep; you maintain the card, check, and commit |
| Mode `сам`: before each substep edit | `references/work.md` (Steps 3-5); substep rules in Step 5 item 1 |
| Mode `сам`: edits complete | `references/check.md` (Step 6: checks and «проверяющий» agent) |
| Checks passed | `references/close.md` (Step 7 - record and commit, Step 8 - summary) |
| You want to ask, do not know how, cannot find documentation, or are stuck | `references/stuck.md` («Если упёрся», «Таблица решений по умолчанию») |
| Substep or migration unit `review` | `references/review-subagent.md` |
| Framework documentation needed | `references/doc-subagent.md` (documentation agent) |
| Checks (matchers) in `core`, `usage`, `fix` | `references/matchers.md`, «Как писать проверку» and «Запрещённые приёмы» |

Do NOT read all of `references/code-rules.md`. The script writes the current substep rules to a file (`references/work.md`, Step 5, item 1).

**The scripts for this skill are in `.gigacode/skills/migration-step/scripts/`.** Copy and run the commands below as given.
Run them from the root of the project under migration, where `.gigacode/` exists. Python 3.8+ is required.
Use `python3 ...`; on Windows without `python3`, use `python ...` or `py -3 ...`.
If the script is not at this path because skills are installed elsewhere, find it once:
`find . ~/.gigacode -path "*migration-step/scripts/*.py" 2>/dev/null | head -3`. Substitute the directory found.
If a script fails, show the error in the chat. Do the same work manually with commands from this skill.
Do not skip a script silently.

## Цикл работы

```
Режим менеджер (по умолчанию):
Шаг 1-2 (start.md) -> для каждого подшага по порядку:
    пакет (recite, rules, документация) -> ИСПОЛНИТЕЛЬ правит код -> check -> проверяющий
    -> находки? ИСПОЛНИТЕЛЬ ещё раз -> чекпоинт -> коммит подшага      (manager.md)
-> чекпоинты юнита -> Шаг 7-8 (close.md) -> СТОП

Режим сам:
Шаг 1-2 (start.md) -> для каждого подшага по порядку:
    правила подшага -> Шаги 3-5 (work.md) -> Шаг 6 + проверяющий (check.md) -> коммит подшага
-> чекпоинты юнита -> Шаг 7-8 (close.md) -> СТОП
```

Подшаг - проверка - подшаг - проверка. Следующий подшаг не начинается, пока у текущего нет
строки `проверка: ...` и коммита.

## Правила исполнителя

Общие правила миграции - `references/core-rules.md`, прочитай в начале чата. Ниже - только
то, что касается исполнителя.

0. **Режим менеджера - ты не трогаешь код проекта.** Правишь только файлы в `.gigacode/`
   (карточка, карта, журнал). Файл вне `.gigacode/` не правишь никогда: ни «одну строку», ни
   импорт, ни исправление находки проверяющего или `unit.py check`, ни ошибку компиляции,
   ни «быстрее самому». Всё это - повторный запуск исполнителя с находками
   (`references/manager.md`, п.8). Перед КАЖДОЙ правкой файла спроси себя: путь начинается с
   `.gigacode/`? Нет -> стоп, это работа исполнителя. Код в твоём контексте копится и
   вытесняет правила - ради этого режим и существует.
1. **Правило подтверждения.** Каждое имя PVATF (класс, метод, аннотация, matcher, настройка,
   зависимость) сначала записано в «Таблицу подтверждений» карточки со ссылкой на запись
   конспекта. Нет строки - не пишешь. Даже при `cannot find symbol` ответ - в документации,
   не в `.jar`.
2. **Ты вопросов не задаёшь.** Хочется спросить -> `references/stuck.md`: решение по таблице
   или место с пометкой `решить человеку` во «Входящие», и дальше. Остановка - только когда
   работать физически нельзя (не компилируется после 3 попыток, нет MCP, чужие изменения в
   git). В разделе 6 карты вопрос с `ответ: -` -> СТОП на Шаге 1.
3. **Один чат - один юнит, целиком.** Юнит `tech` - все подшаги подряд в этом чате. Контекст
   сожмётся сам - тогда `unit.py recite` и продолжай с первого несделанного подшага.
   Несколько юнитов - только пачкой (`references/start.md`).
4. **Одна нить.** Только шаги «Что сделать» текущего подшага по порядку; вспомнил другое
   дело - строка во «Входящие» и назад к текущему шагу.
5. **Вид подшага задаёт границы.** `env` - только сборка и конфигурация; `core` - по
   `core_mode` (`new` - новое основание, старое не трогаешь; `in-place` - внутренности,
   публичные методы прежние); `usage` - шаги и тесты на фрейм; `cleanup` - только удаляешь;
   `fix` - только находки из карточки; `arch` - только шаги карточки; `markup` - только
   аннотации разметки (`references/markup.md`); `review` - по
   `references/review-subagent.md`.
6. **Образец - карта, а не старый код.** Блок `T-<tech>`, архитектурный план и конспект.
   Из старого берёшь только данные. Класс, которого нет в плане и в карточке, не создаёшь.
   Legacy удаляется под корень: без адаптеров и «для совместимости».
7. **Правила кода - только правила подшага** (`unit.py rules`, `references/work.md`, Шаг 5,
   п.1); механические ловит `unit.py check`. Самые частые ошибки: ответ превращают в DTO
   (`MR-41`), проверки - своими конструкциями вместо `.should(...)` с matchers (`MR-48`),
   лишние слои, делегаты и вложенные классы (`MR-49`), своё чтение настроек (`MR-47`).
8. **Каждый подшаг проверяет сабагент «проверяющий»** с чистым контекстом - до коммита
   (`references/check.md`, Шаг 6, п.9).
9. **Тесты - только точечно.** `env` и `core` режима `new` - только компиляция. Остальное -
   ОДИН показательный тест из карточки, `timeout 600`. Весь набор, модуль, класс - никогда.
10. **Данные подключения - только из `CONNECTIONS.md`.** Те же значения, что у проекта
    раньше, в файлах настроек фрейма; несколько стендов - разные ключи. Пустых значений,
    `TODO`, выдуманного нет.
11. **Создал - подключи.** У созданного класса есть вызывающие или подшаги, которые на него
    переводят (`references/check.md`, п.7).
12. **Сабагенты исполнителя:** «документация» и «примеры» - агенты `pvatf-docs` и
    `pvatf-examples` (`references/doc-subagent.md`), «проверяющий» - агент `pvatf-checker`
    (`references/check.md`), «ревью» (`references/review-subagent.md`) - только читают и
    отвечают. В режиме менеджера есть ещё «исполнитель подшага» - агент `pvatf-executor`
    (`references/manager.md`): он меняет файлы своего подшага и запускает сборку и тест, но
    карточку, карту и коммиты делаешь только ты. Юнит `markup` вместо него делает агент
    `pvatf-marker` (`references/markup.md`): он сам коммитит свои файлы, карточку и карту
    по-прежнему ведёшь ты. Агентов вызываешь по имени и передаёшь
    только задание (`references/core-rules.md`, правило 7). Все они ОБЯЗАТЕЛЬНЫ там, где скилл их
    называет (`references/core-rules.md`, правило 7).

## Если потерял нить

Признаки: делаешь то, чего нет в шагах карточки; начал второе дело, не закончив первое;
правишь файл не из карточки; не можешь назвать номер шага, который выполняешь; контекст
только что сжался и ты не помнишь, где был. Тогда остановись и:

(1) выполни `unit.py recite M-<nnn>` - он напечатает текущий подшаг, его файлы, итог и
чекпоинт; (2) выполни `git status --short`, чтобы увидеть, что уже изменено; (3) открой
файл из таблицы «Этот скилл разбит на части» для текущего момента и продолжи с первого
невыполненного шага. Не помогло - перечитай этот SKILL.md и карточку юнита. Карточка - источник истины, не чат. Начатое
постороннее дело верни как было (`git checkout -- <файл>`) и запиши строкой во «Входящие».

## Перед каждым коммитом подшага - пять вопросов

0. Перед подшагом запускался `unit.py recite`, а его вывод есть в чате?
1. Правила подшага получены `unit.py rules` и прочитаны, `unit.py check` - `находок 0`
   (последняя строка вывода переписана в «Сделано»)?
2. В «Сделано» есть строка `проверка: ...` от проверяющего?
3. Ни одного вопроса человеку, ни одного DTO ответа, ни одного пустого ключа настроек?
4. Режим менеджера: файлы проекта в этом подшаге правил только исполнитель, а ты - только
   файлы в `.gigacode/`?

Хоть один ответ «нет» -> не коммить, вернись к нужному шагу.

## Контракт «вход -> выход»

Вход: ID юнита (или пачка) от orchestrator. Выход: изменённые файлы только из карточки,
коммит на каждый подшаг, карточка с заполненными «Сделано» и статусом `done` / `blocked`,
строка юнита в разделе 4 карты, запись в «7. Журнал сессий». Итог в чате - по
`references/close.md`.

## Обработка ошибок

| Что случилось | Что делаешь |
|---------------|-------------|
| Скрипт скилла без компиляции и без MCP-вызова не закончил работу за 120 секунд | Прерви вызов, покажи вывод дословно, дальше не иди. Повторно не запускай |
| Скрипт упал с ошибкой | Покажи ошибку в чате и сделай то же самое командами вручную по описанию скилла |
| Компиляция или тест не проходят после 3 попыток | `references/stuck.md` |
| Сабагент не запустился | Ошибку - в чат и в журнал карты `сабагент не запустился: <ошибка>`; работу сабагента делаешь сам только в этом случае |
| Контекст сжался | «Если потерял нить» выше |

## Чек-лист проверки

- [ ] Для каждого подшага в чате есть вывод `unit.py recite`; для подшагов всех видов, кроме `разбор` и `review`, - ещё `unit.py rules` и `unit.py check` с `находок 0`.
- [ ] В «Сделано» каждого подшага - строка `проверка: ...` от проверяющего.
- [ ] Изменены только файлы из карточки (`unit.py check` - нет строк `ГРАНИЦЫ`).
- [ ] Чекпоинты юнита сошлись, статус юнита в карте совпадает со статусом карточки.

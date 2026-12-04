# Stage 5 agents: technology analysis, card author, card reviewer

This file is part of the `migration-map` skill. Open it in Stage 5 when you build a `tech` migration unit card.

By Stage 5, your context contains inventory, doc notes, and the matrix. A card written from memory can omit information.
Build the card from FILES. An agent with a clean context does each part:

```
5.1 разбор технологии   -> inventory/analysis-<tech>.md   (скрипт analyze.py)
5.2 заготовка + составитель -> units/M-<nnn>.md           (скрипт card.py new, потом сабагент заполняет)
5.3 card.py           -> механические находки            (скрипт)
5.4 проверяющий         -> смысловые находки               (сабагент сверяет карточку с разбором)
5.5 исправление         -> составитель правит по находкам   (не больше 2 кругов)
```

Process technologies one at a time, in passport order. Complete the full cycle 5.1-5.5 for each technology before the next one.
Steps 5.1 and 5.3 use scripts. Steps 5.2 (author) and 5.4 (reviewer) MUST each use a separate agent.
Only if the agent call returns an error, show the error in chat. Do not use this fallback because the call is slow or doing it yourself is easier.
Write `сабагент не запустился: <ошибка>` in the migration map log. Do this step yourself with the same prompts and templates.

---

## 5.1 Technology analysis - script

The analysis contains the code facts for the whole card: technology consumers, their actions, and counts of each check type.
The script reads the project files and writes `inventory/analysis-<tech>.md` from the template.
Do not open the project files for the analysis. Do not start an analysis agent.

Use these values:
- `--old` - the old technology library: packages from the `G` rows of the map (`io\.restassured`);
- `--core` - the old technology core classes: names from the `L` rows of the map, separated by `|`;
- `--frame` - calls to the framework service that bypass steps (names from the doc notes
  `doc-notes/<tech>.md`, which show how the framework gets the technology client); omit this option if there are none;
- `--steps` - step classes for this technology from the architecture plan (do not count these as consumers);
- `--other` - imports of other `migrate` technologies from the passport: `метка=regex;метка=regex`;
- at the end - source directories from the passport.

Command (timeout 120 seconds):
```
python3 .gigacode/skills/migration-map/scripts/analyze.py <tech> --old "<regex>" --core "<Класс|Класс>" --frame "<regex>" --steps "<Класс|Класс>" --other "<метка=regex;...>" <каталоги>
```
Example for `db`:
```
python3 .gigacode/skills/migration-map/scripts/analyze.py db --old "java\.sql|org\.postgresql" --core "DbConnectionPool|BaseDao|PaymentDao" --steps "DbSteps" --other "rest=io\.restassured;kafka=org\.apache\.kafka" src/test/java
```
- `ОК: ... · потребителей <n> ...` -> the script wrote the analysis. Continue to 5.2.
  Do not read the whole analysis file into the chat. The author and reviewer read it themselves.
- `НИЧЕГО: ...` (code 1) -> `--old` / `--core` did not match the code. Compare them with the `G` and `L` rows. Run the script again.
  If it returns `НИЧЕГО` a second time, write to the map log. The technology has no `tech` unit. Put a question in «Входящие».
- If «Не удалось» contains old core classes that the script did not find, check the name in the `L` row (`find . -name "<Класс>.java"`). Correct `--core`. Run the script again.

If a consumer uses another `migrate` technology that comes later (column «Другие технологии»), defer the file (Stage 5, «Файлы на несколько технологий»).
The file stays in the analysis. The author does not include it in the card.

---

## 5.2 Card author agent

The agent writes ONE file: the `tech` unit card. The agent follows the template and uses only the supplied files.
This is the only map agent that can write a file. The agent does not change project code.

**First create the draft with the script** (timeout 60 seconds):
```
python3 .gigacode/skills/migration-map/scripts/card.py new M-<nnn> <tech> --depends <M-nnn,M-nnn> --core-mode <new|in-place>
```
The script writes `units/M-<nnn>.md`: the header, `covers` (technology `G` and `L` rows), «Данные подключения» from `CONNECTIONS.md`, search commands, the consumer table from the analysis, and substep `S-01`.
If the script prints `ОК: заготовка ...`, start the author. The author fills the remaining `<...>` fields and writes the substeps.
If the script prints `ОШИБКА: ...`, follow its instructions. If there is no analysis, do 5.1. If there is no «Перенос в фрейм» table, do Stage 3 for this technology. Run the script again.

Use these values:
- unit number, `depends_on`, `core_mode`, step style, `scope` - from the map;
- paths to source files (the agent reads them).

**Prompt (copy exactly, replace `<...>`):**
```
Ты пишешь карточку юнита миграции одной технологии на фрейм PVATF. Меняешь ОДИН файл:
<абсолютный путь>/.gigacode/data/migration/units/M-<nnn>.md. В нём уже лежит заготовка:
шапка, «Данные подключения», команды поиска, таблица потребителей, подшаг S-01 - их не
переписывай, только заполни в них поля `<...>`. Больше ничего не создавай и
не меняй, код проекта не трогай, сборку не запускай. Всё, что пишешь, бери только из
файлов ниже - по памяти ничего не добавляй. Имена классов и методов фрейма - только из
конспекта.

Шаблон карточки и правила «Как писать подшаг» (прочитай целиком и выполни каждое):
<путь к скиллу>/references/tech-unit-template.md

Источники (прочитай):
- разбор технологии: <путь>/.gigacode/data/migration/inventory/analysis-<tech>.md
- целевая картина: блок `T-<tech>` в <путь>/.gigacode/data/migration/MIGRATION-MAP.md (раздел 2), строки `G` и `L` с технологией <tech>
- архитектурный план: строки технологии <tech> и разделы 1-2 в <путь>/.gigacode/data/migration/ARCHITECTURE.md
- конспект: <путь>/.gigacode/data/migration/doc-notes/<tech>.md и doc-notes/common.md
- подключения: раздел <tech> в <путь>/.gigacode/data/migration/CONNECTIONS.md
- отложенные в другую технологию файлы: <список; нет - "-">

Параметры юнита: id M-<nnn>; depends_on [<...>]; core_mode <new|in-place>; стиль шагов <steps|flow>; scope <full|core>.

Как строить:
1. Таблица «Потребители» карточки - из «Потребители» разбора, кроме отложенных файлов.
2. Подшаги по порядку видов из шаблона. `core`: первым - базовый слой технологии, если он
   есть в плане; методы классов шагов - действия из колонки «Действия» разбора, ни одного
   лишнего. `usage`: снизу вверх по колонке «Уровень», тесты последними; лимит - 3 файла и
   600 строк; каждый потребитель - ровно в одном `usage`.
3. В каждом `usage` - таблица «Критерии по файлам»: «Было» - числа из разбора по этому
   файлу (ассертов, разборов в объект, обращений к старому, DTO), «Должно стать» - с
   именами классов шагов и записями `D-<tech>-n` для каждого вида проверок файла.
4. `cleanup` - каждая строка `L` технологии; `review` - все файлы `core` и `usage`.
5. «Правила подшага» - строго по `references/substep-rules.md`: строка вида подшага плюс добавки, других номеров нет.

Верни ТОЛЬКО:
- Файл: <путь> - записан / не записан: <причина>
- Подшагов: <n> (разбор 1, env <n>, core <n>, usage <n>, cleanup <n>, review <n>)
- Полей `<...>` из шаблона осталось: <n; все заполнены - 0>
- Потребителей в разборе: <n>, в подшагах usage: <n>, отложено: <n>
- Чего не хватило в источниках: <что и где; нет - "нет">
```

If the agent cannot write files, add «Файл не пиши, верни текст карточки целиком» to the end of the prompt.
Save the whole answer to the file yourself, word for word. Do not change it.

---

## 5.3 Mechanical check - script

```
python3 .gigacode/skills/migration-map/scripts/card.py M-<nnn>
```

The script checks unfilled template fields `<...>` and files «нет в проекте», except files created by an earlier unit or substep.
It checks each substep's fields, empty words, file limits, «Правила подшага», and the `MR-48` command in `usage` checkpoints.
It checks consumer coverage (each consumer in exactly one `usage`) and «Критерии по файлам» in each `usage`.
It checks technology `L` rows, `D-<tech>-n` links to existing doc notes entries, «создал - подключи», and file line counts.
If the script prints `находок 0`, go to 5.4. If there are findings, collect them for 5.5.

---

## 5.4 Card reviewer agent

The agent checks meaning that the script cannot check.

**Prompt (copy exactly, replace `<...>`):**
```
Ты проверяешь карточку юнита миграции на фрейм PVATF. Только читаешь и находишь
нарушения: ничего не меняй. Свои правила не придумывай, вкусовые замечания не пиши.

Карточка: <путь>/.gigacode/data/migration/units/M-<nnn>.md
Разбор технологии: <путь>/.gigacode/data/migration/inventory/analysis-<tech>.md
Шаблон и правила «Как писать подшаг»: <путь к скиллу>/references/tech-unit-template.md
Конспект: <путь>/.gigacode/data/migration/doc-notes/<tech>.md

Проверь по пунктам:
К1. Каждое действие из колонки «Действия» разбора есть методом в подшагах `core`; в `core`
    нет методов, которых нет в разборе.
К2. В «Критериях по файлам» каждого `usage` числа «Было» совпадают с разбором по этому файлу.
К3. Для каждого вида проверок файла из разбора в «Должно стать» названа запись `D-<tech>-n`,
    и в конспекте эта запись про такой вид проверки.
К4. «Что сделать» каждого подшага - действия с именами файлов, классов, методов; по ним
    можно работать, ничего не додумывая.
К5. «Итоговый результат» - по строке на каждый файл подшага, проверяемый факт.
К6. «Чекпоинт» проверяет именно «Итоговый результат» этого подшага.
К7. `usage` идут снизу вверх по уровням из разбора, тесты последними.
К8. DTO ответа из разбора удаляются: метод возвращает валидируемый объект, вызывающие
    переходят на `.should(...)`.
К9. Нет шагов, которые правят или повторяют старое ядро («перевести RestHelper на PVATF»),
    делегатов, фасадов, вложенных классов, вспомогательных методов в тест-классах.

Верни РОВНО так:

## Находки
| Пункт | Подшаг | Что не так (1 строка) | Как исправить (1 строка) |
|-------|--------|-----------------------|--------------------------|
| К<n> | S-<nn> | <...> | <...> |

## Без находок
- <пункты без находок через запятую>
```

---

## 5.5 Correction

1. Collect the script findings (5.3) and reviewer findings (5.4) in one list.
2. If there are no findings, accept the card. Then add a row to section 4 of the map (Stage 5, «Для каждого юнита»).
3. If there are findings, start the author again. Use the same prompt and add «Карточка уже есть. Исправь в ней ТОЛЬКО эти находки, остальное не трогай:» and the list at the end. Then repeat 5.3 and 5.4.
4. Do not do more than two correction rounds. If findings remain after the second round, correct them yourself (usually 1-2 lines). Run 5.3 again. Write `M-<nnn>: карточка дописана вручную, находки: <коротко>` in the map log.

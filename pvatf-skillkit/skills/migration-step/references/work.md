# Work on the substep (unit): Steps 3-5

This is part of the `migration-step` skill. For the main rules and reading order, see `SKILL.md`.
«Если упёрся» and «Таблица решений по умолчанию» - `references/stuck.md`.

**Manager mode (default): use only Step 3 from this file (documentation before the executor starts, `references/manager.md`, п.2).** The executor agent `pvatf-executor` does Steps 4 and 5 in this mode (read project files and change code).

## Step 3 - Get the documentation (doc notes first, then agent)

**Unit of type `review` and `review` substep of a technology unit:** Do not do Steps 3, 4 and 5. Read `references/review-subagent.md` instead. Follow section «Порядок работы в юните `review`». Find the text of the `MR` rule for the finding by its number: `grep -n "MR-<n> ·" .gigacode/skills/migration-step/references/code-rules.md`. Read only that rule. Then do Step 6 (`references/check.md`, п.1, 2, 6, 8, 10) and Step 7 (`references/close.md`).

1. Read all of `references/doc-subagent.md`. It contains rules, the agent task and the record template.
2. The substep doc notes are already in `.gigacode/data/migration/tmp/docs-now.md`. `unit.py rules` puts them there (Step 5, п.1). If you have not run it, run it now. Read the whole file. Do not read the whole doc notes file.
3. Go through the steps in «Что сделать» of the card. For each step, ask: «каждое имя из PVATF, которое мне тут нужно написать (класс, аннотация, метод, зависимость, параметр конфигурации), есть в прочитанных записях?»
   - If yes, add the exact name and record ID to «Таблицу подтверждений» in the card.
   - If no, first run `notes.py find <tech> <слова>` with two sets of words. See `references/doc-subagent.md`, «Сначала конспект». The doc notes often already contain an answer from map construction or earlier substeps. If you find it, add it and its ID to «Таблицу подтверждений». If not, this is a question for the agent. List these questions with the `notes.py find` output for each one.
4. If there are questions, start agent `pvatf-docs` (use the task template, no more than 5 questions per run). Do NOT call `get_pv_at_doc` yourself. Phrase questions about an action («как
   <сделать то-то> в <технология>»), not an old class name.
5. Add the answers as new records to the technology doc notes IMMEDIATELY. Add their IDs to «Док-основание» and «Таблицу подтверждений» in the card.
6. If the answer is `найден частично` or `НЕТ В ДОКЕ`, ask again under the rules in `references/doc-subagent.md` (different wording). If the final answer is `НЕТ В ДОКЕ` for a question required for the step, go to «Если упёрся».
7. If the agent answers `MCP НЕДОСТУПЕН`, **СТОП**. Do not execute the unit without documentation. Keep status `in-progress`. Record the reason in «Где остановился».

## Step 4 - Read the unit files (only these files)

1. Read the files in table «Файлы юнита». Do not open other project files. Exception: 1-2 files that the card directly refers to as examples.
2. Count the tests and record «число тестов до» in the card:
   ```
   grep -cE "^\s*@Test\b" <файлы юнита>
   ```
3. **Representative test - run BEFORE changes.** Do this only if the card has a test. Skip this item for `env` and `core`-`new`: they have no test. Run with a 10-minute limit: `timeout 600 <команда из карточки>`. If `timeout` is unavailable, run the command as is. Stop it yourself if it runs for more than 10 minutes. If it exceeds the limit, do not run it again. It is not a fast test; see «Если упёрся».
   Run the command from section «Показательный
   тест» of the card. Record the result in «Проверки» (`зелёный` / `красный: <ошибка в 1 строку>` / `не запускается: <причина>`). This is the baseline. If it fails or does not start before your changes, do not fix it. Record the result and compare it after migration. If the card has `-` with a reason instead of a test, skip this item.
4. Map each location in the files to a card step and a row in «Таблицы подтверждений». If a location has no row, return to Step 3. If the documentation has no answer, go to «Если упёрся».

## Шаг 5 - Мигрируй

1. **Правила этого подшага (юнита) - только их.** Скрипт сам берёт номера из поля
   «Правила подшага» карточки (в обычном юните - «Правила юнита»; поле пустое - по виду
   подшага) и кладёт их текст в файл:
   ```
   python3 .gigacode/skills/migration-step/scripts/unit.py rules M-<nnn> S-<nn>
   ```
   Прочитай `.gigacode/data/migration/tmp/rules-now.md` целиком. Скрипт написал
   `ОШИБКА: не найдены в code-rules.md` - номер в карточке с ошибкой, поправь карточку и запусти снова. Весь
   `references/code-rules.md` не читай. Файл `rules-now.md` нужен ещё проверяющему (Шаг 6,
   п.9), его не удаляй и не коммить. В обычном юните (не `tech`) номер подшага не пиши.
2. Выполняй шаги «Что сделать» из карточки по порядку (юнит `fix` - строки таблицы
   «Находки (что исправить)» сверху вниз). После каждого шага карточки - одна
   строка в «Что сделано».
   **Куда класть код (архитектурный план).** Перед тем как создать файл или добавить метод:
   - файл с действием `создать` из карточки есть в разделе 3 плана -> создавай; пиши в него
     только то, что подходит под его «За что отвечает»;
   - нужен метод (новое действие, общий кусок логики) -> найди в разделах 3 и 5 плана класс
     с подходящей ответственностью и добавь метод туда. Такой же метод уже есть - вызови
     его, второй не пиши;
   - подходящего класса в плане нет -> можно создать ОДИН новый класс за юнит (в юните
     технологии - за подшаг): одна
     ответственность одним предложением, говорящее имя (не `Utils`/`Helper`/`Common`), есть
     кто его вызывает. Сразу допиши строку в раздел 5 плана «Добавлено по ходу миграции» и
     в «Что сделано» карточки. Нужен второй такой класс -> план неполный: создай
     и его, тоже допиши в раздел 5 плана, и добавь строку во «Входящие» `решить человеку:
     план неполный, добавлены классы <...>`;
   - код не подходит под ответственность класса, в который его хочется дописать, -> не
     дописывай «заодно»: действуй по предыдущим пунктам.
3. **Проверки - на matchers фрейма.** Прочитай `references/matchers.md` - там объяснено, как
   устроены проверки во фрейме, и какими словами спрашивать документацию про нужный matcher.
   Выпиши все РАЗНЫЕ виды проверок из файлов юнита, по каждому виду, которого ещё нет в
   конспекте, задай вопрос сабагенту документации (Шаг 3). В `usage`-юните каждую старую проверку (`Assertions`,
   `assertEquals`, `assertThat`, свой assert-класс, свою обёртку над ответом, ручной разбор
   JSON ради сравнения) заменяй на matcher/condition фрейма. Проверяется
   то же самое, что и раньше (`MR-9`, `MR-11`), меняется только способ. **Не меняй ассерт механически:** если проверяемое значение достали руками из ответа,
   строки БД или сообщения (геттер DTO, `jsonPath().get`, свой check-метод), пройди
   цепочку назад и перепиши её целиком - метод возвращает валидируемый объект, проверка
   через `.should(...)`, лишние DTO и check-методы удаляются (`MR-41`, «разбери всю
   цепочку»). Нужного matcher нет в
   конспекте -> вопрос сабагенту документации (Шаг 3); в документации его нет -> см. «Если
   упёрся».
4. Пиши только то, что подтверждено таблицей. Старый код заменяй, а не оставляй
   закомментированным. Старые комментарии, которые описывали прежнюю реализацию, удаляй
   вместе с ней.
5. **Удали legacy юнита.** Пройди раздел карточки «Legacy под удаление в этом юните». Перед
   удалением каждого класса/пакета проверь, что ссылок на него не осталось:
   ```
   grep -rln "<ИмяКласса>" --include=*.java --include=*.kt --include=*.xml --include=*.properties --include=*.yml --include=*.yaml . | grep -v "/target/\|/build/"
   ```
   - пусто (или только сам удаляемый файл) -> удаляй (`git rm <файл>`);
   - ссылки есть в файлах этого юнита -> сначала доделай миграцию этих мест;
   - ссылки есть в файлах ВНЕ юнита -> НЕ удаляй и не правь чужие файлы; запиши во
     «Входящие» карты, кто ещё ссылается. В `cleanup` - см. «Если упёрся», строка про legacy.
   Зависимость/плагин из сборки удаляй так же: сначала убедись grep-ом, что импортов её
   пакетов в проекте нет. Удаляй её ИЗ ВСЕХ мест сборки сразу, а не только из модуля:
   ```
   grep -rn "<artifactId или имя библиотеки>" --include=pom.xml --include=*.gradle --include=*.kts --include=*.toml --include=gradle.properties .
   ```
   Maven: `<dependency>`/`<plugin>` в модулях, `<dependencyManagement>`/`<pluginManagement>`
   в родителе, свойство версии в `<properties>`, `<exclusions>` ради неё. Gradle: блоки
   `dependencies`/`plugins`, строки в `gradle/libs.versions.toml` (`[versions]`,
   `[libraries]`, `[bundles]`, `[plugins]`), `gradle.properties`, `buildSrc/`. Место есть в
   выводе grep, но его нет в карточке - это тот же случай, что «лишний файл» в «Если упёрся»:
   правка механическая, допиши файл в карточку с пометкой `добавлен по ходу`.
6. Если после твоих правок в проекте стал никому не нужен старый класс, которого НЕТ в
   карточке (grep показывает ноль ссылок), - удали его тоже и допиши в карточку с пометкой
   `удалён - больше не используется`. Это единственное разрешённое расширение списка файлов.
7. Не переформатируй строки, которые не меняешь. Не переименовывай и не переноси классы,
   если этого нет в шагах карточки.

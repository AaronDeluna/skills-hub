# Stage 2 - Project passport and inventory

This is part of the `migration-map` skill. For common rules, see `references/core-rules.md`. For map rules and the stage order, see `SKILL.md`.

Read `references/inventory-guide.md` and follow it. Obtain the results below.

0. **Project technologies** (table in the passport). First read `references/frame-topics.md`. It lists framework documentation sections with technology labels (`rest`, `kafka`, `db`, `openshift` ...). Then use one of these branches:
   - **Branch A - the user named the technologies** in the request or through the orchestrator. Use the list as given. Do NOT start the technology agent. Write `от пользователя` in the «Откуда» column.
   - **Branch B - no technologies were named:** Start the project technology agent per `references/inventory-subagents.md` (section 2). Use the prompt verbatim. Write its report as given to `.gigacode/data/migration/inventory/technologies.md`. Take the technology list from the report. Write `сабагент` in the «Откуда» column. Do not search the project for technologies yourself.

   For each technology, complete a row in the «Технологии проекта» table in the passport:
   - **Метка** - take it from `frame-topics.md`. If the technology is absent from the list, create a label in Latin letters (for example, `otel`, `db-oracle`). Use this label everywhere after this. Use `common` for general items that do not concern one technology.
   - **Раздел документации** - the section name from `frame-topics.md` or `нет в списке`.
   - **Решение** - use `migrate` for now. Stage 3 sets the final decision. If the documentation does not cover the technology, use `keep` (map rule 4).
   - **Порядок** - the number that sets the migration order for technologies (map rule 6). If the user named an order, use it. Otherwise use the order below. Skip items that are absent from the project:
     1) `rest`; 2) `db`, `datasource`; 3) `kafka`; 4) `graphql`, `websocket`; 5) `grpc`;
     6) other framework services (`sbermock`, `sessions`, `audit`, `opensearch`, `metrics`,
     `journals` and others); 7) `ui-selenide`, `ui-playwright`, `appium-android`,
     `appium-ios`; 8) `openshift`, `testcontainers` last.
1. **Passport** (section 1 of the map): Record the build system and runner (wrapper or system), modules, languages, and test framework. Identify the test framework from `@Test` imports, not dependencies. Record the main branch, compile and test commands, and whether tests can run locally or need a test stand. Record the code style/checkstyle and the branch and commit conventions.
   **Execution mode** (passport row): `менеджер` is the default. A separate executor agent with clean context does each substep. The main chat maintains the card, checks, and commits. Use `сам` only if the user asked for it («подшаги делай сам», «без сабагентов»). If GigaCode agents cannot change files, the executor changes the mode at the first substep. Do not check this here.
   **Java version - mandatory.** The framework requires Java 17 or higher. Find the version set in the build and ALL places where it is set. Write them in the passport:
   ```
   grep -rnE "maven\.compiler\.(source|target|release)|<java\.version>|<source>|<target>|<release>|sourceCompatibility|targetCompatibility|languageVersion|jvmTarget|JavaVersion\." --include=pom.xml --include=*.gradle --include=*.kts --include=gradle.properties .
   java -version 2>&1 | head -1
   ```
   - If the build version is 17 or higher, write `Java <n> - менять не надо`.
   - If the version is below 17 (8, 11 ...), write `Java <n> -> нужно 17` and list the locations. In Stage 5, this becomes the FIRST migration unit in the map (see phase 1). This is mandatory. Do not ask the user.
   - If the locally installed JDK (`java -version`) is below 17, add a question to the user in section 6: «нужен JDK 17, сейчас установлен <n>». The project cannot compile without it.
   **Step style - `flow` or `steps` (passport row «Стиль шагов»).** The framework has FlowRunner. A test uses a chain of named steps. Actions and checks are in a flow class. This is the recommended method for ИФТ tests and tests already written as steps. Decide as follows. Do not ask the user:
   - If the user specified how to write («через FlowRunner», «без флоу»), follow that instruction.
   - Otherwise, calculate:
     ```
     grep -rliE "ифт|[^a-z]ift[^a-z]" --include=*.properties --include=*.yml --include=*.yaml --include=pom.xml --include=*.gradle --include=*.md --include=Jenkinsfile . | grep -v "/target/\|/build/\|\.gigacode" | head
     grep -rlE "@Step|Allure\.step\(|[^A-Za-z]step\(\"|// *(Шаг|Step|шаг) *[0-9]" --include=*.java --include=*.kt <каталог тестов> | wc -l
     grep -rl "@Test" --include=*.java --include=*.kt <каталог тестов> | wc -l
     ```
     первая команда что-то нашла (стенд, профиль, тег или описание ИФТ) -> `flow`;
     файлов с шагами (вторая команда) не меньше трети от числа тест-классов (третья) ->
     `flow`; иначе -> `steps` (обычные классы шагов);
   - `scope: core` -> пиши `steps`: тесты и шаги в этом режиме не меняются.
   Стиль `flow` -> запусти сабагента документации (технология `common`) с вопросом:
   «FlowRunner: как создать класс-флоу (интерфейс Flow), как описать шаги теста через step
   и запустить, как передавать данные между шагами (поле класса-флоу, Stash), пример теста и
   класса-флоу». Ответ - запись `D-common-7`. Второй вопрос: «Какие готовые интерфейсы
   технологий можно подключить к классу-флоу (RestFlow, DataBaseFlow и другие), какие
   готовые шаги и методы они дают (DatabaseSteps, выполнение запроса из шаблона SQL -
   SqlTemplates), как сделать свой подключаемый интерфейс флоу». Ответ - запись
   `D-common-8`. Документация не
   ответила -> лестница источников (в проекте-примере смотри пакет с классами `*Flow`).
   **Spring - строка паспорта «Spring».** Проверь, есть ли в проекте Spring:
   ```
   grep -rlE "org\.springframework" --include=pom.xml --include=*.gradle --include=*.kts . | grep -v "/target/\|/build/" | head
   grep -rlE "@SpringBootTest|@ContextConfiguration|@Autowired|@Component|@Configuration|SpringExtension" --include=*.java --include=*.kt <каталог тестов> | wc -l
   ```
   Первая команда ничего не вывела и вторая вывела `0` -> `Spring: нет`. Что-то нашлось -> это ВСЕГДА вопрос человеку в
   раздел 6 (фильтр вопросов к нему не применяется - решение меняет всю карту). Текст:
   «В проекте используется Spring (<где: зависимости, n классов с аннотациями>). Как
   поступаем?», варианты:
   1) убрать Spring полностью: тесты на JUnit 5 и фрейме, без контекста Spring
      (рекомендуем - проще и меньше кода);
   2) оставить Spring: фрейм подключается к проекту на Spring через свой стартер.
   Пока ответа нет - в паспорте `Spring: есть, ждём ответа`. После ответа:
   - **«оставить»** -> `Spring: оставить`. Запусти сабагента документации (технология
     `common`) с вопросом: «Как подключить фрейм к проекту на Spring: стартер, зависимости,
     конфигурация, как тесты и шаги получают сервисы фрейма в Spring-контексте». Ответ -
     запись `D-common-9`. Новый код пишется по ней; Spring-аннотации, которые нужны по
     документации, остаются;
   - **«убрать»** -> `Spring: убрать`. Spring - отдельная технология с меткой `spring`,
     решение `migrate`, Порядок - ПОСЛЕДНИЙ среди технологий. Её юнит удаляет контекст
     Spring из тестов (`@SpringBootTest`, `@Autowired`, `@Component`, классы
     `@Configuration`, `SpringExtension`), Spring-зависимости и Spring-конфиги; тесты
     остаются на JUnit 5 с аннотациями фрейма. В юнитах других технологий новый код
     пишется уже БЕЗ Spring (без `@Component` и `@Autowired`), старые бины доживают до
     юнита `spring`.
1а. **Реестр подключений - файл `CONNECTIONS.md` (обязательно).** Проект рабочий: его
   тесты запускаются, значит все адреса, порты, логины, пароли, токены, clientId и
   clientSecret, сертификаты и пароли к ним, топики, группы, схемы БД, namespace и
   кластеры OpenShift, адреса заглушек Сбермок в нём уже есть. Собери их сейчас в
   `.gigacode/data/migration/CONNECTIONS.md` (шаблон - `references/map-template.md`,
   раздел «Шаблон CONNECTIONS.md»). Ни ты, ни исполнитель потом не спрашиваете у человека
   то, что есть в проекте. Делай по пунктам, ни один не пропускай:
   1) Файлы настроек:
      ```
      find . -type f \( -name "*.properties" -o -name "*.yml" -o -name "*.yaml" -o -name "*.conf" -o -name "*.cfg" -o -name "*.ini" -o -name "*.env" -o -name ".env*" -o -iname "*config*.json" -o -iname "*config*.xml" -o -iname "*settings*.json" \) -not -path "*/target/*" -not -path "*/build/*" -not -path "*/.git/*" -not -path "*/.gigacode/*" -not -path "*/.idea/*" -not -name "gradle-wrapper.properties"
      find . -type f \( -name "Jenkinsfile*" -o -name ".gitlab-ci.yml" -o -name "docker-compose*.yml" -o -name "*.groovy" \) -not -path "*/target/*" -not -path "*/build/*" -not -path "*/.git/*"
      ```
   2) Сертификаты и хранилища ключей:
      ```
      find . -type f \( -name "*.jks" -o -name "*.p12" -o -name "*.pfx" -o -name "*.pem" -o -name "*.crt" -o -name "*.cer" -o -name "*.key" -o -name "*.keystore" -o -name "*.truststore" \) -not -path "*/target/*" -not -path "*/build/*" -not -path "*/.git/*"
      ```
      Для каждого файла - кто его подключает и где пароль к нему:
      `grep -rn "<имя файла>" --include=*.java --include=*.kt --include=*.properties --include=*.yml --include=*.yaml --include=pom.xml --include=*.gradle* . | grep -v "/target/\|/build/"`.
   3) Что задаётся снаружи - переменные окружения, системные свойства, профили сборки:
      ```
      grep -rhoE "System\.(getenv|getProperty)\(\"[^\"]+\"|@Value\(\"[^\"]+\"|\$\{[A-Za-z0-9_.-]+\}" --include=*.java --include=*.kt --include=*.properties --include=*.yml --include=*.yaml --include=pom.xml --include=*.gradle --include=*.kts . | sort -u | head -80
      grep -nE "<profile>|<id>|<systemPropertyVariables>|<environmentVariables>|<argLine>|systemProperty|environment\(|jvmArgs" pom.xml */pom.xml build.gradle* */build.gradle* 2>/dev/null | head -60
      ```
      Для каждого имени - где ему дают значение:
      `grep -rn "<ИМЯ>" --include=Jenkinsfile* --include=*.yml --include=*.yaml --include=pom.xml --include=*.gradle* --include=*.md --include=*.properties . | grep -v "/target/\|/build/\|\.gigacode"`.
   4) Адреса и учётные данные, зашитые прямо в код:
      ```
      grep -rnE "\"(https?|wss?|jdbc:[a-z0-9]+)://[^\"]+\"|\"[a-z0-9.-]+\.[a-z]{2,}:[0-9]{2,5}\"|(password|passwd|pass|token|secret|clientId|client_id|login|username|user)[A-Za-z]* *= *\"[^\"]+\"" --include=*.java --include=*.kt <каталоги исходников> | head -60
      ```
   5) **Прочитай ЦЕЛИКОМ каждый файл из пункта 1.** Файл длиннее 300 строк - не целиком, а
      `grep -nE "host|url|uri|port|server|broker|bootstrap|topic|group|jdbc|schema|user|login|pass|token|secret|client|cert|ssl|tls|keystore|truststore|sasl|jaas|namespace|cluster|openshift|mock|stub|alias" <файл>`.
      Файл оказался тестовыми данными (тела запросов, ожидаемые ответы) - в «Откуда
      собрано» пометь `данные, не подключение` и дальше не разбирай.
   6) Отнеси каждый ключ к технологии - по имени ключа, имени файла и по тому, кто его
      читает: `grep -rn "<ключ>" --include=*.java --include=*.kt <каталоги исходников> | head -5`.
      Подсказка по словам:

      | Технология | Слова в ключах, файлах и классах |
      |------------|----------------------------------|
      | `kafka` | kafka, bootstrap, broker, topic, group.id, consumer, producer, security.protocol, sasl, jaas, ssl |
      | `db` | jdbc, datasource, db, database, schema, driver; user и password рядом с jdbc |
      | `rest` | base.url, baseUri, api, host, endpoint, clientId, clientSecret, token, oauth, auth; ssl рядом с http |
      | `sbermock` | sbermock, mock, stub |
      | `openshift` | openshift, ocp, k8s, kubernetes, namespace, cluster, project; token рядом с api |

      Ключ подходит нескольким технологиям - запиши в каждую. Ни одной - раздел `common`.
   7) Запиши всё в `CONNECTIONS.md` по шаблону. Значение пиши ровно так, как в проекте:
      ссылку `${VAR}` - ссылкой, пароль - как записан. Значение приходит снаружи (CI,
      параметр запуска) - в колонке «Значение» пиши `снаружи: <имя переменной>` и где оно
      задаётся. Несколько стендов - строка на каждый стенд.
   Ворота: в `CONNECTIONS.md` есть раздел на КАЖДУЮ технологию из таблицы «Технологии
   проекта»; технологии, которой подключение не нужно, - одна строка `подключение не нужно -
   <почему>`. Раздел технологии пуст, а в проекте она есть - ты плохо искал: проект ею
   пользуется, значит, куда-то подключается. Повтори пункты 4-6 со словами из имени
   технологии и из имён её классов (`KafkaConfig`, `DbClient` ...) и прочитай эти классы.
1б. **Разметка тестов - строка паспорта «Разметка».** После миграции тесты размечаются
   аннотациями allure-annotations (юнит `markup`, Этап 5). Значения для неё собираются
   сейчас, в начале карты: после утверждения карты вопросов нет. Прочитай
   `references/markup-rules.md` (ищи только в проекте - раздел 0 правил: без `~/.m2`,
   .jar, проекта фреймворка и других папок компьютера) и сделай по порядку:
   1) `scope: core` -> в паспорт `Разметка: не нужна - scope core`, дальше не иди;
   2) первым делом - зависимость и версия: дерево зависимостей, команда «Зависимость и
      версия» из раздела 5 правил. По файлам сборки зависимость не ищи - только дерево.
      Есть -> `версия: есть в сборке <версия>`; нет -> `версия: 2.0.2`, юнит разметки
      подключит её с нуля. Команда упала -> `версия: не определена - дерево зависимостей не
      построилось`, вопрос `upgrade` не задавай: агент разметки построит дерево ещё раз
      перед правками. В .jar, `~/.m2` и интернет за версией не ходи.
      Мажорная версия (число до первой точки) 0 или 1 -> разметить по правилам можно только
      после подъёма до 2.x: в п.5 первым идёт вопрос `upgrade` (раздел 2б правил, п.2);
   3) выполни остальные команды проверки из раздела 5 правил, включая ключи в
      аннотациях тест-методов (`@DisplayName`, `@Zephyr` и другие, раздел 2а правил). Каждый тест-класс уже размечен набором агента из раздела 1 правил
      (сам или через базовый класс; `@Team` не считается - раздел 1 правил) и ключей тест-кейсов для `@TmsLink` (раздел 2а правил) нет ->
      `Разметка: не нужна - проект размечен`, дальше не иди;
   4) по каждому ключу из раздела 4 правил (`teams`, `team`, `fos`, `system`, `model`,
      `stage`, `regress`, `story`) поищи значение в проекте: аннотации, настройки, README, Jenkinsfile
      (`grep -rniE "CI[0-9]+|@Team|team|testops|zephyr|allure" --include='*.md' --include='*.properties' --include='*.yml' --include='Jenkinsfile*' . | grep -v "/target/\|/build/\|\.gigacode" | head`).
      Нашёл -> пиши в паспорт с пометкой `из проекта: <файл>`. КЭ (`system`) - только по
      подразделу «КЭ» раздела 4 правил: все КЭ по `CI[0-9]+`, принадлежность тест-классам.
      Команда и ФОС (`teams`, `team`, `fos`) - только по подразделу «Команда и ФОС» раздела 4
      правил: `@Team("<команда> (<ФОС>)")` и при одной команде, и при нескольких (у каждой свой
      ФОС); ФОС из поиска сам не выбирай - он идёт в вопрос;
   5) ключи без значения - вопросы человеку. Фильтр вопросов к ним не применяется: эти
      значения есть только у человека. Задай их **прямо сейчас, по одному**, строго по
      «Опроснику» раздела 4 правил: сначала список всех ключей, первым из вопросов о значениях -
      `teams` (одна команда или несколько), потом `team` (и `fos`, если команда одна), потом КЭ и дальше по
      таблице. Обычным сообщением, ровно текстом из колонки «Вопрос» -
      без своих пояснений и вариантов (раздел 4 правил, «Как задавать»). Перед первым
      вопросом скажи:
      «Для разметки тестов нужны значения, которых нет в проекте. Задам несколько вопросов
      по одному». Каждый вопрос до ответа запиши в раздел 6 карты:
      ```
      - Q-<n> · <вопрос из раздела 4 правил> · относится к: разметка:<ключ>
        - Где это в проекте: <каталог тестов> - <аннотации нет ни в одном тест-классе / какие классы без неё>
        - Варианты ответа: <из колонки «Ответ»>
        - ответ: -
      ```
      Человек ответил -> впиши `ответ: <значение>` и значение в строку паспорта, задай
      следующий. `upgrade`: `да` -> `версия: поднять <версия> -> 2.0.2`; `нет` -> паспорт
      `Разметка: не делается - allure-annotations <версия>, поднять до 2.x отказались`,
      человеку - «Разметить тесты по правилам не получится: в проекте allure-annotations
      <версия>, а нужна 2.x. Миграция продолжится без разметки», остальные вопросы разметки
      не задавай. Ответ на `model` убирает вопросы, которые нужны только при другом ответе
      (`regress` и `story` - только для `testops`). Ответ `несколько` на `teams` -> `team`
      вторым текстом (какие команды, ФОС каждой и чьи тесты), `fos` отдельно не задаётся, в паспорт
      `team: <команда> (<ФОС>) - <тесты>; ...` - ФОС у каждой команды в круглых скобках. Ответ `одна` -> `team` и `fos`, в паспорт одним
      значением `team: <команда> (<ФОС>)` - ФОС обязательно в круглых скобках. Человек не ответил - вопрос остаётся с
      `ответ: -`, его закроют ворота перед Этапом 5.
      Последние вопросы заданы -> сверка «Опросника» (раздел 4 правил): в строке «Разметка»
      паспорта есть `team`, `system`, `model`, `stage`, а при `model: testops` ещё `regress`, `story`. Ключа нет ->
      задай его вопрос сейчас, до пункта 2;
2. **Инвентаризация по модулям - через сабагентов (обязательно).** Запусти сабагентов
   инвентаризации по `references/inventory-subagents.md` (раздел 1): число = `min(3, число модулей)`,
   промпт дословно. Каждый вернувшийся шаблон запиши в
   `.gigacode/data/migration/inventory/<модуль>.md`. Ворота: файл есть на КАЖДЫЙ модуль.
3. В раздел 1 карты впиши сводную таблицу модулей (модуль - файлов - строк - чем написан).

**Размер проекта - скриптом.** Сам размер не оцениваешь. Запусти (таймаут 120 секунд):
```
python3 .gigacode/skills/migration-map/scripts/map.py size
```
Первую строку вывода (`Размер: большой (...)` или `Размер: обычный (...)`) впиши в паспорт
как есть. Проект большой (больше 150 файлов, или 10 000 строк, или 5 модулей) -> после
Этапов 2, 3 и 4 чат заканчивается; об этом скажет `map.py done` строкой `СТОП`.
Нельзя: посчитать строки и решить «20 249 строк - это обычный». Нужно: строка из `map.py size`.

**Закрытие этапа - скриптом** (таймаут 60 секунд):
```
python3 .gigacode/skills/migration-map/scripts/map.py done 2
```
- Код 0, строка `ОК: Этап 2 отмечен` -> этап закрыт. Есть строка `СТОП` -> скажи
  пользователю текст из неё и закончи чат: следующий этап - в новом чате.
- Код 1 -> скрипт перечислил, чего не хватает. Доделай каждый пункт и запусти снова.
Нельзя: поставить `[x]` и `map_stage` правкой карты. Нужно: `map.py done 2` - он сам
отмечает этап, только когда ворота пройдены.


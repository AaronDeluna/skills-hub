# Stage 3 - Matrix «как сейчас -> как в PVATF» (map section 2)

This is part of the `migration-map` skill. See `references/core-rules.md` for general rules.
See `SKILL.md` for map rules and the order of stages.

This is the core of the map. Use each usage pattern from the inventory: the old framework, custom wrappers,
and methods to write tests, steps, pages, API calls, configurations, and reports.

1. Follow the technology list in the passport. Process ONE technology at a time.
   For each technology, run the documentation agent twice, in sequence (`references/subagents.md`, section 1).
   Put «Якорь технологии» from `references/frame-topics.md` in the Run A prompt.
   The agent starts with a query for the service name (`RestService`, `DatabaseService`, `KafkaService` ...).
   It returns a dictionary of documentation keywords. `notes.py merge` writes it as the second line of the doc notes («Ключевые слова: ...»).
   Use THESE words for Run B questions: the class and method names from this line.
   Put the dictionary in the prompt. The runs are:
   - **Run A - how the module works.** Use EXACTLY these questions. Substitute the technology:
     1. Which framework module handles <технология>, and what can it do?
     2. Which dependencies and plugins does <технология> need?
     3. How do you set up and configure <технология>: configuration files, parameters, and connection to the test stand?
     4. How do you perform the main actions with <технология> (<действия, которые делает проект:
        напр. отправить запрос и разобрать ответ>): classes, methods, and an example?
     5. What does a test or step with <технология> on the framework look like? Give an example.
   - **Run B - replacements for what the project has.** Ask one question for each usage pattern of this technology in the inventory.
     Ask about the ACTION, not the old class name: «как <что делает старый код>».
     If there are more than 5 questions, use multiple runs.
   Immediately after each run, run `notes.py merge <tech> migration/doc-notes "этап 3"`.
   See `references/subagents.md`, section 1, for the order.
   The script writes entries `D-<tech>-<n>` to `.gigacode/data/migration/doc-notes/<технология>.md`.
   Do not edit the doc notes. If the status is `найден
   частично` or `НЕТ В ДОКЕ`, follow «Сначала конспект, потом сабагент». Ask again with different words.
   - **The first Run B questions are always about checks.** Read `references/matchers.md`.
     Ask questions according to it: (1) «Какой объект возвращает <операция технологии> и как у
     него вызвать проверку через .should()?».
     (2) Ask one question for each TYPE of check the project uses for this technology.
     Examples are response code, JSON field, row count, cell value, and topic message.
     Include the matcher class name from the keyword table. The answers replace old assertions and response DTOs (map rule 5).
   - **The documentation is silent about the whole technology.** If Run A question 1 ends with `НЕТ В ДОКЕ`, use `keep` (map rule 4).
     Use 8 phrasings; see `references/subagents.md`. In «Технологии проекта», write `keep` and the reason.
     Add the technology to «Остаётся как есть» in section 2. Do not do Run B.
     Do not write `G` or `L` rows for it. Do not create a question for the user.
     Run `map.py tech-done <метка>`. The script adds the label to map section 0.
     Continue with the next technology.
   - **The documentation is silent about PART of the technology.** For example, it covers `db`, but not Oracle.
     Add a separate row for this part in «Технологии проекта» (label `db-oracle`, decision `keep`).
     Migrate the rest.
2. Write a `G-<n>` row in map section 2: technology -> current state -> location and quantity -> replacement in PVATF -> documentation basis -> example project file.
   Use the passport label for the technology. Use the same label for all items of one technology.
   Give modules and file count for location and quantity. Use the **exact** names from the documentation for the replacement.
   Use `D-<tech>-<n>` for the documentation basis.
3. If the documentation does not identify a replacement or fully describe the process, first check «Документация молчит» below the DTO table.
   This includes unclear calls or additional configuration. If a row applies, use its decision. Do not create a question.
   If no row applies, follow the sources ladder in `references/sources-ladder.md`, section 4.
   Check framework sources, then the example project; the passport has their paths.
   Then put a question with options for the user in map section 6.
   Until there is an answer, put `НЕТ В ДОКЕ` in the replacement column. Do not select a replacement yourself.
4. Mark items already implemented on PVATF according to the documentation as `уже PVATF`. Do not migrate them.
5. **Legacy под удаление.** For each technology, write `L-<n>` rows in «Legacy под удаление» in map section 2.
   Include all old items that must disappear COMPLETELY after migration of the technology to PVATF:
   custom classes and wrappers, including wrappers for RestAssured, JDBC, and the Kafka client;
   base classes, utilities, helpers, custom assertion classes and assertions, comparators, and JSON parsers;
   custom filters, interceptors, and utilities for request and response logs (the framework logs calls itself, `MR-43`);
   all old project logs (see below), custom settings read code, and old connection settings files (see below);
   old packages, build dependencies and plugins, configurations, and resources.
   Do not write `L` rows for technologies with the decision `keep`.
   **Connection settings - the framework reads them.** The framework reads its own settings files and configures services (`MR-47`).
   For each technology, do the following. (a) In `CONNECTIONS.md`, fill in «Перенос в фрейм» in the technology section.
   List the files and keys the framework needs, from the answer to Run A question 3.
   For each key, give its value from «Сейчас в проекте».
   Transfer values as data to framework properties, where and as specified in the doc notes.
   Do not repeat the old project substitution method: profiles, `-D`, filtering, or file selection in code.
   That method was only necessary to find the values.
   If there are multiple test stands, the framework uses different property keys for them, as in the doc notes.
   Use separate keys for each test stand's values. Select the test stand as described in the documentation.
   If the table has no value for a framework key:
   1) Repeat the search in step 1a, points 4-6, with the key's words. Inspect the history:
      `git log --all -p -S "<слово>" -- '*.properties' '*.yml' '*.yaml' | head -60`;
   2) If you find it, add it to both tables.
   3) If you do not find it and the key is optional or has a default value in the doc notes,
      write `<ключ> - необязательный / по умолчанию <...>, D-...` in «Чего фрейму не хватает».
   4) If you do not find it, the key is mandatory, and the project uses its function, the value comes from outside.
      Find how it comes in (step 1a, point 3). Write `снаружи: <имя>`.
   5) If the project does not use its function, the key is not needed (question filter, check 3).
   Ask the user only if a mandatory value is still missing after points 1-5 and the project explicitly uses it.
   The question must also pass «Фильтр вопросов».
   (b) Create `L` rows for old code that reads settings and builds connections, and for old settings files.
   Find them:
   ```
   grep -rlE "ConfigFactory\.create|new Properties\(\)|ResourceBundle\.getBundle|System\.(getProperty|getenv)\(|@Value\(" --include=*.java --include=*.kt <src>
   find <src> -name "*Config*.java" -o -name "*Propert*.java" -o -name "*Settings*.java" | head -40
   ```
   Перенос значений в файлы настроек фрейма - в подшаге `env` технологии (фаза 2); удаление
   старого кода чтения и старых файлов - в её `cleanup`.
   **Свои конфигурационные классы** (`DbConfig`, `KafkaConfig`, `ApiConfig`, класс с
   хостами) после миграции не нужны - их работу делает фрейм. Каждый такой класс - строка
   `L`: обслуживает одну технологию -> удаляется в её `cleanup`; общий на несколько
   технологий -> в `cleanup` каждой технологии шаг «убрать из <Класс> поля и методы
   <технология>», а строка `L` на сам класс - в юните последней из них. Классы
   конфигурации фрейма (`*EnvironmentConfiguration`, `*ServiceConfiguration`) в `L` не
   попадают.
   **Логирование - всегда в `L`, технология `common`.** На фрейме логирование - это один
   файл `simplelogger.properties` в ресурсах тестов (простой логгер SLF4J), остальное не
   нужно. Найди и заведи строки `L` на всё старое:
   ```
   find . \( -name "logback*.xml" -o -name "log4j*.xml" -o -name "log4j*.properties" -o -name "logging.properties" \) -not -path "*/target/*" -not -path "*/build/*"
   grep -rnE "logback|log4j|slf4j-(log4j12|reload4j|jdk14)|jul-to-slf4j|jcl-over-slf4j" --include=pom.xml --include=*.gradle --include=*.gradle.kts --include=*.toml .
   grep -rlE "import (org\.apache\.logging\.log4j|org\.apache\.log4j|java\.util\.logging|ch\.qos\.logback)" --include=*.java --include=*.kt <src>
   ```
   Конфигурации и зависимости логгеров - строки `L` вида «конфиг» и «зависимость»; свои
   аппендеры, фильтры, форматтеры - вида «класс». Файлы из третьей команды (код пользуется
   не SLF4J, а другим логгером) впиши в подшаги `usage` их технологий с шагом «убрать ручное
   логирование запросов и ответов; оставшиеся сообщения перевести на `org.slf4j.Logger`».
   **Файл `simplelogger.properties` обязателен.** Проверь, есть ли он:
   `find . -name simplelogger.properties -not -path "*/target/*" -not -path "*/build/*"`.
   Нет -> его создаёт подшаг `env` технологии `common` в фазе 2: в карточку впиши шаг
   «создать `<каталог ресурсов тестов>/simplelogger.properties`» и содержимое файла
   ДОСЛОВНО, шесть строк:
   ```
   org.slf4j.simpleLogger.defaultLogLevel=INFO
   org.slf4j.simpleLogger.showShortLogName=true
   org.slf4j.simpleLogger.showDateTime=true
   org.slf4j.simpleLogger.dateTimeFormat=HH:mm:ss:SSS
   org.slf4j.simpleLogger.logFile=System.out

   #org.slf4j.simpleLogger.log.ru.sber.at=INFO
   ```
   (в конспекте `D-common-6` или в проекте-примере файл выглядит иначе - бери оттуда).
   **Зависимости логгера в сборке обязательны** - без них файл никто не читает. В тот же
   шаг карточки впиши: в `pom.xml` (в `<dependencies>`, а при общем `<dependencyManagement>` -
   и туда) добавить ДОСЛОВНО
   ```xml
   <!-- Logger -->
   <dependency>
       <groupId>org.slf4j</groupId>
       <artifactId>slf4j-simple</artifactId>
       <version>${log.version}</version>
   </dependency>
   <dependency>
       <groupId>org.slf4j</groupId>
       <artifactId>slf4j-api</artifactId>
       <version>${log.version}</version>
   </dependency>
   ```
   и свойство `<log.version>2.0.16</log.version>` в `<properties>` (в проекте-примере или
   конспекте версия другая - бери оттуда). Gradle - те же две зависимости
   `org.slf4j:slf4j-simple` и `org.slf4j:slf4j-api` с одной переменной версии. Уже есть -
   не дублируй, проверь только, что версия у обеих одна.
   В проекте несколько модулей с тестами -> файл нужен в ресурсах тестов каждого. Файл уже
   есть -> в карточке шаг «проверить, что в нём задан `defaultLogLevel`», содержимое не
   перезаписывай; старые конфигурации и зависимости логгеров удаляются в фазе 4
   (финальная зачистка), когда код ими уже не пользуется.
   **Сборку проверь во ВСЕХ местах, где она хранит зависимости,** и на каждое найденное
   место заведи свою строку `L`:
   - Maven: `<dependency>` и `<plugin>` в `pom.xml` каждого модуля; `<dependencyManagement>`
     и `<pluginManagement>` в родительском `pom.xml`; свойства версий в `<properties>`
     (`<restassured.version>` и т.п.); `<exclusions>`, написанные ради старой библиотеки;
     профили `<profile>`, которые её подключают;
   - Gradle: блоки `dependencies` и `plugins` в `build.gradle(.kts)` каждого модуля;
     `gradle/libs.versions.toml` (строки в `[versions]`, `[libraries]`, `[bundles]`,
     `[plugins]`); `gradle.properties` (версии); `buildSrc/` и convention-плагины;
     `ext { ... }` с версиями; `settings.gradle(.kts)`;
   - конфиги и ресурсы старой технологии в `src/*/resources` (properties, yml, шаблоны).
   Команда, чтобы найти все места: `grep -rn "<artifactId или имя библиотеки>" --include=pom.xml
   --include=*.gradle --include=*.kts --include=*.toml --include=gradle.properties .`
   Принцип: у нас есть фрейм и его реализация, всё накрученное поверх старой технологии не
   нужно. Ничего не оставляется «на всякий случай» и «для совместимости».

6. **Целевая картина технологии.** Для каждой технологии `migrate` запиши в раздел 2 карты
   блок `T-<tech>` (шаблон - в `references/map-template.md`): как код этой технологии должен
   выглядеть ПОСЛЕ миграции. Источник - только конспект `doc-notes/<технология>.md` (пример
   теста из Запуска А, вопрос 5; настройка - вопрос 3; проверки - запись про matchers).
   Не хватает - доспроси сабагента: «как выглядит полный тест <технология> на фрейме от
   настройки до проверки». В блоке четыре списка:
   - **Что будет:** какие классы/файлы останутся или появятся в проекте и зачем (по
     документации: конфигурация фрейма, настройка сервиса, тест). В блоке `T-common` здесь
     обязательно есть **базовый тест-класс**: класс только с аннотациями подключения фрейма
     (расширение фрейма и конфигурация окружения - имена из `D-common-4`), от которого
     наследуются тест-классы. Аннотации фрейма в каждом тесте не повторяются. В проекте
     уже есть базовый тест-класс -> он остаётся под своим именем, а клиенты, хелперы и
     методы из него идут в `L` или в шаги;
   - **Что вызывается и кем:** (а) ТЕСТ вызывает шаги и проверяет результат через
     `.should(...)` - перечисли matchers с ID записей конспекта; (б) ШАГИ вызывают фрейм -
     перечисли точные имена механизмов фрейма для действий с ID записей. Действия, которые
     нужны нескольким тестам или требуют подготовки, - всегда в шагах. Разовое короткое
     обращение к фрейму в теле одного теста допустимо, вспомогательные методы в
     тест-классе - нет;
   - **Слой шагов:** где лежит логика действий (отправка запросов, запросы в БД, чтение
     Kafka): пакет и классы шагов по предметным областям, и как документация велит их
     оформлять (раздел «Как работает Flow и ConfigurationService» - спроси сабагента, если
     в конспекте этого нет). Для каждого класса шагов - какие действия в нём будут. Классов
     шагов в проекте нет -> они создаются: внеси их в «Что будет». **Стиль шагов в
     паспорте `flow`:** слой шагов - это классы-флоу (запись `D-common-7`). Для каждого
     класса-флоу выпиши: какой сценарий или предметную область он ведёт, какие готовые
     интерфейсы технологий фрейма он подключает (запись `D-common-8`) и что берёт из них
     готовым, какие в нём свои методы-действия и методы-проверки, что он хранит между
     шагами. Тест в «Что вызывается
     и кем» - цепочка шагов FlowRunner, каждый шаг вызывает один метод флоу;
   - **Как проект пользуется технологией сейчас:** 1-3 строки - что вызывает, куда и каким
     способом (например: «вызывает заглушённые REST-эндпоинты Сбермок по адресу из
     `rest.properties`, ключ `sbermock.host`; заглушки включает API управления»). После
     миграции проект пользуется технологией ТАК ЖЕ, меняется только механизм на фреймовый.
     Не планируй то, чего фрейм не умеет: каждое действие из «Что вызывается и кем» должно
     быть в конспекте;
   - **Данные подключения:** ссылка на раздел технологии в `CONNECTIONS.md` и одна строка:
     сколько файлов и ключей фрейма, все ли значения есть («`CONNECTIONS.md`, `## kafka`: 2
     файла фрейма, 9 ключей, значения есть у всех»). Исполнитель берёт значения оттуда и
     никогда не спрашивает у человека;
   - **Данные проекта, которые переезжают как данные:** адреса и пути эндпоинтов, тела
     запросов и DTO, которыми эти тела собираются, SQL-запросы, имена топиков, тестовые
     данные - они нужны тестам и сохраняются, но лежат там, где велит документация, а не
     внутри старых классов. **DTO ОТВЕТА сюда не входят:** во фрейме ответ проверяется
     через `.should(...)` у валидируемого объекта, превращать его в свой объект не нужно;
   - **Чего НЕ будет:** перечисли поимённо старые классы-прослойки этой технологии из
     инвентаризации (свои клиенты, базовые классы, обёртки, хелперы, ассерты) и DTO
     ответа, которые нужны только для того, чтобы сравнивать поля ассертами, - они не
     переносятся, а удаляются (их же внеси строками `L`). Как найти DTO ответа:
     `grep -rnE "\.as\([A-Z][A-Za-z0-9_]*\.class\)|readValue\(|fromJson\(" --include=*.java <src>` -
     классы из этих вызовов. Что делать с DTO, моделями, Jackson и JAXB - только по
     таблице ниже, человека об этом не спрашивай.

   **DTO, Jackson, JAXB - таблица решений.**

   | Что в проекте | Решение (всегда такое, не вопрос) |
   |---------------|-----------------------------------|
   | DTO или модель ответа: ответ разбирают в объект (`.as(X.class)`, `readValue`, `fromJson`, `unmarshal`, `JacksonHelper.parse...`), чтобы потом проверять поля | Удаляется. Ответ запроса уже лежит в валидируемом объекте фрейма - от него вызывается `.should(...)` с matchers по пути к полю. Десериализация для проверок не нужна |
   | Одно значение из ответа нужно дальше по сценарию (id для следующего запроса, токен) | Достаётся одним вызовом у валидируемого объекта, способом из конспекта. DTO для этого не нужен |
   | DTO или модель, из которой собирают ТЕЛО запроса или сообщения (в том числе XML-модели JAXB) | Остаётся как данные проекта вместе с аннотациями Jackson и JAXB. Тело передаётся в запрос фрейма так, как показывает конспект |
   | Одна и та же модель и для тела запроса, и для разбора ответа | Остаётся как модель тела запроса; разбор ответа в неё убирается, проверки - `.should(...)` |
   | Своя обёртка над Jackson или JAXB (`JacksonHelper`, `XmlUtils`, `JsonUtils`) | Методы разбора ответа удаляются вместе с их вызовами. Методы, которые собирают тела запросов или читают файлы с тестовыми данными, остаются, пока ими пользуются. Класс опустел - удаляется |
   | В документации нет десериализации JSON/XML в объект, нет получения тела ответа строкой, не упомянуты Jackson или JAXB | Это не пробел документации: во фрейме это не нужно, ответ проверяется через `.should(...)`. Вопрос не задаётся |
   | Matcher для нужного поля не нашёлся | Стандартный ассерт (`MR-29`) над значением, которое достали у валидируемого объекта (не через DTO), и строка во «Входящие» |

   **Документация молчит - таблица решений.** Молчание документации почти никогда не
   вопрос: фрейм не обязан описывать каждую библиотеку проекта. Сначала найди строку здесь;
   подходит - пиши решение в карту (строки `G`, `L`, блок `T`) и иди дальше, в раздел 6
   ничего не пиши.

   | Что в проекте, а документация про это молчит | Решение (всегда такое, не вопрос) |
   |----------------------------------------------|-----------------------------------|
   | Библиотека общего назначения, не обёртка над технологией фрейма: Lombok, Apache Commons, Guava, Awaitility, генераторы тестовых данных и т.п. | Остаётся как есть, со своими зависимостями, плагинами и настройками сборки (`annotationProcessorPaths` и т.п.). Новый код может ей пользоваться. Переписывать на «чистую Java» нельзя |
   | Генератор мапперов (MapStruct и т.п.), который обслуживает только DTO ответа | Уходит вместе с этими DTO (таблица про DTO): строки `L` на мапперы, зависимости и плагины |
   | Драйвер или клиент конкретной СУБД, брокера, протокола, про который документация молчит (Oracle `ojdbc`, а в доке только PostgreSQL) | Эта часть - `keep` (правило карты 4): драйвер, его зависимость и код остаются как есть |
   | Свои аннотации и метки отчёта: Allure-аннотации проекта или внешнего jar (`@Team`, `@Regress`, `@AllureId`, `@Link`, `@LabelAnnotation`) | Остаются как есть, тесты не переразмечаются. Если после подключения фрейма метки пропадут из отчёта - это найдёт ревью, вопрос заранее не задаётся |
   | Чтение файлов с тестовыми данными (JSON, XML, CSV) из ресурсов, а штатного способа в доке нет или раздел «в разработке» | Остаётся своё чтение файлов; хелпер сокращается до чтения файлов (без разбора ответов). Строка во «Входящие»: «вернуться, когда в доке появится штатный способ» |
   | Строки результата БД собирают в DTO (`RowMapper`, `BeanListHandler`, свой маппер `ResultSet`), чтобы проверять поля | Как DTO ответа: маппинг удаляется, проверки - matchers БД по имени колонки из конспекта; одно значение дальше по сценарию - одним вызовом из конспекта |
   | Технология, модуль или инфраструктура, которой тесты реально не пользуются (0 вызывающих, 0 тестов: Selenium-обвязка без UI-тестов) | Мёртвый код: строки `L`, удаляется со своими зависимостями и конфигами. Модуль фрейма под неё не подключается, выбирать между модулями не нужно |
   | Уровень логирования и настройки логгера | Всегда `simplelogger.properties` (шаг про логирование выше); Log4j, Logback, их конфиги и обёртки логгеров - строки `L` |
   | Несколько стендов (ИФТ, DEV...) | Во фрейме стенды - разные ключи в его properties (наборы значений под префиксом-именем стенда, по конспекту). Значения каждого стенда - из `CONNECTIONS.md` своими ключами. Старое переключение стенда (профили, `-D`, выбор файла в коде, `@BeforeAll`, статические поля) - строки `L` |
   | Имена ключей стандартной библиотеки (`ssl.keystore.location`, `ssl.truststore.password`, `security.protocol`, `sasl.*`, `bootstrap.servers`) не перечислены в доке фрейма | Это стандартные имена клиента (Kafka, JDBC): пишутся как есть, с префиксом из конспекта. Значения - из `CONNECTIONS.md` |
   | Фрейму нужно то, чего в проекте нет и из проекта не достать (токен service account вместо логина и пароля) | Не вопрос карты: ключ заводится со значением `снаружи: <ИМЯ_ПЕРЕМЕННОЙ>` (имя - по ключу), в «Входящие» - `решить человеку: получить <что>`; если в доке сказано у кого - укажи. Миграция не останавливается |
   | Пример в документации покрывает случай не целиком | Делай по примеру; недостающее (значения, имена, данные) - так, как проект делает сейчас |

   Строки не нашлось -> лестница источников (пункт 3 выше), затем «Фильтр вопросов».

   Про проверки спрашивай документацию так, как описано в `references/matchers.md` (там -
   как устроены проверки во фрейме и какими словами ставить вопрос); имена matchers в блок
   `T` идут из ответа документации, с ID записи конспекта. В блоке `T-common` обязательно запиши: классы конфигурации
   фрейма (`ApiEnvironmentConfiguration` и остальные) лежат в пакете `config` - в том,
   который уже есть в проекте (`src/main/java` или `src/test/java`), а если его нет - в
   новом `<базовый пакет>.config`; укажи точный путь.
   **Ворота целевой картины.** В списках «Что будет», «Что вызывается и кем» и «Слой
   шагов» должны
   стоять ТОЧНЫЕ имена из конспекта (класс, метод, matcher) с ID записи. Строки вида
   «использовать сервис фрейма», «проверять через matchers» без имён - это не картина.
   Имён нет, потому что источников не хватило -> лестница источников
   (`references/sources-ladder.md`), вплоть до вопроса человеку. Технология с
   неполной картиной в юниты не разбивается.
   Правило различения: в старом классе есть ДАННЫЕ (что вызываем, что отправляем, что
   ожидаем) и есть МЕХАНИКА (как вызвать, как разобрать, как сравнить). Данные сохраняются,
   механика заменяется фреймом целиком.

**Отмечай технологии и не делай всё за один чат.** Закончил технологию (конспект записан,
строки `G`, `L` и блок `T` по ней внесены) -> запусти `python3 .gigacode/skills/migration-map/scripts/map.py tech-done <метка>`
(он допишет метку в строку «Этап 3 сделан для технологий» раздела 0). Сделал в этом чате 4 технологии, а в паспорте есть ещё -> остановись и
скажи: «Откройте новый чат и напишите: `/orchestrator Продолжи миграцию`». В новом чате продолжай с первой
технологии, которой нет в этой строке.

Проверь полноту: каждая технология из паспорта есть в строке «Этап 3 сделан для
технологий» и у каждой стоит решение `migrate` или `keep`; каждый пакет из топа импортов в `inventory/*.md`, который не JDK и не PVATF,
должен быть либо в строке `G-<n>`, либо в списке «остаётся как есть» (с причиной).

**Закрытие этапа - скриптом** (таймаут 60 секунд):
```
python3 .gigacode/skills/migration-map/scripts/map.py done 3
```
- Код 0, строка `ОК: Этап 3 отмечен` -> этап закрыт. Есть строка `СТОП` -> скажи
  пользователю текст из неё и закончи чат: следующий этап - в новом чате.
- Код 1 -> скрипт перечислил, чего не хватает. Доделай каждый пункт и запусти снова.
Нельзя: поставить `[x]` и `map_stage` правкой карты. Нужно: `map.py done 3` - он сам
отмечает этап, только когда ворота пройдены.
Скрипт заодно сверяет имена фрейма в строках `G` с конспектом и пути к файлам в последней колонке.

**Остановка по размеру** - её объявляет `map.py done 3` строкой `СТОП`.


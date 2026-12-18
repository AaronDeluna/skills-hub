# Проектные проверки P1-P16

Каталоги исходников и файлы сборки - из паспорта. Из вывода бери числа и первые 30 строк,
сырой вывод целиком в отчёт не копируй. Каталоги `target/`, `build/` исключай.

| № | Что проверяем | Как | Находка, если |
|---|---------------|-----|---------------|
| P1 | Старые импорты | Для каждой строки `G` с решением «заменить»: `grep -rln "import <старый пакет>" --include=*.java --include=*.kt <src> \| grep -v "/target/\\|/build/"` | список не пуст (кроме технологий `keep`) |
| P2 | Legacy не удалено | Для каждой строки `L`: класс/файл - `find . -name "<Имя>.java" -not -path "*/target/*"`; зависимость/плагин - `grep -rn "<artifactId>" --include=pom.xml --include=*.gradle --include=*.kts --include=*.toml --include=gradle.properties .` | что-то нашлось |
| P3 | Ссылки на удалённое | Для каждого класса из `L` и из «Чего НЕ будет» блоков `T`: `grep -rln "\\b<Имя>\\b" --include=*.java --include=*.kt <src>` | список не пуст |
| P4 | Компиляция | команда компиляции из паспорта, таймаут 600 секунд; таймаут -> прерви, пункт `не проверено: таймаут компиляции` | не компилируется |
| P5 | Тесты не пропали | `grep -rE "^\\s*@Test\\b" --include=*.java --include=*.kt <src> \| wc -l` и сравни с суммой «Тестов» из `inventory/*.md`; `grep -rnE "@Disabled\|@Ignore\|enabled *= *false" --include=*.java --include=*.kt <src>` | тестов стало меньше; появились отключённые |
| P6 | Конфигурация фрейма в `config` | `grep -rlE "class [A-Za-z0-9_]*(EnvironmentConfiguration\|ServiceConfiguration)" --include=*.java <src>` | файл лежит не в каталоге `config` |
| P7 | Версия Java | `scaffold.py java --dry-run` (строка `ИТОГ`) | где-то осталась версия не 17 |
| P8 | Хвосты в рабочем дереве | `git status --short` | есть незакоммиченные изменения |
| P9 | Классы вне архитектурного плана | `git diff --name-only --diff-filter=A <основная ветка>...<ветка миграции>` - для каждого нового исходного файла ищи имя класса в `ARCHITECTURE.md` (`grep -c "<ИмяКласса>"`). Файла плана нет - проверку пропусти, в отчёте `плана нет` | новый класс не записан ни в разделе 3, ни в разделе 5 плана; в разделе 5 больше 5 классов (план не продуман - покажи список человеку) |
| P10 | Старое логирование | три команды под таблицей | осталась конфигурация или зависимость другого логгера (logback, log4j); нет файла `simplelogger.properties` в ресурсах тестов; в сборке нет `slf4j-simple` или `slf4j-api` |
| P11 | Свои конфигурационные классы | две команды под таблицей | остался свой класс, который хранит или читает настройки подключения мигрированной технологии (не класс конфигурации фрейма); остался старый файл настроек, значения из которого перенесены |
| P12 | Нить не сошлась: класс создан, но не подключён | две команды под таблицей | новый класс никто не вызывает; обращение к сервису фрейма повторяется в файлах, которые не являются классами шагов, хотя класс шагов для этого есть |
| P13 | Свои конструкции вокруг проверок | команды `MR-48` под таблицей, по всем исходникам тестов | своя обёртка над matcher, свой класс matcher или condition, список matchers в цикле, разбор ответа в `JsonNode`, число или дата проверяются текстом, `assertAll` |
| P14 | Лишние слои | команды `MR-49` под таблицей, по всем исходникам тестов | метод-делегат (фасад), вложенный класс в классе шагов, класс «всё общее» (`...Common`, `...Helper`, `...Utils`) |
| P15 | Данные подключения не перенесены | две команды под таблицей | в файлах настроек фрейма ключ без значения или заглушка (`TODO`, `changeme`, `<...>`), а в проекте (в `CONNECTIONS.md` или в старых файлах основной ветки) значение есть |
| P16 | Тесты не размечены | команды из раздела 5 `references/markup-rules.md`, по каталогу тестов | в паспорте `Разметка: нужна`, а тест-класс без обязательной аннотации - ни своей, ни через базовый класс; `@Team` не считается, она желательная (раздел 1 правил) (обязательный набор - раздел 1 правил, значения - строка «Разметка» паспорта). Тест-методы без `@TmsLink` и без ключа в аннотациях - не находка: одна строка `решить человеку` с их числом. Ключи - `python3 .gigacode/skills/migration-step/scripts/markup_keys.py missing <каталоги тестов>` и `... dup <каталоги тестов>` (раздел 5 правил): строка `missing` с одним ключом, которого нет в выводе `dup`, - находка (агент должен был поставить `@TmsLink`); с двумя ключами, со строкой «значение не разобрать» или с ключом из `dup` - `решить человеку`; последнюю строку `итого:` не считай. Аннотация со значением `-` в паспорте не требуется. `Разметка: не нужна`, `Разметка: не делается`, `scope: core` или режим «без карты» - пункт пропускается |

Команды для `P10`:
```
find . \( -name "logback*.xml" -o -name "log4j*.xml" -o -name "log4j*.properties" \) -not -path "*/target/*" -not -path "*/build/*"
grep -rnE "logback|log4j|slf4j-(log4j12|reload4j)" --include=pom.xml --include=*.gradle --include=*.gradle.kts .
find . -name simplelogger.properties -not -path "*/target/*" -not -path "*/build/*"
grep -rnE "slf4j-(simple|api)" --include=pom.xml --include=*.gradle --include=*.gradle.kts --include=*.toml .
```

Команды для `P13` и `P14` - это команды `MR-48` и `MR-49` из раздела «Быстрая самопроверка
grep-ом» (`code-rules.md` скилла `migration-step`), только вместо `<файлы юнита>` -
`-r --include=*.java <каталоги исходников тестов>`:
```
grep -rnE "implements [A-Za-z.]*(Matcher|Condition)\b|List<[A-Za-z.]*Matcher>|matchers\.add\(|\.toArray\(new [A-Za-z.]*Matcher|static [A-Za-z.<>]*(Matcher|Condition) [a-z][A-Za-z0-9]*\(" --include=*.java <каталоги исходников тестов>
grep -rnE "getRestHistory\(\)\.getLast\(\)|JacksonHelper|JsonNode|textOrNull|intOrNull|compareNumbers|assertDatesEqual|bigDecimalsEqual|equalToText\(String\.valueOf|assertAll\(" --include=*.java <каталоги исходников тестов>
grep -rnE "^\s+(public |private |protected )?(static )?(final )?class [A-Z]" --include=*.java <каталоги исходников тестов>
grep -rnE "^\s+return [A-Z][A-Za-z0-9]*\.[a-z][A-Za-z0-9]*\([a-zA-Z, ]*\);" --include=*.java <каталоги исходников тестов>
find <каталоги исходников тестов> \( -name "*Common.java" -o -name "*Helper.java" -o -name "*Utils.java" \) -not -path "*/target/*"
```
Число строк по файлам - в отчёт; в «Как исправить» - ссылка на `MR-48` / `MR-49`. Строку
с `return Класс.метод(...)` открой и проверь: параметры те же, что у самого метода, и
больше в методе ничего нет -> делегат, находка `P14`; иначе не находка.

Команды для `P12`. Первая - для каждого нового исходного файла не из тестов (список из `P9`;
без карты - для каждого класса в каталоге шагов):
```
grep -rl "\b<ИмяКласса>\b" --include=*.java --include=*.kt <каталоги исходников> | grep -v "<ИмяКласса>.java" | wc -l
grep -rlE "<прямое обращение к сервису фрейма, из конспекта технологии>" --include=*.java --include=*.kt <каталоги исходников>
```
Первая дала 0 -> находка `P12`: «класс <Имя> никто не вызывает». Вторая: из списка убери
классы шагов (из раздела 3 плана; без плана - файлы каталога шагов этой технологии);
остались файлы, а класс шагов с этим действием в проекте есть -> находка `P12` на каждый
такой файл: «обращается к сервису фрейма сам, в обход <КлассШагов>». Конспекта нет -
вторую команду пропусти и запиши это в отчёт.

Команды для `P15`. Первая - пустые значения и заглушки в файлах настроек ресурсов тестов:
```
grep -rnE "^[^#!]+=\s*$|TODO|changeme|CHANGE_?ME|<[a-zA-Z _-]+>" --include=*.properties <каталоги ресурсов тестов>
grep -rnE "TODO|changeme|CHANGE_?ME|<[a-zA-Z _-]+>|:\s*\"\"\s*$" --include=*.yml --include=*.yaml <каталоги ресурсов тестов>
```
Для каждой найденной строки ищи значение: в `CONNECTIONS.md` (`grep -n "<слово ключа>"
.gigacode/data/migration/CONNECTIONS.md`), без реестра - в старых файлах основной ветки:
`git grep -niE "<слово ключа>" <основная ветка> -- '*.properties' '*.yml' '*.yaml' '*.java' | head -20`.
Значение нашлось -> находка `P15`, «Как исправить»: «записать в `<файл>` ключ `<ключ>` =
`<значение>` (откуда: `<файл: ключ>`)». Не нашлось нигде -> не находка, строка в отчёт.
Команды для `P11` (из вывода убери классы конфигурации фрейма - `*EnvironmentConfiguration`,
`*ServiceConfiguration` - и классы технологий `keep`):
```
find <каталоги исходников> \( -name "*Config.java" -o -name "*Config*.java" -o -name "*Propert*.java" -o -name "*Settings.java" -o -name "Endpoints*.java" \) -not -path "*/target/*" -not -path "*/build/*"
grep -rlE "ConfigFactory\.create|new Properties\(\)|ResourceBundle\.getBundle|System\.(getProperty|getenv)\(" --include=*.java --include=*.kt <каталоги исходников>
```
Каждый найденный файл открой на первые 40 строк (`head -40`) и реши: хранит или читает
настройки подключения -> находка `P11`; иначе - не находка.

`simplelogger.properties` - настройка логирования проекта на фрейме, она должна быть в
ресурсах тестов каждого модуля с тестами. Третья команда `P10` ничего не нашла, или в файле
нет строки `org.slf4j.simpleLogger.defaultLogLevel` -> находка `P10`, «Как исправить»:
«создать `<каталог ресурсов тестов>/simplelogger.properties`» с содержимым:
```
org.slf4j.simpleLogger.defaultLogLevel=INFO
org.slf4j.simpleLogger.showShortLogName=true
org.slf4j.simpleLogger.showDateTime=true
org.slf4j.simpleLogger.dateTimeFormat=HH:mm:ss:SSS
org.slf4j.simpleLogger.logFile=System.out

#org.slf4j.simpleLogger.log.ru.sber.at=INFO
```
Четвёртая команда не нашла `slf4j-simple` или `slf4j-api` -> находка `P10`, «Как
исправить»: «добавить в сборку зависимости `org.slf4j:slf4j-simple` и `org.slf4j:slf4j-api`
с одной версией `${log.version}` (свойство `log.version`, 2.0.16)».
Эта проверка делается и в режиме «без карты».

Быстрые счётчики по правилам кода (только по файлам из Шага 2; нужны, чтобы сверить потом с
находками сабагентов):

```
grep -cE "(^|[^A-Za-z0-9_])var +[A-Za-z_][A-Za-z0-9_]* *(=|:)" <файл>
grep -cE "Assertions\.|assert(Equals|True|False|NotNull|Null|That|All)\(|SoftAssertions" <файл>
grep -cE "\.as\([A-Z][A-Za-z0-9_]*\.class\)|readValue\(|fromJson\(" <файл>
grep -c "getForCurrentThread()" <файл>
grep -cE "Thread\.sleep|TODO|FIXME" <файл>
grep -cE "\b(log|logger|LOG|LOGGER)\.(info|debug|trace|warn|error)\(|System\.(out|err)\.print|\.log\(\)\.(all|body|headers|ifValidationFails)|(Request|Response)LoggingFilter|\.prettyPrint\(|\.prettyPeek\(|\.peek\(" <файл>   # ручное логирование (V21)
grep -cE "ConfigFactory\.create|new Properties\(\)|getResourceAsStream\(|ResourceBundle\.getBundle|System\.(getProperty|getenv)\(|@Value\(|PropertiesLoader|ConfigReader|PropertyReader" <файл>   # своё чтение настроек (V24)
# только для файлов с @Test: вспомогательные методы в тест-классе (должно быть 0)
grep -cE "^\s*(private|protected|static) .*\(.*\)\s*(throws [A-Za-z, ]+)?\{" <тест-класс>
# обращения к фрейму в тест-классе: само по себе не находка (в теле теста разово - можно); находка, если счётчик вспомогательных методов не ноль или одно действие повторяется в нескольких тестах
grep -cE "getForCurrentThread\(\)|restClient\(\)|dataBaseClient\(|executeSelect\(|consumerClient\(|producerClient\(" <тест-класс>
```

Запиши в отчёт таблицу «файл - счётчики» только для файлов, где хоть один счётчик не ноль.

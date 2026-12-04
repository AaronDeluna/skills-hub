# Stage 2 agents: module inventory and project technologies (for migration-map)

This file is part of the `migration-map` skill. Open it in Stage 2 when you start these agents.
For the full list of map agents, see `references/subagents.md`.

# 1. Module inventory agent

## Mandatory requirement

Only agents perform the counts of module sources (Stage 2, item 2).
The grep output for a large module is very large. Do not receive it; use only the summarized result.
The only exception is when the agent tool is unavailable. In that case, count yourself with `references/inventory-guide.md`.
Count one module at a time. Record this in the map log.

## Number of agents

```
число сабагентов = min(3, число модулей)
```

Divide the modules as evenly as possible between the agents, without overlap. Cover ALL modules.
If the project has one module, use one agent.

## Prompt (copy exactly, replace <...>)

```
Ты делаешь инвентаризацию исходников для СПИСКА модулей одного проекта. Только считаешь и
ищешь командами. Не меняй файлы. Не читай target/, build/, .gradle/, .idea/, *.jar, *.class.
Не открывай файлы целиком, кроме случаев, когда это прямо сказано. Верни ТОЛЬКО заполненные
шаблоны (по одному на модуль), без рассуждений и без сырого вывода команд.

Проект: <абсолютный путь к корню проекта>
Модули (обработай КАЖДЫЙ): <модуль: путь к его каталогу src>, <модуль: путь>

Для КАЖДОГО модуля (SRC - его каталог src) выполни команды:

1. find SRC \( -name "*.java" -o -name "*.kt" \) | wc -l
2. find SRC \( -name "*.java" -o -name "*.kt" \) -exec cat {} + | wc -l
3. grep -rE "^\s*@Test\b" --include=*.java --include=*.kt SRC | wc -l
4. grep -rhoE "^import (static )?[a-zA-Z0-9_]+\.[a-zA-Z0-9_]+\.[a-zA-Z0-9_]+" --include=*.java --include=*.kt SRC | sed -E "s/^import (static )?//" | sort | uniq -c | sort -rn | head -40
5. grep -rhoE "(extends|implements) [A-Z][A-Za-z0-9_<>, ]+" --include=*.java SRC | sort | uniq -c | sort -rn | head -30
6. grep -rhoE "^\s*@[A-Z][A-Za-z0-9_]+" --include=*.java --include=*.kt SRC | sed -E "s/^\s+//" | sort | uniq -c | sort -rn | head -30
7. find SRC \( -name "*.java" -o -name "*.kt" \) -exec wc -l {} + | sort -rn | head -15
8. find SRC -path "*resources*" -type f | head -40
9. grep -rlE "^import (static )?(ru\.sber\.qa|io\.perfeccionista)\." --include=*.java --include=*.kt SRC | wc -l
10. find SRC -name "*Utils.java" -o -name "*Helper.java" -o -name "*Wrapper.java" -o -name "Base*.java" -o -name "Abstract*.java" | head -40

Верни на каждый модуль РОВНО такой шаблон (заголовки сохрани):

# Инвентаризация: <модуль>

- Файлов: <n> · Строк: <n> · Тестов (@Test): <n>
- Уже на PVATF файлов: <n>

## Топ импортов (пакет - сколько раз)
- <пакет> - <n>      (JDK-пакеты java.*, javax.* не перечисляй)

## Базовые классы / интерфейсы (имя - сколько наследников)
- <имя> - <n>

## Аннотации (имя - сколько)
- <имя> - <n>

## Большие файлы (путь - строк)
- <путь> - <n>

## Конфиги и ресурсы
- <путь>

## Самописные обёртки и базовые классы (кандидаты в legacy)
- <путь>

## Команды, которые не выполнились
- <номер команды: ошибка>   (если все выполнились - напиши: нет)
```

## Process the results

1. Write each template as is to `.gigacode/data/migration/inventory/<модуль>.md`.
2. **Gate:** there must be a template for EACH module in the passport. If any are missing, start an agent for the missing modules.
3. Select and read the sample files for the matrix (Stage 3) yourself. Use no more than 3 per pattern.

# 2. Project technologies agent

## When to start

Start the agent in Stage 2, item 0, **only if the user did not name the technologies**.
If the user named them, use the user's list. Start one agent once for the whole project.

## Prompt (copy exactly, replace <...>)

```
Ты определяешь, с какими технологиями работает проект автотестов. Только считаешь и ищешь
командами. Не меняй файлы. Не читай target/, build/, .gradle/, .idea/, *.jar, *.class. Файлы
исходников целиком не открывай. Верни ТОЛЬКО заполненный шаблон отчёта, без рассуждений и
без сырого вывода команд.

Проект: <абсолютный путь к корню проекта>

Выполни команды из корня проекта:

1. find . \( -name pom.xml -o -name "build.gradle" -o -name "build.gradle.kts" -o -name "libs.versions.toml" \) -not -path "*/target/*" -not -path "*/build/*"
2. Для каждого найденного файла сборки:
   grep -hoE "<artifactId>[^<]+</artifactId>|['\"][a-zA-Z0-9_.-]+:[a-zA-Z0-9_.-]+(:[^'\"]*)?['\"]" <файл> | sort -u
3. grep -rhoE "^import (static )?[a-zA-Z0-9_]+\.[a-zA-Z0-9_]+\.[a-zA-Z0-9_]+" --include=*.java --include=*.kt . | sed -E "s/^import (static )?//" | sort | uniq -c | sort -rn | head -80
4. find . -path "*resources*" -type f \( -name "*.properties" -o -name "*.yml" -o -name "*.yaml" -o -name "*.conf" -o -name "*.json" \) -not -path "*/target/*" -not -path "*/build/*" | head -60
5. grep -rhoiE "(jdbc:[a-z0-9]+|kafka|bootstrap\.servers|grpc|graphql|wss?://|openshift|kubernetes|elastic|opensearch|selenide|playwright|appium|rabbit|mq|redis|mongo|s3|ftp|smtp|otel|opentelemetry)" --include=*.properties --include=*.yml --include=*.yaml --include=*.conf . | tr 'A-Z' 'a-z' | sort | uniq -c | sort -rn | head -40

По результатам определи технологии. Подсказка, по каким признакам (зависимость или пакет
импорта -> технология):
- io.restassured, okhttp3, org.apache.http, retrofit2, feign, java.net.http -> rest
- java.sql, javax.sql, org.sql2o, org.jooq, org.hibernate, org.springframework.jdbc, jdbc:... -> db (впиши КАКАЯ база: postgresql / oracle / mssql / ... - по драйверу и строке jdbc)
- org.apache.kafka, org.springframework.kafka -> kafka
- io.grpc, com.google.protobuf -> grpc
- graphql -> graphql
- websocket, org.java_websocket -> websocket
- com.codeborne.selenide, org.openqa.selenium -> ui-selenide
- com.microsoft.playwright -> ui-playwright
- io.appium -> appium-android / appium-ios
- io.fabric8, io.kubernetes, openshift -> openshift
- org.opensearch, org.elasticsearch, co.elastic -> opensearch
- org.testcontainers -> testcontainers
- io.qameta.allure -> allure
- org.awaitility -> timeouts
- com.github.tomakehurst.wiremock, org.mockserver -> моки (sbermock)
- io.opentelemetry -> otel
- com.rabbitmq, javax.jms, com.ibm.mq -> очередь, не Kafka (впиши какая)
- org.junit.jupiter -> runner JUnit 5; org.junit (без jupiter) -> runner JUnit 4; org.testng -> runner TestNG; io.cucumber -> runner Cucumber
- org.assertj, org.hamcrest, net.javacrumbs.jsonunit, org.skyscreamer.jsonassert -> проверки (asserts)
Нашёл технологию, которой нет в подсказке, - тоже впиши, своими словами.
Признаков технологии нет - не вписывай её.

Верни РОВНО такой шаблон (заголовки сохрани):

# Технологии проекта

| Метка | Технология (что именно) | Признак: зависимости | Признак: импорты (пакет - сколько раз) | Признак: конфиги | Модули |
|-------|-------------------------|----------------------|-----------------------------------------|------------------|--------|
| <rest> | <REST API, RestAssured> | <io.rest-assured:rest-assured> | <io.restassured - 143> | <-> | <модули, где встречается> |

## Тест-фреймворк
- <JUnit 5 / TestNG / ...> - <признак>

## Библиотеки проверок
- <AssertJ / Hamcrest / JsonUnit / свои классы> - <пакет - сколько раз>

## Пакеты из топа импортов, которые не удалось отнести к технологии
- <пакет - сколько раз>     (JDK-пакеты java.*, javax.* не перечисляй; нет - напиши: нет)

## Команды, которые не выполнились
- <номер команды: ошибка>   (если все выполнились - напиши: нет)
```

## Process the report

1. Write the report as is to `.gigacode/data/migration/inventory/technologies.md`.
2. For each report table row, add a row to the «Технологии проекта» table in the map passport.
   Compare the label with `references/frame-topics.md`. Set the order by the Stage 2 rule.
3. Keep «Пакеты, которые не удалось отнести». In Stage 3, each such package must go into a `G` row or «остаётся как есть».
4. If the report does not follow the template, start the agent again with the same task.
   Only if the agent call returns an error, show the error in chat. Do not use this fallback because the call is slow or doing it yourself is easier.
   Write `сабагент не запустился: <ошибка>` in the map log. Run the prompt commands yourself.

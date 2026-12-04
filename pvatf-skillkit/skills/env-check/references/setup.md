# Environment setup (setup mode)

This file is part of the `env-check` skill. Open it only when SKILL.md directs you here.

Get connection instructions only from the framework documentation (agent `pvatf-docs`).
If the user gave a draft path, you can also use the example project (agent `pvatf-examples`).
Do not write dependency, class, or key names from memory.
- do not: «добавлю ru.sber.qa:allure2 с версией, которую помню, так обычно» ->
  do: «D-env-2: зависимость `<group:artifact>` из ответа pvatf-docs, версия - `${<свойство версии фрейма из ENV.json>}`».

## 1. Collect questions

Use one question for each `ПРОБЛЕМА` line. Use the questions in the table verbatim:

| Problem code | Question for pvatf-docs |
|--------------|-----------------------|
| `MANDATORY_DEPENDENCIES_MISSING` (`<артефакты>`) | Как подключить зависимости `<артефакты>` фрейма в `<Maven / Gradle>`: groupId, artifactId, версия |
| `RECOMMENDED_DEPENDENCIES_MISSING` | Какие зависимости нужны для отчёта Allure в проекте на фрейме: allure-junit5, aspectjweaver |
| `LOGGING_MISSING` (`<чего нет>`) | no question: edit verbatim per section 3, «Логирование» (same as migration) |
| `ENVIRONMENT_CONFIGURATION_MISSING` | Как объявить класс конфигурации окружения (EnvironmentConfiguration) и подключить его к тестам |
| `STASH_CONFIGURATION_MISSING` | Как объявить AllureDataSourceServiceConfiguration для передачи данных между шагами (Stash) |
| `REST_ALLURE_MISSING` | no question: class verbatim per section 3, «Allure для REST»; imports - question «Из каких пакетов импортировать DefaultRestServiceConfiguration, RequestResponseConsoleLoggingFilter и Level» |
| `PERFECCIONISTA_PROPERTIES_MISSING` / `PERFECCIONISTA_REQUIRED_KEY_MISSING` | Какие ключи нужны в perfeccionista.properties, в том числе perfeccionista.attachment.dir |
| `MAVEN_PLUGINS_MISSING` (`<плагины>`) | Как настроить плагины `<плагины>` для запуска тестов фрейма и отчёта Allure |
| `TEST_ROOT_MISSING` | Какая структура каталогов нужна проекту автотестов на фрейме |
| `FRAME_VERSION_NOT_FOUND` | no question: MCP, framework sources, and the example project did not supply a version - section 3 rule, line «Строки `САМАЯ НОВАЯ` нет» |
| `FRAME_VERSION_UNKNOWN` (`<версия>`) | no question: replace the framework version property value with the line `САМАЯ НОВАЯ` |
| `TC_MODULES_MISSING` (`<ключ ТК>: <технология>; ...`) | Как подключить модуль фрейма для раздела «`<технология>`» в `<Maven / Gradle>`: groupId, artifactId, версия. One question per technology |

Do not fix problems with severity `info` (`FRAME_OUTDATED`, `RELEASE_NOTES_EMPTY`) here.
Use only `env-update` to update the framework version.
Section 3 describes what setup does with the version for a new project and `FRAME_VERSION_UNKNOWN`.
Do not fix problems with `COMPILE_*` codes here.
The user fixes compilation, or `env-update` fixes errors after a version update.

## 2. Ask the documentation

First, search the doc notes shared by the environment and generation, `.gigacode/data/doc-notes/`:
```
python3 .gigacode/skills/env-check/scripts/notes.py find env <2-4 слова вопроса>
```
If an entry has status `найден` and answers the question, use it. Do not ask the question.

Send the other questions to agent `pvatf-docs`. Send no more than 5 questions per call.
Use the template in `references/autotest-rules.md`, rule 3, and technology `env`.

The agent writes its answer to a file. `notes.py merge env doc-notes` transfers it to `.gigacode/data/doc-notes/env.md`.
See `references/autotest-rules.md`, rule 2, for the order. Do not edit the doc notes yourself.

## 3. Edits

**Get the framework version from the `САМАЯ НОВАЯ` line. If that line is absent, get it from the user.**
Get the number from the `САМАЯ НОВАЯ` line in the env_check.py summary.
The script calculates it from the MCP `get_pvat_release_notes` response.
If MCP is unavailable (`--offline`), the script uses the downloaded framework source tags, then the example project build.
The line has the label «без MCP» in that case.
Do not search for the version yourself. Do not use the `pvatf-docs` answer, documentation examples, manually opened example project files, or memory.
The script reads the example project.
- If the build has a framework version property (the `ВЕРСИЯ` line), framework dependencies reference it. Do not change the number; only `env-update` updates it.
  For `FRAME_VERSION_UNKNOWN`, this version does not exist. Replace its value with `САМАЯ НОВАЯ`.
- If there are no `ВЕРСИЯ` lines (a new project, `init` skeleton), add a `pvat.version` property to `<properties>`.
  Set it to the value from `САМАЯ НОВАЯ`. Use `${pvat.version}` for all framework dependencies and the framework BOM, if the documentation answer includes it.
- If the `САМАЯ НОВАЯ` line is absent or contains `-` (release notes were not received), do not connect framework dependencies.
  Ask the user in one line: «Какую версию фрейма PVATF подключить? release notes не получены: <ошибка>».
  If the answer is a version number, use it as the `pvat.version` value, like the `САМАЯ НОВАЯ` line.
  Write «версия фрейма - от человека» in `ENV-SETUP.md`.

Do not use a number from a documentation example, a manually opened example project file, or memory in `<pvat.version>`.
Use `<pvat.version><число из строки САМАЯ НОВАЯ></pvat.version>`.
Copy the number verbatim from the summary. Do not invent or round it.

**Logging - `LOGGING_MISSING`.** The framework uses the SLF4J simple logger: two dependencies and one file.
Make the edit yourself without a documentation question. Follow the `ПРОБЛЕМА` line exactly.
Add only missing items. Do not change the other items.
- If `slf4j-simple` / `slf4j-api` are absent, add this VERBATIM to `pom.xml` (in `<dependencies>`):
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
  Add the property `<log.version>2.0.16</log.version>` to `<properties>`.
  If the example project or `doc-notes/env.md` has a different version, use that version.
  For Gradle, use the same two dependencies `org.slf4j:slf4j-simple` and `org.slf4j:slf4j-api` with one version variable.
  If one dependency is already present, add the other with the same version.
- If `simplelogger.properties` is absent, use the path `<модуль>/src/test/resources/simplelogger.properties` from the line.
  Create the file at that exact path in each module from the line. Use these six lines VERBATIM:
  ```
  org.slf4j.simpleLogger.defaultLogLevel=INFO
  org.slf4j.simpleLogger.showShortLogName=true
  org.slf4j.simpleLogger.showDateTime=true
  org.slf4j.simpleLogger.dateTimeFormat=HH:mm:ss:SSS
  org.slf4j.simpleLogger.logFile=System.out

  #org.slf4j.simpleLogger.log.ru.sber.at=INFO
  ```
  If the file in the example project is different, use that file.
Do not add configuration or dependencies for another logger (`logback`, `log4j`).
The REST configuration class writes REST requests and responses to the console and Allure (see «Allure для REST» below).
Do not add a logger or filters to test code.

**Allure for REST - `REST_ALLURE_MISSING` or the `НУЖНО: allure-rest` line.**
Without this class, REST requests and responses do not appear in the Allure report or the console.
Create this yourself, VERBATIM, as in the framework example project:
```java
package <пакет>;

<импорты>

public class Allure2RestServiceConfiguration extends DefaultRestServiceConfiguration {

    @Override
    public RequestSpecification requestSpecification() {
        return super.requestSpecification()
                .filter(new AllureRestAssured())
                .filter(new RequestResponseConsoleLoggingFilter(Level.WARN));
    }
}
```
- For a new project, use `<корень пакетов>.config.services` for `<пакет>`.
  For an existing project, use the package with the project's other `*ServiceConfiguration` classes.
  If there are none, use the `services` subpackage next to the environment configuration class package.
- For `<импорты>`, use `io.restassured.specification.RequestSpecification` for `RequestSpecification`.
  Use `io.qameta.allure.restassured.AllureRestAssured` for `AllureRestAssured`.
  Get the packages for `DefaultRestServiceConfiguration`, `RequestResponseConsoleLoggingFilter`, and `Level` from the `pvatf-docs` answer.
  See the question in the section 1 table. Do not write them from memory.
- Register this configuration class in `getServiceConfigurations()` of `RestService`:
  `.put(ConfiguredServiceHolder.of(RestService.class, new Allure2RestServiceConfiguration()))`.
  If `RestService` is registered with another class, change only the configuration class in that line.
  Do not change the rest of the line (for example, `.setOrder(-10)`).
- If compilation fails on `AllureRestAssured`, the build lacks `allure-rest-assured`.
  Ask `pvatf-docs`: «Как подключить allure-rest-assured к проекту на фрейме: groupId, artifactId, версия».

- do not: register `RestService` with `DefaultRestServiceConfiguration` and finish ->
  do: use one `Allure2RestServiceConfiguration` class from this recipe and register `RestService` with it.
  Allure will not show the requests in the first case.
- do not: add `.filter(new AllureRestAssured())` to steps or tests ->
  do: use one `Allure2RestServiceConfiguration` class from this recipe and register `RestService` with it.

Make one edit per problem, only in build and configuration files.
For `TEST_ROOT_MISSING`, create `src/test/java` in the module with the build file that has framework dependencies (`mkdir -p <модуль>/src/test/java`).
Do not make other edits for this problem.
- Add a dependency to the `pom.xml` / `build.gradle(.kts)` that already has the framework dependencies.
  Use a reference to the framework version property (the summary `ВЕРСИЯ` line), not a number, for a framework dependency.
  Use `${log.version}` for logger dependencies (`slf4j-*`) as in the «Логирование» recipe above.
- Put the configuration class in `<корень пакетов>.config` (the «Корень пакетов» line in `ENV-INIT.md`, rule 13 of `autotest-rules.md`).
  If `ENV-INIT.md` is absent, use the test base package from the `ПРОЕКТ` line and its `config` subpackage.
- Put `perfeccionista.properties` in `src/test/resources/` of the test module.

If the documentation answers «НЕТ В ДОКЕ» or «найден частично» without the required name, do not make the edit.

## 4. ENV-SETUP.md report

Use this template verbatim for `.gigacode/data/autotest/ENV-SETUP.md`. A new run appends a block:

```markdown
## Настройка <дата время>
| Проблема | Файл | Что сделано | Основание |
|----------|------|-------------|-----------|
| <код> | <путь> | <что добавлено или «не исправлено: <причина>»> | <D-env-n / путь в проекте-примере> |

Проверка после правок: <СТАТУС из env_check.py>, проблем было <n>, стало <m>
```

## 5. Environment for a TC

Use this section only in setup mode with a TC key, after sections 1-4.
Use the `НУЖНО` lines from `env_tc.py <ключ>` output as the source.
The script knows what the test case (TC) needs: plan technologies and values from «Тестовых данных» in the TC.
The script does not know framework names.
Get artifact, service, configuration class, and key names only from `pvatf-docs` or the example project.
Get values (addresses, users, passwords) only from the `НУЖНО` line, verbatim.

### 5.1 Questions

Search the doc notes first (`notes.py find env <слова>`).
Send the other questions to `pvatf-docs` with technology `env`. Send no more than 5 questions per call.
Use one question per `НУЖНО` line. Use one question for identical `значение` lines for one technology:

| `НУЖНО` line | Question for pvatf-docs |
|----------------|-----------------------|
| `модуль · <технология>` | Как подключить модуль фрейма для раздела «<технология>» в Maven: groupId, artifactId, версия |
| `драйвер · jdbc:<вендор>` | Какой драйвер JDBC подключить к проекту на фрейме для адреса jdbc:<вендор>: groupId, artifactId, версия |
| `логирование · <чего нет>` | no question: edit verbatim per section 3, «Логирование» |
| `allure-rest · Allure2RestServiceConfiguration` | no question: class verbatim per section 3, «Allure для REST» (imports - question from the section 1 table) |
| `allure · allure-junit5` | Как подключить allure-junit5 к проекту на фрейме: groupId, artifactId, версия |
| `сервис · <технология>` | Какой сервис фрейма нужен для раздела «<технология>» и как зарегистрировать его в классе конфигурации окружения: класс сервиса, класс его настройки, пример регистрации |
| `значение · адрес REST-клиента <имя>` | Как задать базовый адрес REST-клиента <имя>: класс настройки, метод и ключ настроек |
| `значение · адрес / пользователь / пароль БД <имя>` | Как описать подключение к базе <имя> (адрес, пользователь, пароль): класс настройки и ключи настроек |
| `значение · логин / пароль пользователя` | Как задать логин и пароль пользователя для авторизации через сессию фрейма: ключи настроек |
| `компиляция · failed: <причина>` | no question: process the other lines first, then check again |

### 5.2 Edits

| Item | Location | Method |
|-----|------|-----|
| module, driver, allure-junit5 | build file with framework dependencies | For a framework module, reference the framework version property, or omit the version if the framework BOM is present. See section 3 for the version rule. Get the driver and allure-junit5 versions from the answer. If the answer has no version, ask the user for the driver version in one line. |
| service configuration class | Use the configuration class from the answer as it is. Create your own class only if the answer shows a custom subclass. Put it in the package with the existing `*EnvironmentConfiguration` (for a new project, `<корень пакетов>.config`). | Get the name and parent from the answer. |
| registration | Use `getServiceConfigurations()` in the existing `*EnvironmentConfiguration`. Do not move the class (rule 13 of `autotest-rules.md`). If the class is absent, create it in `<корень пакетов>.config`. | Use one `.put(ConfiguredServiceHolder.of(<Сервис>.class, new <класс настройки>()))` line per service, as in the answer. Do not change registered services. |
| values | `src/test/resources/perfeccionista.properties` | Get the key from the answer and the value verbatim from the `НУЖНО` line. |

- do not: invent registration from memory (`services()`, `.register(...)`, `ServicesConfiguration.builder()`) ->
  do: add lines from the answer to the `getServiceConfigurations()` chain.
  The framework has no such API.
- do not: leave the configuration class without the new service ->
  do: add lines from the answer to the `getServiceConfigurations()` chain.
  The `сервис` line will remain if the class has no new service.
- do not: use the key `auth.url=http://localhost:8081;` ->
  do: use the value that the script prints without the semicolon from the TC.

Add lines from the answer to the `getServiceConfigurations()` chain:
```java
@Override
public @NotNull ServiceConfigurationManager getServiceConfigurations() {
    return super.getServiceConfigurations()      // начало цепочки - как уже стоит в классе, не меняешь
            // ... сервисы, которые уже были, - без изменений
            .put(ConfiguredServiceHolder.of(<сервис REST из ответа>.class, new <класс настройки REST из ответа>()))
            .put(ConfiguredServiceHolder.of(<сервис БД из ответа>.class, new <класс настройки БД из ответа>()));
}
```
Get the names in angle brackets from the `pvatf-docs` answer. Do not write them from memory.
If the answer shows a different registration form, follow the answer. Do not repeat the example above.
Put values in `perfeccionista.properties`: keys from the `pvatf-docs` answer and values from the `НУЖНО` lines.

Write a line in `ENV-SETUP.md` for each edit (section 4 template).
Write `НУЖНО <что> · <чего>` in the «Проблема» column.

### 5.3 Check

Run `env_tc.py <ключ>` again. If there are fewer `НУЖНО` lines, start the next round for the remaining lines.
Use no more than 3 rounds. If the script prints `ОКРУЖЕНИЕ ТК: готово`, the section is complete.

## New project

Use this section only in init mode, after sections 1-3 of this file.
Below, `<пакет>` is the «Корень пакетов» line in `.gigacode/data/autotest/ENV-INIT.md`.
Test classes go in «Пакет тестов» = `<корень>.tests` later.

1. Base test class. Ask agent `pvatf-docs` (technology `env`): «Какие аннотации подключают
   фрейм и класс конфигурации окружения к тест-классу JUnit 5».
   Create `<пакет>.BaseTest` with only these annotations from the answer.
   Do not add fields, clients, or methods (rule MR-46 of `code-rules.md`).
   Write a line in `ENV-SETUP.md`: `src/test/java/<путь пакета>/BaseTest.java - создан - D-env-<n>`.
2. Ask in one line: «Создать пример теста REST? да / нет».
   If the answer is yes, ask `pvatf-docs` (technology `rest`): «Минимальный тест REST на фрейме: вызов RestService и проверка кода ответа
   matcher фрейма».
   Create `<пакет>.SampleRestTest extends BaseTest` with one `@Test` from the answer.
   Use the settings key from the answer for the service address, not a string in code.
   Write a line in `ENV-SETUP.md`.
3. Run env_check.py again (check mode, step 1). If E6 is not `ok`, delete only the files from items 1-2.
   Write the reason in `ENV-SETUP.md`. Finish.

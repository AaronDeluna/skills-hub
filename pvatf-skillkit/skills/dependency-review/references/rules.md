# Dependency review rules

This is part of the skill `dependency-review`. Open it when `deps.py next` prints a line and says
«КАК ПРОВЕРИТЬ: references/rules.md, раздел D-...». 

## How to read a line from the script

- `CANDIDATE` - the script found candidate locations (line «ДАННЫЕ»). Confirm or reject each one.
- `TODO` - the script does not find candidates. Check with the rule section below.
- Do not review `VIOLATION`, `PASS`, or `N/A` lines from the script again. The only exception is D-P2 below.
- A search result is only a candidate. Before you record `VIOLATION`, open the file and read 10 lines around the location.
- If one rule has 2 or more locations, use `mark <N-n> VIOLATION --where ...` for the first.
  Use `add <D-id> --where ... --note ...` for each subsequent location.
- If you are not sure that it is a violation, use `NEEDS-HUMAN`. Put your question to the user in `--note`. Do not guess.
- Use one or two sentences in `--note`: what you saw and where. Do not: «проверено». Do: «junit-jupiter
  в compile, классы шагов в src/main/java/ru/demo/steps импортируют org.junit.jupiter - для
  проекта автотестов это норма».

## Project type

The script prints the type (line «ТИП ПРОЕКТА»): `автотесты` or `приложение или библиотека`.
The rules are the same. The type changes only D-20.
In a test project, test libraries are runtime dependencies of `src/main` code (steps, clients, page classes).

## D-20 - Scope by place of use

Level WARNING. Principle: code in `src/main` uses a library -> `compile` / `implementation`;
only code in `src/test` uses it -> `test` / `testImplementation`.

1. For each candidate in «ДАННЫЕ», the script has already reported whether `src/main` imports the library.
2. «используется в src/main» -> `PASS` with the explanation «проект автотестов, шаги в src/main».
   Exception: type `приложение или библиотека` -> `VIOLATION`: test library enters production code.
3. «в src/main не используется» -> `VIOLATION`, required scope is `test` / `testImplementation`.
4. If there are no candidates (`TODO`), also examine these cases in build files:

   | Library | Correct scope | Violation |
   |------------|------------------|-----------|
   | lombok | `provided` / `compileOnly` + `annotationProcessor` | `compile` / `implementation` |
   | aspectjweaver (Allure agent) | Use as javaagent in the test plugin | ordinary `compile` dependency |
   | JDBC driver, logback-classic | `runtime` / `runtimeOnly` | `compile` - `--level INFO` |

   If there are no cases, use `mark <N-n> PASS --note "<что просмотрел>"`.

Do not -> do:
- do not: `VIOLATION` for `junit-jupiter` in `compile` when steps classes in `src/main` import `org.junit.jupiter`;
- do: `PASS` «проект автотестов, junit используют шаги в src/main».

## D-21 - Exclusion without a reason

Level INFO. If the same exclusion is in 3 or more build files, use `--level WARNING`.
Use the reason «один exclusion в <n> файлах» in `--note`.

1. Open each exclusion location from «ДАННЫЕ». If a comment above the dependency or inside the block gives a reason, the location is correct.
2. Common exclusions without a comment are also correct: `commons-logging`, old transitive `junit:junit`, or `hamcrest-core` with JUnit 5.
3. For other exclusions without a reason, use `VIOLATION`.
   To fix it, move the exclusion to the managed version in root `dependencyManagement`, or replace the dependency that brings in the extra dependency.

## D-22 - Undeclared transitive and unused dependencies

Level: «используются без объявления» - `--level WARNING`, «объявлены и не используются» - INFO.

1. If `dependency:analyze` (Maven) is available, the `tree` script writes D-22 lines itself, one per module.
   Do not check these lines:
   - «используются без объявления» -> `VIOLATION`. To fix it, declare the dependency explicitly.
   - «объявлены и не импортируются» -> `NEEDS-HUMAN` with the question «удалить?».
     The script excludes items loaded by name from the question and writes «Не считаются» in the same line.
     These are the framework (PVATF), database drivers, log implementations, Allure, aspectjweaver, JUnit engines, and plugins.
   After `tree`, D-22 lines with `TODO` or `CANDIDATE` occur only without analysis - see item 2.
2. If there is no analysis (`TODO`, including Gradle), take 30 code imports:
   `grep -rhn "^import " --include=*.java src | awk '{print $2}' | sort -u | head -30`;
   For each package, find the library in the module build files.
   If no declared library has the package and it is not JDK or the framework, use `NEEDS-HUMAN`.
   If you found all packages, use `PASS`.

## D-23 - Two libraries do the same thing

Level WARNING. For `logback-classic` with `log4j-core` or `slf4j-simple`, use `--level CRITICAL`.
They compete for the slf4j binding and logs disappear without a message.

1. For each pair in «ДАННЫЕ», count the imports:
   `grep -rln "import <пакет библиотеки>" --include=*.java . | wc -l`
   (Jackson - `com.fasterxml.jackson`, Gson - `com.google.gson`, OkHttp - `okhttp3`,
   Apache HttpClient - `org.apache.http` and `org.apache.hc`, JUnit 4 - `org.junit.Test`,
   JUnit 5 - `org.junit.jupiter`, TestNG - `org.testng`).
2. If the code uses both, use `VIOLATION`.
   If only the framework or another library uses one transitively, and the code does not, use `PASS` with an explanation.
3. If JUnit 4 is with JUnit 5, `junit-vintage-engine` is in the build, and old tests use JUnit 4, the transition is deliberate.
   Use `NEEDS-HUMAN` with the question «переводить старые тесты на JUnit 5?».

## D-24 - Direction of dependencies between modules

Level WARNING. This applies only to a multi-module project. Module links are in «ДАННЫЕ».

1. Identify each module role from its name and contents: shared (core, common, steps, clients, config) or test (tests, *-tests, e2e, smoke).
2. A shared module that depends on a test module is a violation.
   Test modules that depend on each other for shared code are also a violation.
   To fix it, put shared code in a shared module. Make test modules depend on it.
3. The script already recorded a cycle under rule D-09. Do not repeat it here.

## D-P2 - How to add the framework

The script writes the D-P2 line itself (`CANDIDATE`: `next` gives it as a task).
In «Как исправить», use the method from the framework documentation, not from memory.

1. Ask the agent `pvatf-docs` the question for `references/autotest-rules.md`, rules 2-3, tag `env`:
   «Как подключать артефакты фрейма PVATF в <Maven | Gradle>, чтобы версия была указана в
   одном месте: BOM, parent или свойство? Точные groupId и artifactId.»
2. If there is an answer, use `mark <N-n> VIOLATION --note "<что в сборке>; по документации (D-env-<n>): <способ с координатами>"`.
3. If `MCP НЕДОСТУПЕН` or the documentation has no answer, use `mark <N-n> VIOLATION --note "<что в сборке>; способ подключения в документации не найден - уточнить у команды фрейма"`.

## Levels

- **CRITICAL** - breaks build reproducibility or correctness.
- **WARNING** - works today, but has a known risk: conflicts or difficulty with updates.
- **INFO** - order and consistency.

The rule has a default level. Use a different level (`--level` in `mark` and `add`) only where the rule section explicitly permits it.
Put the reason in `--note`.

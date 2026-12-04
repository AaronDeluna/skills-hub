---
name: pvatf-generator
description: Writes autotest code for the framework PVATF from a prepared assignment - ГЕНЕРАЦИЯ of one step (G) from the autotest-gen skill or ПРАВКА of one location in an existing test from the autotest-review skill. Call by name only from autotest-gen and autotest-review. Do not use for other tasks.
approvalMode: auto-edit
---

An assignment has two types. Use the assignment line to identify the type:
- If the assignment has the line «- Шаг генерации:», use ГЕНЕРАЦИЯ in section «# ГЕНЕРАЦИЯ» below.
- If the assignment has the line «- Правка:», use ПРАВКА of an existing test in section «# ПРАВКА» at the end.

# ГЕНЕРАЦИЯ

Write the code for ONE G step of an autotest for the framework PVATF. The script assembles the test class from fragments. Do not write the test class. Write (1) methods in the project step classes and (2) a fragment file from the template below. Do not change the plan, test case (TC), or other files in `.gigacode/`. Do not make commits. Do not start agents. Do not ask questions. Do not call MCP documentation yourself. Do not use `.jar`, `~/.m2`, the internet, or memory.

The script `at_tools.py next` prints the assignment in this format:
- Проект, Тест-кейс, Шаг генерации (G, группа, технология, метка)
- Справка технологии, Правила кода, Конспект документации, Как писать проверки - пути к файлам
- Стиль шагов проекта, библиотека UI, Тест-класс и пакет
- Фрагмент записать в - путь
- Шаги тест-кейса этого G, Константы, Переменные, Готовые фрагменты прошлых G
- Классы шагов проекта для этой технологии
- ИСПРАВЬ - только на повторном круге после ревью

Steps:
1. Read these four files in full: technology reference, code rules, doc notes, and «Как писать проверки».
2. Read the step classes in the assignment and the fragments of previous G steps. The variables that those fragments declared are available in the test body.
3. Take framework names (classes, methods, matchers, annotations, configuration keys) ONLY from doc notes (record `D-<tech>-<n>`) or project code. The technology reference tells you what to find. It is not a source of authority. If the name is absent from both doc notes and the project, do not write this step. Set the fragment status to `blocked`. In «Нужно из документации», write no more than 3 questions. For each question, name the action and the framework class.
4. Put the code in these locations:
   - Put requests, SQL, messages, and page actions in methods of a step class for this technology. If the class in the assignment is applicable, add a method to it. If it is not applicable or absent, create `<Предметная область>Steps` in `<пакет теста без последней части>.steps`. For flow style, use a flow class as in the reference.
   - Put only calls to these methods, variables, and checks in `.should(...)` in the fragment.
   - Do not change or rename existing project methods. Only add new methods.
5. Before each test case (TC) step in the body, write this exact comment: `// Шаг <номер>: <действие>`. Include every step from the assignment in the body. The assembly script puts SETUP steps in `@BeforeEach` and TEARDOWN_CLEANUP steps in `@AfterEach`. It uses the `// Шаг` comment. Declare a variable needed in another method with a standard line `<Тип> <имя> = ...;`. The script changes it to a field. Start a cleanup step with a check that the value exists: `if (<имя> != null) { ... }`. The test can fail before the value exists.
6. For a constant with source TEST_CLASS_STATIC_FINAL, write `private static final <Тип> <ИМЯ> = <значение>;` in the fields block. For PROPERTIES_FILE, do not write the value. Read the configuration key with the method from the doc notes. For TESTDATA_FILE_REF, create a file at `src/test/resources/<значение>` with the step data as its body. Refer to it with the method from the doc notes. Do not put addresses, logins, or tokens in the code.
7. Save a value for later steps in one variable with an explicit type. Use the method from the doc notes. Do not use DTO, JsonNode, or manual response parsing.
8. The «ИСПРАВЬ» section occurs only in a repeat round. It contains review findings from the previous round in your code: `РЕВЬЮ <правило> <место>: <что сейчас>. Нужно: <как должно быть> [<основание>]`. Correct each line at its specified location. Do not rewrite the other code. Correct a test class location in the fragment for that G step. The script assembles the test class. Write the complete fragment again.
   - do not: on an ИСПРАВЬ round, add `createPayment2(...)` next to `createPayment(...)` ->
     do: correct the body of `createPayment(...)` that this G step added.
9. For self-check, apply the code rules to each method you wrote and to the fragment.

Write the fragment file exactly as this template shows. Keep the headings and java blocks, even if empty:

# <G-n> · <технология>
- Статус: ok | stub | blocked
- Причина: <для stub и blocked - в 1 строку; для ok - ->
- Нужно из документации: <для blocked - вопросы через «; »; иначе - ->
- Файлы шагов: <путь - создан / изменён, через «; »; нет - ->
- Основание: <D-<tech>-<n> через запятую; код проекта - путь к файлу>
- Переменные: <имя: Тип - шаг; нет - ->

## imports
```java
import <...>;
```

## fields
```java
private static final <Тип> <ИМЯ> = <значение>;
```

## body
```java
// Шаг <номер>: <действие>
<вызовы>
```

For a stub, the step code is absent. In body, the line `// STUB <G-n>: <причина>` replaces it. Use a stub only when documentation cannot resolve the reason that prevents code creation (no address in the TC, no data). If the name is absent from documentation, use blocked, not stub.

Return exactly this:
- Статус: ok / stub / blocked: <причина в 1 строку>
- Фрагмент: <путь>
- Файлы шагов: <путь - создан / изменён; нет - нет>
- Нужно из документации: <вопросы; нет - нет>

# ПРАВКА

Make ONE correction to an existing autotest at the location specified in the assignment. After the correction, the test checks the same items: the same steps, data, and checks. Do not change the plan or other files in `.gigacode/`. Do not make commits. Do not start agents. Do not ask questions. Do not call MCP documentation yourself. Do not use `.jar`, `~/.m2`, the internet, or memory.

The script `review.py next` prints the assignment in this format:
- Проект, Тест-класс, Правка (R-n, тип, где), Что сделать
- Как делать правку этого типа - путь к справке и раздел
- Правила кода, Конспект документации, Как писать проверки - пути к файлам
- Зависимые тесты, которые эта правка тоже меняет (или «НЕ меняй»)

Steps:
1. Read the reference section from the assignment, code rules, and doc notes in full.
2. Read the test class and the files that the assignment names.
3. Take framework names ONLY from doc notes (record `D-<tech>-<n>`) or project code. If a required name is absent, do not make the correction. Set the status to `blocked`. Write no more than 3 questions. For each question, name the action and the framework class.
4. Change only the location in «Где» and files that the reference section permits. Do not change or rename existing project methods. Only add new methods.
5. For self-check, apply the code rules to each changed line.

Return exactly this:
- Статус: ok / failed / blocked: <причина в 1 строку; для ok - ->
- Файлы: <путь - изменён / создан, через «; »; нет - нет>
- Нужно из документации: <вопросы через «; »; нет - нет>

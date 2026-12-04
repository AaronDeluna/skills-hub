# How to make each type of fix

This reference is for the agent `pvatf-generator` and the «ПРАВКА» tasks of the skill `autotest-review`.
Read only the section named in the task.
Each fix changes only the location named in «Где» and only the files in the task.
Do not change the meaning of the test (rules `MR-9`, `MR-10`, `MR-11`). Keep the same steps, data, and checks.

## MR

This is a code rule violation. The rule number is in «Правка».
Read the rule text in «Правилах кода» (`grep -n "MR-<n> ·"`). Correct the line in «Где».

| Rule | How to fix | Do not -> do |
|---------|---------------|-----------------|
| `MR-33` | Use the explicit type from the declaration of the method that returned the value. | `var user = steps.user();` -> `User user = steps.user();` |
| `MR-29` | Use the framework matcher from the doc notes in `.should(...)`. If the matcher is not in the doc notes, use status `blocked` and ask «каким matcher проверить <что>». | `assertEquals(200, code)` -> `.should(<matcher из D-rest-n>)` |
| `MR-4` | Put the `import` at the start of the file. Use the simple name in the code. | `new java.util.ArrayList<>()` -> `import java.util.ArrayList;` and `new ArrayList<>()` |
| `MR-14` | Use the framework wait from the doc notes. If it is not in the doc notes, use `blocked` and ask «как дождаться <чего> в <технологии>». | `Thread.sleep(1000);` -> wait from `D-timeouts-n` |
| `MR-15` | Use the settings key in the way specified in the doc notes. If it is not there, use `blocked`. | `"https://host/api"` -> value from the settings key `D-env-n` |
| `MR-41`, `MR-48` | Check the framework response without DTO or manual parsing. Use the matcher from the doc notes. | `response.as(User.class).getName()` -> `.should(<matcher по полю из D-rest-n>)` |
| `MR-42` | Move the method from the test class to the steps class for this technology. Keep the call in the test. | `private Response sendPay()` in the test -> `PaySteps.sendPay()` |
| `MR-43` | Delete the log line. The framework writes requests to the report. | `log.info("ответ " + body);` -> no line |
| `MR-45` | Rename to lowerCamelCase. Rename all uses in this file. | `user_id` -> `userId` |
| `MR-47` | Read the settings in the framework way from the doc notes. If it is not there, use `blocked`. | `System.getProperty("url")` -> way from `D-env-n` |

## SQL

The code uses string concatenation to put a value in the SQL text.
Rewrite the query with parameters in the way that the framework provides.
Use the doc note about queries with parameters, with the `db` tag.
If there is no note, use status `blocked` and ask «как выполнить запрос с параметрами в DatabaseService».
Do not: `"SELECT name FROM pay WHERE id = '" + id + "'"`. Do: use query text with a parameter and the value as a separate argument, in the way from `D-db-n`.
Do not write `SELECT *`. List the columns that the test checks.

## MR-22

An empty `catch` suppresses the error. If the test does not expect the exception, remove `try/catch`. Let the test fail.
If the test checks that the exception occurs, use the framework check from the doc notes. If it is not there, use `blocked`.
Do not: `catch (Exception e) {}`. Do: use no `try/catch`.

## CONST

Move the literal to a constant in the test class. Rule `MR-42` permits test data constants in the test class.
The task gives the declaration. Choose `<ИМЯ>` from the meaning of the value at this location (rule `MR-40`).
Use UPPER_SNAKE_CASE and 1-4 words. Do not use a name that is already in the file.
Put the declaration with the other `private static final` declarations at the start of the class (rule `MR-1`).
Replace the literal with the name in all lines from «Где».
Do not: `private static final int VALUE_1 = 1500;`. Do: `private static final int PAY_AMOUNT = 1500;`.

## SHARED-CONST

The literal occurs in the test class and in 2 or more other tests. Put the constant in a shared constants class:
1. If a constants class exists in the project (`*Constants`, `*TestData` in the test package), add the constant there.
   If it does not exist, create `<Предметная область>Constants` in `<пакет теста без последней части>.constants`.
   Use `public final class`, a private constructor, and `public static final` fields.
2. Replace the literal with the constant name in the test class (lines from «Где»).
   Replace it in dependent tests from the task only if «Зависимые тесты, которые эта правка тоже меняет» lists them.
   If the line is `-` or «НЕ меняй», change only the test class.
3. Add an `import` for the constant to each changed file.

## DUP

A block of 5 or more lines occurs more than once. Move it to a method in a steps class.
Rule `MR-42` prohibits helper methods in the test class. Rule `MR-39` prohibits duplicates.
1. If a steps class for this technology exists in the project, add the method there.
   If it does not exist, create `<Предметная область>Steps` in `<пакет теста без последней части>.steps`.
2. Name the method for the action of the block (rule `MR-40`). Use the values that differ between the copies as parameters.
   Do not change or rename existing project methods.
3. Replace each copy in the test class with a method call. For dependent tests, follow item 2 of «SHARED-CONST».
Do not: `private void doStuff()` in the test class. Do: `PaySteps.payAndConfirm(PHONE, AMOUNT)`.

## FIX

The previous `check` found errors after the fixes.
These are a new code rule violation (line `MR-<n> <файл>:<строка>`) or a compilation error (line `КОМПИЛЯЦИЯ ...`).
Fix each line from «Что сделать» at the named location in the named file. For a violation, use section «MR» of this reference.
For a compilation error, use the error text (missing `import`, a typo in a name, or an incorrect type).
Change only files that this check has already changed. If you cannot fix the error without a change to the meaning of the test, use status `failed`. Put this line in the reason.

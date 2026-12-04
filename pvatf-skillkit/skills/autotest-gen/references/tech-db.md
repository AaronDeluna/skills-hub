# Guide: db (databases, DataSource, OpenSearch)

For the agent `pvatf-generator`. Search for the names below in the doc notes.
Use a name in code only if an entry `D-<tech>-<n>` or the project code confirms it.

## What to find in the doc notes

| Item | Names from kit examples |
|------|-------------------------|
| service | `DatabaseService`, `getService(DatabaseService.class)` |
| database client | `databaseService.dataBaseClient("<имя базы из настроек>")` |
| query | `.executeSelect("""<SQL>""")`, `.executeUpdate("""<SQL>""")` |
| checks | `.should(tableHaveSize(<n>))`, `.firstRow().should(haveCellValue("<колонка>", TextConditions.equalToText("<значение>")))`, `haveNonNullCellValue`, `haveColumn` |
| conditions | `TextConditions`, `NumberConditions`, `BooleanConditions` |
| OpenSearch | `OpenSearchService`, `getOpenSearchClient("<кластер>")`, `JsonMatchers` |

## How to write

1. Use a text block `"""..."""` for SQL and the `QUERY_*` constant from the plan. List columns explicitly:
   `SELECT id, status, price FROM orders WHERE id = ?`. Do not use `SELECT *`.
2. Use only `?` parameters for query values. Use the method from the doc notes.
   Do not use concatenation, `String.format` or `formatted`.
3. For multiple checks of one table, use one query and a `.should(...).firstRow().should(...)` chain.
   Do not use multiple identical SELECT queries.
4. Select a matcher for the expected result:
   | Expected result | Matcher |
   |-----------------|---------|
   | «поле X = Y», «сохраняется значение» | column value (`haveCellValue` + condition) |
   | «поле не пустое», «заполнено» | `haveNonNullCellValue` |
   | «есть колонка X» word for word | `haveColumn` |
   | «найдено N записей», «обновлена 1 строка» | `tableHaveSize(N)` |
5. The database name (`dataBaseClient("...")`) is the connection name from the project settings.
   Do not write the address or login in code.
6. To wait for an asynchronous record, use the wait mechanism from the doc notes. Do not use `Thread.sleep`.

## Do not -> do

- do not: `List<Map<String,Object>> rows = ...getResult(); assertEquals(1, rows.size());` ->
  do: `.executeSelect(QUERY_SELECT).should(tableHaveSize(1))`.
- do not: use the `OrderDto` class for a result row ->
  do: use matchers for columns.

## Fragment example (names are illustrative, check the doc notes)

```java
// Шаг 4: Проверить запись в таблице orders
orderDbSteps.selectOrder(QUERY_SELECT, orderId)
        .should(tableHaveSize(1))
        .firstRow()
        .should(haveCellValue("status", TextConditions.equalToText(EXPECTED_ACTIVE)));
```

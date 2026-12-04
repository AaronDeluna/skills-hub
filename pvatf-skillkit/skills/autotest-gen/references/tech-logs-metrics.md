# Reference: logs_metrics (Unified Audit, ЕФС and ППРБ journals, PVM-ABYSS, metrics, СУП)

For the agent `pvatf-generator`. Get framework names only from the doc notes (`D-audit-`, `D-journal-`,
`D-abyss-`, `D-metrics-`, `D-sup-`) or project code.

## What to find in the doc notes

| What is needed | Names from the kit examples |
|-----------|--------------------------|
| Audit | `AuditService`, `AuditFlow`, `auditFlow.unifiedAudit("<клиент>")`, `getValues(...)` |
| Journals | `JournalService`, `JournalFlow` (`ufs`, `pprb`), `JournalSearchRequest.Condition` |
| PVM-ABYSS | `UnofficialPvmAbyssClient`, `UnofficialPvmAbyssClientConfiguration.Builder`, `getRequiredValues(...)` |
| Metrics | `MetricService`, `MetricsFlow`, `metricsService("<клиент>")`, `getMetrics(...)` |
| Result | `ValidatableJson` and its checks (`filter(...)`, matchers from the doc notes) |
| Conditions | `NumberConditions.equalTo(...)`, `TextConditions` |

## How to write

1. Find the record by a value from a previous step (order ID, rqUID). Use a variable from the plan, not a literal.
2. Use the framework mechanism to wait for a record (record count condition, timeout from the doc notes). Do not use `Thread.sleep` or a loop.
3. Check record fields on `ValidatableJson` by the method in the doc notes. Do not use `assertThat(response).isNotNull()`. The search condition detects an empty result.
4. Get client names (`"audit"`, `"ufs"`, `"esa"`) from the project settings. If the settings have no names, use `blocked`.
5. Do not convert audit and journal records into an object. Do not use `AuditRecord` with `@Data`.

## Do not -> do

- do not: `assertThat(response).isNotNull(); response.filter("...").isNotEmpty();` -> do: check `ValidatableJson` with a matcher from the doc notes in one chain.

## Fragment example (names are placeholders, check them against the doc notes)

```java
// Шаг 5: Проверить запись аудита о смене статуса заказа
auditSteps.findByOrder(orderId).should(haveJsonValueEqualTo(JSON_PATH_EVENT_TYPE, EXPECTED_ORDER_STATUS_CHANGED));
```

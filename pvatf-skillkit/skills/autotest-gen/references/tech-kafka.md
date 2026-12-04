# Reference: kafka

For the agent `pvatf-generator`. The names below show what to find in the doc notes.
Use only items confirmed by a `D-kafka-<n>` record or project code in the code.

## What to find in the doc notes

| What is needed | Names from the kit examples |
|-----------|--------------------------|
| Service | `KafkaService`, `getService(KafkaService.class)` |
| Send | `kafkaService.producerClient("<продюсер из настроек>").sendRecord(<топик>, <ключ>, <значение>)` |
| Read | `kafkaService.consumerClient("<консьюмер из настроек>").subscribe(<топик>)` |
| Checks | `.should(KafkaMatchers.haveRecordsCount(NumberConditions.greaterThan(0)))`, other `KafkaMatchers` |

## How to write

1. Use a `TOPIC_*` constant for the topic (source `PROPERTIES_FILE`). Read the topic name from the settings with the key from the doc notes. Do not write the name as a string in the code.
2. Use the client names from the project framework settings for the producer and consumer (`*.properties` next to the environment configuration). If the project has no names, use `blocked`. Ask «как объявить продюсер и консьюмер Kafka в настройках».
3. Use the file `TESTDATA_FILE_REF` or a string from the body template for the message body from the test case (TC). Do not create an event object (`OrderCreatedEvent` with `@Data`).
4. If the doc notes require it, subscribe before the action that creates the message. To find a record by key or field, use the matcher from the doc notes. To wait, use the framework mechanism. Do not use a loop with `sleep`.

## Do not -> do

- do not: `/* TODO: bind consumerName */` -> do: use the name from the settings or `blocked`.
- do not: `ConsumerRecords<String,String> r = consumer.poll(...); assertTrue(r.count() > 0)` -> do: `.subscribe(TOPIC_ORDERS).should(KafkaMatchers.haveRecordsCount(NumberConditions.greaterThan(0)))`.

## Fragment example (names are placeholders, check them against the doc notes)

```java
// Шаг 2: Отправить сообщение о заказе в топик orders.created
orderKafkaSteps.sendOrderCreated(BODY_2, orderId);
// Шаг 3: Проверить сообщение в топике orders.processed
orderKafkaSteps.processedMessages().should(KafkaMatchers.haveRecordsCount(NumberConditions.greaterThan(0)));
```

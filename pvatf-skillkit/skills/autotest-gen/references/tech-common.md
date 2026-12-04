# Common rules for technology guides

This file is part of the `autotest-gen` skill. The agent `pvatf-generator` reads the guide `tech-<группа>.md`.
This file is for the main chat. It describes what the guides have in common and their structure.

1. **A guide is a hint, not a source.** The class and method names in the guides come from kit examples.
   Use them in code only if they are in the doc notes (`D-<tech>-<n>`) or the project code.
   If they are absent, the agent returns `blocked` with documentation questions.
2. **Fragment statuses** are only `ok`, `stub`, `blocked`. There are no others: not `DECLARED_ONLY`, `PARTIAL`, or `SUCCESS`.
3. **Checks** use framework matchers in `.should(...)` on the object that the framework returned.
   `assertEquals`, `assertThat`, `assertTrue`, `assertNotNull` and AssertJ are forbidden for all technologies (rule MR-29).
   If the doc notes have no matcher, return `blocked`. Ask «каким matcher проверить <что>».
4. **Constants** follow the «Источник» column of the plan for all technologies:
   `TEST_CLASS_STATIC_FINAL` is a `private static final` field; `PROPERTIES_FILE` is a settings key, with no value in code;
   `TESTDATA_FILE_REF` is a file in `src/test/resources/`.
5. Get the **framework service** once in the step class (a field or one private method).
   Do not get it in each method (MR-35).
6. **No response DTO.** Use one variable with an explicit type for the next step's value.
   Use the method from the doc notes (MR-41, MR-48).
7. **Each test case (TC) step** has a `// Шаг <номер>: <действие>` comment in the fragment body.
   Without it, `at_tools.py check` treats the step as not generated.

| Plan group | Guide | Doc notes tags |
|--------------|---------|-----------------|
| `integration` | `tech-integration.md` | `rest`, `grpc`, `graphql`, `websocket` |
| `db` | `tech-db.md` | `db`, `opensearch` |
| `kafka` | `tech-kafka.md` | `kafka` |
| `ui` | `tech-ui.md` | `ui` |
| `mobile` | `tech-mobile.md` | `mobile` |
| `logs_metrics` | `tech-logs-metrics.md` | `audit`, `journal`, `abyss`, `metrics`, `sup` |
| `tools` | `tech-tools.md` | `fixtures`, `timeouts`, `testcontainers`, `sbermock`, `openshift`, `dataconverter`, `toggler`, `launcher` |
| `other` | `tech-other.md` | `value`, `session`, `invocation` |

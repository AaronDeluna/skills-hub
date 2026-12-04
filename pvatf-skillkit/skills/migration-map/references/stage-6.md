# Stage 6 - Show the map to the user and get approval

This is part of the `migration-map` skill. For general rules, see `references/core-rules.md`. For map rules and stage order, see `SKILL.md`.

1. Set `map_status: review` in the header.
2. Show the user a summary: the passport (2-3 lines), and the technology table with order, migration decisions, and `keep` reasons. Show the count of `G` matrix rows, `A` problems, and migration units by phase. Show **all open questions** from section 6. Show the architecture plan separately: the package tree and new classes with their responsibilities (sections 2 and 3 of `ARCHITECTURE.md`). Tell the user that they can change it before approval.
3. **Questions first, then approval.** At this stage, there are normally no questions left (the gate before Stage 5). If section 6 still has an unanswered question (`ответ: -`), do NOT approve the map. Ask the user to answer each question. When the user answers, enter the answer in section 6. Immediately update the map and cards from it: `G` and `L` rows and migration units. While any question is unanswered, `map_status` stays `review`.
4. If no questions are unanswered, ask one question: «Карту утверждаем? да / нет (что
   поправить)».
   - «да» -> `map_status: approved`. Say: «Откройте новый чат и напишите: `/orchestrator Продолжи миграцию`».
   - Changes -> apply them to the map and cards. Show the map again.

**Update the map** (the map is already `approved`, but the project changed or «Входящие» accumulated):
Do not rebuild anything. Examine each item in section 5 «Входящие». Turn each item into a new migration unit or a question for the user. Put a new migration unit at the end of the applicable phase. Use the next free number `M-<nnn>`. It must be greater than every number in the table, its «В архиве» row, and the `units/` folder. Items for a technology whose `tech` migration unit is not yet `done` become substeps at the end of its card. Put them before the `review` substep if it is not yet complete. Items from review marked «крупно» (split a class, remove an intermediary layer) become `arch` migration units. Add another `review` migration unit for the affected files after them. Do not change completed migration unit statuses. Show the changes and get «да» again.

If `scope` changed from `full` to `core`, rewrite incomplete `core` substep cards for `in-place` mode (Stage 5, mode table). Do not change completed substeps.

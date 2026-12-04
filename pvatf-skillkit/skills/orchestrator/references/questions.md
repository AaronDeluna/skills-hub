# Open questions for the user

This file is part of skill `orchestrator`. Open it only when SKILL.md directs you here.

1. This also applies when the user wrote «продолжи миграцию». Do NOT continue migration. Show the questionnaire.
   Write politely and address the user with «вы». Do not reproach the user.
   Start with: «Прежде чем продолжить миграцию, нужны ваши ответы - в карте остались открытые вопросы:».
   Then show ALL questions from section 6 of the map that have `ответ: -`, per this template:
   ```
   Q-<n>. <текст вопроса>
   Где это в проекте: <файл>:<строка>
   Варианты ответа:
     1) дам полный путь к драфт-проекту Platform V (проект-пример).
   ```
   Use the options from the question's «Варианты ответа» field in the map. If the field is absent, use this one option.
   The user writes a custom answer in the input field. A separate «отвечу сам» option is not needed.
   Do not add «Другое» («Свой вариант», «Иное», «Укажу своё значение», «Напишу в чате»).
   The question window always has a field for a custom answer as its last item.
   End with: «Ответьте, пожалуйста, на каждый вопрос: номер вопроса и вариант».
2. The user answered (in this chat or with answers in a new chat):
   - write the answer exactly in section 6 of the map in place of `-`;
   - if the unit for the question was `blocked`, set it to `todo` in the section 4 table and in the card.
     Add the user's answer to section «Блокер» in the card;
   - if the answer has the full path to the example project or the framework source, write it in the map passport.
     Use line «Проект-пример» or «Исходники фрейма». Do not access this path yourself.
     An agent of the skill you start will examine it;
   - if the answer is «запусти поиск по документации ещё раз», this is also an answer. Write it down.
     Start the skill that sent the question (`migration-map` if the map is still under construction or the question is about `G`/`T`;
     `migration-step` for the unit if the question is about a unit);
   - if the answer changes the map (a different replacement, no migration for a technology, a new unit), start `migration-map` in update mode (Stage 6).
     Pass it the answer.
3. If not all questions have answers, record the available answers and stop. Do not start units.
4. If no unanswered questions remain, run `next_action.py` again in this chat (SKILL.md, Step 2).

Do not answer the questions yourself. Do not regard a question as «неважным».
If the path to the draft project is already in the map passport, do not offer option 2 (the example was already examined). Keep option 1.

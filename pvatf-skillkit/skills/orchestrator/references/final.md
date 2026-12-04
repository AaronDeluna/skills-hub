# Migration final

This is part of the `orchestrator` skill. Open it only when SKILL.md directs you here.

1. Say that all map units are complete and the migration review found no issues. Give the round number.
2. Check section «5. Входящие» of the map. If it has unprocessed items, tell the user. Offer to run `migration-map` (map update) to convert them into units.
3. Name the reports: `.gigacode/data/migration/MIGRATION-REVIEW.md` and `.gigacode/data/migration/review/*.md`.
   Offer: «Напишите: `/orchestrator проверь зависимости` - после миграции в сборке часто остаются старые библиотеки и разные версии одной библиотеки».
4. **Service folder.** Ask one question: «Миграция завершена. Удалить служебные файлы
   миграции `.gigacode/data/migration/`? да / нет». Only after the answer «да», run:
   `git rm -r --cached .gigacode/data/migration 2>/dev/null; rm -r .gigacode/data/migration`.
   Without «да», do not delete anything. If units remain incomplete, questions remain open, or `review_status` is not `clean`, do not offer deletion.

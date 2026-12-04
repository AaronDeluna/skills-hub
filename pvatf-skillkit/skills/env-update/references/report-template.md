# ENV-UPDATE.md template

This file is part of the `env-update` skill. The path is `.gigacode/data/autotest/ENV-UPDATE.md`.
Use the template verbatim. Fill only `<...>`.
For a subsequent update, rewrite the file.
Rename the old file to `ENV-UPDATE-<from>-<to>.md`.
Then run `env_update.py reset` - SKILL.md, step 1.

```markdown
---
update_status: in-progress
update_stage: 1
from: -
to: -
before_status: -
started: <дата время>
---

# Обновление фрейма PVATF

## Объявления версии
<вывод env_update.py versions, этап 2>

## Изменения
| Имя | Что изменилось | Версия | Мест в проекте |
|-----|----------------|--------|----------------|

## Файлы сборки
<строки ИЗМЕНЕНО из этапа 6>

## Исправления
| Место | Было | Стало | Основание |
|-------|------|-------|-----------|

## Осталось человеку
- нет

## Журнал
| Этап | Итог |
|------|------|
```

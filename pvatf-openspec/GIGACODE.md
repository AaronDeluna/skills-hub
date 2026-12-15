# pvatf-openspec

Скиллы фрейма PVATF поверх OpenSpec: изменение `openspec/changes/<имя>/` -> proposal -> tc -> design -> tasks -> apply.

- Точка входа - скилл `pvatf-kit-orchestrator` (команда `/opsx-pvatf-kit`): он выбирает изменение и следующий шаг.
- Артефакты изменения пишут скрипты `os_artifacts.py` и `os_work.py`, не ты: инструкцию артефакта бери из
  `openspec instructions <артефакт> --change <имя> --json`, не по памяти.
- Ванильные скиллы `openspec-*`, если установлены, для изменений PVATF не используй.

# pvatf-openspec

Набор PVATF (автотесты по ТК, окружение, обновление фрейма, ревью, разметка,
зависимости) поверх OpenSpec. Каждая работа - изменение `openspec/changes/<имя>/`:
proposal -> tc -> design -> tasks -> apply -> архив. Схема у всех работ одна - `pvatf-autotests`.
Миграции проекта на фрейм в этом наборе нет: её ведёт набор `pvatf-skillkit`. Артефакты пишут скрипты набора,
модель только запускает их; apply выполняют скиллы набора и агенты pvatf-*.

| Что | Где |
|-----|-----|
| Установка и как пользоваться | [INSTALL.md](INSTALL.md) |
| Версии и что поменялось | [CHANGELOG.md](CHANGELOG.md). Версия набора - `gigacode-extension.json`, версия скилла - `metadata.version` в шапке `SKILL.md` |
| Схема всех работ | `openspec/schemas/pvatf-autotests/` (proposal -> tc -> design -> tasks). У работ без ТК артефакт tc - отметка «ТК не нужен» |
| Создание изменений и «что дальше» | `skills/pvatf-kit-orchestrator/scripts/os_work.py` |
| Старый класс целиком | `skills/pvatf-kit-autotest-plan/scripts/os_class.py`. Планы тестов - `tests/<ключ>/` внутри изменения |
| Разбор старого кода и проверка плана | `code_read.py` и `plan_review.py` скилла `pvatf-kit-autotest-plan`, агенты `pvatf-code-analyst` и `pvatf-plan-checker` |
| Артефакты автотеста | `skills/pvatf-kit-autotest-plan/scripts/os_artifacts.py`. Артефакты других работ он передаёт `os_work.py` |
| Разметка тестов | `skills/pvatf-kit-orchestrator/references/markup.md`, агенты `pvatf-markup-analyst` и `pvatf-marker` |
| Ревью кода автотеста | `at_review.py` скилла `pvatf-kit-autotest-gen` (`at_tools.py review`), агент `pvatf-reviewer`: после каждого G и после check; потом ревью слоя шагов (`review <ключ> layer`), агент `pvatf-step-reviewer` |
| Точка входа | скилл `pvatf-kit-orchestrator`, `references/work.md` (режим OpenSpec) |

Всё по работе лежит в `openspec/changes/<имя>/` (план автотеста или план работ - это `design.md` изменения,
рабочие файлы - `outputs/`), общее для проекта - в `openspec/pvatf/`. Пути считает `skills/*/scripts/pvatf_paths.py`.
В проекте без `openspec/config.yaml` набор работает в обычном режиме (файлы в `.gigacode/data/`), без миграции.

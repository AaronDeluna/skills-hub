# Установка pvatf-openspec

Набор PVATF поверх OpenSpec: каждая работа - изменение `openspec/changes/<имя>/` с артефактами
proposal -> tc -> design -> tasks -> apply -> архив. Документ читается человеком и агентом:
агенту достаточно сказать «установи pvatf-openspec по INSTALL.md» - он идёт по шагам.

## Пререквизиты

1. CLI OpenSpec 1.12 или новее (Node.js 20.19+):
   ```
   npm install -g @fission-ai/openspec@latest
   openspec --version
   ```
2. GigaCode CLI: `gigacode --version`.
3. Python 3.8+ - скрипты набора.

## 1. Скиллы, агенты, команды

Вариант А - расширение GigaCode (каталог этого пакета в клоне):
```
gigacode
/extensions install /полный/путь/к/pvatf-openspec
```
Агенты расширение не ставит: скопируйте `agents/` пакета в `.gigacode/agents/` проекта.

Вариант Б - копированием в проект:

| Из пакета | В проект |
|-----------|----------|
| `skills/*` | `.gigacode/skills/` |
| `agents/*` | `.gigacode/agents/` |
| `commands/*` | `.gigacode/commands/` |

## 2. Каталог openspec/ проекта

Отдельный проект автотестов (основной случай):

| Из пакета | В проект |
|-----------|----------|
| `openspec/schemas/pvatf-autotests/` | `openspec/schemas/pvatf-autotests/` |
| `openspec/config-example/config.yaml` | `openspec/config.yaml` (поправить `context`) |

Создайте пустые `openspec/changes/` и `openspec/specs/`, если их нет.
`openspec init` / `openspec update` не запускайте - они перезапишут скиллы стандартными.

Автотесты в репозитории сервиса, где уже стоит openspec-de: вторую основную схему не ставьте.
Скопируйте только схему `pvatf-autotests` в `openspec/schemas/` - изменения
набора создаются с явной схемой (`openspec new change --schema ...`, это делает os_work.py),
`schema:` в config.yaml не меняйте.

## 3. Проверка

```
openspec --version
openspec schema validate pvatf-autotests
ls .gigacode/skills/de-pvatf-orchestrator/SKILL.md .gigacode/agents/pvatf-generator.md .gigacode/agents/pvatf-artifacts.md .gigacode/agents/pvatf-planner.md .gigacode/agents/pvatf-code-analyst.md .gigacode/agents/pvatf-plan-checker.md .gigacode/agents/pvatf-reviewer.md
python3 .gigacode/skills/de-pvatf-orchestrator/scripts/os_work.py next
```
Последняя команда печатает `ИЗМЕНЕНИЯ: нет` и `ДЕЙСТВИЕ: создай изменение ...` - всё стоит.

## Как пользоваться

В чате GigaCode: `/opsx-de-pvatf <просьба>` (или команда `/pvatf <просьба>`).

| Просьба | Изменение |
|---------|-----------|
| «сгенерируй автотест по CMN-T120» | `autotest-cmn-t120` (схема pvatf-autotests) |
| «переведи весь класс old/ClientTest.java» | `autotest-class-clienttest`: сначала план и задачи всех тестов, потом код. ТК не нужен |
| «проверь тест-кейс CMN-T120» | `autotest-cmn-t120` с остановкой после артефакта tc; «сгенерируй автотест по CMN-T120» снимает остановку |
| «настрой окружение» | `env-setup` |
| «обнови фрейм» | `frame-update` |
| «мигрируй проект на PVATF» | изменения нет: миграцию ведёт набор `pvatf-skillkit` |
| «проверь автотест src/test/java/.../XTest.java» | `autotest-review-xtest` |
| «разметь тесты» | `markup` |
| «проверь зависимости» | `deps-review` |
| «продолжи» | следующее действие по активному изменению |

Код задачи в просьбе («по задаче ABCDE-123») попадает в имя изменения: `abcde-123-autotest-cmn-t120`.

## Где что лежит

| Что | Где |
|-----|-----|
| Работа (автотест, окружение, ревью, ...) | `openspec/changes/<имя>/`: `proposal.md`, `tc/`, `design.md`, `tasks.md`, рабочие файлы скиллов - `outputs/` |
| План автотеста по ТК | `design.md` изменения `autotest-<ключ>`; ТК и его проверка - `tc/<ключ>.md` |
| Общее для проекта | `openspec/pvatf/`: конспект документации фрейма (`doc-notes/`), паспорт окружения `env/ENV.json`, `env/release-notes.md` |
| Готовые работы | `openspec/changes/archive/<дата>-<имя>/` после архива |

Каталога `.gigacode/data/` в режиме OpenSpec нет.

## Переход с версии 0.3

- Схемы `pvatf-work` больше нет. Удалите `openspec/schemas/pvatf-work/` из проекта.
  Незаконченное изменение со схемой `pvatf-work` скрипт `os_work.py` сам переводит на `pvatf-autotests`.
- Скиллов `de-pvatf-migration-*` и агентов `pvatf-checker`, `pvatf-executor` больше нет. Удалите их из `.gigacode/`.
  Миграцию ведите набором `pvatf-skillkit`.

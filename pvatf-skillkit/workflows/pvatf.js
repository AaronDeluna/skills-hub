export const meta = {
  name: 'pvatf',
  description: 'Конвейер набора PVATF от просьбы до результата. Следующее действие выбирает скрипт next_action.py, а не модель. Каждый скилл ведёт агент pvatf-manager. Код пишут только агенты-исполнители, задания им выдаёт этот workflow. Результат проверяют скрипты: компиляция, проверки, прогон теста. Workflow идёт по действиям, пока задача не закончена или не нужен человек.',
  whenToUse: 'Запускает только скилл orchestrator, шаг 3. Аргумент - объект {"arg": "<аргумент next_action.py из шага 2>", "request": "<просьба человека дословно>"}.',
  phases: [
    { title: 'Маршрут', detail: 'next_action.py печатает ДЕЙСТВИЕ; workflow выполняет ровно его' },
    { title: 'Скилл', detail: 'pvatf-manager идёт по шагам скилла; агенты-исполнители получают задания дословно от workflow' },
    { title: 'Юнит миграции', detail: 'workflow pvatf-unit: исполнитель, компиляция, unit.py check, проверяющий, судьи, чекпоинт, коммит' },
    { title: 'Итог', detail: 'скрипт подтверждает результат: тест прошёл на текущем коде, юнит закрыт' },
  ],
}

// ---------- настройки запуска ----------

const input = typeof args === 'string' ? { arg: args } : (args || {})
const ARG0 = oneLine(input.arg).replace(/\\/g, '/')   // путь Windows: Python понимает и прямые косые
const REQUEST = String(input.request || '').trim()
const ANSWER = input.answer === true                    // REQUEST - ответ человека на вопрос прошлого запуска
const MAX_ACTIONS = posInt(input.max_actions, 40)   // действий next_action.py за один запуск
const MAX_ROUNDS = posInt(input.max_rounds, 40)     // вызовов менеджера на один скилл
let MODELS = input.models && typeof input.models === 'object' ? input.models : {}   // + .gigacode/workflows/models.json
const UNIT_OPTIONS = input.unit && typeof input.unit === 'object' ? input.unit : {}

const PY = 'python3'
const ORCH = '.gigacode/skills/orchestrator/scripts'
const NEXT = `${PY} ${ORCH}/next_action.py`
const STATE = `${PY} ${ORCH}/wf_state.py`
const QUEUE = `${PY} ${ORCH}/autotest_queue.py`
const AT = `${PY} .gigacode/skills/autotest-gen/scripts/at_tools.py`

/** Агенты-исполнители набора: им менеджер может передать задание. */
const KIT_AGENTS = ['pvatf-checker', 'pvatf-code-analyst', 'pvatf-docs', 'pvatf-env-fixer', 'pvatf-examples',
  'pvatf-executor', 'pvatf-generator', 'pvatf-marker', 'pvatf-markup-analyst', 'pvatf-reviewer']
/** Сабагент без своего агента в наборе: промпт целиком из файла скилла (migration-map, migration-review). */
const GENERIC = 'сабагент'
/** Агенты, которые меняют файлы проекта: только по одному, никогда одновременно. */
const WRITERS = ['pvatf-env-fixer', 'pvatf-executor', 'pvatf-generator', 'pvatf-marker']
const READERS_AT_ONCE = 3

/** ДЕЙСТВИЯ, на которых workflow останавливается и отдаёт ход оркестратору (его таблица шага 2). */
const STOPS = ['финал', 'ядро готово', 'очередь пройдена', 'нельзя', 'нечего делать', 'заблокировано',
  'нужна миграция', 'нет агентов', 'проверка не сходится', 'вопросы', 'вопросы разметки', 'одобрение карты',
  'карта повреждена', 'autotest-plan', 'autotest-review']
/** Из них - задача выполнена. */
const SUCCESS = ['финал', 'ядро готово', 'очередь пройдена']

// ---------- схемы ответов ----------

const RUN = {
  type: 'object', required: ['results'],
  properties: {
    results: {
      type: 'array',
      items: {
        type: 'object', required: ['command', 'exit', 'output'],
        properties: { command: { type: 'string' }, exit: { type: 'integer' }, output: { type: 'string' } },
      },
    },
  },
}
const MANAGER = {
  type: 'object', required: ['status', 'summary'],
  properties: {
    status: { type: 'string', enum: ['delegate', 'done', 'question', 'error'] },
    delegate: {
      type: 'array',
      items: {
        type: 'object', required: ['agent', 'task'],
        properties: {
          agent: { type: 'string', description: `агент набора или «${GENERIC}» - сабагент по промпту из файла скилла` },
          task: { type: 'string', description: 'задание агенту дословно' },
          writes: { type: 'boolean', description: `только для «${GENERIC}»: true, если он меняет файлы` },
        },
      },
    },
    resume: { type: 'string', description: 'шаг скилла, с которого продолжить, и что сделать с ответом агента' },
    summary: { type: 'string', description: 'done/error - итог скилла по его шаблону; question - вопрос человеку' },
    key: { type: 'string', description: 'ключ тест-кейса, если скилл с ним работал; нет - пустая строка' },
  },
}

// ---------- помощники ----------

function oneLine(value) {
  return String(value || '').replace(/\s+/g, ' ').trim()
}

function posInt(value, fallback) {
  return Number.isInteger(value) && value > 0 ? value : fallback
}

function lines(text) {
  return String(text || '').split('\n').map(l => l.trimEnd()).filter(l => l.trim() !== '')
}

function head(text, n) {
  return lines(text).slice(0, n).join('\n')
}

/** Аргумент уходит в командную строку: кавычки и управляющие символы оболочки не пропускаем. */
function safe(value) {
  return !/[;&|`$<>"'\\\n\r]/.test(value)
}

/** Опции агента: модель для роли, если человек её задал в args.models. */
function opts(role, extra) {
  const model = MODELS[role]
  return typeof model === 'string' && model ? { ...extra, model } : extra
}

/** Команды через агента pvatf-runner; вывод - как есть. Ответ не на все команды - ошибка. */
async function run(label, commands) {
  const prompt = 'Выполни команды по порядку, из корня проекта, и верни код выхода и вывод каждой.\n'
    + commands.map((c, i) => `${i + 1}. ${c}`).join('\n')
  for (let attempt = 0; attempt < 2; attempt++) {
    const answer = await agent(prompt, opts('pvatf-runner', { agentType: 'pvatf-runner', schema: RUN, label: attempt ? `${label} (повтор)` : label }))
    if (answer && Array.isArray(answer.results) && answer.results.length === commands.length) {
      return answer.results
    }
  }
  throw new Error(`pvatf-runner не вернул вывод команд: ${label}`)
}

function parseNext(output) {
  const text = String(output || '')
  return {
    action: oneLine((text.match(/ДЕЙСТВИЕ:\s*(.*)/) || [])[1]),
    why: oneLine((text.match(/ПОЧЕМУ:\s*(.*)/) || [])[1]),
    notes: [...text.matchAll(/ЗАМЕТКА:\s*(.*)/g)].map(m => oneLine(m[1])),
  }
}

const KEY_RE = /\b([A-Z][A-Z0-9]*-T[0-9]+|NOTC-[0-9]+)\b/

// ---------- ход работы ----------

const ctx = { root: '', steps: [], units: [], items: [], human: [], report: '', request: REQUEST, answer: null }

function finish(status, firstLine, extra) {
  return {
    status,                                   // done | stop | question | manual | error
    first_line: firstLine,
    action: '', skill_action: '', why: '', notes: [],
    ...(extra || {}),
    report: ctx.report,                       // итог последнего скилла по его шаблону
    steps: ctx.steps,                         // ДЕЙСТВИЯ по порядку
    units: ctx.units,                         // юниты миграции, закрытые в этом запуске
    queue_items: ctx.items,                   // пункты очереди, доведённые в этом запуске
    human: ctx.human,                         // что осталось на человеке
  }
}

/** Задача выполнена: ответы человека прошлых запусков больше не нужны. */
async function done(what, extra) {
  await run('ответы человека', [`${STATE} clear`])
  return finish('done', `Задача выполнена: ${what}`, extra)
}
const notDone = (why, extra) => finish('stop', `Задача не выполнена: ${why}`, extra)

/** Просьба для командной строки: %-кодировка, только буквы, цифры и - _ . % */
function encode(text) {
  return encodeURIComponent(text).replace(/[!'()*~]/g, c => `%${c.charCodeAt(0).toString(16).toUpperCase()}`)
}

/** Вопрос человеку: wf_state.py запоминает аргумент и исходную просьбу; следующий /orchestrator продолжит с ответом. */
async function ask(firstLine, why, extra) {
  await run('вопрос человеку', [`${STATE} ask ${ARG0}${ctx.request ? ` --request ${encode(ctx.request)}` : ''}`.replace(/ +/g, ' ')])
  return finish('question', firstLine, { ...(extra || {}), why })
}

/** Вход скилла: что передать ему из ДЕЙСТВИЯ (таблица шага 2 оркестратора). */
function skillFor(action) {
  let m
  if (action === 'migration-map') {
    return { skill: 'migration-map', family: 'migration', input: ARG0 === 'update-map'
      ? 'Режим обновления карты (Этап 6).'
      : 'Технологии, пути к проекту-примеру и исходникам фрейма, ответы на вопросы - из просьбы человека дословно.' }
  }
  if (action === 'migration-review') {
    return { skill: 'migration-review', family: 'migration',
      input: 'Названные человеком старые библиотеки - из просьбы дословно.' }
  }
  if (action === 'env-check') return { skill: 'env-check', family: 'other', input: 'Режим check.' }
  if (action === 'env-setup') {
    return { skill: 'env-check', family: 'other', input: 'Режим setup. Путь к проекту-примеру - из просьбы человека, если он есть.' }
  }
  if (action === 'env-init') {
    return { skill: 'env-check', family: 'other', input: 'Режим init. groupId, artifactId, пакет и путь к проекту-примеру - из просьбы человека, если они есть.' }
  }
  if ((m = action.match(/^env-setup (\S+)$/))) {
    return { skill: 'env-check', family: 'autotest', key: m[1], input: `Режим setup с ключом ${m[1]}: окружение под этот тест-кейс `
      + '(модули фрейма, драйвер, сервисы, подключения из ТК). Это шаг генерации, а не просьба человека - не спрашивай, нужно ли.' }
  }
  if (action === 'env-update') {
    return { skill: 'env-update', family: 'other', input: 'Названная версия и слово «откати» - из просьбы человека дословно, если они есть.' }
  }
  if ((m = action.match(/^autotest-plan (.+)$/))) {
    const key = (m[1].match(KEY_RE) || [])[1] || ''
    return { skill: 'autotest-plan', family: 'autotest', key, input: `Артефакт или ключ тест-кейса: ${m[1]}. `
      + 'Нет `.gigacode/data/autotest/<ключ>/TC.md` -> скилл загрузит ТК из Zephyr по ключу (его шаг 1).' }
  }
  if ((m = action.match(/^autotest-gen (\S+) запуск$/))) {
    return { skill: 'autotest-gen', family: 'autotest', key: m[1], input: `Ключ: ${m[1]}. Режим запуска (шаги 8-10), человека не спрашивай. `
      + 'Слова «отчёт» и «уже запускал сам» - из просьбы человека дословно, если они есть.' }
  }
  if ((m = action.match(/^autotest-gen (\S+)$/))) {
    return { skill: 'autotest-gen', family: 'autotest', key: m[1], input: `Ключ: ${m[1]}.` }
  }
  if ((m = action.match(/^autotest-review (.+)$/))) {
    return { skill: 'autotest-review', family: 'other', input: `Файл теста: ${m[1]}. Слово «откати» - из просьбы человека дословно, если оно есть.` }
  }
  if (action === 'dependency-review') {
    return { skill: 'dependency-review', family: 'other', input: 'Слова «сборку не запускай» - из просьбы человека дословно, если они есть.' }
  }
  return null
}

/** ДЕЙСТВИЕ - сама цель просьбы (аргумент шага 2), а не предусловие другого процесса. */
function isTarget(action) {
  const [first, mode] = ARG0.split(' ')
  // env init в проекте со сборкой: next_action.py даёт env-setup - это и есть цель
  if (first === 'env') return action === `env-${mode || 'check'}` || (mode === 'init' && action === 'env-setup')
  if (first === 'review') return /^autotest-review /.test(action)
  if (first === 'deps') return action === 'dependency-review'
  if (first === 'check-migration') return action === 'migration-review'
  return false
}

/** Не больше n задач одновременно; результат - по позициям. */
async function limited(thunks, n) {
  const out = []
  for (let i = 0; i < thunks.length; i += n) {
    out.push(...await parallel(thunks.slice(i, i + n)))
  }
  return out
}

/** Задания агентам: пишущие - строго по одному, читающие - не больше READERS_AT_ONCE одновременно. */
async function dispatch(skill, round, list) {
  const label = (d, i) => `${skill}: ${d.agent} (раунд ${round}${list.length > 1 ? `, ${i + 1}` : ''})`
  const call = (d, i) => agent(d.task, opts(d.agent, d.agent === GENERIC ? { label: label(d, i) } : { agentType: d.agent, label: label(d, i) }))
  if (list.some(d => WRITERS.includes(d.agent) || (d.agent === GENERIC && d.writes === true))) {
    const answers = []
    for (let i = 0; i < list.length; i++) answers.push(await call(list[i], i))
    return answers
  }
  return limited(list.map((d, i) => () => call(d, i)), READERS_AT_ONCE)
}

/**
 * Скилл ведёт агент pvatf-manager. Задания исполнителям он не выполняет, а возвращает (status: delegate):
 * workflow запускает агента и возвращает менеджеру ответ в следующем вызове. Состояние - в файлах .gigacode/data/.
 */
async function runSkill(skill, file, inputText, why) {
  phase('Скилл')
  log(`скилл ${skill}: ${file}`)
  const intro = `Проект: ${ctx.root}\nСкилл: ${skill}\nФайл скилла: ${file} - прочитай его целиком и иди по его шагам.\n`
    + `Вход скилла: ${inputText}\n${why ? `ДЕЙСТВИЕ оркестратора: ${why}\n` : ''}`
    + `Просьба человека дословно: ${ctx.request || '-'}\n`
    + (ctx.answer !== null
      ? `Ответ человека на вопрос, который скилл задал в прошлом запуске, дословно: ${ctx.answer || '-'}\n`
        + 'Сначала запиши ответ туда, куда велит скилл. Скилл копит ответы до последнего вопроса -> допиши ответ в '
        + '.gigacode/data/WF-ANSWERS.md (вопрос и ответ одной строкой) и прочитай этот файл: в нём все ответы прошлых запусков.\n'
      : '')
    + 'Работаешь по правилам агента pvatf-manager.'
  ctx.answer = null        // ответ человека получает только первый скилл запуска
  const history = []
  let prompt = `Задача: выполни скилл\n${intro}`
  let lastSig = ''
  let same = 0
  for (let round = 1; round <= MAX_ROUNDS; round++) {
    let answer = await agent(prompt, opts('pvatf-manager', { agentType: 'pvatf-manager', schema: MANAGER, label: `${skill}: менеджер, раунд ${round}` }))
    if (!answer) {
      log(`менеджер ${skill} не ответил по схеме - повтор`)
      answer = await agent(prompt, opts('pvatf-manager', { agentType: 'pvatf-manager', schema: MANAGER, label: `${skill}: менеджер, раунд ${round} (повтор)` }))
    }
    if (!answer) return { status: 'error', summary: `агент pvatf-manager 2 раза не ответил по схеме (скилл ${skill}, раунд ${round})`, key: '' }
    if (answer.status !== 'delegate') {
      return { status: answer.status, summary: String(answer.summary || ''), key: oneLine(answer.key) }
    }
    const list = Array.isArray(answer.delegate) ? answer.delegate.filter(d => d && d.agent && d.task) : []
    const wrong = list.filter(d => !KIT_AGENTS.includes(d.agent) && d.agent !== GENERIC).map(d => d.agent)
    if (!list.length || wrong.length) {
      const reason = !list.length ? 'список заданий пуст' : `таких агентов нет в наборе: ${wrong.join(', ')}`
      log(`задание менеджера отклонено: ${reason}`)
      history.push(`${round}. задание агентам отклонено: ${reason}`)
      prompt = `Задача: продолжи\n${intro}\nТвой прошлый ответ delegate отклонён: ${reason}. Агенты набора: ${KIT_AGENTS.join(', ')}, или «${GENERIC}». `
        + `Продолжи с того же места: ${answer.resume || '-'}`
      continue
    }
    const sig = JSON.stringify(list)
    same = sig === lastSig ? same + 1 : 1
    lastSig = sig
    if (same >= 3) {
      return { status: 'error', summary: `менеджер 3 раза подряд выдал одно и то же задание агенту ${list[0].agent} - нет прогресса`, key: oneLine(answer.key) }
    }
    log(`раунд ${round}: ${list.map(d => d.agent).join(', ')} · дальше: ${oneLine(answer.resume)}`)
    const answers = await dispatch(skill, round, list)
    history.push(`${round}. ${list.map(d => d.agent).join(', ')} -> ${oneLine(answer.resume) || '-'}`)
    prompt = `Задача: продолжи\n${intro}\n\nХод работы до тебя (раунды):\n${history.slice(-15).join('\n')}\n\n`
      + `Ты остановился на: ${answer.resume || '-'}\nОтветы агентов дословно:\n\n`
      + list.map((d, i) => `### ${d.agent}, задание ${i + 1}\n${answers[i] === null || answers[i] === undefined ? 'АГЕНТ НЕ ОТВЕТИЛ (ошибка или таймаут)' : String(answers[i])}`).join('\n\n')
      + '\n\nСделай с ответами то, что велит скилл, и иди по его шагам дальше.'
  }
  return { status: 'error', summary: `скилл ${skill} не закончился за ${MAX_ROUNDS} вызовов менеджера - запустите снова: /orchestrator продолжи`, key: '' }
}

/** Итог автотеста подтверждает скрипт: at_tools.py done. «Выполнено» - только при прогоне на текущем коде. */
async function autotestGate(key) {
  phase('Итог')
  const [r] = await run(`итог ${key}`, [`${AT} done ${key}`])
  const passed = /ИТОГ: тест прошёл на текущем коде/.test(r.output)
  const itog = (String(r.output).match(/ИТОГ:.*$/m) || [''])[0]
  log(`${key}: ${itog || head(r.output, 2)}`)
  return { passed, itog: itog || head(r.output, 5), output: head(r.output, 30) }
}

/**
 * Юнит миграции: режим менеджера - workflow pvatf-unit; юнит markup - скилл у менеджера (код правит pvatf-marker);
 * режим «сам» - код правит тот, кто ведёт скилл, а pvatf-manager код не правит -> юнит отдаётся основному чату.
 */
async function unitFlow(id) {
  phase('Юнит миграции')
  const result = await workflow('pvatf-unit', { ...UNIT_OPTIONS, unit: id, models: MODELS })
  if (!result) return { ok: false, reason: `workflow pvatf-unit не вернул результат (${id})` }
  if (result.status === 'manual') return { ok: false, manual: true, reason: result.reason || 'режим исполнения «сам»' }
  if (result.status === 'skill') {
    log(`${id}: ${result.reason} - юнит ведёт менеджер по скиллу migration-step`)
    const res = await runSkill('migration-step', '.gigacode/skills/migration-step/SKILL.md', `Юнит ${id}. ${result.reason}`, `migration-step ${id}`)
    ctx.report = res.summary
    if (res.status === 'done') {
      ctx.units.push(id)
      return { ok: true }
    }
    return { ok: false, reason: res.summary || res.status, question: res.status === 'question' }
  }
  if (Array.isArray(result.human)) ctx.human.push(...result.human)
  ctx.report = result.summary || ctx.report
  if (result.status === 'done') {
    ctx.units.push(id)
    return { ok: true }
  }
  if (result.status === 'paused') {
    // юнит остановился по tech-flow.md, п.5 (дописан подшаг, scope: core): следующее ДЕЙСТВИЕ решит next_action.py
    log(`${id}: пауза - ${result.reason || ''}`)
    return { ok: true, paused: true }
  }
  return { ok: false, reason: `${id}: ${result.status}${result.step ? ` (${result.step})` : ''} - ${result.reason || ''}` }
}

// ---------- запуск ----------

if (!safe(ARG0)) {
  return finish('error', 'Задача не выполнена: в аргументе workflow есть кавычки или управляющие символы оболочки', { why: ARG0 })
}

phase('Маршрут')
const [rootResult] = await run('корень проекта', [`${STATE} root`])
ctx.root = lines(rootResult.output)[0] || ''
if (rootResult.exit !== 0 || !ctx.root) {
  return finish('error', 'Задача не выполнена: скрипт wf_state.py не запустился', { why: head(rootResult.output, 5) })
}
if (ANSWER) {
  // ответ на вопрос прошлого запуска: исходная просьба - из wf_state.py, ответ получит первый скилл
  const [pending] = await run('вопрос получил ответ', [`${STATE} pending`, `${STATE} clear-question`])
  ctx.request = oneLine((String(pending.output).match(/^ПРОСЬБА:\s*(.*)$/m) || [])[1])
  ctx.answer = REQUEST
} else {
  // новая задача: ответы прерванных запусков не нужны
  await run('новая задача', [`${STATE} clear`])
}
{
  const [models] = await run('модели под роли', [`${STATE} models`])
  let fromFile = {}
  try { fromFile = JSON.parse(lines(models.output)[0] || '{}') } catch (e) { fromFile = {} }
  MODELS = { ...(fromFile && typeof fromFile === 'object' ? fromFile : {}), ...MODELS }
}

// разметка: процедура оркестратора references/markup.md, next_action.py её не ведёт
if (ARG0 === 'markup') {
  const res = await runSkill('разметка', '.gigacode/skills/orchestrator/references/markup.md', 'Разметка тестов по просьбе человека.', '')
  ctx.report = res.summary
  ctx.steps.push('разметка')
  if (res.status === 'done') return done('разметка')
  if (res.status === 'question') return ask('Задача не выполнена: нужен ответ человека', res.summary)
  return notDone(res.summary || 'разметка не закончилась')
}

let arg = ARG0
let queueMode = ARG0 === 'autotest queue'
let focus = ''          // очередь: ключ тест-кейса, который доводим до финала
let lastSig = ''
let same = 0
const ranOnce = new Set()   // ДЕЙСТВИЯ-скиллы окружения и миграции, выполненные в этом запуске

for (let step = 0; step < MAX_ACTIONS; step++) {
  phase('Маршрут')
  const current = focus ? `autotest ${focus}` : arg
  const [nx, fp] = await run(`next_action ${current || '(миграция)'}`, [`${NEXT} ${current}`.trim(), `${STATE} fingerprint`])
  const na = parseNext(nx.output)
  if (nx.exit !== 0 || !na.action) {
    return finish('error', 'Задача не выполнена: next_action.py не напечатал ДЕЙСТВИЕ', { why: head(nx.output, 8) })
  }
  log(`ДЕЙСТВИЕ: ${na.action} · ПОЧЕМУ: ${na.why}`)
  ctx.steps.push(na.action)
  const sig = `${current}|${na.action}|${lines(fp.output)[0] || ''}`
  same = sig === lastSig ? same + 1 : 1
  lastSig = sig
  if (same >= 3) {
    return notDone('ДЕЙСТВИЕ повторилось 3 раза подряд, файлы процесса не менялись', { skill_action: na.action, why: na.why, notes: na.notes })
  }
  const action = na.action
  // action - только ДЕЙСТВИЕ-остановка для таблицы шага 2; ДЕЙСТВИЕ-скилл - в skill_action (оркестратор его не запускает)
  const stopAction = STOPS.includes(action) || /^финал \S+$/.test(action)
  const base = stopAction ? { action, why: na.why, notes: na.notes } : { skill_action: action, why: na.why, notes: na.notes }
  let m

  // финал автотеста: подтверждает скрипт
  if ((m = action.match(/^финал (\S+)$/))) {
    const gate = await autotestGate(m[1])
    if (queueMode) {
      ctx.items.push(`${m[1]}: ${gate.passed ? 'прошёл на текущем коде' : gate.itog}`)
      if (!gate.passed) ctx.human.push(`${m[1]}: ${gate.itog}`)
      focus = ''
      continue
    }
    return gate.passed
      ? done(`автотест ${m[1]} прошёл на текущем коде`, { ...base, why: gate.itog })
      : notDone(`автотест ${m[1]} не прошёл - ${gate.itog}`, { ...base, why: gate.output })
  }

  // очередь: заблокированный пункт не останавливает остальные
  if (queueMode && focus && STOPS.includes(action) && action !== 'нет агентов') {
    ctx.items.push(`${focus}: ${action} - ${na.why}`)
    ctx.human.push(`${focus}: ${action} - ${na.why}`)
    focus = ''
    continue
  }

  if (STOPS.includes(action)) {
    if (SUCCESS.includes(action)) return done(action === 'финал' ? 'миграция закончена' : action, base)
    // юнит или диапазон закрыт в этом запуске -> next_action.py говорит «нечего делать»: задача выполнена
    if (action === 'нечего делать' && ctx.units.length) return done(`закрыты юниты ${ctx.units.join(', ')}`, base)
    return finish(['вопросы', 'вопросы разметки', 'одобрение карты', 'autotest-plan', 'autotest-review'].includes(action) ? 'question' : 'stop',
      `Задача не выполнена: ${action} - ${na.why}`, base)
  }

  if ((m = action.match(/^очередь (.+)$/))) {
    if (!safe(m[1])) return notDone('путь в ДЕЙСТВИИ с кавычками или управляющими символами', base)
    const [added] = await run('очередь', [`${QUEUE} add ${m[1]}`])
    log(head(added.output, 6))
    if (added.exit !== 0) return notDone(`autotest_queue.py add вернул код ${added.exit}`, { ...base, why: head(added.output, 8) })
    arg = 'autotest queue'
    queueMode = true
    focus = ''
    continue
  }

  if ((m = action.match(/^migration-step (?:пачка: )?(.+)$/))) {
    const ids = [...m[1].matchAll(/M-\d+/g)].map(x => x[0])
    if (!ids.length) return notDone(`в ДЕЙСТВИИ нет номера юнита: ${action}`, base)
    for (const id of ids) {
      const r = await unitFlow(id)
      if (!r.ok) {
        if (r.question) return ask(`Задача не выполнена: нужен ответ человека (${id})`, r.reason, base)
        if (r.manual) {
          return finish('manual', `Задача не выполнена: юнит ${id} в режиме «сам» - его ведёт основной чат`,
            { skill_action: `migration-step ${id}`, why: r.reason, notes: na.notes })
        }
        return notDone(r.reason, base)
      }
      if (r.paused) break      // start.md, «Пачка юнитов»: юнит остался in-progress - пачка останавливается
    }
    continue
  }

  const plan = skillFor(action)
  if (!plan) return notDone(`ДЕЙСТВИЕ не знакомо workflow: ${action} - продолжите через /orchestrator`, base)
  if (!safe(action)) return notDone('путь или ключ в ДЕЙСТВИИ с кавычками или управляющими символами', base)

  // скилл окружения или миграции уже закончился «done», а next_action.py снова даёт его -> скилл не помог, круг
  if (plan.family !== 'autotest' && ranOnce.has(action)) {
    return notDone(`${action} уже выполнен в этом запуске, а next_action.py снова дал его - ${na.why}`, base)
  }
  const res = await runSkill(plan.skill, `.gigacode/skills/${plan.skill}/SKILL.md`, plan.input, `${action} · ${na.why}`)
  if (res.status === 'done') ranOnce.add(action)
  ctx.report = res.summary || ctx.report
  const key = plan.key || ((res.key || '').match(KEY_RE) || [])[1] || ''

  if (res.status !== 'done') {
    // очередь: разбор ТК не удался -> пункт blocked, очередь идёт дальше (шаг 2 оркестратора)
    const item = (na.why.match(/пункт (\d+) из/) || [])[1]
    if (queueMode && plan.skill === 'autotest-plan' && item) {
      const reason = oneLine(res.summary).replace(/[;&|`$<>"'\\]/g, ' ').slice(0, 200) || res.status
      await run('очередь: пункт blocked', [`${QUEUE} block ${item} ${reason}`])
      ctx.items.push(`пункт ${item}: разбор не удался - ${reason}`)
      ctx.human.push(`пункт ${item} очереди: ${reason}`)
      focus = ''
      continue
    }
    if (res.status === 'question') return ask('Задача не выполнена: нужен ответ человека', res.summary, base)
    return notDone(oneLine(res.summary).slice(0, 300) || `скилл ${plan.skill} закончился ошибкой`, base)
  }

  // просьба человека была именно об этом скилле -> задача закончена; скилл-предусловие (например, env-check перед
  // проверкой автотеста) -> снова next_action.py с тем же аргументом
  if (isTarget(action)) return done(`${plan.skill} - ${action}`, base)
  if (plan.family === 'autotest') {
    if (queueMode) {
      focus = key
      if (!key) log('ключ тест-кейса неизвестен - очередь возьмёт следующий пункт')
    } else if (key) {
      arg = `autotest ${key}`
    } else {
      return notDone('скилл не назвал ключ тест-кейса - продолжите: /orchestrator продолжи генерацию <ключ>', base)
    }
    continue
  }
  // миграция: тот же юнит, диапазон или без аргумента
  arg = ARG0 === 'update-map' || ARG0 === 'check-migration' ? '' : arg
}

return notDone(`действий больше ${MAX_ACTIONS} за один запуск - напишите: /orchestrator продолжи`)

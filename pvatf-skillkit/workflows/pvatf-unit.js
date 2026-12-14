export const meta = {
  name: 'pvatf-unit',
  description: 'Один юнит миграции на PVATF по одобренной карте, режим менеджера. Подшаги идут по очереди. Менеджер готовит пакет, документацию даёт pvatf-docs, код правит pvatf-executor. Потом скрипты проверяют компиляцию, unit.py check и границы. Дальше pvatf-checker смотрит свежим взглядом, судьи голосуют по каждой находке и каждому правилу, затем чекпоинт. Простые находки - исполнителю (до 2 повторов), крупные - новый подшаг. Подшаг закрывается, только если скрипт видит статус done, коммит и чистое дерево. Порядок и проверки ведёт workflow, пропустить их нельзя.',
  whenToUse: 'Запускает только workflow pvatf. Аргумент: {"unit": "M-007"}; необязательно: "repeats", "votes", "judges", "checker", "models".',
  phases: [
    { title: 'Вход', detail: 'шаги 1-2 migration-step: ворота, карточка, ветка, режим исполнения' },
    { title: 'Подшаги', detail: 'пакет -> исполнитель -> скрипты -> проверяющий -> судьи -> чекпоинт -> повторы -> закрытие -> ворота' },
    { title: 'Конец юнита', detail: 'чекпоинты юнита, close.md, проверка статуса done' },
  ],
}

// ---------- настройки запуска ----------

const input = typeof args === 'string' ? { unit: args } : (args || {})
const UNIT = (String(input.unit || '').match(/M-\d+/) || [''])[0]
const REPEATS = Number.isInteger(input.repeats) && input.repeats >= 0 ? input.repeats : 2   // повторов исполнителя (manager.md, п.8)
const VOTES = Number.isInteger(input.votes) && input.votes > 0 ? input.votes : 3            // судей на спорное утверждение
const USE_JUDGES = input.judges !== false                                                    // судьи по правилам подшага
const USE_CHECKER = input.checker !== false                                                  // pvatf-checker (check.md, п.9)
const MODELS = input.models && typeof input.models === 'object' ? input.models : {}
const MAX_STEPS = 40
const MAX_MANAGER_ROUNDS = 12      // заданий агентам на одну задачу менеджера
const READERS_AT_ONCE = 3          // читающих агентов одновременно (check.md, п.9)
const PY = 'python3'
const UNIT_PY = `${PY} .gigacode/skills/migration-step/scripts/unit.py`
const ROOT_PY = `${PY} .gigacode/skills/orchestrator/scripts/wf_state.py root`
const MAP = '.gigacode/data/migration/MIGRATION-MAP.md'
const STATUS = "git status --porcelain --untracked-files=all -- . ':(exclude).gigacode'"
const KIT_AGENTS = ['pvatf-checker', 'pvatf-code-analyst', 'pvatf-docs', 'pvatf-env-fixer', 'pvatf-examples',
  'pvatf-executor', 'pvatf-generator', 'pvatf-marker', 'pvatf-markup-analyst', 'pvatf-reviewer']
const GENERIC = 'сабагент'          // сабагент без своего агента в наборе: промпт целиком из файла скилла
const WRITERS = ['pvatf-env-fixer', 'pvatf-executor', 'pvatf-generator', 'pvatf-marker']
const CORE_KINDS = ['разбор', 'env', 'core']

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
const DELEGATE = {
  type: 'array',
  items: {
    type: 'object', required: ['agent', 'task'],
    properties: {
      agent: { type: 'string', description: `агент набора или «${GENERIC}» - сабагент по промпту из файла скилла` },
      task: { type: 'string', description: 'задание дословно' },
      writes: { type: 'boolean', description: `только для «${GENERIC}»: true, если он меняет файлы` },
    },
  },
}
const STEP = {
  type: 'object', required: ['id', 'kind', 'status'],
  properties: { id: { type: 'string' }, kind: { type: 'string' }, title: { type: 'string' }, status: { type: 'string' } },
}
const START = {
  type: 'object', required: ['ok', 'mode', 'type', 'compile', 'steps'],
  properties: {
    ok: { type: 'boolean' }, stop_reason: { type: 'string' },
    mode: { type: 'string', enum: ['менеджер', 'сам'], description: 'режим исполнения из паспорта карты; строки нет - менеджер' },
    type: { type: 'string', description: 'поле type карточки' },
    compile: { type: 'string', description: 'команда компиляции из паспорта карты' },
    steps: { type: 'array', items: STEP, description: 'таблица «Подшаги» карточки; подшагов нет - пустой список' },
  },
}
const PREP = {
  type: 'object', required: ['ok', 'package', 'checkpoint_command', 'checkpoint_expect'],
  properties: {
    ok: { type: 'boolean' }, stop_reason: { type: 'string' },
    package: { type: 'string', description: 'задание агенту pvatf-executor по шаблону manager.md, все строки' },
    checkpoint_command: { type: 'string', description: 'команда из поля «Чекпоинт» - только сама команда; нет - "-"' },
    checkpoint_expect: { type: 'string', description: 'что должна вывести команда чекпоинта, дословно из поля' },
    old_code: { type: 'string', description: '«Чего в коде быть не должно» (check.md, п.9); нет - "-"' },
  },
}
const CLOSE = {
  type: 'object', required: ['ok', 'steps', 'continue'],
  properties: {
    ok: { type: 'boolean' }, stop_reason: { type: 'string' },
    steps: { type: 'array', items: STEP, description: 'таблица «Подшаги» карточки после этой задачи' },
    continue: { type: 'boolean', description: 'идти ли к следующему подшагу (tech-flow.md, п.5)' },
    continue_reason: { type: 'string' },
  },
}
const STUCK = {
  type: 'object', required: ['ok', 'steps', 'continue', 'retry'],
  properties: {
    ...CLOSE.properties,
    retry: { type: 'string', description: 'решение stuck.md, которое требует правки кода: задание исполнителю на повтор одной-тремя строками; нет - пустая строка' },
  },
}
const BOUNDS = {
  type: 'object', required: ['ok', 'added', 'usage', 'usage_step'],
  properties: {
    ok: { type: 'boolean' }, stop_reason: { type: 'string' },
    added: { type: 'array', items: { type: 'string' }, description: 'файлы, дописанные в «Файлы» подшага с пометкой «добавлен по ходу» (правка механическая)' },
    usage: { type: 'array', items: { type: 'string' }, description: 'файлы, для которых дописан новый подшаг usage сразу следующим (правка не механическая)' },
    usage_step: { type: 'string', description: 'номер дописанного подшага usage, S-<nn>; usage пустой - пустая строка' },
  },
}
const REVIEW = {
  type: 'object', required: ['ok', 'mechanical', 'prompts'],
  properties: {
    ok: { type: 'boolean' }, stop_reason: { type: 'string' },
    mechanical: { type: 'string', description: 'вывод п.1 review-subagent.md' },
    prompts: { type: 'array', items: { type: 'string' }, description: 'промпт сабагенту ревью на каждую группу файлов' },
  },
}
const REVIEW_REPORT = {
  type: 'object', required: ['ok', 'fixes', 'big', 'files'],
  properties: {
    ok: { type: 'boolean' }, stop_reason: { type: 'string' },
    fixes: { type: 'array', items: { type: 'string' }, description: 'настоящие находки с пометкой «просто»: «<файл>:<строка> - <что> -> <как исправить>»' },
    big: { type: 'array', items: { type: 'string' }, description: 'настоящие находки с пометкой «крупно» (review-subagent.md, п.4): новый подшаг или строка во «Входящие»' },
    files: { type: 'array', items: { type: 'string' }, description: 'файлы, которые затрагивают fixes' },
  },
}
const UNIT_END = {
  type: 'object', required: ['ok', 'unit_done', 'steps', 'summary'],
  properties: {
    ok: { type: 'boolean' }, stop_reason: { type: 'string' }, unit_done: { type: 'boolean' },
    steps: { type: 'array', items: STEP }, summary: { type: 'string', description: 'сводка Шага 8 close.md' },
    human: { type: 'array', items: { type: 'string' }, description: 'что осталось на человеке' },
  },
}
const JUDGE = {
  type: 'object', required: ['verdict', 'violations'],
  properties: {
    verdict: { type: 'string', enum: ['нарушено', 'не нарушено', 'не относится'] },
    violations: {
      type: 'array',
      items: {
        type: 'object', required: ['file', 'line', 'what'],
        properties: { file: { type: 'string' }, line: { type: 'integer' }, what: { type: 'string' }, fix: { type: 'string' } },
      },
    },
  },
}

// ---------- помощники ----------

function opts(role, extra) {
  const model = MODELS[role]
  return typeof model === 'string' && model ? { ...extra, model } : extra
}

function lines(text) {
  return String(text || '').split('\n').map(l => l.trimEnd()).filter(l => l.trim() !== '')
}

function head(text, n) {
  return lines(text).slice(0, n).join('\n')
}

function oneLine(text) {
  return String(text || '').replace(/\s+/g, ' ').trim()
}

/** Не больше n задач одновременно; результат - по позициям. */
async function limited(thunks, n) {
  const out = []
  for (let i = 0; i < thunks.length; i += n) {
    out.push(...await parallel(thunks.slice(i, i + n)))
  }
  return out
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

/** Задания агентам: пишущие - строго по одному, читающие - не больше READERS_AT_ONCE одновременно. */
async function dispatch(list, label) {
  const call = (d, i) => agent(d.task, opts(d.agent,
    d.agent === GENERIC ? { label: `${label}: сабагент ${i + 1}` } : { agentType: d.agent, label: `${label}: ${d.agent}${list.length > 1 ? ` ${i + 1}` : ''}` }))
  const writes = d => WRITERS.includes(d.agent) || (d.agent === GENERIC && d.writes === true)
  if (list.some(writes)) {
    const answers = []
    for (let i = 0; i < list.length; i++) answers.push(await call(list[i], i))
    return answers
  }
  return limited(list.map((d, i) => () => call(d, i)), READERS_AT_ONCE)
}

/**
 * Задача менеджеру. Документацию и другие задания агентам он не выполняет сам: возвращает status: delegate,
 * workflow запускает агентов и отдаёт ответы. Результат задачи - поле result по схеме.
 */
async function manager(task, body, schema, label) {
  const wrapped = {
    type: 'object', required: ['status'],
    properties: { status: { type: 'string', enum: ['delegate', 'done'] }, delegate: DELEGATE, resume: { type: 'string' }, result: schema },
  }
  const intro = `Задача: ${task}\nПроект: ${ctx.root}\nЮнит: ${UNIT}\nСкилл: migration-step, режим менеджера `
    + `(.gigacode/skills/migration-step/SKILL.md, references/manager.md)\n${body}\n\n`
    + 'Задание агенту (например, pvatf-docs по references/doc-subagent.md) не выполняй сам: верни status: delegate, имя агента и задание дословно. '
    + `Сабагент, у которого нет своего агента в наборе, - agent: «${GENERIC}», задание - промпт из файла скилла целиком. `
    + 'Задача сделана -> status: done и поле result по схеме.'
  let prompt = intro
  for (let round = 1; round <= MAX_MANAGER_ROUNDS; round++) {
    let answer = await agent(prompt, opts('pvatf-manager', { agentType: 'pvatf-manager', schema: wrapped, label: round > 1 ? `${label} (раунд ${round})` : label }))
    if (!answer) answer = await agent(prompt, opts('pvatf-manager', { agentType: 'pvatf-manager', schema: wrapped, label: `${label} (повтор)` }))
    if (!answer) return null
    if (answer.status === 'done') return answer.result || null
    const list = Array.isArray(answer.delegate) ? answer.delegate.filter(d => d && d.agent && d.task) : []
    const wrong = list.filter(d => !KIT_AGENTS.includes(d.agent) && d.agent !== GENERIC).map(d => d.agent)
    if (!list.length || wrong.length) {
      prompt = `${intro}\n\nТвой прошлый ответ delegate отклонён: ${!list.length ? 'список заданий пуст' : `таких агентов нет в наборе: ${wrong.join(', ')}`}. `
        + `Агенты набора: ${KIT_AGENTS.join(', ')}, или «${GENERIC}». Продолжи с того же места: ${answer.resume || '-'}`
      continue
    }
    log(`${label}: ${list.map(d => d.agent).join(', ')}`)
    const answers = await dispatch(list, label)
    prompt = `${intro}\n\nПродолжи задачу. Ты остановился на: ${answer.resume || '-'}\nОтветы агентов дословно:\n\n`
      + list.map((d, i) => `### ${d.agent}, задание ${i + 1}\n${answers[i] === null || answers[i] === undefined ? 'АГЕНТ НЕ ОТВЕТИЛ (ошибка или таймаут)' : String(answers[i])}`).join('\n\n')
  }
  return null
}

function stepTitle(s) {
  return s.id ? `${s.id} · ${s.kind} · ${s.title || ''}` : `весь юнит (подшагов нет) · ${s.kind}`
}

/** Пути из вывода git status --porcelain. */
function changed(porcelain) {
  return lines(porcelain).map(l => ({ code: l.slice(0, 2), path: l.slice(3).split(' -> ').pop().replace(/^"|"$/g, '') }))
}

/** Вывод unit.py recite: файлы подшага, итоговый результат, правила. */
function parseRecite(output) {
  const text = String(output || '')
  const files = []
  let inFiles = false
  for (const line of lines(text)) {
    if (/^Файлы \(менять можно ТОЛЬКО их\):/.test(line)) { inFiles = true; continue }
    if (inFiles) {
      const m = line.match(/^- (.+) \(([^)]*)\)$/)
      if (m && m[1] === 'нет') continue          // «- нет (код не меняется)»
      if (m) { files.push({ path: m[1], action: m[2] }); continue }
      inFiles = false
    }
  }
  const result = ((text.match(/^Итоговый результат:\s*(.*)$/m) || [])[1] || '').trim()
  const rules = [...new Set(((text.match(/^Правила подшага:\s*(.*)$/m) || [])[1] || '')
    .split(/[,\s]+/).filter(r => /^MR-[0-9H]+$/.test(r)))]
  return { files, result, rules }
}

/** Строки находок unit.py check (без шапки и итога). */
function checkFindings(output) {
  return lines(output).filter(l => !/^CHECK /.test(l) && !/^ИТОГ: находок/.test(l) && !/^КЛАССИФИКАТОР:/.test(l))
}

function checkCount(output) {
  const all = [...String(output || '').matchAll(/ИТОГ: находок (\d+)/g)]
  return all.length ? Number(all[all.length - 1][1]) : -1
}

/** Таблица «## Находки» ответа pvatf-checker. */
function checkerRows(answer) {
  const table = (String(answer || '').split('## Находки')[1] || '').split('\n## ')[0]
  return lines(table)
    .filter(l => /^\|/.test(l) && !/^\|\s*(Файл|-{2,}|<путь>)/.test(l))
    .map(l => l.split('|').slice(1, -1).map(c => c.trim()))
    .filter(c => c.length >= 4 && c[0])
    .map(c => ({ file: c[0], line: c[1], rule: c[2], what: c[3], fix: c[4] || '', size: c[5] || '' }))
}

function ruleText(rule) {
  return /^MR-/.test(rule)
    ? `.gigacode/data/migration/tmp/rules-now.md, пункт списка, который начинается с «- **${rule} ·»`
    : `${rule}: «ИТОГ» - не достигнут итоговый результат шага; «СТАРОЕ» - в коде осталось то, чего быть не должно`
}

/** Голосование: утверждение верно, если «нарушено» у большинства из VOTES независимых судей. */
async function vote(label, prompt) {
  const answers = await limited(Array.from({ length: VOTES }, (_, i) => () =>
    agent(prompt, opts('pvatf-judge', { agentType: 'pvatf-judge', schema: JUDGE, effort: 'high', label: `${label} · судья ${i + 1}` }))), READERS_AT_ONCE)
  const voted = answers.filter(a => a)
  const yes = voted.filter(a => a.verdict === 'нарушено')
  return { yes: yes.length, voted: voted.length, confirmed: voted.length > 0 && yes.length * 2 > voted.length }
}

/** Находки pvatf-checker: каждую проверяют VOTES судей. Простые - исполнителю, крупные - новый подшаг. */
async function verifyChecker(rows, base) {
  const verdicts = []
  for (let i = 0; i < rows.length; i++) {
    const r = rows[i]
    verdicts.push(await vote(`находка ${i + 1}`,
      `Проверка находки\nПроект: ${ctx.root}\nНаходка: ${r.file}:${r.line} · ${r.rule} · ${r.what}${r.fix ? ` · как исправить: ${r.fix}` : ''}\n`
      + `Текст правила: ${ruleText(r.rule)}\nБаза: ${base}`))
  }
  const simple = []
  const big = []
  let refuted = 0
  rows.forEach((r, i) => {
    const v = verdicts[i]
    const line = `${r.rule} ${r.file}:${r.line} - ${r.what}${r.fix ? ` (как исправить: ${r.fix})` : ''} [проверяющий; судьи: ${v.yes} из ${v.voted}]`
    if (!v.confirmed) {
      refuted++
      log(`находка проверяющего отклонена судьями: ${r.file}:${r.line} ${r.rule} (${v.yes} из ${v.voted})`)
    } else if (/крупно/.test(r.size)) {
      big.push(line)
    } else {
      simple.push(line)
    }
  })
  return { simple, big, refuted }
}

/** Судьи по правилам: по судье на правило; «нарушено» перепроверяют ещё VOTES-1 судей, решает большинство. */
async function ruleJudges(rules, files, result, base) {
  const ask = (rule, label) => agent(
    `Проверка правила\nПроект: ${ctx.root}\nПравило: ${rule}\n`
      + `Текст правила: ${rule === 'ИТОГ' ? 'проверь, достигнут ли «Что шаг должен был сделать»' : ruleText(rule)}\n`
      + `Что шаг должен был сделать: ${result}\nФайлы шага:\n${files.map(f => `- ${f}`).join('\n')}\nБаза: ${base}`,
    opts('pvatf-judge', { agentType: 'pvatf-judge', schema: JUDGE, effort: 'high', label }))
  const first = await limited(rules.map(rule => () => ask(rule, `судья ${rule}`)), READERS_AT_ONCE)
  const suspects = rules.filter((r, i) => first[i] && first[i].verdict === 'нарушено')
  const unchecked = rules.filter((r, i) => !first[i])
  const confirmed = []
  for (const rule of suspects) {
    const more = await limited(Array.from({ length: VOTES - 1 }, (_, i) => () => ask(rule, `судья ${rule} · перепроверка ${i + 1}`)), READERS_AT_ONCE)
    const yes = 1 + more.filter(a => a && a.verdict === 'нарушено').length
    const voted = 1 + more.filter(a => a).length
    log(`${rule}: нарушено у ${yes} из ${voted} судей`)
    if (yes * 2 > voted) {
      const found = first[rules.indexOf(rule)]
      for (const v of found.violations.length ? found.violations : [{ file: files[0] || '-', line: 1, what: 'правило нарушено' }]) {
        confirmed.push(`${rule} ${v.file}:${v.line} - ${v.what}${v.fix ? ` (как исправить: ${v.fix})` : ''} [судьи: ${yes} из ${voted}]`)
      }
    }
  }
  return { confirmed, suspects: suspects.length, unchecked }
}

async function checkpoint(prep) {
  if (!prep.checkpoint_command || prep.checkpoint_command.trim() === '-') {
    return { ok: true, output: 'чекпоинта нет' }
  }
  const [r] = await run('чекпоинт', [prep.checkpoint_command])
  const verdict = await agent(
    `Сверка чекпоинта\nКоманда: ${prep.checkpoint_command}\nОжидается: ${prep.checkpoint_expect}\nКод выхода: ${r.exit}\nВывод:\n${r.output || '(пусто)'}`,
    opts('pvatf-judge', { agentType: 'pvatf-judge', schema: JUDGE, label: 'сверка чекпоинта' }))
  const ok = !!(verdict && verdict.verdict === 'не нарушено')
  const why = verdict && verdict.violations.length ? verdict.violations.map(v => v.what).join('; ') : ''
  return { ok, output: `${head(r.output, 20) || '(пусто)'}${verdict ? (why ? ` - ${why}` : '') : ' - сверка не ответила'}` }
}

function dedupe(list) {
  const seen = new Set()
  return list.filter(f => {
    const key = f.replace(/\s*\[[^\]]*\]$/, '')
    if (seen.has(key)) return false
    seen.add(key)
    return true
  })
}

/** Ворота: подшаг закрыт по-настоящему - статус done в карточке, коммит есть, дерево чистое. */
async function gate(sid, base) {
  const [row, tree, headAfter] = await run(`ворота ${sid || UNIT}`, [
    sid ? `grep -n "^| ${sid} |" .gigacode/data/migration/units/${UNIT}.md` : `grep -n "^status:" .gigacode/data/migration/units/${UNIT}.md`,
    "git status --porcelain -- . ':(exclude).gigacode'",
    'git rev-parse HEAD',
  ])
  const problems = []
  if (sid && !row.output.split('|').map(c => c.trim()).includes('done')) problems.push(`в карточке у ${sid} статус не done: ${head(row.output, 1)}`)
  if (lines(tree.output).length) problems.push(`незакоммиченные файлы: ${head(tree.output, 5)}`)
  if (lines(headAfter.output)[0] === base) problems.push('коммита подшага нет')
  return problems
}

/** Дальше ли идти: решение менеджера плюс правило scope: core (tech-flow.md, п.5) - его проверяет скрипт. */
function nextDecision(closed) {
  if (!closed.continue) return { go: false, reason: closed.continue_reason || 'менеджер остановил юнит по tech-flow.md, п.5' }
  const next = closed.steps.find(s => s.status !== 'done')
  if (ctx.scopeCore && next && !CORE_KINDS.includes(next.kind)) {
    return { go: false, reason: `scope: core - подшаг ${next.id} (${next.kind}) ждёт полной миграции` }
  }
  return { go: true }
}

// ---------- вход ----------

const ctx = { root: '', base: '', compile: '', verified: false, scopeCore: false }
if (!UNIT) return { status: 'stopped', unit: '', reason: 'не передан номер юнита M-<nnn>' }

phase('Вход')
const [rootResult, modeLine, scopeLine] = await run('корень и паспорт карты', [ROOT_PY, `grep -n "Режим исполнения" ${MAP}`, `grep -n "^scope:" ${MAP}`])
ctx.root = lines(rootResult.output)[0] || ''
ctx.verified = /проверено/.test(modeLine.output)
ctx.scopeCore = /scope:\s*core\b/.test(scopeLine.output)

const start = await manager('start', `Сделай Шаги 1-2 скилла migration-step (\`references/start.md\`) для этого юнита: ворота, карточка,
git и ветка миграции, \`status: in-progress\` в карточке и в таблице карты. Юнит \`tech\` - карточку читай так, как в
\`references/tech-flow.md\`, п.1. Подшаги НЕ выполняй. Ворота не пройдены или работать нельзя -> ok: false, причина - в stop_reason.
Верни режим исполнения из паспорта карты (строки нет - менеджер), тип юнита, команду компиляции из паспорта карты и таблицу «Подшаги» карточки.`, START, 'вход в юнит')
if (!start || !start.ok) {
  return { status: 'stopped', unit: UNIT, reason: start ? start.stop_reason : 'менеджер не ответил по схеме' }
}
if (start.type === 'markup') {
  return { status: 'skill', unit: UNIT, reason: 'юнит markup - разметку ведёт менеджер по references/markup.md, задания агенту pvatf-marker' }
}
if (start.mode === 'сам') {
  return { status: 'manual', unit: UNIT, reason: 'режим исполнения «сам» - подшаги делает основной чат по references/work.md и check.md' }
}
ctx.compile = start.compile
let steps = start.steps.length ? start.steps : [{ id: '', kind: start.type, title: '', status: 'todo' }]
const doneNow = []
const human = []

// ---------- подшаги ----------

phase('Подшаги')

for (let guard = 0; guard < MAX_STEPS; guard++) {
  const step = steps.find(s => s.status !== 'done')
  if (!step) break
  const sid = step.id
  const target = sid ? `${UNIT} ${sid}` : UNIT
  log(`подшаг ${stepTitle(step)}`)
  const [baseRun] = await run(`база ${sid || UNIT}`, ['git rev-parse HEAD'])
  const stepBase = lines(baseRun.output)[0]
  const stopped = (reason, status) => ({ status: status || 'stopped', unit: UNIT, step: sid, done: doneNow, human, reason })

  // разбор менеджер делает сам (manager.md, «Цикл подшага»): код не меняется
  if (step.kind === 'разбор') {
    const closed = await manager('razbor', `Подшаг: ${stepTitle(step)}
Выполни подшаг \`разбор\` по \`references/tech-flow.md\`, «Подшаг \`разбор\`», и закрой его по tech-flow.md, п.4 (статус done, коммит).
Верни таблицу «Подшаги» после него и реши по tech-flow.md, п.5, идти ли дальше.`, CLOSE, `разбор ${sid}`)
    if (!closed || !closed.ok) return stopped(closed ? closed.stop_reason : 'нет ответа менеджера')
    const problems = await gate(sid, stepBase)
    if (problems.length) return stopped(`подшаг не закрыт: ${problems.join('; ')}`)
    steps = closed.steps
    doneNow.push(sid)
    const decision = nextDecision(closed)
    if (!decision.go) return { status: 'paused', unit: UNIT, done: doneNow, human, reason: decision.reason }
    continue
  }

  // review: сабагенты ревью по группам, правки - исполнитель, закрытие - менеджер
  if (step.kind === 'review') {
    const prepared = await manager('review-prepare', `Подшаг: ${stepTitle(step)}
Выполни подшаг \`review\` по \`references/review-subagent.md\`, «Порядок работы», ТОЛЬКО п.1 (механическая проверка) и подготовь п.2:
раздели файлы на группы не больше 8 и для каждой группы заполни «Промпт сабагенту ревью» дословно. Сабагентов не запускай - их запустит workflow.`,
    REVIEW, `review ${sid}: подготовка`)
    if (!prepared || !prepared.ok) return stopped(prepared ? prepared.stop_reason : 'нет ответа менеджера')
    const answers = await dispatch(prepared.prompts.map(p => ({ agent: GENERIC, task: p })), `review ${sid}`)
    const report = await manager('review-report', `Подшаг: ${stepTitle(step)}
Сабагенты ревью ответили. Сделай п.3 \`references/review-subagent.md\` (отчёт). Каждую находку открой и проверь, что она настоящая.
Код НЕ правь: правки сделает исполнитель. Верни настоящие находки: с пометкой \`просто\` - в fixes, с пометкой \`крупно\` - в big
(\`references/review-subagent.md\`, п.4).
Механическая проверка (п.1):
${prepared.mechanical}
${answers.map((a, i) => `Ответ сабагента ${i + 1}:\n${a === null ? 'сабагент не ответил - пройди чек-лист по его группе сам' : a}`).join('\n\n')}`,
    REVIEW_REPORT, `review ${sid}: отчёт`)
    if (!report || !report.ok) return stopped(report ? report.stop_reason : 'нет ответа менеджера')
    let result = 'правок по ревью нет'
    if (report.fixes.length) {
      // те же правила, что у обычного подшага (manager.md, п.4 и п.8): статус исполнителя, компиляция, unit.py check = 0
      let left = []
      let comp = null
      let mech = -1
      let execStatus = ''
      for (let attempt = 0; attempt <= REPEATS; attempt++) {
        const task = `Проект: ${ctx.root}
Подшаг: ${UNIT} ${sid} · review · правки по отчёту ревью
Файлы (менять можно ТОЛЬКО их):
${report.files.map(f => `- ${f} - изменить`).join('\n')}
Что сделать (по порядку):
${report.fixes.map((f, i) => `${i + 1}. ${f}`).join('\n')}
Итоговый результат: все пункты «Что сделать» исправлены, проект компилируется
Компиляция: ${ctx.compile}
Показательный тест: -${attempt ? `\n\nПодшаг уже начат. Исправь ТОЛЬКО это:\n${left.map(f => `- ${f}`).join('\n')}` : ''}`
        const label = `review ${sid}: исполнитель${attempt ? ` (повтор ${attempt})` : ''}`
        let out = String(await agent(task, opts('pvatf-executor', { agentType: 'pvatf-executor', label })) || '')
        if (!/Статус:/.test(out)) out = String(await agent(task, opts('pvatf-executor', { agentType: 'pvatf-executor', label: `${label} · заново` })) || '')
        execStatus = (out.match(/Статус:\s*(сделан|не сделан[^\n]*)/) || [])[1] || 'не по шаблону'
        const [headNow] = await run('HEAD', ['git rev-parse HEAD'])
        if (lines(headNow.output)[0] !== stepBase) await run('откат коммита исполнителя', [`git reset --soft ${stepBase}`])
        const results = await run(`review ${sid}: проверки`, [ctx.compile, `${UNIT_PY} check ${target}`])
        comp = results[0]
        mech = checkCount(results[1].output)
        left = []
        if (execStatus !== 'сделан') left.push(`исполнитель: ${execStatus} - ${head((out.match(/Не сделано и почему:([^\n]*)/) || [])[1], 1) || 'причина не названа'}`)
        if (comp.exit !== 0) left.push(`компиляция не проходит:\n${head(comp.output, 15)}`)
        left.push(...checkFindings(results[1].output))
        if (mech < 0) left.push(`unit.py check не дал строку «ИТОГ: находок»: ${head(results[1].output, 5)}`)
        log(`исполнитель review: ${execStatus}; компиляция ${comp.exit === 0 ? 'ок' : 'ошибка'}; unit.py check находок ${mech}`)
        if (!left.length) break
      }
      if (left.length) {
        await manager('block-step', `Подшаг: ${stepTitle(step)}\nПравки по ревью не сделаны после ${REPEATS} повторов исполнителя.
Сделай по \`references/manager.md\`, п.8 (подшаг \`blocked\`) и \`references/tech-flow.md\`, п.6.\nОсталось:\n${left.map(f => `- ${f}`).join('\n')}`, CLOSE, `блокер ${sid}`)
        return stopped(`правки по ревью не сделаны: ${oneLine(left[0]).slice(0, 200)}`, 'blocked')
      }
      result = `исполнитель: сделан; компиляция ок; unit.py check находок 0; исправлено находок ревью ${report.fixes.length}`
    }
    const closed = await manager('review-close', `Подшаг: ${stepTitle(step)}
Сделай п.5-6 \`references/review-subagent.md\` (проверка и запись) и закрой подшаг по tech-flow.md, п.4 (статус done, коммит).
Правки по отчёту сделал исполнитель, проверки сделал workflow: ${result}.
${report.big.length ? `Находки, для которых нужен новый подшаг (tech-flow.md, «Дописывание подшагов») или строка во «Входящие»:\n${report.big.map(f => `- ${f}`).join('\n')}` : 'Крупных находок нет.'}
Верни таблицу «Подшаги» после этого и реши по tech-flow.md, п.5, идти ли дальше.`, CLOSE, `review ${sid}: закрытие`)
    if (!closed || !closed.ok) return stopped(closed ? closed.stop_reason : 'нет ответа менеджера')
    const problems = await gate(sid, stepBase)
    if (problems.length) return stopped(`подшаг не закрыт: ${problems.join('; ')}`)
    steps = closed.steps
    doneNow.push(sid)
    const decision = nextDecision(closed)
    if (!decision.go) return { status: 'paused', unit: UNIT, done: doneNow, human, reason: decision.reason }
    continue
  }

  // остальные подшаги: пакет -> исполнитель -> проверки -> повторы
  const prep = await manager('prepare', `Подшаг: ${stepTitle(step)}
Подготовь пакет подшага по \`references/manager.md\`, «Цикл подшага», п.1-2: \`unit.py recite\` и \`unit.py rules\` для этого
подшага, статус подшага \`in-progress\`, документация (п.2: записи конспекта, \`notes.py find\`; чего нет - задание агенту
\`pvatf-docs\` через status: delegate), «Таблица подтверждений» в карточке. Потом заполни задание агенту \`pvatf-executor\` по разделу
«Задание агенту \`pvatf-executor\`» того же файла - все строки. Исполнителя НЕ запускай.`,
  PREP, `пакет ${sid}`)
  if (!prep || !prep.ok) return stopped(prep ? prep.stop_reason : 'нет ответа менеджера')

  const [recited] = await run(`паспорт ${sid}`, [`${UNIT_PY} recite ${target}`])
  const passport = parseRecite(recited.output)
  ctx.base = stepBase
  let allowed = passport.files.map(f => f.path)
  const askedBounds = new Set()
  const usageFiles = new Set()
  let usageStep = ''
  const rules = [...passport.rules, 'ИТОГ']
  const result = passport.result || '-'

  let report = ''
  let status = ''
  let findings = []
  let big = []
  let compiled = false
  let mechanical = -1
  let summary = ''
  let handled = false
  let nothing = false
  let firstConfirmed = 0
  let refutedTotal = 0
  for (let attempt = 0; attempt <= REPEATS; attempt++) {
    const task = attempt === 0 ? prep.package
      : `${prep.package}\n\nПодшаг уже начат. Исправь ТОЛЬКО это, остальное не трогай:\n${findings.map(f => `- ${f}`).join('\n')}`
    const label = `исполнитель ${sid}${attempt ? ` (повтор ${attempt})` : ''}`
    report = String(await agent(task, opts('pvatf-executor', { agentType: 'pvatf-executor', label })) || '')
    if (!/Статус:/.test(report)) {
      log('ответ исполнителя не по шаблону - тот же пакет ещё раз (manager.md, п.4)')
      report = String(await agent(task, opts('pvatf-executor', { agentType: 'pvatf-executor', label: `${label} · заново` })) || '')
    }
    if (!/Статус:/.test(report)) return stopped('исполнитель 2 раза не ответил по шаблону (нет строки «Статус:»)')
    status = (report.match(/Статус:\s*(сделан|не сделан[^\n]*)/) || [])[1] || 'не по шаблону'
    log(`исполнитель: ${status}`)

    const [headNow] = await run('HEAD', ['git rev-parse HEAD'])
    if (lines(headNow.output)[0] !== ctx.base) {
      await run('откат коммита исполнителя', [`git reset --soft ${ctx.base}`])   // manager.md, п.4
    }

    // «не сделан» - «Если упёрся» (manager.md, п.4; stuck.md): решает менеджер по таблице stuck.md
    if (/^не сделан/.test(status)) {
      // manager.md, п.8: закрыть подшаг можно, только если проект компилируется и unit.py check - находок 0
      const [sComp, sCheck] = await run(`проверки ${sid} (упёрся)`, [ctx.compile, `${UNIT_PY} check ${target}`])
      const sMech = checkCount(sCheck.output)
      const canClose = sComp.exit === 0 && sMech === 0
      const stuck = await manager('stuck', `Подшаг: ${stepTitle(step)}
Проверки workflow сейчас: компиляция ${sComp.exit === 0 ? 'ок' : 'ошибка'}; unit.py check находок ${sMech}.${canClose ? '' : ' Закрыть подшаг нельзя (manager.md, п.8): варианты 2 и 3 запрещены.'}
Исполнитель ответил «${status}». Сделай по \`references/stuck.md\` («Если упёрся», «Таблица решений по умолчанию»). Варианты:
1) решение требует правки кода -> карточку поправь, если велит таблица, а решение для исполнителя верни в retry - он повторит подшаг;
2) отложи место (\`решить человеку\` во «Входящие») и закрой подшаг по tech-flow.md, п.4;
3) допиши новый подшаг по tech-flow.md, «Дописывание подшагов», на то, что не сделано, и закрой текущий по tech-flow.md, п.4 (сделанное - в «Сделано»);
4) подшаг \`blocked\`.
${usageStep ? `Закрываешь ${sid} (вариант 2 или 3) -> закрой так же и подшаг ${usageStep} (usage, файлы ${[...usageFiles].join(', ')}): «Сделано», \`done\`, отдельный коммит.\n` : ''}Код сам не правь. Вариант не 1 -> retry пустой. Верни таблицу «Подшаги» после этого и реши по tech-flow.md, п.5, идти ли дальше.
Отчёт исполнителя:
${report}`, STUCK, `упёрся ${sid}`)
      if (!stuck || !stuck.ok) return stopped(stuck ? stuck.stop_reason : 'нет ответа менеджера')
      if (stuck.retry && stuck.retry.trim()) {
        if (attempt >= REPEATS) {
          await manager('block-step', `Подшаг: ${stepTitle(step)}\nИсполнитель упёрся ${REPEATS + 1} раза, повторы кончились. Сделай по \`references/manager.md\`, п.8 (подшаг \`blocked\`) и \`references/tech-flow.md\`, п.6.\nПоследний отчёт исполнителя:\n${report}`, CLOSE, `блокер ${sid}`)
          return stopped(`исполнитель упёрся ${REPEATS + 1} раза: ${status}`, 'blocked')
        }
        findings = [`решение по stuck.md: ${stuck.retry.trim()}`]
        log(`упёрся -> повтор с решением: ${oneLine(stuck.retry)}`)
        continue
      }
      const now = stuck.steps.find(s => s.id === sid)
      const appended = stuck.steps.length > steps.length
      if (now && now.status === 'blocked') return stopped(`исполнитель: ${status}`, 'blocked')
      if (now && now.status === 'done') {
        if (!canClose) return stopped(`менеджер закрыл ${sid}, а проект не компилируется или unit.py check нашёл нарушения (manager.md, п.8)`)
        const problems = await gate(sid, ctx.base)
        if (usageStep) problems.push(...(await gate(usageStep, ctx.base)).filter(x => /^в карточке/.test(x)))
        if (problems.length) return stopped(`подшаг не закрыт: ${problems.join('; ')}`)
        doneNow.push(sid)
        if (usageStep) doneNow.push(usageStep)
      } else {
        return stopped(`исполнитель: ${status}; по stuck.md подшаг не закрыт${appended ? ' (новый подшаг дописан, а текущий не done)' : ''}, не blocked и повтора нет`)
      }
      steps = stuck.steps
      const decision = nextDecision(stuck)
      if (!decision.go) return { status: 'paused', unit: UNIT, done: doneNow, human, reason: decision.reason }
      handled = true
      break
    }

    const [comp, check, porcelain] = await run(`проверки ${sid}`, [ctx.compile, `${UNIT_PY} check ${target}`, STATUS])
    compiled = comp.exit === 0
    let checkOut = check.output

    // границы подшага: изменён файл вне списка «Файлы» - находка (check.md, п.8)
    const touched = changed(porcelain.output)
    nothing = !touched.length && allowed.length > 0
    let outside = allowed.length ? touched.filter(t => !allowed.includes(t.path)) : []
    const fresh = outside.filter(t => !askedBounds.has(t.path))
    if (fresh.length) {
      // stuck.md, «Чтобы проект компилировался, надо поменять файлы не из подшага»: решает менеджер, карточку правит он
      fresh.forEach(t => askedBounds.add(t.path))
      const bounds = await manager('bounds', `Подшаг: ${stepTitle(step)}
Исполнитель изменил файлы не из списка «Файлы» подшага:
${fresh.map(t => `- ${t.path}`).join('\n')}
Сделай по \`references/stuck.md\`, строка «Чтобы проект компилировался, надо поменять файлы не из подшага»: правка механическая
(импорт, имя типа, вызов) и нужна для компиляции -> допиши файл в «Файлы» подшага с пометкой \`добавлен по ходу\`, верни его в added.
Не механическая -> допиши новый подшаг \`usage\` на этот файл сразу следующим (\`references/tech-flow.md\`, «Дописывание подшагов»),
верни файл в usage и номер подшага в usage_step: его правку исполнитель уже сделал, подшаг закроется вместе с этим. Правка не нужна - не дописывай никуда.
Код сам не правь. Отчёт исполнителя:
${report}`, BOUNDS, `границы ${sid}`)
      if (!bounds || !bounds.ok) return stopped(bounds ? bounds.stop_reason : 'нет ответа менеджера')
      if (bounds.usage.length && !/^S-\d+$/.test(String(bounds.usage_step || '').trim())) {
        return stopped(`менеджер дописал подшаг usage на ${bounds.usage.join(', ')}, но не вернул его номер S-<nn> - карточку проверьте вручную`)
      }
      bounds.usage.forEach(f => usageFiles.add(f))
      if (bounds.usage.length) usageStep = String(bounds.usage_step).trim()
      if (bounds.added.length || bounds.usage.length) {
        // карточка изменилась: паспорт и unit.py check - заново, иначе исполнитель получит «верни файл», который уже разрешён
        const [again, check2] = await run(`паспорт и check ${sid} заново`, [`${UNIT_PY} recite ${target}`, `${UNIT_PY} check ${target}`])
        allowed = parseRecite(again.output).files.map(f => f.path)
        checkOut = check2.output
      }
    }
    // файлы дописанного подшага usage исполнитель делает в этом же заходе (stuck.md: «допиши ... сразу следующим и сделай его»)
    outside = allowed.length ? touched.filter(t => !allowed.includes(t.path) && !usageFiles.has(t.path)) : []
    findings = []
    if (!compiled) findings.push(`компиляция не проходит:\n${head(comp.output, 15)}`)
    const usageBounds = checkFindings(checkOut).filter(l => [...usageFiles].some(f => l.startsWith(`ГРАНИЦЫ ${f} `)))
    mechanical = checkCount(checkOut) < 0 ? -1 : checkCount(checkOut) - usageBounds.length
    findings.push(...checkFindings(checkOut).filter(l => !usageBounds.includes(l)))
    if (mechanical < 0) findings.push(`unit.py check не дал строку «ИТОГ: находок»: ${head(checkOut, 5)}`)
    for (const t of outside) {
      if (!findings.some(f => f.startsWith(`ГРАНИЦЫ ${t.path} `))) {
        findings.push(`ГРАНИЦЫ ${t.path}: файла нет в списке «Файлы» подшага - верни его как было или напиши в отчёте, почему без него нельзя`)
      }
    }
    if (!touched.length && allowed.length) {
      if (attempt === 0 && !ctx.verified) {
        // первый исполнитель в карте не смог менять файлы (manager.md, «Первый исполнитель в карте») -> режим «сам»
        const switched = await manager('switch-mode', `Подшаг: ${stepTitle(step)}
Исполнитель ответил «${status}», но файлов подшага в git status нет: сабагент не смог менять файлы. Сделай по
\`references/manager.md\`, «Первый исполнитель в карте», второй пункт: строка паспорта \`- Режим исполнения: сам · основание: сабагент
не смог менять файлы (${UNIT} ${sid || '-'}, файлов подшага нет в git status)\`. Человека не спрашивай. Подшаги не выполняй.
Верни таблицу «Подшаги» и continue: true.`, CLOSE, 'режим «сам»')
        if (!switched || !switched.ok) return stopped(switched ? switched.stop_reason : 'нет ответа менеджера')
        return { status: 'manual', unit: UNIT, reason: 'сабагент не смог менять файлы - режим исполнения переключён на «сам», юнит продолжит основной чат. '
          + 'Частая причина - GigaCode запущен в режиме plan. Вернуть сабагентов позже: перезапустите GigaCode в обычном режиме и напишите «/orchestrator Подшаги делай сабагентами»' }
      }
      findings.push(`файлов подшага в git status нет: сделай «Что сделать» в файлах ${allowed.join(', ')}`)
    }

    let judged = { confirmed: [], suspects: 0, unchecked: [] }
    let checked = { simple: [], big: [], refuted: 0 }
    let point = { ok: false, output: 'не запускался' }
    if (compiled && mechanical === 0 && !outside.length && touched.length) {
      const files = touched.map(t => t.path)
      if (USE_CHECKER) {
        const groups = []
        for (let i = 0; i < files.length; i += 8) groups.push(files.slice(i, i + 8))
        const kind = f => { const c = touched.find(t => t.path === f).code; return c.includes('D') ? 'удалён' : c.includes('?') || c.includes('A') ? 'создан' : 'изменён' }
        const answers = await limited(groups.map((g, i) => () => agent(`Проект: ${ctx.root}\nЧто шаг должен был сделать: ${result}\n`
          + `Чего в коде быть не должно: ${prep.old_code || '-'}\nФайлы шага:\n${g.map(f => `- ${f} - ${kind(f)}`).join('\n')}`,
        opts('pvatf-checker', { agentType: 'pvatf-checker', label: `проверяющий ${sid}${groups.length > 1 ? ` · группа ${i + 1}` : ''}` }))), READERS_AT_ONCE)
        const rows = answers.flatMap(a => checkerRows(a))
        answers.forEach((a, i) => { if (a === null) findings.push(`проверяющий не ответил по группе ${i + 1}: ${groups[i].join(', ')}`) })
        if (rows.length) checked = await verifyChecker(rows, ctx.base)
        findings.push(...checked.simple)
        big = dedupe([...big, ...checked.big])
      }
      if (USE_JUDGES) {
        judged = await ruleJudges(rules, files, result, ctx.base)
        findings.push(...judged.confirmed)
      }
      point = await checkpoint(prep)
      if (!point.ok) findings.push(`чекпоинт не сошёлся: ${point.output}`)
    }
    findings = dedupe(findings)
    if (attempt === 0) firstConfirmed = checked.simple.length + checked.big.length + judged.confirmed.length
    refutedTotal += checked.refuted
    summary = `компиляция ${compiled ? 'ок' : 'ошибка'}; unit.py check находок ${mechanical}; вне списка файлов ${outside.length}; `
      + `проверяющий: простых ${checked.simple.length}, крупных ${checked.big.length}, отклонено судьями ${checked.refuted}; `
      + `судьи по правилам: правил ${rules.length}, подозрений ${judged.suspects}, подтверждено ${judged.confirmed.length}`
      + `${judged.unchecked.length ? `, не ответили: ${judged.unchecked.join(', ')}` : ''}; чекпоинт: ${point.output}`
    log(summary)
    if (!findings.length) break
  }
  if (handled) continue   // «не сделан»: подшаг уже обработал менеджер по stuck.md

  // manager.md, п.8: подшаг закрывается, только если проект компилируется, unit.py check - находок 0 и файлы подшага изменены
  if (!compiled || mechanical !== 0 || nothing) {
    const blocked = await manager('block-step', `Подшаг: ${stepTitle(step)}
Подшаг не закрыт после ${REPEATS} повторов исполнителя: ${!compiled ? 'проект не компилируется' : nothing ? 'исполнитель не изменил ни одного файла подшага' : `unit.py check - находок ${mechanical}`}. Сделай по
\`references/manager.md\`, п.8 (подшаг \`blocked\`) и \`references/tech-flow.md\`, п.6 (стоп чата: записи в карточку и карту, коммит карты и карточки).
Оставшиеся находки:
${findings.map(f => `- ${f}`).join('\n')}
Последний отчёт исполнителя:
${report}`, CLOSE, `блокер ${sid}`)
    return stopped(blocked && blocked.stop_reason ? blocked.stop_reason : (!compiled ? 'проект не компилируется' : nothing ? 'исполнитель не изменил файлы подшага' : `unit.py check: находок ${mechanical}`), 'blocked')
  }

  const leftovers = findings
  if (leftovers.length) human.push(...leftovers.map(f => `${UNIT} ${sid}: ${f}`))
  const fixed = Math.max(0, firstConfirmed - big.length - leftovers.length)
  const closed = await manager('close-step', `Подшаг: ${stepTitle(step)}
Закрой подшаг по \`references/manager.md\`, «Цикл подшага», п.9 и \`references/tech-flow.md\`, п.4: «Сделано» подшага, статус \`done\`,
коммит файлов подшага и карточки, хэш - в колонку «Коммит». Проверки уже сделал workflow - сам их не повторяй, запиши их итог.
В паспорте карты рядом с режимом нет пометки \`проверено\` -> допиши \`· проверено ${UNIT} ${sid || '-'}\` (manager.md, «Первый исполнитель в карте»).
${usageStep ? `Подшаг ${usageStep} (usage, файлы ${[...usageFiles].join(', ')}) исполнитель сделал в этом же заходе, проверки выше - общие. Закрой и его так же:
«Сделано», статус \`done\`, отдельный коммит его файлов после коммита ${sid}.
` : ''}Отчёт исполнителя:
${report}
Проверки workflow: ${summary}
Строка проверки для «Сделано»: \`проверка: находок ${firstConfirmed + refutedTotal}, исправлено ${fixed}, ложных ${refutedTotal}, в подшаги или Входящие ${leftovers.length + big.length}\`
${leftovers.length ? `Не исправлено за ${REPEATS} повтора - каждую строку впиши во «Входящие» карты как \`решить человеку: <файл>:<строка> - <что>\`:\n${leftovers.map(f => `- ${f}`).join('\n')}` : 'Осталось после повторов: нет'}
${big.length ? `Крупные находки (правка в других файлах или перенос кода) - допиши подшаг \`fix\` или \`usage\` по tech-flow.md, «Дописывание подшагов»; юнит не \`tech\` - строка во «Входящие»:\n${big.map(f => `- ${f}`).join('\n')}` : 'Крупных находок нет'}
Потом реши по tech-flow.md, п.5, идти ли дальше, и верни таблицу «Подшаги».`, CLOSE, `закрытие ${sid}`)
  if (!closed || !closed.ok) return stopped(closed ? closed.stop_reason : 'нет ответа менеджера')

  const problems = await gate(sid, ctx.base)
  if (usageStep) problems.push(...(await gate(usageStep, ctx.base)).filter(x => /^в карточке/.test(x)))
  if (problems.length) return stopped(`подшаг не закрыт: ${problems.join('; ')}`)
  ctx.verified = true
  doneNow.push(sid || UNIT)
  if (usageStep) doneNow.push(usageStep)
  steps = closed.steps.length ? closed.steps : steps.map(s => s === step ? { ...s, status: 'done' } : s)
  const decision = nextDecision({ ...closed, steps })
  if (!decision.go) return { status: 'paused', unit: UNIT, done: doneNow, human, reason: decision.reason }
}

// ---------- конец юнита ----------

phase('Конец юнита')
if (steps.some(s => s.status !== 'done')) {
  return { status: 'paused', unit: UNIT, done: doneNow, human, reason: `подшагов больше ${MAX_STEPS} за запуск - следующий запуск продолжит` }
}
const end = await manager('close-unit', `Все подшаги done (сделаны в этом запуске: ${doneNow.join(', ') || '-'}).
Выполни «Конец юнита» (\`references/tech-flow.md\`, п.7: чекпоинты юнита), потом \`references/close.md\` (Шаг 7 - запись и коммит,
Шаг 8 - сводка). Юнит без подшагов - сразу close.md. Чекпоинт юнита не сошёлся -> допиши подшаг по tech-flow.md, п.7,
верни ok: true, unit_done: false и таблицу «Подшаги» с новым подшагом.`, UNIT_END, 'закрытие юнита')
if (!end || !end.ok) return { status: 'stopped', unit: UNIT, done: doneNow, human, reason: end ? end.stop_reason : 'нет ответа менеджера' }
if (!end.unit_done) {
  return { status: 'paused', unit: UNIT, done: doneNow, human, reason: 'чекпоинт юнита дописал подшаг - следующий запуск продолжит с него' }
}
const [card] = await run('ворота юнита', [`grep -n "^status:" .gigacode/data/migration/units/${UNIT}.md`])
if (!/status:\s*done/.test(card.output)) {
  return { status: 'stopped', unit: UNIT, done: doneNow, human, reason: `менеджер сказал «юнит закрыт», а в карточке ${head(card.output, 1)}` }
}
return { status: 'done', unit: UNIT, done: doneNow, human: [...human, ...(end.human || [])], summary: end.summary }

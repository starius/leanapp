// Use a fresh, dedicated browser profile. Generate cases with tools/course_hint_cases.py.
import assert from 'node:assert/strict'
import { readFile, writeFile } from 'node:fs/promises'
import { recordRequests } from './cdp-requests.mjs'
const [url, casesPath, output] = process.argv.slice(2)
if (!output) throw Error('usage: node web/tests/browser-course-hints.mjs BUNDLE_URL CASES.json REPORT.json')
const cases = JSON.parse(await readFile(casesPath, 'utf8'))
const devtools = process.env.LEAN_BROWSER_DEBUG_URL || 'http://localhost:9222'
// about:blank first: the bundle is opened once the page's and its workers' requests are recorded
const target = await fetch(`${devtools}/json/new?about:blank`, { method: 'PUT' }).then(r => r.json())
const socket = new WebSocket(target.webSocketDebuggerUrl)
await new Promise((resolve, reject) => { socket.onopen = resolve; socket.onerror = reject })
let nextId = 0
const pending = new Map(), requests = []
let connectionFailure
function failPending(error) {
  connectionFailure = error
  for (const p of pending.values()) { clearTimeout(p.timer); p.reject(error) }
  pending.clear()
}
socket.onclose = () => failPending(Error('Browser debugging connection closed'))
socket.onerror = () => failPending(Error('Browser debugging connection failed'))
socket.onmessage = ({ data }) => {
  const m = JSON.parse(data)
  if (m.method === 'Inspector.targetCrashed' || m.method === 'Inspector.detached') {
    failPending(Error(`${m.method}: ${JSON.stringify(m.params)}`))
  }
  if (m.method === 'Network.requestWillBeSent') requests.push(m.params.request.url)
  if (m.id && pending.has(m.id)) {
    const p = pending.get(m.id); pending.delete(m.id); clearTimeout(p.timer)
    if (m.error) p.reject(Error(m.error.message)); else p.resolve(m.result)
  }
}
function call(method, params = {}) {
  if (connectionFailure) return Promise.reject(connectionFailure)
  const id = ++nextId
  return new Promise((resolve, reject) => {
    const timer = setTimeout(() => { pending.delete(id); reject(Error(`Timed out: ${method}`)) }, 600000)
    pending.set(id, { resolve, reject, timer }); socket.send(JSON.stringify({ id, method, params }))
  })
}
async function evaluate(expression) {
  const result = await call('Runtime.evaluate', { expression, returnByValue: true, awaitPromise: true })
  if (result.exceptionDetails) throw Error(JSON.stringify(result.exceptionDetails))
  return result.result.value
}
const report = { cases: [], status: 'running' }
const labels = cases[0]?.ui_labels ?? { next: 'Next hint', failed: 'Failed command', completed: 'Level completed!' }
const nextButton = `[...document.querySelectorAll("button")].find(el => el.innerText.trim() === ${JSON.stringify(labels.next)} && el.offsetWidth > 0)`
const pause = ms => new Promise(resolve => setTimeout(resolve, ms))
const normalize = s => s.replaceAll('`', '').replaceAll('**', '').normalize('NFKC')
  .replace(/&[lr]dquo;|[“”]/g, '"').replaceAll('&mdash;', '—').replace(/\s+/g, '')
const count = (doc, text) => normalize(doc).split(normalize(text)).length - 1

async function waitFor(test, label, timeout = 60000) {
  const deadline = Date.now() + timeout
  do {
    try {
      const value = await test()
      if (value) return value
    } catch (e) {
      if (!/destroyed|Cannot find (default execution )?context/.test(String(e))) throw e
    }
    await pause(150)
  } while (Date.now() < deadline)
  throw Error('Timeout waiting for ' + label + ': ' + (await evaluate('document.body.innerText')).slice(-1800))
}

function ui() {
  return evaluate(`(() => {
    const edit = document.querySelector("textarea:not([disabled])")
    const submit = edit?.closest("form").querySelector("button[type=submit]")
    return { text: document.body.innerText, button: !!(${nextButton}), ready: !!submit && !submit.disabled }
  })()`)
}

async function enter(text) {
  await waitFor(async () => (await ui()).ready, 'editable input')
  await evaluate(`(() => {
    const t = document.querySelector("textarea:not([disabled])")
    t.focus()
    t.setSelectionRange(0, t.value.length)
  })()`)
  await call('Input.insertText', { text })
  await evaluate('document.querySelector("textarea:not([disabled])").closest("form").requestSubmit()')
}

function progress(row) {
  const game = JSON.stringify('g/' + row.game)
  return evaluate(`JSON.parse(localStorage.getItem("game_progress"))?.games?.[${game}]?.data?.[${JSON.stringify(row.world)}]?.[${row.level}]`)
}

async function checkTable(row) {
  const world = row.world
  const table = await evaluate(`(() => {
    const table = document.querySelector("table")
    if (!table) return null
    return {
      cells: [...table.rows].map(row => [...row.cells].map(cell => cell.innerText.trim())),
      tableRight: table.getBoundingClientRect().right,
      parentRight: table.parentElement.getBoundingClientRect().right
    }
  })()`)
  assert.ok(table, world + ' missing HTML table')
  const expected = row.expected_table ?? (world === 'Profiles'
    ? [['Row / Column', 'Cooperate', 'Defect'], ['Cooperate', '(3, 3)', '(0, 5)'], ['Defect', '(5, 0)', '(1, 1)']]
    : [['Sent', 'Weight', 'Byte', 'Adds'], ['First (low)', '1', '244', '244'], ['Second (high)', '256', '1', '256']])
  assert.deepEqual(table.cells, expected)
  assert.ok(table.tableRight <= table.parentRight + 1, 'Table overflows the chat pane')
  return table
}

async function checkMistake(step, before) {
  await enter('exact lean_offline_missing_name')
  const after = await waitFor(async () => {
    const state = await ui()
    return state.ready && state.button && state.text.includes(labels.failed) &&
      state.text.includes('lean_offline_missing_name') && state
  }, 'failed command and previous hints')
  for (const phrase of [...step.visible, ...step.hidden]) {
    assert.equal(count(after.text, phrase), count(before.text, phrase), 'Failed command changed hint visibility')
  }
  return after
}

async function checkLevel(row) {
  const label = row.game + '/' + row.world + '/' + row.level
  const entry = { label, steps: [], source_sha256: row.source_sha256 }
  report.cases.push(entry)
  await evaluate('location.hash=' + JSON.stringify('/g/' + label.toLowerCase()))
  for (const [i, step] of row.steps.entries()) {
    // Some lessons teach the step in the introduction or offer only optional hints.
    // Confirm the submitted prefix so an unchanged goal cannot advance the test early.
    const prefix = row.steps.slice(0, i).map(s => s.entered)
    let state = await waitFor(async () => {
      const current = await ui()
      if (!current.ready || current.button !== (step.hidden.length > 0)) return false
      if (!step.visible.every(hint => count(current.text, hint) > 0)) return false
      const proof = (await progress(row))?.proof ?? []
      return proof.length === i && prefix.every((line, index) => line === proof[index]) && current
    }, label + ' concept ' + i, i === 0 ? 360000 : 60000)
    if (i === 0 && (row.expected_table || (row.level === 1 && ['Profiles', 'Bytes'].includes(row.world)))) {
      entry.table = await checkTable(row)
    }
    const mark = { i, visible: step.visible[0] ?? null, entered: step.entered, hidden: [], goals: step.goal_count }
    const prior = entry.steps.flatMap(s => s.hidden)
    entry.steps.push(mark)
    for (const hint of step.hidden) {
      assert.equal(count(state.text, hint), prior.filter(h => h === hint).length, 'Hint exposed before a click')
    }
    for (const [j, hint] of step.hidden.entries()) {
      assert.ok(state.button, 'Missing Next hint')
      const before = state
      await evaluate('(' + nextButton + ').click()')
      state = await waitFor(async () => {
        const current = await ui()
        const more = j + 1 < step.hidden.length
        return count(current.text, hint) === count(before.text, hint) + 1 && current.button === more && current
      }, label + ' reveal ' + i + '/' + j, 10000)
      for (const later of step.hidden.slice(j + 1)) {
        assert.equal(count(state.text, later), count(before.text, later), 'More than one hint revealed')
      }
      mark.hidden.push(hint)
      if (j === 0 && i === 1 && ['Dominance', 'Lengths'].includes(row.world)) {
        state = await checkMistake(step, state)
        mark.failedCommandKeptHints = true
      }
    }
    await enter(step.entered)
  }
  await waitFor(async () => (await ui()).text.includes(labels.completed), label + ' completion')
  const saved = await waitFor(async () => {
    const p = await progress(row)
    return p?.completed && p
  }, label + ' saved progress')
  assert.deepEqual(saved.proof, row.steps.map(s => s.entered))
  assert.deepEqual(saved.help ?? [], row.steps.flatMap((s, i) => s.hidden.map(() => i)))
  entry.completed = true
  entry.persistedHelp = saved.help
  console.log(label + ' passed ' + row.steps.length + ' hint sequences')
  await writeFile(output, JSON.stringify(report, null, 2) + '\n')
}

let workerRequests
try {
  await call('Inspector.enable')
  await call('Network.enable')
  workerRequests = await recordRequests(devtools, target, requests)
  await call('Emulation.setDeviceMetricsOverride', { width: 1440, height: 1000, deviceScaleFactor: 1, mobile: false })
  await call('Page.navigate', { url })
  await waitFor(() => evaluate('crossOriginIsolated && document.body?.innerText?.includes(' + JSON.stringify(cases.find(r => r.catalog_title)?.catalog_title ?? 'Game Theory') + ')'), 'catalog')
  assert.ok(cases.length > 1, 'Pass multiple levels to exercise revisits')
  for (const row of cases) {
    const saved = await progress(row)
    assert.ok(!saved?.proof?.length && !saved?.help?.length, 'Use a fresh, dedicated browser profile')
    await checkLevel(row)
  }
  const first = cases[0]
  const firstHint = first.steps.find(step => step.hidden.length)?.hidden[0]
  const path = '/g/' + first.game + '/' + first.world.toLowerCase() + '/' + first.level
  await evaluate('location.hash=' + JSON.stringify(path))
  await waitFor(async () => {
    const state = await ui()
    return state.text.includes(labels.completed) &&
      (firstHint ? count(state.text, firstHint) > 0 : first.steps.every(s => count(state.text, s.entered) > 0))
  }, 'first level and saved hints on revisit', 360000)
  report.revisit = true
  // first every worker's setup, whose requests may still arrive
  report.unobservedWorkers = await workerRequests.failures()
  assert.deepEqual(report.unobservedWorkers, [], 'Some workers could not be observed')
  report.external = requests.filter(r => /^https?:/.test(r) && new URL(r).origin !== new URL(url).origin)
  assert.deepEqual(report.external, [])
  report.status = 'passed'
  console.log('Saved hints and local-only requests passed.')
} catch (e) {
  report.status = 'failed'
  report.error = String(e)
  throw e
} finally {
  workerRequests?.close()
  await writeFile(output, JSON.stringify(report, null, 2) + '\n')
  socket.close()
  for (const p of pending.values()) { clearTimeout(p.timer); p.reject(Error('Test ended')) }
  await fetch(devtools + '/json/close/' + target.id)
}

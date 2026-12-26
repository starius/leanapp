import test from 'node:test'
import assert from 'node:assert/strict'
import { clearSession, headerProblem, installConsole, savedSession } from '../runtime/console.mjs'

test('restoring a console session requires Continue and Undo never replays saved code', async () => {
  const storage = new Map([['lean-offline-desktop-console-v1', JSON.stringify({ header: '', commands: [{ text: '#eval IO.println "side effect"', answer: [{ text: 'side effect' }] }], history: ['#eval IO.println "side effect"'] })]])
  globalThis.window = {}
  globalThis.localStorage = { getItem: k => storage.get(k), setItem: (k, v) => storage.set(k, v) }
  globalThis.addEventListener = () => {}
  let workers = 0
  globalThis.Worker = class { constructor() { workers++; throw new Error('Code replayed unexpectedly') } }
  installConsole(new URL('http://localhost/example/'), { console: {} })
  const messages = []
  window.LeanBridge.onmessage = e => messages.push(JSON.parse(e.data))
  window.LeanBridge.postMessage(JSON.stringify({ type: 'attach' }))
  const state = messages.at(-1).state
  assert.equal(state.waiting, true)
  assert.equal(state.commands[0].checked, false)
  assert.equal(workers, 0)
  window.LeanBridge.postMessage(JSON.stringify({ type: 'console', id: 1, action: 'undo' }))
  await Promise.resolve()
  assert.equal(workers, 0)
  assert.equal(messages.findLast(m => m.type === 'state').state.commands.length, 0)
  assert.equal(messages.findLast(m => m.type === 'state').state.waiting, false)
  for (const name of ['window', 'localStorage', 'addEventListener', 'Worker']) delete globalThis[name]
})

/** A console with `saved` as its session and no Lean, which counts how often Lean is started */
function consoleWith(saved, manifest = { console: { leanPath: ['core'] }, games: [] }) {
  const storage = new Map(saved ? [['lean-offline-desktop-console-v1', JSON.stringify(saved)]] : [])
  const messages = [], workers = [], listeners = {}
  globalThis.window = {}
  globalThis.localStorage = { getItem: k => storage.get(k) ?? null, setItem: (k, v) => storage.set(k, v), removeItem: k => storage.delete(k) }
  globalThis.addEventListener = (type, run) => { listeners[type] = run }
  globalThis.Worker = class { constructor() { workers.push(this); throw new Error('no Lean in this test') } }
  installConsole(new URL('http://localhost/example/'), manifest)
  window.LeanBridge.onmessage = e => messages.push(JSON.parse(e.data))
  let id = 0
  return {
    workers, listeners,
    state: () => messages.findLast(m => m.type === 'state').state,
    async request(action, args = {}) {
      window.LeanBridge.postMessage(JSON.stringify({ type: 'console', id: ++id, action, ...args }))
      for (let i = 0; i < 50 && !messages.some(m => m.type === 'reply' && m.id === id); i++) await new Promise(r => setTimeout(r, 2))
      return messages.find(m => m.type === 'reply' && m.id === id)
    },
    close() { for (const name of ['window', 'localStorage', 'addEventListener', 'Worker']) delete globalThis[name] },
  }
}
const old = { id: 'old', started: 1000, updated: 2000, origin: { kind: 'game', title: 'Level 3' }, game: 'a/b', header: 'import Game.Metadata',
  commands: [{ text: 'namespace N', answer: [], setup: true }, { text: 'example : 1 = 1 := by', answer: [{ severity: 1, text: 'unsolved goals' }] }], draft: 'rfl' }

test('a session from the history is shown as it was, and Lean waits for Continue', async () => {
  const c = consoleWith({ id: 'now', header: '', commands: [{ text: '#eval 1' }], history: ['#eval 1'] })
  assert.equal((await c.request('ready')).ok, true)
  assert.equal((await c.request('open', { session: old, run: false })).ok, true)
  const s = c.state()
  assert.deepEqual([s.id, s.started, s.updated, s.origin, s.game, s.header, s.draft], ['old', 1000, 2000, old.origin, 'a/b', old.header, 'rfl'])
  assert.deepEqual(s.commands.map(x => [x.text, x.setup, x.checked]), [['namespace N', true, false], ['example : 1 = 1 := by', false, false]])
  assert.equal(s.commands[1].answer[0].text, 'unsolved goals')
  assert.deepEqual([s.waiting, s.busy, s.history], [true, null, ['#eval 1']], 'what was entered stays for the arrow')
  assert.equal(c.workers.length, 0)
  assert.equal(savedSession().id, 'old')
  c.close()
})

test('a session that cannot be opened changes nothing', async () => {
  const c = consoleWith({ id: 'now', header: '', commands: [] })
  const reply = await c.request('open', { session: { ...old, header: '#eval 1' }, run: true })
  assert.deepEqual([reply.ok, reply.status], [false, 400])
  await c.request('ready'); assert.equal(c.state().id, 'now'); assert.equal(c.workers.length, 0)
  c.close()
})

test('the code of a level needs the libraries of its game', async () => {
  const c = consoleWith(null)
  await c.request('open', { session: old, run: true })
  assert.match(c.state().error.detail, /a\/b is not in this app/)
  assert.deepEqual([c.state().id, c.state().busy, c.workers.length], ['old', null, 0])
  // without its game the same session runs with the console's own libraries
  await c.request('open', { session: { ...old, game: null }, run: true })
  assert.doesNotMatch(c.state().error.detail, /not in this app/)
  c.close()
})

test('the session can be cleared from another page', async () => {
  const c = consoleWith(old)
  assert.equal(savedSession().id, 'old'); clearSession(); assert.equal(savedSession(), null)
  // the console of another tab takes that over, instead of saving its session again
  c.listeners.storage({ key: 'another', newValue: null }); assert.equal(savedSession(), null)
  c.listeners.storage({ key: 'lean-offline-desktop-console-v1', newValue: null })
  assert.notEqual(c.state().id, 'old'); assert.deepEqual([c.state().commands, c.state().draft, c.state().waiting], [[], '', false])
  await c.request('draft', { text: 'typed' })
  assert.deepEqual([savedSession().commands, savedSession().draft], [[], 'typed'])
  c.close()
})

test('the imports field cannot execute commands', () => {
  assert.equal(headerProblem('import Init Lean -- comment\n-- text'), null)
  assert.match(headerProblem('#eval IO.println "hello"'), /Only import lines/)
  assert.match(headerProblem('import Init\n#eval 42'), /Only import lines/)
})

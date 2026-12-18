import test from 'node:test'
import assert from 'node:assert/strict'
import { installConsole, headerProblem } from '../runtime/console.mjs'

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

test('the imports field cannot execute commands', () => {
  assert.equal(headerProblem('import Init Lean -- comment\n-- text'), null)
  assert.match(headerProblem('#eval IO.println "hello"'), /Only import lines/)
  assert.match(headerProblem('import Init\n#eval 42'), /Only import lines/)
})

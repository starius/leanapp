import test from 'node:test'
import assert from 'node:assert/strict'

const sent = []
globalThis.webkit = { messageHandlers: { leanOffline: { postMessage: m => sent.push(m) } } }
const { NativeWorker, importsOnly } = await import('../pages/native-worker.mjs')
const { BrowserEngine } = await import('../../web/runtime/engine.mjs')
const { Lsp } = await import('../../web/runtime/lsp.mjs')
const event = e => globalThis.leanOfflineEvent(e)
const tick = () => new Promise(resolve => setTimeout(resolve, 5))

const manifest = { bundles: { 'a.xz': 'a.xz 0a 7', 'b.xz': 'b.xz 0b 9' } }
const game = { dir: 'games/a/b', leanPath: ['p', 'q'], bundles: ['b.xz'], options: { 'linter.all': false, x: 1 } }

test('only the imports stay of a document', () => {
  assert.equal(importsOnly('import A\nimport B\n\n#eval 1\n'), 'import A\nimport B\n')
  assert.equal(importsOnly('public import A\n-- import\ntheorem x : 1 = 1 := rfl'), 'public import A\n')
  assert.equal(importsOnly('#eval 1'), '\n')
})

test('the web edition\'s engine works with the app\'s Lean', async () => {
  globalThis.leanOfflineCreateWorker = m => new NativeWorker(m.bundles)
  const engine = new BrowserEngine(new URL('https://example.org/'), manifest)
  const installs = []
  engine.onInstall = p => installs.push(p)
  const opened = engine.open(game, 'file:///content/x.lean')
  await tick()
  const [start] = sent.splice(0)
  assert.deepEqual(start, { type: 'start', worker: start.worker, directory: 'games/a/b', leanPath: ['p', 'q'],
    options: ['linter.all=false', 'x=1'], bundles: ['b.xz 0b 9'], allBundles: ['a.xz 0a 7', 'b.xz 0b 9'] })
  event({ type: 'install', worker: start.worker, done: 3, total: 9 })
  event({ type: 'install', worker: start.worker + 1, done: 5, total: 9 })  // another worker's
  assert.deepEqual(installs, [{ done: 3, total: 9 }])
  event({ type: 'ready', worker: start.worker })
  await opened
  assert.equal(JSON.parse(sent.splice(0)[0].text).method, 'initialize')
  // a message with characters of several bytes, both ways
  engine.lsp.notify('textDocument/didOpen', { textDocument: { uri: 'u', version: 1, text: 'import A\n#eval "∀ 𝔸"\n' } })
  assert.equal(JSON.parse(sent.splice(0)[0].text).params.textDocument.text, 'import A\n#eval "∀ 𝔸"\n')
  const answer = engine.lsp.request('test', {})
  const { id } = JSON.parse(sent.splice(0)[0].text)
  event({ type: 'message', worker: start.worker, text: JSON.stringify({ jsonrpc: '2.0', id, result: '∀ 𝔸' }) })
  assert.equal(await answer, '∀ 𝔸')
  // stopping lets Lean drop its work first
  await engine.stop()
  assert.deepEqual(sent.map(m => m.type), ['send', 'stop'])
  const change = JSON.parse(sent[0].text)
  assert.equal(change.method, 'textDocument/didChange')
  assert.deepEqual(change.params, { textDocument: { uri: 'u', version: 2 }, contentChanges: [{ text: 'import A\n' }] })
  sent.length = 0
  event({ type: 'ended', worker: start.worker, error: '' })  // not of interest any more
})

test('an end that nobody asked for is an error', async () => {
  const engine = new BrowserEngine(new URL('https://example.org/'), manifest)
  const opened = engine.open(game, 'file:///content/x.lean')
  await tick()
  event({ type: 'ended', worker: sent.splice(0)[0].worker, error: 'no space left' })
  await assert.rejects(opened, /no space left/)
})

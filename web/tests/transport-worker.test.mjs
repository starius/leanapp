import test from 'node:test'
import assert from 'node:assert/strict'
import { readFile } from 'node:fs/promises'
import vm from 'node:vm'
import { Ring, CAPACITY } from '../runtime/ring.mjs'
import { BrowserEngine } from '../runtime/engine.mjs'
import { frame } from '../runtime/lsp.mjs'

test('transport keeps shared memory in the child and preserves bytes under backpressure', async () => {
  const stride = CAPACITY + 16
  const buffer = new SharedArrayBuffer(3 * stride), rings = [0, stride, 2 * stride]
  const [input, output, stderr] = rings.map(offset => new Ring(buffer, offset))
  const sent = [], ready = []
  const port = { postMessage(message, transfers) {
    assert.equal(transfers[0], message.bytes.buffer)
    assert.ok(!(transfers[0] instanceof SharedArrayBuffer))
    sent.push(message)
  } }
  let tick
  const context = vm.createContext({ Ring, self: { postMessage: message => ready.push(message) },
    setInterval: callback => { tick = callback },
  })
  const source = await readFile(new URL('../runtime/transport-worker.mjs', import.meta.url), 'utf8')
  vm.runInContext(source.replace(/^import .*\n/, ''), context)
  context.self.onmessage({ data: { buffer, rings, port } })
  assert.equal(ready[0].type, 'ready')
  assert.equal(Object.keys(ready[0]).join(), 'type', 'no shared buffer should be sent to the page')
  const bytes = Uint8Array.from({ length: 2 * CAPACITY + 19 }, (_, i) => i % 251)
  port.onmessage({ data: bytes })
  tick(); assert.deepEqual(input.read(), bytes.subarray(0, CAPACITY))
  tick(); assert.deepEqual(input.read(), bytes.subarray(CAPACITY, 2 * CAPACITY))
  const unicode = new TextEncoder().encode('Goals: 世界 → ∀ n, n = n')
  output.write(unicode); stderr.write(unicode)
  tick(); assert.deepEqual(input.read(), bytes.subarray(2 * CAPACITY))
  assert.equal(sent.map(m => m.type).join(), 'stdout,stderr')
  for (const message of sent) assert.deepEqual(message.bytes, unicode)
})

test('engine bounds diagnostics and ignores messages from a terminated transport', async () => {
  const originalWorker = globalThis.Worker
  class Worker {
    constructor() {
      this.port = { postMessage() {}, close() { this.closed = true } }
    }
    postMessage({ type }) {
      const data = type === 'start' ? { type: 'ready', port: this.port } : { type: 'stopped' }
      queueMicrotask(() => this.onmessage({ data }))
    }
    terminate() { this.terminated = true }
  }
  globalThis.Worker = Worker
  const engine = new BrowserEngine(new URL('http://localhost/'), {})
  const game = { packs: [] }
  try {
    await engine.open(game, 'file:///test.lean')
    const previousWorker = engine.worker, previousPort = engine.port
    for (let version = 1; version <= 100; version++) {
      engine.version = version
      previousPort.onmessage({ data: { type: 'stdout', bytes: frame({ jsonrpc: '2.0',
        method: 'textDocument/publishDiagnostics', params: { version, diagnostics: [{ message: 'test' }] },
      }) } })
    }
    assert.deepEqual([...engine.diagnostics.keys()], [99, 100])
    const lateMessage = previousPort.onmessage
    const stopped = engine.stop()
    assert.equal(previousPort.closed, true)
    assert.equal(previousPort.onmessage, null)
    await stopped
    assert.equal(previousWorker.terminated, true)
    await engine.open(game, 'file:///test.lean')
    const current = engine.worker
    lateMessage({ data: { type: 'error', error: 'Late message from an old engine' } })
    assert.equal(engine.worker, current)
  } finally { await engine.stop(); globalThis.Worker = originalWorker }
})

// Load both classic scripts in one worker scope. Stand in for lean.js and the
// two module workers so we can interrupt startup at the library index fetch.
async function startOwner(fetchIndex) {
  const owner = await readFile(new URL('../runtime/lean-worker.js', import.meta.url), 'utf8')
  const libraries = await readFile(new URL('../runtime/library-fs.js', import.meta.url), 'utf8')
  const events = [], children = []
  const context = vm.createContext({
    URL, TextDecoder, name: '', addEventListener() {},
    postMessage: ({ type }) => events.push(type), close: () => events.push('closed'),
    fetch: fetchIndex,
    MessageChannel: class { port1 = {}; port2 = {} },
    Worker: class {
      constructor(url) {
        this.name = url.pathname.split('/').at(-1)
        children.push(this)
      }
      postMessage(data) {
        if (data.type === 'init') queueMicrotask(() => this.onmessage({ data: { type: 'ready' } }))
      }
      terminate() { events.push('terminated ' + this.name) }
    },
    PThread: { terminateAllThreads() { events.push('pthread'); throw new Error('partially initialized') } },
    importScripts(url) {
      if (url.endsWith('/library-fs.js')) return vm.runInContext(libraries, context)
      assert.ok(url.endsWith('/lean.js'))
      Object.assign(context.Module, {
        FS: { mkdirTree() {}, chdir() {} }, HEAPU8: new Uint8Array(), _lean_web_ring: n => n,
        addRunDependency() {}, removeRunDependency() { context.Module.onRuntimeInitialized() },
        callMain() { events.push('main') },
      })
      context.Module.preRun[0]()
    },
  })
  context.self = context
  vm.runInContext(owner, context)
  await context.onmessage({ data: { type: 'start', base: 'http://localhost/',
    game: { dir: 'test', leanPath: [] }, packs: [], libraryIndex: 'index.json', enginePath: 'engine/0123/' } })
  await new Promise(resolve => setImmediate(resolve))
  return { context, events, children, stop: () => context.onmessage({ data: { type: 'stop' } }) }
}

const emptyIndex = { ok: true, json: async () => ({ version: 1, packs: {}, files: {} }) }

test('owner terminates both children before acknowledging even if pthread cleanup throws', async () => {
  const { context, events, children, stop } = await startOwner(async () => emptyIndex)
  assert.deepEqual(children.map(c => c.name), ['library-worker.mjs', 'transport-worker.mjs'])
  const lateReady = children[1].onmessage
  stop(); stop()
  lateReady({ data: { type: 'ready' } })
  context.Module.onRuntimeInitialized()
  assert.equal(children.length, 2)
  assert.deepEqual(events, ['pthread', 'terminated library-worker.mjs', 'terminated transport-worker.mjs', 'stopped', 'closed'])
})

test('a library fetch resolving after shutdown cannot launch a child', async () => {
  const index = Promise.withResolvers()
  const { events, children, stop } = await startOwner(() => index.promise)
  stop()
  index.resolve(emptyIndex)
  await new Promise(resolve => setImmediate(resolve))
  assert.equal(children.length, 0)
  assert.deepEqual(events, ['pthread', 'stopped', 'closed'])
})

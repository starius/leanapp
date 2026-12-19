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
    postMessage() { queueMicrotask(() => this.onmessage({ data: { type: 'ready', port: this.port } })) }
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
    engine.stop()
    assert.equal(previousPort.closed, true); assert.equal(previousWorker.terminated, true)
    await engine.open(game, 'file:///test.lean')
    const current = engine.worker
    previousPort.onmessage({ data: { type: 'error', error: 'Late message from an old engine' } })
    assert.equal(engine.worker, current)
  } finally { engine.stop(); globalThis.Worker = originalWorker }
})

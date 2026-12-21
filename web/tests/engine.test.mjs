import test from 'node:test'
import assert from 'node:assert/strict'
import { setImmediate as nextTurn } from 'node:timers/promises'
import { BrowserEngine, SupersededError } from '../runtime/engine.mjs'
import { installApi } from '../runtime/api.mjs'
import { Parser, frame } from '../runtime/lsp.mjs'

const base = new URL('http://localhost/')
const game = { dir: 'games/example/course', owner: 'example', repo: 'course', packs: [] }

// Exercise the real request queue, transport framing, and LSP close path. Each
// test controls just the event that needs to arrive in a particular order.
function fixture(t) {
  const original = globalThis.Worker
  const engine = new BrowserEngine(base, {})
  const workers = []
  const control = { stop: worker => worker.ack() }
  globalThis.Worker = class {
    terminations = 0
    stops = 0
    constructor() {
      workers.push(this)
      const respond = message => {
        const result = message.method === '$/lean/rpc/connect' ? { sessionId: 'test' } : { completed: true }
        const bytes = frame({ jsonrpc: '2.0', id: message.id, result })
        queueMicrotask(() => this.port.onmessage?.({ data: { type: 'stdout', bytes } }))
      }
      control.respond = respond
      const parser = new Parser(message => {
        if (!message.id || control.hold?.(message)) return
        respond(message)
      })
      this.port = { postMessage: bytes => parser.push(bytes), close() {} }
    }
    postMessage(data) {
      if (data.type === 'start') {
        this.uri = data.uri
        queueMicrotask(() => this.onmessage?.({ data: { type: 'ready', port: this.port } }))
      } else if (data.type === 'stop') {
        this.stops++
        control.stop(this)
      }
    }
    ack() { this.onmessage?.({ data: { type: 'stopped' } }) }
    terminate() { this.terminations++ }
  }
  t.after(async () => {
    control.stop = worker => worker.ack()
    const stopped = engine.stop()
    for (const worker of workers) worker.ack()
    await stopped
    globalThis.Worker = original
  })
  const check = (world, level, readText = async () => 'import Game.Common\nLevel 1') =>
    engine.check(game, { world, level }, async () => ({ module: `Game.${world}.L${level}`, name: 'Test' }), readText)
  return { engine, workers, control, check }
}

test('a replacement waits for shutdown, and late acknowledgments and errors are harmless', async t => {
  const { engine, workers, control } = fixture(t)
  await engine.open(game, 'first')
  const old = engine.worker
  control.stop = () => {}
  const next = engine.open(game, 'second')
  const oldMessage = old.onmessage, oldError = old.onerror
  oldMessage({ data: { type: 'log' } })
  await nextTurn()
  assert.equal(workers.length, 1)
  assert.equal(old.terminations, 0)
  old.ack()
  await next
  oldError({})
  oldMessage({ data: { type: 'stopped' } })
  assert.equal(old.terminations, 1)
  assert.equal(workers.length, 2)
  assert.equal(engine.worker, workers[1])
})

test('stop during shutdown cancels the pending open, even if restarted immediately', async t => {
  const { engine, workers, control } = fixture(t)
  await engine.open(game, 'first')
  control.stop = () => {}
  const canceled = assert.rejects(engine.open(game, 'canceled'), /superseded/)
  engine.stop()
  const next = engine.open(game, 'next')
  assert.equal(workers[0].stops, 1)
  workers[0].ack()
  await Promise.all([canceled, next])
  assert.deepEqual(workers.map(w => w.uri), ['first', 'next'])
  const last = assert.rejects(engine.open(game, 'also-canceled'), /superseded/)
  engine.stop()
  workers[1].ack()
  await last
  assert.equal(workers.length, 2)
  assert.equal(engine.worker, null)
})

test('a blocked worker is forcibly terminated after two seconds', async t => {
  t.mock.timers.enable({ apis: ['setTimeout'] })
  const { engine, workers, control } = fixture(t)
  await engine.open(game, 'first')
  control.stop = () => {}
  const next = engine.open(game, 'second')
  const lateAck = workers[0].onmessage
  t.mock.timers.tick(1999)
  await nextTurn()
  assert.equal(workers.length, 1)
  assert.equal(workers[0].terminations, 0)
  t.mock.timers.tick(1)
  await next
  lateAck({ data: { type: 'stopped' } })
  assert.equal(workers[0].terminations, 1)
  assert.equal(engine.worker, workers[1])
})

test('a failed stop post or a worker error cannot strand the next open', async t => {
  const { engine, workers, control } = fixture(t)
  await engine.open(game, 'first')
  control.stop = () => { throw new Error('already gone') }
  await engine.open(game, 'second')
  control.stop = worker => worker.onerror({})
  await engine.open(game, 'third')
  assert.deepEqual(workers.map(w => w.terminations), [1, 1, 0])
})

test('rejecting a canceled RPC cannot cancel a proof already queued after stop', async t => {
  const { engine, workers, control, check } = fixture(t)
  const pending = Promise.withResolvers()
  control.hold = message => {
    if (message.method !== 'textDocument/waitForDiagnostics') return false
    pending.resolve()
    return true
  }
  const canceled = assert.rejects(check('A', 1), /Lean stopped/)
  await pending.promise
  control.hold = null
  engine.stop()
  const fresh = check('B', 1)
  await canceled
  assert.equal((await fresh).completed, true)
  assert.equal(workers.length, 2)
  assert.equal(workers[0].terminations, 1)
})

test('stop during source loading discards both the read and previously queued checks', async t => {
  const { engine, workers, check } = fixture(t)
  const started = Promise.withResolvers(), source = Promise.withResolvers()
  const superseded = error => error instanceof SupersededError && error.status === 409
  const reading = assert.rejects(check('A', 1, () => { started.resolve(); return source.promise }), superseded)
  const queued = assert.rejects(check('A', 2), superseded)
  await started.promise
  engine.stop()
  source.resolve('import Game.Common\nLevel 1')
  await Promise.all([reading, queued])
  assert.equal(workers.length, 0)
})

test('identical imports reuse a document across worlds until the imports change', async t => {
  const { engine, workers, check } = fixture(t)
  await check('A', 1)
  await check('A', 2)
  assert.equal(workers.length, 1)
  assert.equal(engine.version, 2)
  await check('B', 1)
  assert.equal(workers.length, 1)
  assert.equal(engine.version, 3)
  assert.equal(workers[0].terminations, 0)
  await check('B', 2, async () => 'import Game.Other\nLevel 2')
  assert.equal(workers.length, 2)
  assert.equal(engine.version, 1)
  assert.equal(workers[0].terminations, 1)
})

test('a request body received after instance deletion cannot start another check', async t => {
  const oldWindow = globalThis.window, oldLocation = globalThis.location
  t.after(() => { globalThis.window = oldWindow; globalThis.location = oldLocation })
  let reads = 0
  globalThis.window = { addEventListener() {}, fetch() { reads++; throw new Error('unexpected content read') } }
  globalThis.location = base
  installApi(base, { games: [game] })
  const started = await window.fetch(new URL('api/lean/start/example/course', base), { method: 'POST' })
  const { id } = await started.json()
  const instance = new URL('api/lean/instances/' + id, base)
  let body
  const stream = new ReadableStream({ start(controller) { body = controller } })
  const checking = window.fetch(instance + '/check', { method: 'POST', body: stream, duplex: 'half' })
  assert.equal((await window.fetch(instance, { method: 'DELETE' })).status, 200)
  body.enqueue(new TextEncoder().encode('{}')); body.close()
  assert.equal((await checking).status, 404)
  assert.equal(reads, 0)
})

test('a newer check replaces the waiting one, as on Android, and the running one finishes', async t => {
  const { check, control } = fixture(t)
  const held = Promise.withResolvers(), release = Promise.withResolvers()
  control.hold = message => {
    if (message.method !== 'textDocument/waitForDiagnostics' || control.released) return false
    held.resolve()
    release.promise.then(() => control.respond(message))
    return true
  }
  const running = check('A', 1)
  await held.promise
  const waiting = check('A', 2)
  const newest = check('A', 3)
  await assert.rejects(waiting, error => error instanceof SupersededError && error.status === 409)
  control.released = true
  release.resolve()
  assert.equal((await running).completed, true)
  assert.equal((await newest).completed, true)
})

test('the API answers 409 for a superseded check and 404 once the instance has ended', async t => {
  const { control } = fixture(t)
  const oldWindow = globalThis.window, oldLocation = globalThis.location
  t.after(() => { globalThis.window = oldWindow; globalThis.location = oldLocation })
  const files = {
    [`content/${game.dir}/.lake/gamedata/level__A__1.json`]: { module: 'Game.A.L1' },
    [`content/${game.dir}/.lake/gamedata/level__A__2.json`]: { module: 'Game.A.L2' },
    [`content/${game.dir}/.lake/gamedata/game.json`]: { name: 'Test' },
  }
  globalThis.window = {
    addEventListener() {},
    async fetch(request) {
      const path = new URL(request.url ?? request).pathname.slice(1)
      if (path.endsWith('.lean')) return new Response('import Game.Common\nLevel 1')
      return path in files ? new Response(JSON.stringify(files[path])) : new Response('', { status: 404 })
    },
  }
  globalThis.location = base
  installApi(base, { games: [game] })
  const held = Promise.withResolvers()
  control.hold = message => {
    if (message.method !== 'textDocument/waitForDiagnostics') return false
    held.resolve()
    return true
  }
  const { id } = await (await window.fetch(new URL('api/lean/start/example/course', base), { method: 'POST' })).json()
  const instance = new URL('api/lean/instances/' + id, base)
  const post = level => window.fetch(instance + '/check', { method: 'POST', body: JSON.stringify({ world: 'A', level }) })
  const running = post(1)
  await held.promise
  const waiting = post(2), newest = post(1)
  assert.equal((await waiting).status, 409)
  assert.equal((await window.fetch(instance, { method: 'DELETE' })).status, 200)
  assert.equal((await running).status, 404)
  assert.equal((await newest).status, 404)
})

test('a failure of Lean reaches the waiting check, not a hidden 409, and the next check recovers', async t => {
  const { check, control, workers } = fixture(t)
  const held = Promise.withResolvers()
  control.hold = message => {
    if (message.method !== 'textDocument/waitForDiagnostics') return false
    held.resolve()
    return true
  }
  const running = assert.rejects(check('A', 1), /worker crashed/)
  await held.promise
  const waiting = check('A', 2)
  workers[0].port.onmessage({ data: { type: 'error', error: 'worker crashed' } })
  await running
  await assert.rejects(waiting, error => !(error instanceof SupersededError) && /worker crashed/.test(error.message))
  control.hold = null
  // as after a restored page: a fresh worker answers the next check
  assert.equal((await check('A', 3)).completed, true)
  assert.equal(workers.length, 2)
})

test('a check that a failure of Lean cancels while reading its sources fails with that failure', async t => {
  const { engine, check } = fixture(t)
  const started = Promise.withResolvers(), source = Promise.withResolvers()
  const reading = check('A', 1, () => { started.resolve(); return source.promise })
  await started.promise
  engine.fail(new Error('worker crashed'))
  source.resolve('import Game.Common\nLevel 1')
  await assert.rejects(reading, error => !(error instanceof SupersededError) && /worker crashed/.test(error.message))
})

test('after pagehide the interrupted check and the next one answer 404, so the client starts again', async t => {
  const { control } = fixture(t)
  const oldWindow = globalThis.window, oldLocation = globalThis.location
  t.after(() => { globalThis.window = oldWindow; globalThis.location = oldLocation })
  const listeners = {}
  globalThis.window = {
    addEventListener(type, f) { listeners[type] = f },
    async fetch(request) {
      const path = new URL(request.url ?? request).pathname
      if (path.endsWith('.lean')) return new Response('import Game.Common\nLevel 1')
      return new Response(JSON.stringify(path.endsWith('game.json') ? { name: 'Test' } : { module: 'Game.A.L1' }))
    },
  }
  globalThis.location = base
  installApi(base, { games: [game] })
  const held = Promise.withResolvers()
  control.hold = message => {
    if (message.method !== 'textDocument/waitForDiagnostics') return false
    held.resolve()
    return true
  }
  const { id } = await (await window.fetch(new URL('api/lean/start/example/course', base), { method: 'POST' })).json()
  const instance = new URL('api/lean/instances/' + id, base)
  const post = () => window.fetch(instance + '/check', { method: 'POST', body: JSON.stringify({ world: 'A', level: 1 }) })
  const interrupted = post()
  await held.promise
  listeners.pagehide()
  assert.equal((await interrupted).status, 404)
  control.hold = null
  assert.equal((await post()).status, 404)
  const { id: fresh } = await (await window.fetch(new URL('api/lean/start/example/course', base), { method: 'POST' })).json()
  const checked = await window.fetch(new URL('api/lean/instances/' + fresh + '/check', base), { method: 'POST', body: JSON.stringify({ world: 'A', level: 1 }) })
  assert.equal(checked.status, 200)
})

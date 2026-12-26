import test from 'node:test'
import assert from 'node:assert/strict'
import { readFile } from 'node:fs/promises'
import vm from 'node:vm'

/** As in browsers, which refuse to decode shared memory (Node does not) */
class BrowserTextDecoder extends TextDecoder {
  decode(bytes, options) {
    if (bytes?.buffer instanceof SharedArrayBuffer) throw new TypeError('The provided ArrayBufferView value must not be shared.')
    return super.decode(bytes, options)
  }
}

test('library filesystem keeps no file bodies and bounds read-ahead across seeks and EOF', async () => {
  const body = Uint8Array.from({ length: 2500000 }, (_, i) => i % 251)
  const packed = new Uint8Array(body.length + 47); packed.set(body, 47)
  const nodes = new Map(), requests = []
  class Worker {
    postMessage(data) {
      if (data.type === 'init') {
        this.control = new Int32Array(data.buffer, 0, 4)
        this.output = new Uint8Array(data.buffer, 16)
        queueMicrotask(() => this.onmessage({ data: { type: 'ready' } }))
      } else {
        requests.push(data)
        const bytes = packed.subarray(data.offset, data.offset + data.length)
        this.output.set(bytes)
        Atomics.store(this.control, 1, bytes.length); Atomics.store(this.control, 0, 2)
      }
    }
  }
  const FS = {
    mkdirTree() {},
    createDataFile(dir, name, data, read, write) {
      assert.equal(write, false)
      nodes.set(dir + '/' + name, { contents: new Uint8Array(), stream_ops: {} })
      // Emscripten's method does not return its node.
    },
    lookupPath(path) { return { node: nodes.get(path) } },
  }
  const context = vm.createContext({ URL, Worker, SharedArrayBuffer, Int32Array, Uint8Array, Atomics, TextDecoder: BrowserTextDecoder,
    fetch: async () => ({ ok: true, json: async () => ({ version: 1, packs: { p: {} }, files: { 'lib/世界.olean': ['p', 47, body.length], 'other/game.olean': ['unused', 0, 100] } }) }), self: {},
  })
  vm.runInContext(await readFile(new URL('../runtime/library-fs.js', import.meta.url), 'utf8'), context)
  await context.leanInstallLibraries(FS, 'http://localhost/', ['p'], 'index.json', (...args) => new Worker(...args))
  assert.equal(nodes.size, 1)
  assert.equal(requests.length, 0, 'mounting must not fetch library packs')
  const node = nodes.get('/content/lib/世界.olean'), target = new Uint8Array(body.length + 10)
  assert.equal(node.usedBytes, body.length)
  assert.equal(node.stream_ops.read({}, target, 0, 8, 0), 8)
  assert.equal(requests.length, 1)
  assert.equal(node.stream_ops.read({}, target, 5, body.length, 0), body.length)
  assert.deepEqual(target.subarray(5, 5 + body.length), body)
  assert.equal(requests.length, 3, 'the header and body should share bounded read-ahead')
  assert.equal(node.stream_ops.read({}, target, 0, 99, body.length), 0)
  assert.equal(node.contents.byteLength, 0)
  assert.ok(requests.every(r => r.length <= 1024 * 1024))
})

test('library read errors are EIO and never leave error text in the read-ahead cache', async () => {
  const packed = Uint8Array.from({ length: 4096 }, (_, i) => i % 251)
  const nodes = new Map(), requests = []
  let failNext = false, worker
  class Worker {
    constructor() { worker = this }
    postMessage(data) {
      if (data.type === 'init') {
        this.control = new Int32Array(data.buffer, 0, 4)
        this.output = new Uint8Array(data.buffer, 16)
        queueMicrotask(() => this.onmessage({ data: { type: 'ready' } }))
        return
      }
      requests.push(data)
      const bytes = failNext ? new TextEncoder().encode('Library pack p failed its checksum') : packed.subarray(data.offset, data.offset + data.length)
      this.output.set(bytes)
      Atomics.store(this.control, 1, bytes.length); Atomics.store(this.control, 0, failNext ? 3 : 2)
      failNext = false
    }
  }
  class ErrnoError extends Error { constructor(errno) { super('FS error'); this.errno = errno } }
  const FS = {
    ErrnoError, mkdirTree() {},
    createDataFile(dir, name) { nodes.set(dir + '/' + name, { stream_ops: {} }) },
    lookupPath(path) { return { node: nodes.get(path) } },
  }
  const errors = []
  const context = vm.createContext({ URL, Worker, SharedArrayBuffer, Int32Array, Uint8Array, Atomics, TextDecoder: BrowserTextDecoder, TextEncoder,
    console: { error: (...args) => errors.push(args.join(' ')) },
    fetch: async () => ({ ok: true, json: async () => ({ version: 1, packs: { p: {} }, files: { 'a.olean': ['p', 0, 2048], 'b.olean': ['p', 2048, 2048] } }) }), self: {},
  })
  vm.runInContext(await readFile(new URL('../runtime/library-fs.js', import.meta.url), 'utf8'), context)
  await context.leanInstallLibraries(FS, 'http://localhost/', ['p'], 'index.json', (...args) => new Worker(...args))
  const a = nodes.get('/content/a.olean').stream_ops, b = nodes.get('/content/b.olean').stream_ops
  const target = new Uint8Array(2048)
  assert.equal(a.read({}, target, 0, 16, 0), 16)
  failNext = true
  assert.throws(() => b.read({}, target, 0, 16, 0), error => error instanceof ErrnoError && error.errno === 29)
  assert.match(errors.at(-1), /checksum/)
  // a.olean's bytes were read ahead before the failed request overwrote the buffer
  const count = requests.length
  assert.equal(a.read({}, target, 0, 16, 100), 16)
  assert.equal(requests.length, count + 1, 'the overwritten read-ahead must not be reused')
  assert.deepEqual(target.subarray(0, 16), packed.subarray(100, 116))
  // after the storage worker crashed, reads fail at once and the cache is gone
  worker.onerror({ message: 'worker crashed' })
  assert.throws(() => a.read({}, target, 0, 16, 100), error => error.errno === 29)
  assert.equal(requests.length, count + 1)
  assert.match(errors.at(-1), /worker crashed/)
})

test('after a timed-out read, a late answer cannot serve a later read', async () => {
  const packed = Uint8Array.from({ length: 4096 }, (_, i) => i % 251)
  const nodes = new Map(), requests = []
  let worker
  class Worker {
    constructor() { worker = this }
    postMessage(data) {
      if (data.type === 'init') {
        this.control = new Int32Array(data.buffer, 0, 4)
        this.output = new Uint8Array(data.buffer, 16)
        queueMicrotask(() => this.onmessage({ data: { type: 'ready' } }))
      } else requests.push(data)
    }
    answer({ offset, length }) {
      this.output.set(packed.subarray(offset, offset + length))
      Atomics.store(this.control, 1, length); Atomics.store(this.control, 0, 2)
    }
  }
  class ErrnoError extends Error { constructor(errno) { super('FS error'); this.errno = errno } }
  const FS = {
    ErrnoError, mkdirTree() {},
    createDataFile(dir, name) { nodes.set(dir + '/' + name, { stream_ops: {} }) },
    lookupPath(path) { return { node: nodes.get(path) } },
  }
  // the 120 s wait without waiting: this worker only answers when the test says so
  const atomics = { load: Atomics.load, store: Atomics.store, notify: Atomics.notify, wait: () => 'timed-out' }
  const context = vm.createContext({ URL, Worker, SharedArrayBuffer, Int32Array, Uint8Array, Atomics: atomics, TextDecoder: BrowserTextDecoder, TextEncoder,
    console: { error() {} },
    fetch: async () => ({ ok: true, json: async () => ({ version: 1, packs: { p: {}, q: {} }, files: { 'a.olean': ['p', 0, 2048], 'b.olean': ['q', 0, 2048] } }) }), self: {},
  })
  vm.runInContext(await readFile(new URL('../runtime/library-fs.js', import.meta.url), 'utf8'), context)
  await context.leanInstallLibraries(FS, 'http://localhost/', ['p', 'q'], 'index.json', (...args) => new Worker(...args))
  const target = new Uint8Array(64)
  assert.throws(() => nodes.get('/content/a.olean').stream_ops.read({}, target, 0, 64, 0), error => error.errno === 29)
  // pack p's answer arrives after the timeout
  worker.answer(requests[0])
  assert.throws(() => nodes.get('/content/b.olean').stream_ops.read({}, target, 0, 64, 0), error => error.errno === 29)
  assert.equal(requests.length, 1, 'no request after the channel failed')
})

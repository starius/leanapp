import test from 'node:test'
import assert from 'node:assert/strict'
import { readFile } from 'node:fs/promises'
import vm from 'node:vm'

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
  const context = vm.createContext({ URL, Worker, SharedArrayBuffer, Int32Array, Uint8Array, Atomics, TextDecoder,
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

import test from 'node:test'
import assert from 'node:assert/strict'
import { readFile } from 'node:fs/promises'
import { createHash, webcrypto } from 'node:crypto'
import { gzipSync } from 'node:zlib'
import vm from 'node:vm'

test('library worker persists verified packs, reopens them read-only and reports read failures', async () => {
  const source = await readFile(new URL('../runtime/library-worker.mjs', import.meta.url), 'utf8')
  const body = new TextEncoder().encode('library file contents: 世界')
  const compressed = gzipSync(body)
  const sha256 = createHash('sha256').update(compressed).digest('hex')
  const files = new Map()
  let fetches = 0
  const root = {
    async getDirectoryHandle() { return root },
    async getFileHandle(name) {
      if (!files.has(name)) files.set(name, new Uint8Array())
      return {
        async getFile() { return new Blob([files.get(name)]) },
        async createWritable() {
          const chunks = []
          return new WritableStream({ write(bytes) { chunks.push(bytes) }, async close() {
            files.set(name, new Uint8Array(await new Blob(chunks).arrayBuffer()))
          } })
        },
        async createSyncAccessHandle(options) {
          assert.deepEqual({ ...options }, { mode: 'read-only' })
          return { read(target, { at }) {
            const bytes = files.get(name).subarray(at, at + target.length)
            target.set(bytes); return bytes.length
          } }
        },
      }
    },
  }
  async function start(meta = { sha256, size: body.length }, fetchBody = compressed) {
    const buffer = new SharedArrayBuffer(16 + 1024 * 1024)
    const messages = []
    const context = vm.createContext({
      URL, Int32Array, Uint8Array, Atomics, TextEncoder, Blob, DecompressionStream, performance, crypto: webcrypto,
      self: { postMessage(message) { messages.push(structuredClone(message)) } },
      navigator: { storage: { getDirectory: async () => root }, locks: { request: async (_, fn) => fn() } },
      fetch: async url => {
        fetches++
        assert.equal(url.searchParams.get('v'), meta.sha256)
        return { ok: true, arrayBuffer: async () => fetchBody }
      },
    })
    vm.runInContext(source, context)
    await context.self.onmessage({ data: { type: 'init', base: 'http://localhost/', packs: { pack: meta }, buffer } })
    assert.equal(messages[0].type, 'ready')
    return { context, control: new Int32Array(buffer, 0, 4), output: new Uint8Array(buffer, 16), messages }
  }
  async function read(worker, pack = 'pack') {
    Atomics.store(worker.control, 0, 1)
    await worker.context.self.onmessage({ data: { type: 'read', pack, offset: 3, length: 100 } })
    return worker.output.subarray(0, Atomics.load(worker.control, 1))
  }
  const cold = await start()
  assert.deepEqual(await read(cold), body.subarray(3))
  assert.equal(cold.control[0], 2)
  assert.equal(fetches, 1)
  const warm = await start()
  assert.deepEqual(await read(warm), body.subarray(3))
  assert.equal(fetches, 1, 'a fresh worker should reuse its disk cache')
  assert.ok(warm.messages.some(m => m.stats?.cachedPacks === 1))
  const failure = await read(warm, 'missing')
  assert.equal(warm.control[0], 3)
  assert.match(new TextDecoder().decode(failure), /Unknown Lean library pack/)
  const damaged = await start({ sha256: 'invalid-digest', size: body.length })
  assert.match(new TextDecoder().decode(await read(damaged)), /Damaged Lean library pack/)
  assert.equal(damaged.control[0], 3)
})

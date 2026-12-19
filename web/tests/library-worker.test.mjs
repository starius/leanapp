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
          return new WritableStream({ write(bytes) { chunks.push(bytes.slice()) }, async close() {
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
  const incomplete = await start({ sha256, size: body.length + 1 })
  assert.match(new TextDecoder().decode(await read(incomplete)), /Incomplete Lean library pack/)
  assert.deepEqual(files.get(sha256 + '.pack'), body, 'failed replacement must preserve the published cache')
})

test('pack writes are bounded, byte-exact and abort before publishing on failure', async () => {
  const source = await readFile(new URL('../runtime/library-worker.mjs', import.meta.url), 'utf8')
  const context = vm.createContext({ self: {}, TextEncoder, Uint8Array })
  vm.runInContext(source, context)
  const writePack = vm.runInContext('writePack', context)
  const body = Uint8Array.from({ length: 3 * 1024 * 1024 + 71 }, (_, i) => i % 251)
  async function run({ size = body.length, failWrite = false, failRead = false } = {}) {
    const writes = []
    let offset = 0, closed = false, aborted = false, cancelled = false
    const stream = new ReadableStream({
      pull(controller) {
        if (failRead && offset > 0) { controller.error(Error('decompression failed')); return }
        if (offset === body.length) { controller.close(); return }
        const next = Math.min(offset + 17003, body.length)
        controller.enqueue(body.subarray(offset, next)); offset = next
      },
      cancel() { cancelled = true },
    })
    const file = { async createWritable() {
      return new WritableStream({
        write(bytes) { if (failWrite) throw Error('disk full'); writes.push(bytes.slice()) },
        close() { closed = true },
        abort() { aborted = true },
      })
    } }
    let error
    try { await writePack(stream, file, size) } catch (e) { error = e }
    assert.ok(writes.every(b => b.length <= 1024 * 1024))
    return { writes, closed, aborted, cancelled, error }
  }
  const complete = await run()
  assert.equal(complete.error, undefined)
  assert.equal(complete.closed, true)
  assert.deepEqual(complete.writes.map(b => b.length), [1048576, 1048576, 1048576, 71])
  assert.deepEqual(new Uint8Array(await new Blob(complete.writes).arrayBuffer()), body)
  for (const options of [{ size: body.length + 1 }, { size: body.length - 1 }, { failRead: true }]) {
    const result = await run(options)
    assert.ok(result.error)
    assert.equal(result.closed, false)
    assert.equal(result.aborted, true)
  }
  const full = await run({ failWrite: true })
  assert.match(full.error.message, /disk full/)
  assert.equal(full.closed, false)
  assert.equal(full.cancelled, true)
})

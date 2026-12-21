// Disk-backed, content-addressed library cache. Only packs actually read by Lean
// are fetched/decompressed; no entire library is retained in JavaScript memory.
let base, packs, control, output, root
const handles = new Map()
const stats = { loadedPacks: 0, cachedPacks: 0, diskBytes: 0, bytesRead: 0 }
const encoder = new TextEncoder()
const scratch = new Uint8Array(1024 * 1024)
let lastReport = 0
// DecompressionStream emits small chunks. Coalesce them before crossing the
// storage boundary, without buffering a whole decompressed pack in memory.
async function writePack(stream, file, expectedSize) {
  const reader = stream.getReader()
  const writer = (await file.createWritable()).getWriter()
  const batch = new Uint8Array(1024 * 1024)
  let used = 0, total = 0
  try {
    for (;;) {
      const { value, done } = await reader.read()
      if (done) break
      total += value.length
      if (total > expectedSize) throw new Error('Incomplete Lean library pack: unexpected size')
      let offset = 0
      while (offset < value.length) {
        const count = Math.min(batch.length - used, value.length - offset)
        batch.set(value.subarray(offset, offset + count), used)
        used += count; offset += count
        if (used === batch.length) { await writer.write(batch); used = 0 }
      }
    }
    if (total !== expectedSize) throw new Error('Incomplete Lean library pack: unexpected size')
    if (used) await writer.write(batch.subarray(0, used))
    // Publish only a complete pack. OPFS writable streams replace the old file
    // atomically on close; failed downloads leave the previous cache untouched.
    await writer.close()
  } catch (error) {
    await Promise.allSettled([reader.cancel(error), writer.abort(error)])
    throw error
  } finally {
    reader.releaseLock(); writer.releaseLock()
  }
}
async function openPack(name) {
  if (handles.has(name)) return handles.get(name)
  const meta = packs[name]
  if (!meta) throw new Error(`Unknown Lean library pack: ${name}`)
  const handle = await navigator.locks.request('lean-pack-' + meta.sha256, async () => {
    const file = await root.getFileHandle(meta.sha256 + '.pack', { create: true })
    if ((await file.getFile()).size !== meta.size) {
      const url = new URL(name, base); url.searchParams.set('v', meta.sha256)
      const response = await fetch(url)
      if (!response.ok) throw new Error(`Missing Lean library pack: ${name}`)
      const compressed = await response.arrayBuffer()
      const digest = [...new Uint8Array(await crypto.subtle.digest('SHA-256', compressed))].map(b => b.toString(16).padStart(2, '0')).join('')
      if (digest !== meta.sha256) throw new Error(`Damaged Lean library pack: ${name}`)
      await writePack(new Blob([compressed]).stream().pipeThrough(new DecompressionStream('gzip')), file, meta.size)
      if ((await file.getFile()).size !== meta.size) throw new Error(`Incomplete Lean library pack: ${name}`)
      stats.loadedPacks++
    } else stats.cachedPacks++
    stats.diskBytes += meta.size
    return file.createSyncAccessHandle({ mode: 'read-only' })
  })
  handles.set(name, handle)
  self.postMessage({ type: 'stats', stats })
  return handle
}
self.onmessage = async ({ data }) => {
  try {
    if (data.type === 'init') {
      base = data.base; packs = data.packs
      control = new Int32Array(data.buffer, 0, 4); output = new Uint8Array(data.buffer, 16)
      // browser-support.mjs's advice; the tests run this worker as a script, without imports
      if (!navigator.storage?.getDirectory || !navigator.locks) throw new Error('Lean requires browser storage support. Use a recent desktop Chromium-based browser, such as Chrome or Edge, in a normal window.')
      root = await (await navigator.storage.getDirectory()).getDirectoryHandle('lean-library-cache-v1', { create: true })
      self.postMessage({ type: 'ready' })
    } else if (data.type === 'read') {
      const handle = await openPack(data.pack)
      const size = handle.read(scratch.subarray(0, data.length), { at: data.offset })
      output.set(scratch.subarray(0, size))
      stats.bytesRead += size
      if (performance.now() - lastReport > 500) {
        self.postMessage({ type: 'stats', stats }); lastReport = performance.now()
      }
      Atomics.store(control, 1, size)
      Atomics.store(control, 0, 2); Atomics.notify(control, 0)
    }
  } catch (error) {
    const message = String(error?.message || error)
    if (data.type === 'init') self.postMessage({ type: 'error', error: message })
    else {
      const bytes = encoder.encode(message)
      output.set(bytes.subarray(0, output.length))
      Atomics.store(control, 1, Math.min(bytes.length, output.length))
      Atomics.store(control, 0, 3); Atomics.notify(control, 0)
    }
  }
}

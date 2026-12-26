// Read-only library files. A separate worker handles asynchronous fetch/storage
// while an Emscripten filesystem call waits synchronously for a bounded byte buffer.
async function leanInstallLibraries(FS, base, packs, indexPath, childWorker) {
  const response = await fetch(new URL(indexPath, base), { cache: 'no-store' })
  if (!response.ok) throw new Error('The library index is missing.')
  const index = await response.json()
  if (index.version !== 1) throw new Error('Unsupported library index version.')
  const selected = new Set(packs)
  const buffer = new SharedArrayBuffer(16 + 1024 * 1024)
  const control = new Int32Array(buffer, 0, 4)
  const bytes = new Uint8Array(buffer, 16)
  const io = childWorker(new URL('runtime/library-worker.mjs', base), { type: 'module' })
  await new Promise((resolve, reject) => {
    io.onerror = event => reject(new Error(event.message))
    io.onmessage = ({ data }) => {
      if (data.type === 'ready') resolve()
      else if (data.type === 'error') reject(new Error(data.error))
    }
    io.postMessage({ type: 'init', base, packs: Object.fromEntries(packs.map(p => [p, index.packs[p]])), buffer })
  })
  io.onmessage = ({ data }) => { if (data.type === 'stats') self.leanWebLibraryStats = data.stats }
  const decoder = new TextDecoder()
  let cachedPack, cachedOffset = 0, cachedSize = 0
  // the storage worker's crash or a timed-out read: later reads fail at once
  let failure
  io.onerror = event => {
    failure = event.message || 'Library storage worker failed'
    // the error text overwrites the shared buffer, which the read-ahead cache describes
    cachedPack = undefined
    const message = new TextEncoder().encode(failure)
    bytes.set(message.subarray(0, bytes.length))
    Atomics.store(control, 1, Math.min(message.length, bytes.length))
    Atomics.store(control, 0, 3); Atomics.notify(control, 0)
  }
  // Lean reports an I/O error for EIO; any other exception would abort the engine.
  function fail(message) {
    console.error('Lean library read failed:', message)
    throw new FS.ErrnoError(29 /* EIO */)
  }
  function read(pack, offset, target, start, length, end) {
    if (failure) fail(failure)
    let done = 0
    while (done < length) {
      const position = offset + done
      if (cachedPack === pack && position >= cachedOffset && position < cachedOffset + cachedSize) {
        const count = Math.min(length - done, cachedOffset + cachedSize - position)
        target.set(bytes.subarray(position - cachedOffset, position - cachedOffset + count), start + done)
        done += count
        continue
      }
      const count = Math.min(bytes.length, end - position)
      // the request overwrites the buffer, also if it fails
      cachedPack = undefined
      Atomics.store(control, 0, 1)
      io.postMessage({ type: 'read', pack, offset: offset + done, length: count })
      while (Atomics.load(control, 0) === 1) {
        const status = Atomics.wait(control, 0, 1, 120000)
        if (status === 'timed-out') {
          // A late answer would later pass for another request's: the channel stays failed.
          failure = `Timed out loading Lean library ${pack}`
          fail(failure)
        }
      }
      const size = Atomics.load(control, 1)
      // (a copy: decoders refuse shared memory)
      if (Atomics.load(control, 0) === 3) fail(decoder.decode(bytes.slice(0, size)))
      cachedPack = pack; cachedOffset = position; cachedSize = size
      if (!size) break
    }
    return done
  }
  for (const [path, [pack, offset, size]] of Object.entries(index.files)) {
    if (!selected.has(pack)) continue
    const absolute = '/content/' + path
    FS.mkdirTree(absolute.slice(0, absolute.lastIndexOf('/')))
    FS.createDataFile(absolute.slice(0, absolute.lastIndexOf('/')), absolute.split('/').at(-1), null, true, false)
    const node = FS.lookupPath(absolute).node
    node.usedBytes = size
    node.stream_ops = {
      ...node.stream_ops,
      read(stream, target, start, length, position) {
        return read(pack, offset + position, target, start, Math.max(0, Math.min(length, size - position)), offset + size)
      },
      mmap() { throw new Error('Library mappings must use Lean’s allocated region reader.') },
    }
  }
}

import { normalizeResult } from './results.mjs'
import { Lsp, frame } from './lsp.mjs'

/**
 * A check that a newer check or a stop replaced: the API answers 409, which the client does not
 * show, as Android's CheckSupersededException.
 */
export class SupersededError extends Error {
  status = 409
  constructor(message = 'Superseded by a newer check') { super(message) }
}

/** Import groups can reuse one file worker, as in Android's LevelDocuments. */
export function levelImports(source) {
  const imports = []
  for (const line of source.split('\n')) {
    const text = line.trim()
    if (!text || text.startsWith('--')) continue
    const imported = /^import[ \t]+([^\s]+?)[ \t]*(?:--.*)?$/.exec(text)
    if (imported) { imports.push(imported[1]); continue }
    if (/^(?:import|prelude|module|public|private|meta)\b|^\/-/.test(text)) return null
    return imports
  }
  return null
}

/**
 * The source up to its last import, null as `levelImports`. Lean's worker ends when a new text of
 * its document differs there, be it only by a blank line: levels share one if this is the same.
 */
export function levelHeader(source) {
  if (levelImports(source) === null) return null
  let start = 0, end = 0
  for (const line of source.split('\n')) {
    const imported = /^\s*import[ \t]+\S+/.exec(line)
    if (imported) end = start + imported[0].length
    else if (line.trim() && !line.trim().startsWith('--')) break
    start += line.length + 1
  }
  return source.slice(0, end)
}

// Give the owner a chance to terminate its pthreads and I/O workers first.
// A blocked or crashed owner may never service the stop message.
function shutdownWorker(worker) {
  return new Promise(resolve => {
    let finished = false
    const finish = () => {
      if (finished) return
      finished = true
      clearTimeout(timer)
      worker.onmessage = null; worker.onerror = null
      worker.terminate()
      resolve()
    }
    const timer = setTimeout(finish, 2000)
    worker.onerror = finish
    worker.onmessage = ({ data }) => { if (data.type === 'stopped') finish() }
    try { worker.postMessage({ type: 'stop' }) }
    catch { finish() }
  })
}

export class BrowserEngine {
  stopping = Promise.resolve()
  constructor(base, manifest) { this.base = base; this.manifest = manifest; this.waiting = null; this.busy = false; this.epoch = 0; this.endedBy = new Map(); this.documentUris = new Map() }
  async open(game, uri) {
    if (this.uri === uri && this.game === game && this.lsp) return
    this.stop(new SupersededError('Switching Lean document'), false)
    // The console can stop or replace a pending open even during teardown.
    const token = this.opening = Symbol()
    await this.stopping
    if (this.opening !== token) throw new SupersededError('Lean startup was superseded')
    this.opening = null
    const worker = this.worker = this.createWorker()
    this.game = game; this.uri = uri; this.version = 0
    await new Promise((resolve, reject) => {
      const timer = setTimeout(() => {
        const error = new Error('Lean engine startup timed out')
        reject(error); this.stop(error)
      }, 600000)
      this.rejectStart = error => { clearTimeout(timer); reject(error) }
      worker.onerror = event => { if (this.worker === worker) this.fail(new Error(event.error?.stack || `${event.message} (${event.filename}:${event.lineno}:${event.colno})`)) }
      worker.onmessage = ({ data }) => {
        if (this.worker !== worker) return
        if (data.type === 'error') this.fail(new Error(data.error))
        else if (data.type === 'log') console.debug('[Lean]', data.text)
        else if (data.type === 'install') this.onInstall({ done: data.done, total: data.total })
        else if (data.type === 'ready') {
          const port = this.port = data.port
          const decoder = new TextDecoder()
          this.diagnostics = new Map()
          this.lsp = new Lsp(bytes => port.postMessage(bytes, [bytes.buffer]), (method, params) => {
            if (method === 'textDocument/publishDiagnostics') {
              this.diagnostics.set(params.version, params.diagnostics)
              for (const version of this.diagnostics.keys()) {
                if (version < this.version - 1) this.diagnostics.delete(version)
              }
            }
          })
          port.onmessage = ({ data }) => {
            if (this.worker !== worker || this.port !== port) return
            try {
              if (data.type === 'stdout') this.lsp.parser.push(data.bytes)
              else if (data.type === 'stderr') console.debug('[Lean]', decoder.decode(data.bytes, { stream: true }))
              else if (data.type === 'error') this.fail(new Error(data.error))
            } catch (error) { this.fail(error) }
          }
          // File workers consume initialize without responding to it.
          const initialize = frame({ jsonrpc: '2.0', id: 0, method: 'initialize', params: { processId: null, rootUri: null, capabilities: {} } })
          try { port.postMessage(initialize, [initialize.buffer]) }
          catch (error) { this.fail(error); return }
          clearTimeout(timer); this.rejectStart = null
          resolve()
        }
      }
      const packs = [...new Set(game.packs ?? [])]
      try {
        worker.postMessage({ type: 'start', base: this.base.href, game, uri, packs, libraryIndex: this.manifest.libraryIndex, enginePath: this.manifest.enginePath })
      } catch (error) { this.fail(error) }
    })
  }
  /** The iPhone version runs Lean outside of the page (ios/pages/native-worker.mjs) */
  createWorker() {
    return globalThis.leanOfflineCreateWorker?.(this.manifest) ?? new Worker(new URL('runtime/lean-worker.js', this.base))
  }
  /** The libraries are being unpacked, once after installing the app (iPhone) */
  onInstall = () => {}
  fail(error) { this.stop(error) }
  /**
   * Stops Lean. With `cancelQueued` the waiting check fails with `error` too: a deliberate stop
   * supersedes it (409), a failure of Lean is its failure as well (the client shows it).
   */
  stop(error = new SupersededError('Lean stopped'), cancelQueued = true) {
    if (cancelQueued) {
      // a check of an ended epoch fails with what ended it (see checkNow)
      this.endedBy.set(this.epoch, error); this.endedBy.delete(this.epoch - 8)
      this.epoch++
      this.waiting?.reject(error); this.waiting = null
    }
    this.opening = null
    this.rejectStart?.(error); this.rejectStart = null
    if (this.port) { this.port.onmessage = null; this.port.close(); this.port = null }
    const worker = this.worker; this.worker = null
    if (worker) this.stopping = shutdownWorker(worker)
    this.lsp?.close(error); this.lsp = null
    this.uri = null; this.game = null; this.diagnostics = null
    return this.stopping
  }
  /**
   * One running check and at most one waiting, as Android's scheduleCheck: a newer check
   * replaces the waiting one, which fails with a SupersededError.
   */
  check(game, input, readJSON, readText) {
    const epoch = this.epoch
    return new Promise((resolve, reject) => {
      this.waiting?.reject(new SupersededError())
      this.waiting = { run: () => this.checkNow(game, input, readJSON, readText, epoch), resolve, reject }
      this.next()
    })
  }
  next() {
    if (this.busy || !this.waiting) return
    const { run, resolve, reject } = this.waiting
    this.waiting = null
    this.busy = true
    run().then(resolve, reject).finally(() => { this.busy = false; this.next() })
  }
  async checkNow(game, input, readJSON, readText, epoch) {
    const checkCurrent = () => {
      if (epoch !== this.epoch) throw this.endedBy.get(epoch) ?? new SupersededError('Proof check was superseded')
    }
    checkCurrent()
    const { world, level, difficulty = 2, inventory = [], tactics = [] } = input
    const levelData = await readJSON(`${game.dir}/.lake/gamedata/level__${world}__${level}.json`)
    const gameData = await readJSON(`${game.dir}/.lake/gamedata/game.json`)
    const module = levelData.module.replaceAll('.', '/') + '.lean'
    const source = await readText(`${game.dir}/${module}`)
    checkCurrent()
    const sourceUri = `file:///content/${game.dir}/${module}`
    const key = JSON.stringify([game.dir, levelHeader(source) ?? { module }])
    if (!this.documentUris.has(key)) this.documentUris.set(key, sourceUri)
    const uri = this.documentUris.get(key)
    const steps = tactics.map(t => t.trimEnd().split('\n')).filter(lines => lines.some(l => l.trim()))
    const header = `import GameServer\n${source}\n\nRunner ${JSON.stringify(gameData.name)} ${JSON.stringify(world)} ${level} (difficulty := ${difficulty}) (inventory := ${JSON.stringify(inventory)}) := by\n`
    const text = header + steps.flat().map(line => '  ' + line).join('\n') + '\n'
    await this.open(game, uri)
    checkCurrent()
    const lsp = this.lsp
    const version = ++this.version
    try {
      if (version === 1) lsp.notify('textDocument/didOpen', {
        textDocument: { uri, languageId: 'lean4', version, text }, dependencyBuildMode: 'never',
      })
      else lsp.notify('textDocument/didChange', { textDocument: { uri, version }, contentChanges: [{ text }] })
      await lsp.request('textDocument/waitForDiagnostics', { uri, version })
      checkCurrent()
      const { sessionId } = await lsp.request('$/lean/rpc/connect', { uri })
      checkCurrent()
      const proofStartLine = header.split('\n').length - 1
      const result = await lsp.request('$/lean/rpc/call', {
        textDocument: { uri }, position: { line: proofStartLine, character: 0 }, sessionId,
        method: 'Game.checkProof', params: {
          gameId: gameData.name, worldId: world, levelId: level, proofStartLine,
          stepLines: steps.map(s => s.length), hovers: input.hovers || false,
        },
      })
      checkCurrent()
      return normalizeResult(result, tactics, input.language)
    } catch (error) {
      // Closing an old LSP rejects its pending requests. A new check may
      // already be queued in the next epoch when this handler runs.
      if (this.lsp === lsp) this.stop(error)
      throw error
    }
  }
}

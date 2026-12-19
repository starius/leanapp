import { normalizeResult } from './results.mjs'
import { Lsp, frame } from './lsp.mjs'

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

export class BrowserEngine {
  constructor(base, manifest) { this.base = base; this.manifest = manifest; this.tail = Promise.resolve(); this.epoch = 0; this.documentUris = new Map() }
  async open(game, uri) {
    if (this.uri === uri && this.game === game) return
    this.stop(new Error('Switching Lean document'), false)
    this.game = game; this.uri = uri; this.version = 0
    const worker = this.worker = new Worker(new URL('runtime/lean-worker.js', this.base))
    await new Promise((resolve, reject) => {
      const timer = setTimeout(() => { reject(new Error('Lean engine startup timed out')); this.stop() }, 600000)
      this.rejectStart = error => { clearTimeout(timer); reject(error) }
      worker.onerror = event => { if (this.worker === worker) this.fail(new Error(event.error?.stack || `${event.message} (${event.filename}:${event.lineno}:${event.colno})`)) }
      worker.onmessage = ({ data }) => {
        if (this.worker !== worker) return
        if (data.type === 'error') this.fail(new Error(data.error))
        else if (data.type === 'log') console.debug('[Lean]', data.text)
        else if (data.type === 'ready') {
          clearTimeout(timer); this.rejectStart = null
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
          port.postMessage(initialize, [initialize.buffer])
          resolve()
        }
      }
      const packs = [...new Set(game.packs)]
      worker.postMessage({ type: 'start', base: this.base.href, game, uri, packs, libraryIndex: this.manifest.libraryIndex, enginePath: this.manifest.enginePath })
    })
  }
  fail(error) { this.stop(error) }
  stop(error = new Error('Lean stopped'), cancelQueued = true) {
    if (cancelQueued) this.epoch++
    this.rejectStart?.(error); this.rejectStart = null
    this.port?.close(); this.port = null
    this.worker?.terminate(); this.worker = null
    this.lsp?.close(error); this.lsp = null
    this.uri = null; this.game = null; this.diagnostics = null
  }
  check(game, input, readJSON, readText) {
    const epoch = this.epoch
    const task = this.tail.catch(() => {}).then(() => {
      if (epoch !== this.epoch) throw new Error('Proof check was superseded')
      return this.checkNow(game, input, readJSON, readText)
    })
    this.tail = task
    return task
  }
  async checkNow(game, input, readJSON, readText) {
    const { world, level, difficulty = 2, inventory = [], tactics = [] } = input
    const levelData = await readJSON(`${game.dir}/.lake/gamedata/level__${world}__${level}.json`)
    const gameData = await readJSON(`${game.dir}/.lake/gamedata/game.json`)
    const module = levelData.module.replaceAll('.', '/') + '.lean'
    const source = await readText(`${game.dir}/${module}`)
    const sourceUri = `file:///content/${game.dir}/${module}`
    const imports = levelImports(source)
    const key = JSON.stringify([game.dir, imports === null ? module : imports])
    if (!this.documentUris.has(key)) this.documentUris.set(key, sourceUri)
    const uri = this.documentUris.get(key)
    const steps = tactics.map(t => t.trimEnd().split('\n')).filter(lines => lines.some(l => l.trim()))
    const header = `import GameServer\n${source}\n\nRunner ${JSON.stringify(gameData.name)} ${JSON.stringify(world)} ${level} (difficulty := ${difficulty}) (inventory := ${JSON.stringify(inventory)}) := by\n`
    const text = header + steps.flat().map(line => '  ' + line).join('\n') + '\n'
    await this.open(game, uri)
    const version = ++this.version
    if (version === 1) this.lsp.notify('textDocument/didOpen', {
      textDocument: { uri, languageId: 'lean4', version, text }, dependencyBuildMode: 'never',
    })
    else this.lsp.notify('textDocument/didChange', { textDocument: { uri, version }, contentChanges: [{ text }] })
    try {
      await this.lsp.request('textDocument/waitForDiagnostics', { uri, version })
      const { sessionId } = await this.lsp.request('$/lean/rpc/connect', { uri })
      const proofStartLine = header.split('\n').length - 1
      const result = await this.lsp.request('$/lean/rpc/call', {
        textDocument: { uri }, position: { line: proofStartLine, character: 0 }, sessionId,
        method: 'Game.checkProof', params: {
          gameId: gameData.name, worldId: world, levelId: level, proofStartLine,
          stepLines: steps.map(s => s.length), hovers: input.hovers || false,
        },
      })
      return normalizeResult(result, tactics)
    } catch (error) { this.stop(error); throw error }
  }
}

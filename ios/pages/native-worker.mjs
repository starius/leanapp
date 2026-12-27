/**
 * Lean in the app (ios/engine) with the interface of the web edition's worker
 * (web/runtime/lean-worker.js): web/runtime/engine.mjs uses either.
 *
 * The app (ios/app/main.mm) takes messages through webkit.messageHandlers.leanOffline and answers
 * by calling leanOfflineEvent; ios/tests/shell.py does the same on Linux.
 */
const encoder = new TextEncoder(), decoder = new TextDecoder()
const workers = new Map()
// the app may still run a worker of an earlier page
let nextId = 1 + Math.floor(Math.random() * 2 ** 29)

export function post(message) { globalThis.webkit.messageHandlers.leanOffline.postMessage(message) }

globalThis.leanOfflineEvent = event => {
  if (event.type === 'log') console.debug('[Lean]', event.text)
  else workers.get(event.worker)?.receive(event)
}

/** The document `text` up to its last import: with it Lean keeps its libraries and has no work */
export function importsOnly(text) {
  const lines = text.split('\n')
  const last = lines.findLastIndex(line => /^\s*(public\s+|meta\s+)*import\s/.test(line))
  return lines.slice(0, last + 1).join('\n') + '\n'
}

export class NativeWorker {
  onmessage = null
  onerror = null
  onprogress = null
  onend = null  // of the progress
  id = nextId++
  constructor(bundles) { this.bundles = bundles; workers.set(this.id, this) }
  emit(data) { this.onmessage?.({ data }) }
  postMessage(message) {
    if (message.type === 'start') {
      const { game } = message
      post({
        type: 'start', worker: this.id, directory: game.dir, leanPath: game.leanPath,
        options: Object.entries(game.options ?? {}).map(([k, v]) => `${k}=${v}`),
        bundles: game.bundles.map(name => this.bundles[name]),
        allBundles: Object.values(this.bundles),  // others are of an earlier version of the app
      })
    } else if (message.type === 'stop') {
      this.close()
      queueMicrotask(() => this.emit({ type: 'stopped' }))
    }
  }
  terminate() { this.close() }
  close() {
    if (!workers.delete(this.id)) return
    this.onend?.()
    // Lean lets go of what it is doing when the document changes
    if (this.document) {
      const { uri, version, text } = this.document
      this.send({ jsonrpc: '2.0', method: 'textDocument/didChange', params: {
        textDocument: { uri, version: version + 1 }, contentChanges: [{ text: importsOnly(text) }] } })
    }
    post({ type: 'stop', worker: this.id })
  }
  send(message) { post({ type: 'send', worker: this.id, text: JSON.stringify(message) }) }
  receive(event) {
    if (event.type === 'ready') {
      this.onend?.()
      this.emit({ type: 'ready', port: this.port = new NativePort(this) })
    }
    else if (event.type === 'install') {
      this.emit(event)
      this.onprogress?.(event)
    }
    else if (event.type === 'ended') {
      workers.delete(this.id)
      this.onend?.()
      this.emit({ type: 'error', error: event.error || 'Lean stopped' })
    } else if (event.type === 'message') {
      const body = encoder.encode(event.text)
      const header = encoder.encode(`Content-Length: ${body.length}\r\n\r\n`)
      const bytes = new Uint8Array(header.length + body.length)
      bytes.set(header); bytes.set(body, header.length)
      this.port.onmessage?.({ data: { type: 'stdout', bytes } })
    }
  }
}

/** Takes framed messages (web/runtime/lsp.mjs), one per call */
class NativePort {
  onmessage = null
  constructor(worker) { this.worker = worker }
  postMessage(bytes) {
    const text = decoder.decode(bytes)
    const message = JSON.parse(text.slice(text.indexOf('\r\n\r\n') + 4))
    const { textDocument, contentChanges } = message.params ?? {}
    if (message.method === 'textDocument/didOpen') {
      this.worker.document = { uri: textDocument.uri, version: textDocument.version, text: textDocument.text }
    } else if (message.method === 'textDocument/didChange') {
      this.worker.document = { uri: textDocument.uri, version: textDocument.version, text: contentChanges[0].text }
    }
    this.worker.send(message)
  }
  close() { this.onmessage = null }
}

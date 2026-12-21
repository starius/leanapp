import { BrowserEngine } from './engine.mjs'
import { copyText, showCopied } from './clipboard.mjs'
const KEY = 'lean-offline-desktop-console-v1'
const MARKER = '«console»'
const SEPARATOR = `#print "${MARKER}"\n#print "${MARKER}"`

export function headerProblem(header) {
  for (const line of header.split('\n')) {
    const text = line.trim().startsWith('--') ? '' : line.split(' --')[0].trim()
    if (text && !/^import(\s+[\p{L}_][\p{L}\p{N}_'!?.]*)+$/u.test(text)) return `Only import lines and comments: ${line}`
  }
  return null
}

export function installConsole(base, manifest) {
  const engine = new BrowserEngine(base, manifest)
  let saved = {}
  try { saved = JSON.parse(localStorage.getItem(KEY) || '{}') } catch {}
  if (!Array.isArray(saved.commands)) saved.commands = []
  saved.commands = saved.commands.filter(c => typeof c?.text === 'string')
  if (!Array.isArray(saved.history)) saved.history = []
  const state = {
    rev: 0, header: saved.header || '', headerAnswer: saved.headerAnswer || [],
    commands: (saved.commands || []).map(c => ({ ...c, checked: false })),
    history: saved.history || [], draft: saved.draft || '', busy: null,
    phase: 'off', error: null, waiting: !!saved.commands?.length,
    busyFor: 0, missing: { size: 0, unpacked: 0 }, install: null,
  }
  let generation = 0, started = 0, noteId = 0
  const bridge = window.LeanBridge = {
    onmessage: null,
    postMessage(raw) { dispatch(JSON.parse(raw)).catch(error => { state.error = { kind: 'start', detail: error.message }; push() }) },
  }
  function send(message) { bridge.onmessage?.({ data: JSON.stringify(message) }) }
  function push() {
    state.rev++; state.busyFor = state.busy ? Date.now() - started : 0
    try { localStorage.setItem(KEY, JSON.stringify(state)); state.saveError = null }
    catch (error) { state.saveError = error.message }
    send({ type: 'state', state })
  }
  function stop() {
    if (state.busy === 'run' && !state.commands.at(-1)?.checked) {
      const command = state.commands.pop()
      if (command) {
        state.draft = command.text
        state.returned = { id: ++noteId, text: command.text }
        state.note = { id: noteId, kind: 'stopped' }
      }
    }
    generation++; engine.stop()
    state.commands.forEach(c => { c.checked = false })
    state.waiting = !!state.commands.length; state.busy = null; state.phase = 'stopped'
  }
  function sourceDocument() {
    const parts = [state.header, state.commands.map(c => c.text).join(`\n\n${SEPARATOR}\n\n`)].filter(Boolean)
    return parts.join('\n\n') + '\n'
  }
  function assign(diags) {
    let line = state.header ? state.header.split('\n').length + 1 : 0
    const starts = state.commands.map(c => { const start = line; line += c.text.split('\n').length + 4; return start })
    const separators = state.commands.slice(0, -1).map((c, i) => starts[i] + c.text.split('\n').length + 1)
    state.headerAnswer = []
    state.commands.forEach((c, i) => { c.answer = []; c.checked = true; c.unconfirmed = i > 0 })
    for (const d of diags) {
      const pos = d.range.start
      const sep = separators.findIndex(l => pos.line >= l && pos.line < l + 2)
      if (sep >= 0) {
        if (pos.line === separators[sep] && pos.character === 0 && d.severity === 3 && d.message === MARKER) state.commands[sep + 1].unconfirmed = false
        continue
      }
      const i = starts.findLastIndex(l => l <= pos.line)
      const baseLine = i < 0 ? 0 : starts[i]
      const message = { severity: d.severity || 1, text: d.message, line: pos.line - baseLine,
        character: pos.character, endLine: d.range.end.line - baseLine, endCharacter: d.range.end.character }
      if (i < 0) state.headerAnswer.push(message)
      else state.commands[i].answer.push(message)
    }
  }
  async function check(kind, headerOnly = false) {
    const token = ++generation
    state.busy = kind; state.phase = 'starting'; state.error = null; started = Date.now(); push()
    try {
      const uri = 'file:///content/console/Console.lean'
      await engine.open(manifest.console, uri)
      if (generation !== token) return
      const version = ++engine.version
      state.phase = 'loading'; push()
      const text = headerOnly ? state.header + '\n' : sourceDocument()
      if (version === 1) engine.lsp.notify('textDocument/didOpen', { textDocument: { uri, languageId: 'lean4', version, text }, dependencyBuildMode: 'never' })
      else engine.lsp.notify('textDocument/didChange', { textDocument: { uri, version }, contentChanges: [{ text }] })
      await engine.lsp.request('textDocument/waitForDiagnostics', { uri, version })
      if (generation !== token) return
      const diagnostics = engine.diagnostics.get(version) || []
      if (headerOnly) {
        state.headerAnswer = diagnostics.map(d => ({ severity: d.severity || 1, text: d.message,
          line: d.range.start.line, character: d.range.start.character }))
        state.commands.forEach(c => { c.checked = false })
      } else assign(diagnostics)
      state.waiting = headerOnly && !!state.commands.length; state.phase = 'ready'
      if (state.headerAnswer.some(m => m.severity === 1)) { stop(); state.error = { kind: 'header' } }
    } catch (error) {
      if (generation !== token) return
      stop(); state.error = { kind: 'start', detail: error.message }
    } finally { if (generation === token) state.busy = null; push() }
  }
  async function dispatch(message) {
    if (message.type === 'attach') { push(); return }
    if (message.type === 'close') { location.href = new URL('index.html', base); return }
    if (message.type === 'copy') {
      // as the games' tap-to-copy (and Android's console): with the browser's copy command as a
      // fallback, and the brief notice; a copy that failed is no error of Lean
      let copied = false
      try { copied = await copyText(message.text) }
      catch (error) { console.warn('Could not copy text', error) }
      if (copied) {
        try { showCopied() } catch (error) { console.warn('Could not show the notice', error) }
      }
      if (message.id !== undefined) send({ type: 'reply', id: message.id, ok: copied })
      return
    }
    if (message.type === 'export') {
      const text = [state.header, ...state.commands.map(c => c.text)].filter(Boolean).join('\n\n') + '\n'
      const url = URL.createObjectURL(new Blob([text], { type: 'text/plain' }))
      const link = Object.assign(document.createElement('a'), { href: url, download: message.name })
      link.click(); setTimeout(() => URL.revokeObjectURL(url), 1000); return
    }
    if (message.type !== 'console') return
    let text
    const action = message.action
    if (action === 'stop') { stop(); push() }
    else if (action === 'draft') { state.draft = message.text; push() }
    else if (state.busy && !['undo', 'reset'].includes(action)) {
      send({ type: 'reply', id: message.id, ok: false, error: 'Lean is busy' }); return
    } else if (action === 'run') {
      if (state.waiting) { send({ type: 'reply', id: message.id, ok: false, error: 'Continue the saved session first' }); return }
      state.commands.push({ text: message.text, checked: false, answer: null })
      if (state.history.at(-1) !== message.text) state.history.push(message.text)
      state.history = state.history.slice(-100); state.draft = ''
      await check('run')
    } else if (action === 'undo' || action === 'edit') {
      const wasRunning = state.busy === 'run'
      if (state.busy) stop()
      text = wasRunning ? state.draft : state.commands.pop()?.text || ''
      if (action === 'edit') state.draft = text
      if (engine.worker) await check('edit')
      else { state.waiting = !!state.commands.length; push() }
    } else if (action === 'reset') {
      stop(); state.commands = []; state.waiting = false; state.phase = 'off'; push()
    } else if (action === 'header') {
      const problem = headerProblem(message.text)
      if (problem) { send({ type: 'reply', id: message.id, ok: false, status: 400, error: problem }); return }
      stop(); state.header = message.text.trim(); await check('continue', true)
    } else if (action === 'start') await check('continue', true)
    else if (action === 'continue') await check('continue')
    send({ type: 'reply', id: message.id, ok: !state.error, text, error: state.error?.detail })
  }
  addEventListener('pagehide', () => engine.stop())
}

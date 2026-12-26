// The Lean console's page (IMPLEMENTATION.md, "Lean console"). The app's ConsoleEngine keeps
// the session and talks to Lean; this page shows its state, which the app sends after every
// change, and sends the player's requests (`console` messages) through the `LeanBridge` channel
// of ConsoleActivity. The sessions before the current one are this page's (sessions.js).

import { AbbreviationInput, candidates } from './input.js'
import { lang, seconds, size, t, time } from './i18n.js'
import { keepSession, MAX_SESSIONS, newSession, openedFrom, readHistory, takeOpenRequest, writeHistory } from './sessions.js'

const $ = id => document.getElementById(id)
const bridge = window.LeanBridge

function el(tag, cls, text) {
  const e = document.createElement(tag)
  if (cls) e.className = cls
  if (text !== undefined) e.textContent = text
  return e
}

// ---- talking to the app ----

const pending = new Map()
let nextId = 1

function send(msg) {
  bridge.postMessage(JSON.stringify(msg))
}

/** Sends a request; resolves with the app's reply ({ok, status, error}) */
function request(action, extra = {}) {
  const id = nextId++
  return new Promise(resolve => {
    pending.set(id, resolve)
    send({ type: 'console', id, action, ...extra })
  })
}

bridge.onmessage = event => {
  let m
  try {
    m = JSON.parse(event.data)
  } catch (e) {
    return
  }
  if (m.type === 'state') update(m.state)
  else if (m.type === 'reply') {
    const resolve = pending.get(m.id)
    pending.delete(m.id)
    if (resolve) resolve(m)
  }
}

// ---- the page ----

document.documentElement.lang = lang
document.title = t('title')
$('title').textContent = t('title')
$('back').setAttribute('aria-label', t('back'))
$('menu-button').setAttribute('aria-label', t('menu'))
$('run').textContent = t('run')
$('prev').setAttribute('aria-label', t('previous'))
$('next').setAttribute('aria-label', t('next'))
$('continue').textContent = t('continue')
$('continue-text').textContent = t('waiting')
const input = $('input')
input.placeholder = t('placeholder')

const MENU = [
  ['undo', () => request('undo').then(showError)],
  ['stop', () => request('stop').then(showError)],
  // the imports stay; the commands are in the history
  ['reset', () => openSession(newSession({ header: state.header, game: state.game }))],
  ['sessions', () => openHistory()],
  ['examples', () => openExamples()],
  ['imports', () => openImports()],
  ['export', () => send({ type: 'export', name: 'Console.lean' })],
  ['start', () => request('start').then(showError)],
]
for (const [key, action] of MENU) {
  const b = el('button', 'menu-item', t(key))
  b.id = 'menu-' + key
  b.addEventListener('click', () => {
    closeMenu()
    action()
  })
  $('menu').append(b)
}

function closeMenu() {
  $('menu').hidden = true
}
$('menu-button').addEventListener('click', event => {
  event.stopPropagation()
  $('menu').hidden = !$('menu').hidden
})
document.addEventListener('click', event => {
  if (!$('menu').hidden && !$('menu').contains(event.target)) closeMenu()
})

// ---- the page before the console ----

/** What the page before the console asks it to open, until the app's first state is here */
let openRequest = takeOpenRequest()
/** the lesson, level or page to which Back returns; in a browser its address is needed */
const from = openedFrom()

function goBack() {
  send({ type: 'close', url: from?.url })
}
$('back').addEventListener('click', goBack)
$('return').addEventListener('click', goBack)
const BACK_TO = { course: 'backToLesson', term: 'backToTerm', game: 'backToLevel' }
if (from && BACK_TO[from.kind]) {
  $('return').textContent = '← ' + t(BACK_TO[from.kind], { title: from.title })
  $('return').hidden = false
}

/** The phone's Back: closes what is open; false if nothing was, and the console itself closes */
window.leanOfflineBack = () => {
  const dialog = document.querySelector('dialog[open]')
  if (dialog) dialog.close()
  else if (!$('menu').hidden) closeMenu()
  else return false
  return true
}
$('header-chip').addEventListener('click', () => openImports())
$('continue').addEventListener('click', () => request('continue').then(showError))

// ---- state ----

let state = null
let receivedAt = 0
let first = true
let seenReturned = 0
let seenNote = 0
/** a note for the player, until the next request or a while */
let note = null
let noteTimer = 0

function update(s) {
  // a state can arrive after a newer one (the one asked for on attach): the newest counts
  if (state && s.rev < state.rev) return
  const before = state
  state = s
  receivedAt = Date.now()
  if (openRequest) {
    // the page before asked for another session: this one goes to the history, unseen
    const { code } = openRequest
    openRequest = null
    openSession(newSession({ ...code, origin: from }), !!code)
    return
  }
  let returnedTo = null
  if (first) {
    // what happened before the page was loaded is in the session already
    first = false
    if (!input.value && s.draft) {
      draftSent = s.draft
      abbr.set(s.draft)
    }
    seenReturned = s.returned ? s.returned.id : 0
    seenNote = s.note ? s.note.id : 0
    if (!before) request('ready')
  } else if (s.id !== before.id) {
    // another session: its text instead of the input's, which is in the history with the old one
    historyPos = null
    note = null
    draftSent = s.draft
    typedAt = 0
    abbr.set(s.draft)
  } else {
    if (s.returned && s.returned.id > seenReturned) {
      seenReturned = s.returned.id
      // before Run's reply the input still has the command, unless the player changed it: it stays
      if (sending) sending.returned = true
      if (sending && input.value === sending.text) returnedTo = 'backInInput'
      else if (!input.value.trim()) {
        abbr.set(s.returned.text)
        returnedTo = 'backInInput'
      } else returnedTo = 'inHistory'
    }
    if (s.note && s.note.id > seenNote) {
      seenNote = s.note.id
      const key = { stopped: 'noteStopped', timeout: 'noteTimeout', crashed: 'noteCrashed' }[s.note.kind]
      showNote([t(key, { detail: s.note.detail || '' }), returnedTo && t(returnedTo)].filter(Boolean).join(' '))
    }
  }
  render(before)
}

/**
 * Opens `session` instead of the current one, which goes to the history with what is typed; with
 * `run`, Lean checks its commands at once
 */
async function openSession(session, run = false) {
  clearTimeout(draftTimer)
  // before the first session is shown, the input does not have its text yet
  if (!keepSession(first ? state : { ...state, draft: currentDraft(), updated: Math.max(state.updated, typedAt) }) && !confirm(t('historyFull'))) {
    render(null)
    return
  }
  past = null
  setupOpen = false
  const reply = await request('open', { session, run })
  if (reply.ok || state.id === session.id) return
  // the session before it goes on
  if (first) request('ready')
  render(null)
  showError(reply)
}

/** What is typed and not yet run, also while the app has not yet answered Run or Edit */
function currentDraft() {
  const typed = input.value
  // Run: the input keeps the command until the app has it
  if (sending && typed === sending.text && state.commands.at(-1)?.text === typed.trim()) return ''
  // Edit: the app has taken the command out of the session as its draft, not yet in the input
  if (editing && state.commands.length < editing.commands)
    return [state.draft, typed === editing.typed ? '' : typed].filter(s => s.trim()).join('\n\n')
  return typed
}

function showNote(text) {
  note = text
  clearTimeout(noteTimer)
  noteTimer = setTimeout(() => {
    note = null
    renderStatus()
  }, 10000)
}

/** Shows why a request failed, if it did */
function showError(reply) {
  if (!reply || reply.ok) return
  const e = reply.error || ''
  const word = e.match(/^(\w+) belongs in the imports/)
  if (reply.status === 400 && word) showNote(t('headerWord', { word: word[1] }))
  else if (reply.status === 400 && /import/.test(e)) showNote(t('importsOnly'))
  else if (reply.status === 409 && /Continue/.test(e)) showNote(t('continueFirst'))
  else if (reply.status === 409) showNote(t('busy'))
  else if (reply.status === 507) showNote(t('saveFailed', { detail: e.replace(/^Could not save the session: /, '') }))
  else showNote(e)
  renderStatus()
}

// ---- rendering ----

const SEVERITY = { 1: 'sevError', 2: 'sevWarning', 3: 'sevInfo', 4: 'sevInfo' }

function answer(messages, multiline) {
  const box = el('div', 'answer')
  for (const m of messages) {
    const row = el('div', 'msg sev' + m.severity)
    row.setAttribute('aria-label', t(SEVERITY[m.severity] || 'sevInfo'))
    if (multiline) row.append(el('span', 'pos', t('line', { n: m.line + 1 })))
    row.append(el('pre', 'text', m.text))
    box.append(row)
  }
  return box
}

/** Whether the code before a lesson's or a level's own is shown */
let setupOpen = false

function entry(cls, source, messages, opts = {}) {
  const e = el('section', 'entry ' + cls)
  if (opts.setup) {
    const details = el('details')
    details.open = setupOpen || (messages || []).some(m => m.severity === 1)
    details.addEventListener('toggle', () => {
      setupOpen = details.open
    })
    details.append(el('summary', null, t('setup')), el('pre', 'source', source))
    e.append(details)
  } else if (source !== null) e.append(el('pre', 'source', source))
  else e.append(el('p', 'source none', t('leanOnly')))
  if (opts.edit) {
    const b = el('button', 'edit', t('edit'))
    b.id = 'edit'
    b.type = 'button'
    b.addEventListener('click', edit)
    e.append(b)
  }
  if (opts.label) e.append(el('p', 'label', opts.label))
  if (messages && messages.length) e.append(answer(messages, opts.multiline))
  if (opts.hint) e.append(opts.hint)
  // Lean did not show that it read this command as one of its own: no "Checked"
  if (opts.unconfirmed) e.append(el('p', 'unconfirmed', [t('unconfirmed'), opts.last && t('unconfirmedLast')].filter(Boolean).join(' ')))
  else if (messages && !messages.length && opts.checked) e.append(el('p', 'ok', '✓ ' + t('noMessages')))
  if (opts.running) {
    const r = el('p', 'running')
    r.append(el('span', 'spinner'), el('span', 'elapsed'))
    e.append(r)
  }
  return e
}

function render(before) {
  const s = state
  const log = $('log')
  const atBottom = log.scrollHeight - log.scrollTop - log.clientHeight < 40
  log.replaceChildren()
  log.append(entry('header', s.header || null, s.headerAnswer, { multiline: s.header.includes('\n') }))
  s.commands.forEach((c, i) => {
    const running = s.busy === 'run' && i === s.commands.length - 1 && !c.checked
    const saved = !c.checked && c.answer && !running
    log.append(entry('command' + (c.checked ? '' : ' unchecked') + (running ? ' is-running' : ''), c.text,
      // of the code before it only errors matter
      running ? null : c.setup ? (c.answer || []).filter(m => m.severity === 1) : c.answer, {
        setup: c.setup,
        multiline: c.text.includes('\n'),
        checked: c.checked && !c.setup,
        unconfirmed: c.checked && c.unconfirmed && !running,
        last: i === s.commands.length - 1,
        // the last command can be taken back into the input, to change it and run it again
        edit: i === s.commands.length - 1 && !s.busy && !sending && !editing,
        hint: c.checked && !running ? hintFor(c) : null,
        running,
        label: saved ? t('saved') : undefined,
      }))
  })
  // a new session: the one before it, and what to type
  if (!s.commands.length) {
    const [last] = pastSessions()
    if (last) log.append(previousCard(last))
    log.append(examplesCard())
  }
  const grew = !before || s.commands.length !== before.commands.length
  const headerError = !!s.error && s.error.kind === 'header'
  // Lean's message about the imports is at the top
  if (headerError && !(before && before.error && before.error.kind === 'header')) log.scrollTop = 0
  // the examples of a new session are read from their start
  else if (!s.commands.length) {
    if (grew) log.scrollTop = 0
  } else if (atBottom || grew) log.scrollTop = log.scrollHeight
  $('header-chip').textContent = shortHeader(s.header)
  // with imports Lean cannot load, Continue would fail again: the status offers Imports
  $('continue-bar').hidden = !s.waiting || !!s.busy || headerError
  $('continue').disabled = !!s.busy
  renderStatus()
  renderButtons()
  tick()
}

function shortHeader(header) {
  const modules = header.split('\n').flatMap(l => {
    const m = l.replace(/--.*/, '').trim().match(/^import\s+(.*)$/)
    return m ? m[1].split(/\s+/) : []
  })
  if (!modules.length) return t('leanOnly')
  return modules.length === 1 ? modules[0] : `${modules[0]} +${modules.length - 1}`
}

function renderStatus() {
  const s = state
  if (!s) return
  const box = $('status')
  box.replaceChildren()
  const line = (text, cls) => box.append(el('p', cls, text))
  const button = (text, action) => {
    const b = el('button', 'inline', text)
    b.addEventListener('click', action)
    box.append(b)
  }
  if (s.phase === 'installing' && s.install) {
    line(t('installing', { done: size(s.install.done), total: size(s.install.total) }))
    const bar = el('progress')
    bar.max = s.install.total || 1
    bar.value = s.install.done
    box.append(bar)
  } else if (s.phase === 'starting' && !s.busy) line(t('starting'), 'busy')
  else if (s.phase === 'loading' && !s.busy) line(t('loading'), 'busy')
  if (s.busy) {
    const p = el('p', 'busy')
    p.append(el('span', 'spinner'), el('span', 'elapsed-status'))
    box.append(p)
    button(t('stop'), () => request('stop').then(showError))
  }
  if (s.phase === 'stopped' && !s.busy) {
    const e = s.error
    if (e) {
      const texts = {
        storage: () => t('errStorage', { needed: size(e.needed), available: size(e.available) }),
        install: () => t('errInstall', { detail: e.detail || '' }),
        start: () => t('errStart', { detail: e.detail || '' }),
        header: () => t('errHeader'),
        'header-crash': () => t('errHeaderCrash', { detail: e.detail || '' }),
        'header-timeout': () => t('errHeaderTimeout'),
      }
      line((texts[e.kind] || (() => e.kind))(), 'error')
      if (e.kind === 'header') button(t('imports'), () => openImports())
      else button(t('tryAgain'), () => request('start').then(showError))
    } else {
      line(t('stopped'))
      button(t('start'), () => request('start').then(showError))
    }
  }
  if (s.saveError) line(t('saveFailed', { detail: s.saveError }), 'error')
  if (note) line(note, 'note')
  box.hidden = !box.childElementCount
}

function renderButtons() {
  const s = state
  const has = s.commands.length > 0
  const typed = input.value.trim().length > 0
  $('run').disabled = !!s.busy || s.waiting || !typed
  $('prev').disabled = !s.history.length
  $('next').disabled = historyPos === null
  const enable = (key, on) => {
    $('menu-' + key).disabled = !on
  }
  enable('undo', has && s.busy !== 'edit')
  enable('stop', !!s.busy || ['installing', 'starting', 'loading'].includes(s.phase))
  enable('reset', has || typed)
  enable('sessions', pastSessions().length > 0)
  enable('imports', !s.busy)
  enable('export', has || !!s.header)
  enable('start', !s.busy && ['off', 'stopped'].includes(s.phase))
}

/** The seconds Lean has been checking */
function tick() {
  if (!state || !state.busy) return
  const text = t('checking', { time: seconds((state.busyFor + Date.now() - receivedAt) / 1000) })
  for (const e of document.querySelectorAll('.elapsed, .elapsed-status')) e.textContent = text
}
setInterval(tick, 1000)

// ---- the input ----

const abbr = new AbbreviationInput(input, () => {
  grow()
  suggest()
  if (state) renderButtons()
  saveDraftSoon()
})

function grow() {
  input.style.height = 'auto'
  const line = parseFloat(getComputedStyle(input).lineHeight) || 20
  // a longer text, e.g. a proof taken back to change it, gets up to two fifths of the screen
  input.style.height = Math.min(input.scrollHeight + 2, Math.max(line * 6 + 16, window.innerHeight * 0.4)) + 'px'
}
// the width can change (rotation, a new window size when the screen is recreated)
window.addEventListener('resize', grow)

function suggest() {
  const box = $('suggestions')
  box.replaceChildren()
  const a = abbr.typed()
  if (a && a.abbreviation) {
    for (const c of candidates(a.abbreviation, 8)) {
      const b = el('button', 'suggestion')
      b.append(el('span', 'symbol', c.symbol.replace('$CURSOR', '')), el('span', 'abbreviation', '\\' + c.abbreviation))
      // keeps the keyboard open
      b.addEventListener('pointerdown', event => event.preventDefault())
      b.addEventListener('click', () => abbr.complete(c.abbreviation))
      box.append(b)
    }
  }
  box.hidden = !box.childElementCount
}

let draftTimer = 0
let draftSent = null
/**
 * While Run waits for the app's reply: {text: the input as sent, returned: the command came back
 * meanwhile (Stop, a crash, the imports)}. The input still has the command, which is not a draft.
 */
let sending = null
/** when the player last changed the input in this session: the app may not tell a draft's time */
let typedAt = 0
function saveDraftSoon() {
  if (input.value !== draftSent) typedAt = Date.now()
  clearTimeout(draftTimer)
  draftTimer = setTimeout(saveDraft, 500)
}
function saveDraft() {
  clearTimeout(draftTimer)
  if (sending || editing) return
  if (input.value !== draftSent && state) {
    draftSent = input.value
    request('draft', { text: input.value })
  }
}
document.addEventListener('visibilitychange', () => {
  if (document.visibilityState === 'hidden') saveDraft()
})

// history: ▲ goes back from the input to older commands, ▼ forward to the input again
let historyPos = null
let stash = ''
function historyMove(step) {
  const h = (state && state.history) || []
  if (!h.length) return
  if (historyPos === null) {
    if (step > 0) return
    stash = input.value
    historyPos = h.length
  }
  historyPos = Math.max(0, historyPos + step)
  if (historyPos >= h.length) {
    historyPos = null
    abbr.set(stash)
  } else abbr.set(h[historyPos])
  input.focus()
}
input.addEventListener('input', () => {
  historyPos = null
})
$('prev').addEventListener('pointerdown', event => event.preventDefault())
$('next').addEventListener('pointerdown', event => event.preventDefault())
$('prev').addEventListener('click', () => historyMove(-1))
$('next').addEventListener('click', () => historyMove(1))

/**
 * The import lines a text starts with (Lean would read them as its header): {imports, rest},
 * or null. Comments and blank lines among them are left out.
 */
function leadingImports(text) {
  const lines = text.split('\n')
  let i = 0
  const imports = []
  for (; i < lines.length; i++) {
    const l = lines[i].trim()
    if (/^import\s/.test(l)) imports.push(l.replace(/\s+--.*$/, ''))
    else if (l && !l.startsWith('--')) break
  }
  return imports.length ? { imports, rest: lines.slice(i).join('\n').trim() } : null
}

/**
 * While Edit waits for the app's reply: {typed: the input when Edit was asked for}. Text typed
 * meanwhile stays unless the player wants the command instead; the command is in the history.
 */
let editing = null

/** Takes the last command back into the input (asks first if the input has other text) */
async function edit() {
  if (!state || state.busy || sending || editing || !state.commands.length) return
  const text = state.commands[state.commands.length - 1].text
  const typed = input.value.trim()
  if (typed && typed !== text && !confirm(t('editReplace'))) return
  // the app saves the command as the draft: no draft of the page's meanwhile
  clearTimeout(draftTimer)
  editing = { typed: input.value, commands: state.commands.length }
  const { id } = state
  render(state)
  let reply
  try {
    reply = await request('edit')
  } finally {
    const changed = input.value !== editing.typed
    editing = null
    // another session was opened meanwhile: the command is in the history, with its own
    if (state.id !== id) reply = null
    else if (reply && reply.ok && (!changed || !input.value.trim() || input.value === reply.text || confirm(t('editReplace')))) {
      historyPos = null
      draftSent = reply.text
      abbr.set(reply.text)
      grow()
      input.focus()
    } else if (reply && reply.ok) {
      // what was typed meanwhile stays, as the draft
      draftSent = reply.text
      saveDraftSoon()
      showNote(t('inHistory'))
    }
    render(state)
  }
  if (reply && !reply.ok) showError(reply)
}

async function run() {
  if (!state || state.busy || state.waiting || sending || editing) return
  const text = (await abbr.finish()).trim()
  if (!text) return
  // import lines go to the imports: the dialog with them; once applied, the rest stays in the input
  const lead = leadingImports(text)
  if (lead) {
    const header = state.header.trim()
    const have = new Set(header.split('\n').map(l => l.trim()))
    const added = lead.imports.filter(l => !have.has(l))
    const typed = input.value
    openImports([header, ...added].filter(Boolean).join('\n'), () => {
      if (input.value === typed) abbr.set(lead.rest)
    })
    return
  }
  const sent = { text: input.value, returned: false }
  const { id } = state
  sending = sent
  clearTimeout(draftTimer)
  let reply
  try {
    reply = await request('run', { text })
  } finally {
    sending = null
  }
  // another session was opened meanwhile
  if (state.id !== id) {
    render(state)
    return
  }
  if (reply.ok) {
    historyPos = null
    // the app cleared the draft with the command. The input is saved as the draft, unless it
    // is still the command, now Lean's; a command that came back meanwhile stays, with its note
    draftSent = ''
    if (sent.returned) saveDraftSoon()
    else {
      note = null
      if (input.value === sent.text) abbr.set('')
      else saveDraftSoon()
    }
  } else {
    showError(reply)
    saveDraftSoon()
  }
}
$('run').addEventListener('pointerdown', event => event.preventDefault())
$('run').addEventListener('click', run)

input.addEventListener('keydown', event => {
  // with a keyboard: Ctrl+Enter or Shift+Enter runs; Enter makes a new line
  if (event.key === 'Enter' && (event.ctrlKey || event.shiftKey || event.metaKey)) {
    event.preventDefault()
    run()
    return
  }
  const { selectionStart: a, selectionEnd: b, value } = input
  if (a !== b) return
  if (event.key === 'ArrowUp' && !value.slice(0, a).includes('\n')) {
    event.preventDefault()
    historyMove(-1)
  } else if (event.key === 'ArrowDown' && !value.slice(a).includes('\n') && historyPos !== null) {
    event.preventDefault()
    historyMove(1)
  }
})

// tapping a command or a message copies it, as in the games; the outline shows once the app
// has confirmed the copy
$('log').addEventListener('click', async event => {
  const selection = window.getSelection()
  if (selection && !selection.isCollapsed) return
  const pre = event.target.closest('pre')
  if (!pre) return
  const id = nextId++
  const reply = new Promise(resolve => pending.set(id, resolve))
  send({ type: 'copy', id, text: pre.textContent })
  if (!(await reply).ok) return
  pre.classList.add('copied')
  setTimeout(() => pre.classList.remove('copied'), 400)
})

// ---- the sessions before this one ----

let past = null
/** The history without the current session, which is there if it was opened from it */
function pastSessions() {
  past ??= readHistory()
  return past.filter(session => session.id !== state?.id)
}
// kept or imported in another page of the app
window.addEventListener('storage', () => {
  past = null
})

/** The first line of a session's own code */
function firstLine(session) {
  const own = session.commands.filter(c => !c.setup)
  return (own[0]?.text ?? session.draft).trim().split('\n')[0]
}

function sessionInfo(session) {
  const box = el('span', 'session-info')
  box.append(el('span', 'time', time(session.updated)))
  if (session.origin?.title) box.append(el('span', 'origin', session.origin.title))
  box.append(el('code', null, firstLine(session)))
  return box
}

/** An old session, to go on with it: its commands wait for Continue */
function sessionButton(session, then) {
  const b = el('button', 'session')
  b.type = 'button'
  b.append(sessionInfo(session))
  b.addEventListener('click', () => {
    if (then) then()
    openSession(session)
  })
  return b
}

function previousCard(session) {
  const card = el('section', 'entry previous-card')
  card.append(el('h2', null, t('previousSession')), sessionButton(session))
  return card
}

function openHistory() {
  const dialog = $('sessions')
  const close = () => dialog.close()
  const fill = () => {
    const list = el('ul', 'sessions')
    for (const session of pastSessions()) {
      const item = el('li')
      const x = el('button', 'icon', '✕')
      x.type = 'button'
      x.setAttribute('aria-label', t('deleteSession'))
      x.title = t('deleteSession')
      x.addEventListener('click', () => {
        if (!confirm(session.updated ? t('deleteConfirm', { time: time(session.updated) }) : t('deleteUnknown'))) return
        writeHistory(readHistory().filter(s => s.id !== session.id))
        past = null
        if (pastSessions().length) fill()
        else close()
        render(state)
      })
      item.append(sessionButton(session, close), x)
      list.append(item)
    }
    dialog.replaceChildren(dialogHead(t('sessions'), close), el('p', 'intro', t('sessionsIntro', { n: MAX_SESSIONS })), list)
  }
  fill()
  dialog.showModal()
}

/** A dialog's title with a button to close it */
function dialogHead(title, close) {
  const head = el('div', 'dialog-head')
  const x = el('button', 'icon', '✕')
  x.type = 'button'
  x.setAttribute('aria-label', t('close'))
  x.addEventListener('click', close)
  head.append(el('h2', null, title), x)
  return head
}

// ---- examples and hints ----

/** The examples: [title, text, commands] (one command may have several lines) */
const EXAMPLES = [
  ['exCompute', 'exComputeText', ['#eval 2 + 2', '#eval (List.range 10).map (· ^ 2)']],
  ['exCheck', 'exCheckText', ['#check 2 + 2 = 4', '#check Nat.add_comm']],
  ['exDefine', 'exDefineText', ['def double (n : Nat) : Nat := 2 * n', '#eval double 21']],
  ['exProve', 'exProveText', ['example (P Q : Prop) (p : P) (q : Q) : P ∧ Q := by\n  constructor\n  · exact p\n  · exact q']],
  ['exGoal', 'exGoalText', ['example (P Q : Prop) (p : P) (q : Q) : P ∧ Q := by\n  constructor']],
  ['exHyp', 'exHypText', ['variable (A B : Prop) (a : A) (b : B)', '#check (⟨a, b⟩ : A ∧ B)']],
]
const TIPS = ['exTip1', 'exTip2', 'exTip3']

/** Puts [text] into the input, asking first if the input has other text */
function putInInput(text) {
  const typed = input.value.trim()
  if (typed && typed !== text && !confirm(t('replaceInput'))) return false
  historyPos = null
  abbr.set(text)
  grow()
  input.focus()
  return true
}

/** A command to tap: it goes into the input (not run) */
function codeButton(text, then) {
  const b = el('button', 'example-code', text)
  b.type = 'button'
  b.addEventListener('click', () => {
    if (putInInput(text) && then) then()
  })
  return b
}

function examplesContent(then) {
  const box = el('div', 'examples')
  box.append(el('p', 'intro', t('examplesIntro')))
  for (const [title, text, codes] of EXAMPLES) {
    box.append(el('h3', null, t(title)), el('p', null, t(text)))
    for (const c of codes) box.append(codeButton(c, then))
  }
  box.append(el('h3', null, t('exTips')))
  const ul = el('ul')
  for (const k of TIPS) ul.append(el('li', null, t(k)))
  box.append(ul)
  return box
}

/** In the log of a session without commands */
function examplesCard() {
  const card = el('section', 'entry examples-card')
  card.append(el('h2', null, t('examples')), examplesContent())
  return card
}

function openExamples() {
  const dialog = $('examples')
  const close = () => dialog.close()
  dialog.replaceChildren(dialogHead(t('examples'), close), examplesContent(close))
  dialog.showModal()
}

// Lean's tactics, as a command's first word: the command is a step of a proof
const TACTICS = new Set(`exact intro intros apply rw rewrite rwa simp simp_all simpa constructor cases rcases obtain
  induction rfl use refine left right exfalso contradiction assumption trivial omega decide ring ring_nf linarith
  nlinarith norm_num positivity field_simp specialize unfold by_contra by_cases push_neg exists existsi show have
  suffices change symm subst split contrapose tauto aesop nth_rewrite nth_rw exact? apply? gcongr interval_cases
  ext funext congr calc repeat all_goals any_goals try skip`.split(/\s+/))
const NAME = String.raw`[\p{L}_][\p{L}\p{N}_'!?₀-₉]*`
const HYPOTHESIS = new RegExp(String.raw`^(${NAME}(?:\s+${NAME})*)\s*:(?!=)\s*(\S.*)$`, 'u')

/**
 * A hint under a command whose first word Lean did not take as a command (its "…; expected
 * command" at the first character), or that ends with `in`: an element, or null
 */
function hintFor(c) {
  const text = c.text
  const lines = text.split('\n')
  const first = lines[0]
  const at = first.length - first.trimStart().length
  const notCommand = (c.answer || []).some(m => m.severity === 1 && m.line === 0 && m.character === at && /; expected command$/.test(m.text))
  const box = el('div', 'hint')
  const say = (key, params) => box.append(el('p', null, t(key, params)))
  const examplesLink = () => {
    const b = el('button', 'inline', t('examples'))
    b.type = 'button'
    b.addEventListener('click', () => openExamples())
    box.append(b)
  }
  const suggest = code => box.append(el('p', 'put', t('putInInput')), codeButton(code))
  if (notCommand) {
    const word = first.trim().split(/\s+/)[0]
    const hyp = lines.length === 1 && first.trim().match(HYPOTHESIS)
    const letDef = text.trim().match(/^let\s+([\s\S]+?)\s*:=\s*([\s\S]+)$/)
    if (hyp && !TACTICS.has(hyp[1].split(/\s+/)[0]) && !/(^|\s)in$/.test(hyp[2])) {
      const h = `${hyp[1]} : ${hyp[2]}`
      say('hintHypothesis', { hyp: h })
      suggest(`variable (${h})`)
    } else if (TACTICS.has(word)) {
      say('hintTactic', { word })
      examplesLink()
    } else if (letDef) {
      say('hintLet')
      suggest(`def ${letDef[1]} := ${letDef[2]}`)
    } else {
      say('hintCommand')
      examplesLink()
    }
    return box
  }
  if (/(^|\s)in$/.test(lines[lines.length - 1].trim())) {
    say('hintIn')
    return box
  }
  return null
}

// ---- imports ----

// The app has no Mathlib.Tactic (its games import what they use): common parts of Mathlib instead
const MATHLIB = [
  'Mathlib.Tactic.Common', 'Mathlib.Tactic.Linarith', 'Mathlib.Tactic.NormNum', 'Mathlib.Tactic.Positivity',
  'Mathlib.Tactic.Ring', 'Mathlib.Tactic.FieldSimp', 'Mathlib.Tactic.IntervalCases', 'Mathlib.Tactic.GCongr',
  'Mathlib.Data.Real.Basic', 'Mathlib.Data.Nat.Factorial.Basic', 'Mathlib.Algebra.BigOperators.Group.Finset.Basic',
].map(m => `import ${m}`).join('\n')

const CHOICES = [
  ['lean', '', 'choiceLean'],
  ['tactic', MATHLIB, 'choiceTactic'],
  ['other', null, 'choiceOther'],
]

/** The imports dialog, with `proposed` imports (else the session's) chosen; `applied()` after Apply */
function openImports(proposed, applied) {
  if (!state) return
  const dialog = $('imports')
  const form = el('form')
  form.method = 'dialog'
  form.append(el('h2', null, t('importsTitle')))
  const header = proposed ?? state.header
  const current = header.trim()
  // a level's session has the libraries of its game; the other two choices are the console's own
  let chosen = state.game ? null : CHOICES.find(c => c[1] !== null && c[1] === current)
  if (!chosen) chosen = CHOICES.find(c => c[0] === 'other')
  const other = el('textarea', 'other')
  other.rows = 3
  other.spellcheck = false
  other.setAttribute('autocapitalize', 'off')
  other.value = chosen[0] === 'other' ? header : MATHLIB + '\n'
  const installNote = el('p', 'install-note')
  // the app has the parts of Mathlib its games use, not all of it
  const partialNote = el('p', 'partial-note', t('partialNote'))
  const error = el('p', 'error')
  const value = () => {
    const c = form.querySelector('input[name=imports]:checked').value
    return c === 'other' ? other.value : CHOICES.find(x => x[0] === c)[1]
  }
  const refresh = () => {
    const v = value()
    const imports = /^\s*import\b/m.test(v)
    const isOther = form.querySelector('input[name=imports]:checked').value === 'other'
    installNote.textContent = imports && !(isOther && state.game) && state.missing.size > 0
      ? t('installNote', { unpacked: size(state.missing.unpacked) }) : ''
    other.disabled = !isOther
  }
  for (const [key, , label] of CHOICES) {
    const l = el('label', 'choice')
    const r = el('input')
    r.type = 'radio'
    r.name = 'imports'
    r.value = key
    r.checked = key === chosen[0]
    r.addEventListener('change', refresh)
    l.append(r, el('span', null, t(label)))
    form.append(l)
    if (key === 'tactic') form.append(partialNote)
  }
  other.addEventListener('input', refresh)
  form.append(other, installNote)
  if (state.commands.length) form.append(el('p', 'keeps', t('keepsCommands')))
  form.append(error)
  const buttons = el('div', 'buttons')
  const cancel = el('button', null, t('cancel'))
  cancel.type = 'button'
  cancel.addEventListener('click', () => dialog.close())
  const apply = el('button', 'primary', t('apply'))
  apply.type = 'submit'
  buttons.append(cancel, apply)
  form.append(buttons)
  form.addEventListener('submit', async event => {
    event.preventDefault()
    const keepGame = form.querySelector('input[name=imports]:checked').value === 'other'
    const reply = await request('header', { text: value(), keepGame })
    if (reply.ok) {
      dialog.close()
      if (applied) applied()
    }
    else error.textContent = reply.status === 400 ? t('importsOnly') : reply.error || ''
  })
  dialog.replaceChildren(form)
  refresh()
  dialog.showModal()
}

send({ type: 'attach' })
grow()

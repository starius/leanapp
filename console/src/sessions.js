// The sessions of the Lean console besides the current one, which the app's engine keeps
// (ConsoleSession.kt, web/runtime/console.mjs): the history of the sessions before it, and what
// a lesson or a level asks the console to open. Both are in the local storage, which all pages of
// the app share. Used by the console's page, and by the client for the progress file (the build
// copies this file next to the client as console-sessions.js).
//
// A session, as the engine saves it:
//   {id, started, updated,          times in milliseconds since 1970
//    origin: {kind, title},         the lesson (`course`), Inventory entry (`term`) or level (`game`)
//                                   its code is from, or null
//    game: 'owner/repo',            whose libraries it has, or null for the console's own
//    header, headerAnswer,          the import lines and Lean's messages about them
//    commands: [{text, answer, setup}], draft}

const HISTORY_KEY = 'lean-console-history-v1'
const OPEN_KEY = 'lean-console-open'
const FROM_KEY = 'lean-console-from'

/** The history keeps the most recent sessions: at most so many, in at most so many characters */
export const MAX_SESSIONS = 200
const MAX_SIZE = 1_000_000
/** Lean's messages are kept up to this length in the history (`#eval` can print a lot) */
const MAX_MESSAGE = 4000

const isObject = value => typeof value === 'object' && value !== null && !Array.isArray(value)
const text = value => (typeof value === 'string' ? value : '')
const number = value => (Number.isFinite(value) ? Math.max(0, Math.floor(value)) : 0)
/** A time, 0 if it is none that a date can have (a session of a file can have anything) */
const time = value => (number(value) <= 8.64e15 ? number(value) : 0)

export function newId() {
  // randomUUID needs a secure context, which a page on http://localhost or https:// is
  return globalThis.crypto?.randomUUID?.() ?? `${Date.now()}-${Math.random().toString(36).slice(2)}`
}

function messages(value) {
  if (!Array.isArray(value)) return null
  return value.filter(isObject).map(m => {
    const t = text(m.text)
    return {
      severity: number(m.severity) || 1,
      line: number(m.line),
      character: number(m.character),
      endLine: number(m.endLine),
      endCharacter: number(m.endCharacter),
      text: t.length > MAX_MESSAGE ? t.slice(0, MAX_MESSAGE) + '…' : t,
    }
  })
}

/** Where a session's code is from */
function origin(value) {
  if (!isObject(value) || !['course', 'term', 'game'].includes(value.kind)) return null
  return { kind: value.kind, title: text(value.title) }
}

/** The session in `value` with what the history keeps of it; null if it is not a session */
export function readSession(value) {
  if (!isObject(value) || !Array.isArray(value.commands)) return null
  const started = time(value.started)
  return {
    id: text(value.id) || newId(),
    started,
    updated: Math.max(started, time(value.updated)),
    origin: origin(value.origin),
    game: text(value.game) || null,
    header: text(value.header),
    headerAnswer: messages(value.headerAnswer),
    commands: value.commands
      .filter(c => isObject(c) && text(c.text).trim())
      .map(c => ({ text: c.text, answer: messages(c.answer), ...(c.setup === true && { setup: true }) })),
    draft: text(value.draft),
  }
}

/**
 * Whether `value` is a whole session, as an export writes it. `readSession` leaves out what it
 * cannot read, which is right for this device's own history; of a file it would hide that the
 * code is damaged, and an import can replace the sessions here with it.
 */
export function isSession(value) {
  const optional = v => v === undefined || typeof v === 'string'
  return isObject(value) && Array.isArray(value.commands) &&
    value.commands.every(c => isObject(c) && text(c.text).trim() !== '') &&
    optional(value.header) && optional(value.draft) &&
    (value.commands.length > 0 || text(value.draft).trim() !== '')
}

/** Whether anything was done in a session: it has commands, or text in the input */
export function hasContent(session) {
  return session.commands.length > 0 || session.draft.trim() !== ''
}

/** All but the times and the id: the same code with the same answers is kept once */
function content(session) {
  return JSON.stringify([session.origin, session.game, session.header, session.headerAnswer, session.commands, session.draft.trim()])
}

/**
 * Several lists of sessions as one, sorted by time, the newest first: the newer version of a
 * session that both have, one of several with the same content, and no more than the history
 * keeps, the oldest of which go first.
 */
export function mergeSessions(...lists) {
  const byId = new Map()
  for (const session of lists.flat()) {
    const known = byId.get(session.id)
    if (hasContent(session) && (!known || session.updated > known.updated)) byId.set(session.id, session)
  }
  const seen = new Set()
  const sorted = [...byId.values()]
    .sort((a, b) => b.updated - a.updated || (a.id < b.id ? -1 : 1))
    .filter(session => {
      const key = content(session)
      return !seen.has(key) && seen.add(key)
    })
  const kept = []
  let size = 0
  for (let session of sorted.slice(0, MAX_SESSIONS)) {
    // a session that would take much of the space is kept without Lean's messages
    if (JSON.stringify(session).length > MAX_SIZE / 4)
      session = { ...session, headerAnswer: null, commands: session.commands.map(c => ({ ...c, answer: null })) }
    size += JSON.stringify(session).length
    if (size > MAX_SIZE && kept.length) break
    kept.push(session)
  }
  return kept
}

function stored(key) {
  try {
    return JSON.parse(localStorage.getItem(key) ?? 'null')
  } catch (error) {
    console.warn(`${key} is not valid`, error)
    return null
  }
}

/** The sessions before the current one, the newest first */
export function readHistory() {
  const value = stored(HISTORY_KEY)
  return mergeSessions((Array.isArray(value?.sessions) ? value.sessions : []).map(readSession).filter(Boolean))
}

/**
 * Keeps `sessions` as the history. With too little space the oldest go: the progress of the
 * games and the course is in the same storage. If not even the newest fits, the history stays as
 * it was, and the result is false.
 */
export function writeHistory(sessions) {
  let list = mergeSessions(sessions)
  if (!list.length) localStorage.removeItem(HISTORY_KEY)
  while (list.length) {
    try {
      localStorage.setItem(HISTORY_KEY, JSON.stringify({ version: 1, sessions: list }))
      return true
    } catch (error) {
      console.warn('The console history does not fit', error)
      if (list.length === 1) return false
      list = list.slice(0, Math.floor(list.length * 0.8))
    }
  }
  return true
}

/** Puts a session into the history: the current one, before another is opened instead of it */
export function keepSession(value) {
  const session = readSession(value)
  if (!session || !hasContent(session)) return true
  return writeHistory([session, ...readHistory()])
}

/** What the progress file holds: the current session, as the engine gives it, and the history */
export function allSessions(current) {
  return mergeSessions([readSession(current)].filter(Boolean), readHistory())
}

/**
 * The history after an import of the file's sessions `theirs`: merged with the ones here, or
 * instead of them. The `current` session stays out of its own history, unless the file has it as
 * it was after more was done in it.
 */
export function importSessions(theirs, merge, current) {
  if (!merge) return mergeSessions(theirs)
  const mine = readSession(current)
  return mergeSessions(allSessions(current), theirs).filter(s => s.id !== mine?.id || s.updated > mine.updated)
}

/** A new session with `commands` ({text, setup}) after the import lines `header` */
export function newSession({ header = '', commands = [], origin: from = null, game = null } = {}) {
  const now = Date.now()
  return readSession({ id: newId(), started: now, updated: now, origin: from, game, header, commands })
}

/**
 * What the page before the console asks it to open, once: {from: {kind, url, title}, code}. `code`
 * is newSession's argument, null for an empty session. Null if the console was not opened from
 * another page: it goes on with its session, e.g. when its page is loaded again.
 */
export function takeOpenRequest() {
  const value = stored(OPEN_KEY)
  localStorage.removeItem(OPEN_KEY)
  if (!isObject(value)) return null
  const from = isObject(value.from) ? { kind: text(value.from.kind), url: text(value.from.url), title: text(value.from.title) } : null
  localStorage.setItem(FROM_KEY, JSON.stringify(from))
  return { from, code: isObject(value.code) ? value.code : null }
}

/** when this page asked last, until the console covers it */
let askedAt = 0

/**
 * Asks the console, which the page opens next, for a session with `code`; see takeOpenRequest. A
 * second tap before the console covers the page asks for nothing: the console can have taken the
 * first request already, and would find the second one much later.
 */
export function askToOpen(from, code = null) {
  if (Date.now() - askedAt < 1000) return
  // if there is no space for the request, the console does not lead back to an older page
  localStorage.removeItem(FROM_KEY)
  localStorage.setItem(OPEN_KEY, JSON.stringify({ from, code }))
  askedAt = Date.now()
  globalThis.document?.addEventListener('visibilitychange', () => { askedAt = 0 }, { once: true })
}

/** The page the console was opened from, to which its Back returns */
export function openedFrom() {
  const from = stored(FROM_KEY)
  return isObject(from) && text(from.url) ? from : null
}

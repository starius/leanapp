import test, { beforeEach } from 'node:test'
import assert from 'node:assert/strict'
import * as sessions from '../src/sessions.js'

const { allSessions, isSession, mergeSessions, readSession, readHistory, writeHistory, keepSession, newSession } = sessions

let store, limit
/** the page that asks; the console covers it */
const page = (globalThis.document = new EventTarget())
const covered = () => page.dispatchEvent(new Event('visibilitychange'))
beforeEach(() => {
  covered()
  store = new Map()
  limit = Infinity
  globalThis.localStorage = {
    getItem: k => store.get(k) ?? null,
    setItem: (k, v) => {
      if (String(v).length > limit) throw new Error('QuotaExceededError')
      store.set(k, String(v))
    },
    removeItem: k => store.delete(k),
  }
})

const session = (id, updated, text = `#eval ${id}`, extra = {}) =>
  readSession({ id: String(id), started: updated - 1, updated, header: '', commands: [{ text, answer: [] }], ...extra })
const ids = list => list.map(s => s.id)

test('two histories become one, sorted by time, the newest first', () => {
  const mine = [session('a', 40), session('b', 10)]
  const theirs = [session('c', 30), session('d', 20), session('e', 50)]
  assert.deepEqual(ids(mergeSessions(mine, theirs)), ['e', 'a', 'c', 'd', 'b'])
  assert.deepEqual(mergeSessions(mine, theirs), mergeSessions(theirs, mine))
  assert.deepEqual(mergeSessions(mine, mine), mine)
})

test('of the same session the version changed last is kept, and the same code once', () => {
  const old = session('a', 10, '#eval 1')
  const later = session('a', 20, '#eval 2')
  assert.deepEqual(mergeSessions([old], [later]), [later])
  assert.deepEqual(mergeSessions([later], [old]), [later])
  // the same code, run twice
  assert.deepEqual(ids(mergeSessions([session('x', 5, '#eval 7'), session('y', 6, '#eval 7')])), ['y'])
  // but not with the libraries of another game
  assert.equal(mergeSessions([session('x', 5, '#eval 7'), session('y', 6, '#eval 7', { game: 'a/b' })]).length, 2)
})

test('an empty session is not kept, one with only a draft is', () => {
  assert.equal(keepSession(newSession()), true)
  assert.deepEqual(readHistory(), [])
  keepSession({ ...newSession(), draft: '#eval 1' })
  assert.equal(readHistory()[0].draft, '#eval 1')
})

test('the history is limited: the oldest sessions go first', () => {
  const many = Array.from({ length: sessions.MAX_SESSIONS + 30 }, (_, i) => session(i, 1000 + i))
  writeHistory(many)
  const kept = readHistory()
  assert.equal(kept.length, sessions.MAX_SESSIONS)
  assert.equal(kept[0].id, String(many.length - 1))
  // long messages are cut, and a very large session loses its messages, not its commands
  const long = readSession({ ...session('l', 1), commands: [{ text: '#eval 1', answer: [{ severity: 3, text: 'x'.repeat(1e6) }] }] })
  assert.ok(long.commands[0].answer[0].text.length < 5000)
  const messages = Array.from({ length: 200 }, () => ({ severity: 3, text: 'x'.repeat(3000) }))
  const [large] = mergeSessions([session('m', 1, '#eval 2', { commands: [{ text: '#eval 2', answer: messages }] })])
  assert.equal(large.commands[0].text, '#eval 2')
  assert.equal(large.commands[0].answer, null)
})

test('with too little space the newest sessions are kept', () => {
  limit = 1500
  assert.equal(writeHistory(Array.from({ length: 40 }, (_, i) => session(i, 100 + i))), true)
  const kept = readHistory()
  assert.ok(kept.length > 0 && kept.length < 40)
  assert.equal(kept[0].id, '39')
  limit = 0
  store.clear()
  assert.equal(writeHistory([session('a', 1)]), false)
})

test('what is not a session is left out, and unknown fields are not kept', () => {
  for (const value of [null, 1, 'x', [], {}, { commands: 'x' }]) assert.equal(readSession(value), null)
  const read = readSession({ commands: [null, { text: ' ' }, { text: '#eval 1', answer: 'x', setup: true, other: 1 }], updated: 'x', origin: { kind: 'elsewhere' }, evil: 1 })
  assert.deepEqual(read.commands, [{ text: '#eval 1', answer: null, setup: true }])
  assert.equal(read.updated, 0)
  assert.equal(read.origin, null)
  assert.equal('evil' in read, false)
  store.set('lean-console-history-v1', '{"sessions":[1,')
  assert.deepEqual(readHistory(), [])
})

test('a page asks the console once to open its code', () => {
  assert.equal(sessions.takeOpenRequest(), null)
  const from = { kind: 'course', url: '/reading/index.html', title: 'A lesson' }
  sessions.askToOpen(from, { header: 'import Std', commands: [{ text: 'def a := 1', setup: true }, { text: '#eval a' }] })
  const request = sessions.takeOpenRequest()
  assert.deepEqual(request.from, from)
  const opened = newSession({ ...request.code, origin: from })
  assert.equal(opened.header, 'import Std')
  assert.deepEqual(opened.commands.map(c => [c.text, !!c.setup]), [['def a := 1', true], ['#eval a', false]])
  assert.equal(sessions.takeOpenRequest(), null)
  // Back still knows where to return
  assert.deepEqual(sessions.openedFrom(), from)
})

test('a second tap before the console covers the page asks for nothing', () => {
  const [first, second] = [{ kind: 'course', url: '/a', title: 'A' }, { kind: 'course', url: '/b', title: 'B' }]
  sessions.askToOpen(first, { commands: [{ text: '#eval 1' }] })
  sessions.askToOpen(first, { commands: [{ text: '#eval 1' }] })
  assert.deepEqual(sessions.takeOpenRequest().from, first)
  // the console has the request already: a later one would replace its session when it is loaded again
  sessions.askToOpen(first, { commands: [{ text: '#eval 1' }] })
  assert.equal(sessions.takeOpenRequest(), null)
  assert.deepEqual(sessions.openedFrom(), first)
  covered()
  sessions.askToOpen(second)
  assert.deepEqual(sessions.takeOpenRequest().from, second)
})

test('an import joins the histories, and the current session stays the current one', () => {
  const current = session('now', 50)
  writeHistory([session('b', 30), session('a', 10)])
  assert.deepEqual(ids(sessions.allSessions(current)), ['now', 'b', 'a'])
  // the file has an older version of the current session and of `b`, and a newer one of `a`
  const theirs = [session('now', 45, '#eval 1'), session('a', 40, '#eval 2'), session('b', 20, '#eval 3'), session('c', 35)]
  const joined = sessions.importSessions(theirs, true, current)
  assert.deepEqual(joined.map(s => [s.id, s.updated]), [['a', 40], ['c', 35], ['b', 30]])
  writeHistory(joined)
  assert.deepEqual(sessions.importSessions(theirs, true, current), joined, 'the same file again changes nothing')
  // more was done in the current session on the other device: that is not lost
  assert.deepEqual(ids(sessions.importSessions([session('now', 60, '#eval 4')], true, current)), ['now', 'a', 'c', 'b'])
  // instead of the ones here
  assert.deepEqual(ids(sessions.importSessions(theirs, false, current)), ['now', 'a', 'c', 'b'])
  // an engine without a session, as after a new installation
  assert.deepEqual(ids(sessions.importSessions(theirs, true, { commands: [] })), ['now', 'a', 'c', 'b'])
})

test('without space for a request, the console does not lead back to an older page', () => {
  sessions.askToOpen({ kind: 'game', url: '/#/g/a/b/w/1', title: 'Level 1' })
  sessions.takeOpenRequest()
  covered()
  limit = 10
  assert.throws(() => sessions.askToOpen({ kind: 'app', url: '/', title: '' }), /Quota/)
  assert.equal(sessions.takeOpenRequest(), null)
  assert.equal(sessions.openedFrom(), null)
})

test('a session that does not fit leaves the history as it was', () => {
  const kept = [session('a', 40), session('b', 30)]
  writeHistory(kept)
  limit = 2000
  const big = session('big', 50, '#eval ' + 'x'.repeat(3000))
  assert.equal(keepSession(big), false)
  assert.deepEqual(readHistory(), kept)
  // the oldest go for one that fits
  assert.equal(keepSession(session('c', 60, '#eval ' + 'y'.repeat(1500))), true)
  assert.equal(readHistory()[0].id, 'c')
})

test('the same code with other answers is another session', () => {
  const random = (id, updated, answer) => session(id, updated, '', { commands: [{ text: '#eval IO.rand 0 100', answer: [{ severity: 3, text: answer }] }] })
  assert.deepEqual(ids(mergeSessions([random('a', 1, '17')], [random('b', 2, '71'), random('c', 3, '17')])), ['c', 'b'])
})

test('a time that no date can have is taken as unknown', () => {
  const [last, first] = [session('x', 8640000000000001, '#eval 0', { started: 0 }), session('y', 5)]
  assert.equal(last.updated, 0)
  assert.deepEqual(ids(mergeSessions([last, first])), ['y', 'x'])
  assert.doesNotThrow(() => new Intl.DateTimeFormat('en', { dateStyle: 'medium' }).format(readSession({ commands: [], updated: 8.64e15 }).updated))
})

test('a file with damaged sessions is told from one with whole sessions', () => {
  // everything an export writes is whole: a session with commands, and one with only a draft
  for (const whole of allSessions(session('a', 40)).concat(session('b', 30, '', { commands: [], draft: 'x' }))) assert.equal(isSession(JSON.parse(JSON.stringify(whole))), true)
  const good = { text: '#eval 1' }
  for (const damaged of [null, [], {}, { commands: {} }, { commands: [] }, { commands: [{}] }, { commands: [good, null] }, { commands: [good, { text: 5 }] }, { commands: [good, { text: ' ' }] }, { commands: [good], header: 1 }, { commands: [good], draft: [] }, { commands: [], draft: ' ' }])
    assert.equal(isSession(damaged), false, JSON.stringify(damaged))
})

import test from 'node:test'
import assert from 'node:assert/strict'
import vm from 'node:vm'
import { readFile } from 'node:fs/promises'

const dist = process.env.LEAN_READER_DIST || new URL('../../build/reading/preview/', import.meta.url).pathname
const course = JSON.parse(await readFile(dist + '/course.json', 'utf8'))
const published = JSON.parse(await readFile(new URL('./published-0.10.2.json', import.meta.url), 'utf8'))
const source = await readFile(new URL('../ui/app.js', import.meta.url), 'utf8')
const rules = await readFile(new URL('../ui/notebook.js', import.meta.url), 'utf8')

const key = e => e.items.map(i => i.group).join('')
const misplaced = e => String((e.items[0].group + 1) % e.groups.length) + key(e).slice(1)
// [variable, wrong value, right value] for each kind of question.
const attempts = e => e.kind === 'fill' ? ['typedAnswer', '__wrong_fragment__', '  ' + e.accepted[0] + '  ']
  : e.kind === 'sort' ? ['typedAnswer', misplaced(e), key(e)] : ['selected', (e.correct + 1) % 3, e.correct]

function reader() {
  const storage = new Map()
  const context = vm.createContext({
    window: { addEventListener() {} }, document: { addEventListener() {} },
    navigator: { language: 'en-US' }, location: { href: 'http://localhost/reading/index.html' },
    localStorage: { getItem: k => storage.get(k), setItem: (k, v) => storage.set(k, v) },
    URL, console, innerWidth: 1200,
  })
  vm.runInContext(rules, context)
  vm.runInContext(source.slice(0, source.lastIndexOf('(async()=>')), context)
  context.input = course
  vm.runInContext('useCourse(input);lang="en";progress=blank();renderLesson=()=>{};toast=()=>{};', context)
  const evaluate = text => JSON.parse(vm.runInContext('JSON.stringify(' + text + ')', context))
  return { context, evaluate, storage, run: text => vm.runInContext(text, context) }
}

test('answers, completion and notebook round trips preserve honest question history', () => {
  const r = reader()
  for (const chapter of course.chapters) for (const lesson of chapter.lessons) {
    r.context.lessonId = lesson.id
    r.run('active=lessons.find(l=>l.id===lessonId);record(active.id)')
    for (let i = 0; i < lesson.exercises.length; i++) {
      r.context.index = i
      r.run('exerciseIndex=index;selected=null;typedAnswer="";feedback=null;check()')
      assert.equal(r.evaluate('exerciseRecord().attempts'), 0, 'empty answers are not graded')
      const [variable, wrong, right] = attempts(lesson.exercises[i])
      r.context.value = wrong
      r.run(variable + '=value;check()')
      assert.equal(r.evaluate('feedback.correct'), false)
      assert.equal(r.evaluate('record(active.id).complete'), false)
      r.context.value = right
      r.run(variable + '=value;check()')
      assert.equal(r.evaluate('feedback.correct'), true)
      assert.equal(r.evaluate('record(active.id).complete'), i === lesson.exercises.length - 1)
    }
  }
  r.run('progress.notes[lessons[0].id]="A private note";progress.last={id:lessons[0].id,stage:"solve",exerciseId:lessons[0].exercises[0].id}')
  const notebook = r.evaluate('progress')
  r.context.saved = notebook
  assert.deepEqual(r.evaluate('validate(saved)'), notebook)
  assert.ok(r.storage.has('lean-reader-v1'))
  assert.equal(r.storage.has('game_progress'), false)
  assert.equal(r.storage.has('antt-reader-v1'), false)
})

test('foreign notebooks and malformed exercise records are rejected', () => {
  const r = reader()
  r.context.saved = { ...r.evaluate('progress'), format: 'antt-reader' }
  assert.throws(() => r.run('validate(saved)'), /format/)
  const lesson = course.chapters[0].lessons[0]
  r.context.saved = { ...r.evaluate('progress'), lessons: { [lesson.id]: { complete: true, attempts: -1 } } }
  assert.throws(() => r.run('validate(saved)'), /record/)
})

test('new questions do not revoke an earned completion', () => {
  const r = reader(), lesson = course.chapters.flatMap(c => c.lessons).find(l => l.exercises.length > 1)
  r.context.saved = { ...r.evaluate('progress'), lessons: { [lesson.id]: { complete: true, attempts: 2, read: true } } }
  const loaded = r.evaluate('validate(saved)')
  assert.equal(loaded.lessons[lesson.id].complete, true)
  assert.equal(loaded.lessons[lesson.id].exercises[lesson.exercises[1].id].complete, false)
})

test('inline code escapes markup before rendering it', () => {
  const r = reader()
  assert.equal(r.evaluate('rich("Read `<img src=x>` and `Nat`.")'), 'Read <code class="inline-code">&lt;img src=x&gt;</code> and <code class="inline-code">Nat</code>.')
})

const lessonIds = Object.keys(published), core = lessonIds.filter(id => !course.chapters.find(c => c.lessons.some(l => l.id === id)).optional)
function oldNotebook(done, last = null) {
  const exercise = complete => ({ complete, attempts: complete ? 1 : 0, hints: 0, sessionHints: 0, sessionWrong: false, selected: null, answer: '', checked: null })
  return { format: 'lean-reader', version: 1, courseRevision: 1, language: 'ru', size: 'normal', seen: ['type'], notes: { [done[0]]: 'My note' }, last,
    lessons: Object.fromEntries(done.map(id => [id, { complete: true, attempts: published[id].length, hints: 0, due: 0, reviews: 1, read: true, sessionHints: 0, sessionWrong: false,
      exercises: Object.fromEntries(published[id].map(e => [e, exercise(true)])) }])) }
}

test('merging keeps everything that is finished on either side', () => {
  const r = reader(), [a, b, c, d] = course.chapters.flatMap(x => x.lessons)
  // Answers the first `n` questions of a lesson correctly, and the next one wrongly.
  const answer = (lesson, n, wrong) => {
    r.context.lessonId = lesson.id
    r.run('active=lessons.find(l=>l.id===lessonId);record(active.id).read=true')
    lesson.exercises.slice(0, n + (wrong ? 1 : 0)).forEach((e, i) => {
      const [variable, bad, good] = attempts(e)
      Object.assign(r.context, { index: i, value: i < n ? good : bad })
      r.run(`exerciseIndex=index;selected=null;typedAnswer="";${variable}=value;check()`)
    })
  }
  const notebook = work => { r.run('progress=blank()'); work(); return r.evaluate('progress') }
  const mine = notebook(() => {
    answer(a, a.exercises.length); answer(b, 0, true)
    r.context.ids = [a.id, b.id, c.id]
    r.run('progress.notes={[ids[0]]:"mine",[ids[1]]:"same",[ids[2]]:"start"};progress.seen=["type"];progress.size="large";record(ids[2])')
  })
  const theirs = notebook(() => {
    answer(a, 0, true); answer(b, b.exercises.length); answer(c, 0, true); answer(d, 1)
    r.context.ids = [a.id, b.id, c.id, d.id]
    r.run('progress.notes={[ids[0]]:"theirs",[ids[1]]:"same",[ids[2]]:"start and more",[ids[3]]:"new"};progress.seen=["type",data.inventory[5].id];progress.language="ru";progress.last={id:ids[3],stage:"read",exerciseId:"read"}')
  })
  Object.assign(r.context, { mine, theirs })
  const merged = r.evaluate('leanReaderNotebook(data).merge(validate(mine),validate(theirs))')
  const first = l => l.exercises[0].id
  assert.ok(merged.lessons[a.id].complete && merged.lessons[b.id].complete && !merged.lessons[c.id].complete)
  assert.deepEqual(merged.lessons[a.id].exercises[first(a)].checked, true, 'a wrong answer never replaces a right one')
  assert.deepEqual(merged.lessons[b.id].exercises, theirs.lessons[b.id].exercises, 'a right answer replaces a wrong one')
  assert.deepEqual(merged.lessons[c.id].exercises, theirs.lessons[c.id].exercises, 'an answer fills an untouched question')
  assert.equal(merged.lessons[c.id].due, theirs.lessons[c.id].due)
  assert.deepEqual(merged.lessons[d.id], theirs.lessons[d.id])
  assert.deepEqual(merged.notes, { [a.id]: 'mine\n\ntheirs', [b.id]: 'same', [c.id]: 'start and more', [d.id]: 'new' })
  assert.deepEqual([merged.seen.length, merged.size, merged.language, merged.last.id], [theirs.seen.length, 'large', mine.language, mine.last.id])
  r.context.merged = merged
  assert.deepEqual(r.evaluate('leanReaderNotebook(data).merge(merged,validate(theirs))'), merged, 'the same file again changes nothing')
  assert.deepEqual(r.evaluate('leanReaderNotebook(data).merge(merged,merged)'), merged)
  // A device where the course was only opened continues where the file does.
  assert.equal(r.evaluate('leanReaderNotebook(data).merge({...blank(),last:{id:mine.last.id,stage:"read",exerciseId:"read"}},validate(theirs))').last.id, d.id)
})

test('long notes for every lesson survive validation and merging', () => {
  const r = reader(), notes = course.chapters.flatMap(c => c.lessons).map(l => l.id)
  r.context.saved = { ...r.evaluate('progress'), notes: Object.fromEntries(notes.map(id => [id, 'ж'.repeat(5000)])) }
  for (const text of ['validate(saved)', 'leanReaderNotebook(data).merge(blank(),validate(saved))', 'leanReaderNotebook(data).merge(validate(saved),validate(saved))'])
    assert.equal(Object.values(r.evaluate(text).notes).join('').length, 5000 * notes.length)
  r.context.other = { ...r.context.saved, notes: { [notes[0]]: 'theirs' } }
  assert.equal(r.evaluate('validate(leanReaderNotebook(data).merge(validate(saved),validate(other)))').notes[notes[0]], 'ж'.repeat(5000) + '\n\ntheirs', 'a full note is joined, not cut')
  r.context.other.notes[notes[0]] = 'x'.repeat(99999)
  assert.throws(() => r.run('leanReaderNotebook(data).merge(validate(saved),validate(other))'), /note length/, 'nothing is dropped silently')
})

test('a notebook that another page changed is not overwritten', () => {
  for (const event of [true, false]) {
    const r = reader(); let reloads = 0
    r.context.location.reload = () => reloads++
    r.context.document.visibilityState = 'visible'
    r.run('save()'); assert.equal(reloads, 0)
    // The other page's change may be stored before this page gets the storage event.
    const imported = JSON.stringify({ ...r.evaluate('progress'), notes: { [lessonIds[0]]: 'imported' } })
    r.storage.set('lean-reader-v1', imported)
    if (event) r.run('stale=true')
    r.run('progress.notes[lessons[0].id]="old copy";save()')
    assert.equal(r.storage.get('lean-reader-v1'), imported); assert.equal(reloads, 1)
  }
})

test('work that storage refuses is kept, exported and saved later', async () => {
  const r = reader(), set = r.context.localStorage.setItem, files = []; let reloads = 0
  r.context.location.reload = () => reloads++
  r.context.document.visibilityState = 'visible'
  r.context.document.createElement = () => ({ click() { files.push([this.download, this.href]) } })
  r.context.Blob = function (parts) { this.text = parts.join('') }
  r.context.URL = { createObjectURL: blob => blob.text, revokeObjectURL() {} }
  r.context.setTimeout = () => {}
  r.storage.set('game_progress', JSON.stringify({ games: { 'g/a/b': { inventory: ['x'] } } }))
  r.run('save()')
  r.context.localStorage.setItem = () => { throw new Error('full') }
  r.run('progress.notes[lessons[0].id]="unsaved";save()')
  assert.equal(r.evaluate('unsaved&&!!window.onbeforeunload'), true)
  // the console's sessions are read by a module, which a vm context cannot import
  r.run('consoleSessions=async()=>[{id:"s"}]')
  await r.run('exportUnsaved()')
  const file = JSON.parse(files[0][1])
  assert.match(files[0][0], /^lean-progress-\d{4}-\d\d-\d\d\.json$/)
  assert.deepEqual([file.format, file.version, file.games['g/a/b'], file.games['lean-reader'].notes[lessonIds[0]]], ['lean-offline-progress', 1, { inventory: ['x'] }, 'unsaved'])
  assert.deepEqual(file.games['lean-console'], { format: 'lean-console', version: 1, sessions: [{ id: 's' }] })
  // Another page stores something meanwhile: neither side is lost, and nothing is reloaded.
  const editor = { value: 'unsaved' }
  r.context.document.querySelector = selector => selector === '.reflection' ? editor : null
  r.run('active=lessons[0]')
  r.storage.set('lean-reader-v1', JSON.stringify({ ...JSON.parse(r.storage.get('lean-reader-v1')), notes: { [lessonIds[0]]: 'theirs', [lessonIds[1]]: 'imported' } }))
  r.run('stale=true;readAgain()')
  assert.equal(editor.value, 'unsaved\n\ntheirs', 'the open note shows the merged text')
  editor.value += ', more'
  r.context.editor = editor
  r.run('progress.notes[active.id]=editor.value') // as its input handler does
  r.context.localStorage.setItem = set
  r.run('save()')
  assert.deepEqual(JSON.parse(r.storage.get('lean-reader-v1')).notes, { [lessonIds[0]]: 'unsaved\n\ntheirs, more', [lessonIds[1]]: 'imported' })
  assert.deepEqual([reloads, r.evaluate('unsaved||!!window.onbeforeunload')], [0, false])
})

test('a bookmark or discovered terms are worth exporting, an untouched course is not', () => {
  const r = reader(), has = change => r.evaluate(`(()=>{const n={...blank(),${change}};return leanReaderNotebook(data).hasProgress(n)})()`)
  assert.deepEqual([has(''), has('size:"large"'), has('seen:[data.inventory[0].id]'), has('last:{id:lessons[0].id,stage:"read",exerciseId:"read"}')], [false, false, true, true])
})

test('a notebook from 0.10.2 keeps its place in the middle of the course', () => {
  const r = reader(), last = { id: 'witness', stage: 'solve', exerciseId: published.witness[1] }
  r.context.saved = oldNotebook(core.slice(0, core.indexOf('witness')), last)
  const loaded = r.evaluate('validate(saved)')
  assert.deepEqual(loaded.last, last)
  assert.equal(loaded.notes[core[0]], 'My note')
  assert.ok(core.slice(0, core.indexOf('witness')).every(id => loaded.lessons[id].complete))
})

test('a finished 0.10.2 course continues with the first new lesson', () => {
  const r = reader()
  for (const done of [core, lessonIds]) {
    r.context.saved = oldNotebook(done)
    const loaded = r.evaluate('validate(saved)')
    assert.deepEqual(loaded.last, { id: 'record-update', stage: 'read', exerciseId: 'read' })
    assert.ok(done.every(id => loaded.lessons[id].complete))
  }
})

test('a bookmark in the optional proofs is kept, then the new lessons follow', () => {
  const r = reader(), optional = lessonIds.filter(id => !core.includes(id)), last = { id: optional[1], stage: 'read', exerciseId: 'read' }
  r.context.saved = oldNotebook([...core, optional[0]], last)
  r.run('progress=validate(saved)')
  assert.deepEqual(r.evaluate('progress.last'), last)
  assert.equal(r.evaluate('nextAfter(lessons.find(l=>l.id===' + JSON.stringify(optional.at(-1)) + '))'), null)
  r.run('progress.last=null')
  assert.equal(r.evaluate('nextLesson().id'), 'record-update')
})

test('the order of lessons leads through all worlds before the optional one', () => {
  const r = reader(), seen = []
  r.run('at=lessons[0]')
  while (r.evaluate('!!at')) { seen.push(r.evaluate('at.id')); r.run('at=nextAfter(at)') }
  assert.deepEqual(seen, course.chapters.filter(c => !c.optional).flatMap(c => c.lessons.map(l => l.id)))
})

test('saved sorting answers are checked again', () => {
  const r = reader(), lesson = course.chapters.flatMap(c => c.lessons).find(l => l.exercises.some(e => e.kind === 'sort'))
  const e = lesson.exercises.find(e => e.kind === 'sort')
  const load = (answer, checked) => {
    const exercise = { complete: false, attempts: 1, hints: 0, sessionHints: 0, sessionWrong: false, selected: null, answer, checked }
    r.context.saved = { ...r.evaluate('blank()'), lessons: { [lesson.id]: { complete: false, attempts: 1, exercises: { [e.id]: exercise } } } }
    const { answer: kept, checked: verdict } = r.evaluate('validate(saved)').lessons[lesson.id].exercises[e.id]
    return [kept, verdict]
  }
  const partial = '-' + key(e).slice(1)
  assert.deepEqual(load(key(e), true), [key(e), true])
  assert.deepEqual(load(misplaced(e), true), [misplaced(e), null], 'a wrong answer cannot be marked as correct')
  assert.deepEqual(load(misplaced(e), false), [misplaced(e), false])
  assert.deepEqual(load(partial, false), [partial, null])
  for (const bad of ['9'.repeat(e.items.length), key(e) + '0', key(e).slice(1), '<b>']) assert.deepEqual(load(bad, true), ['', null])
})

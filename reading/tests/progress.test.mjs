import test from 'node:test'
import assert from 'node:assert/strict'
import vm from 'node:vm'
import { readFile } from 'node:fs/promises'

const dist = process.env.LEAN_READER_DIST || new URL('../../build/reading/preview/', import.meta.url).pathname
const course = JSON.parse(await readFile(dist + '/course.json', 'utf8'))
const source = await readFile(new URL('../ui/app.js', import.meta.url), 'utf8')

function reader() {
  const storage = new Map()
  const context = vm.createContext({
    window: { addEventListener() {} }, document: { addEventListener() {} },
    navigator: { language: 'en-US' }, location: { href: 'http://localhost/reading/index.html' },
    localStorage: { getItem: k => storage.get(k), setItem: (k, v) => storage.set(k, v) },
    URL, console, innerWidth: 1200,
  })
  vm.runInContext(source.slice(0, source.lastIndexOf('(async()=>')), context)
  context.input = course
  vm.runInContext('data=input;lessons=data.chapters.flatMap(c=>c.lessons.map(l=>({...l,optional:!!c.optional})));lang="en";progress=blank();renderLesson=()=>{};toast=()=>{};', context)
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
      const exercise = lesson.exercises[i]
      r.context.wrong = exercise.kind === 'fill' ? '__wrong_fragment__' : (exercise.correct + 1) % 3
      r.run(exercise.kind === 'fill' ? 'typedAnswer=wrong;check()' : 'selected=wrong;check()')
      assert.equal(r.evaluate('feedback.correct'), false)
      assert.equal(r.evaluate('record(active.id).complete'), false)
      r.context.answer = exercise.kind === 'fill' ? exercise.accepted[0] : exercise.correct
      r.run(exercise.kind === 'fill' ? 'typedAnswer="  "+answer+"  ";check()' : 'selected=answer;check()')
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

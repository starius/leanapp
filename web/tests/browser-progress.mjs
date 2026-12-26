// Exports and imports progress through the dialogs of a packaged web bundle: one file for the
// games and the reading course, merged with the progress on the device or instead of it.
//   PLAYWRIGHT_MODULE=… BUNDLE_URL=http://127.0.0.1:8000/ node web/tests/browser-progress.mjs [name…]
// Android's part is simulated: the real bridge script, and results as MainActivity gives them.
import assert from 'node:assert/strict'
import { mkdir, readFile } from 'node:fs/promises'
import { MAX_SESSIONS } from '../../console/src/sessions.js'
const { chromium } = await import(process.env.PLAYWRIGHT_MODULE || 'playwright-core')
const base = process.env.BUNDLE_URL || 'http://127.0.0.1:8000/'
const shots = process.env.PROGRESS_SHOTS
if (shots) await mkdir(shots, { recursive: true })
const NNG = 'g/leanprover-community/nng4', LOGIC = 'g/trequetrum/lean4game-logic', READER = 'lean-reader'
const get = path => fetch(new URL(path, base)).then(r => { assert.ok(r.ok, path); return r.json() })
const course = await get('reading/course.json')
const lessons = course.chapters.flatMap(c => c.lessons)
const bridge = await readFile(new URL('../../android/app/src/main/assets/web/bridge.js', import.meta.url), 'utf8')

const level = (proof, completed) => ({ proof, selections: [], completed, help: [] })
const game = (levels, more = {}) => ({ inventory: [], difficulty: 2, readIntro: true, data: { Tutorial: { readIntro: true, ...levels } }, ...more })
// A notebook in which the lessons with these numbers are complete.
const notebook = (done, more = {}) => ({
  format: 'lean-reader', version: 1, courseRevision: 2, language: 'en', size: 'normal', seen: [], notes: {}, last: null, ...more,
  lessons: Object.fromEntries(done.map(n => [lessons[n].id, {
    complete: true, attempts: 1, hints: 0, due: 5, reviews: 1, read: true, sessionHints: 0, sessionWrong: false,
    exercises: Object.fromEntries(lessons[n].exercises.map(e => [e.id, { complete: true, attempts: 1, hints: 0, sessionHints: 0, sessionWrong: false, selected: null, answer: '', checked: null }])),
  }])),
})
// A session of the console that was last used at minute `n`
const session = (id, n, text = '#eval ' + n) => ({
  id, started: Date.UTC(2026, 11, 26, 9), updated: Date.UTC(2026, 11, 26, 9, n), origin: { kind: 'game', title: 'Level ' + n }, game: null,
  header: '', headerAnswer: null, commands: [{ text, answer: [{ severity: 3, line: 0, character: 0, endLine: 0, endCharacter: 5, text: String(n) }] }], draft: '',
})
const CONSOLE = 'lean-console'
const sessionsFile = sessions => ({ format: CONSOLE, version: 1, sessions })
const appFile = games => JSON.stringify({ format: 'lean-offline-progress', version: 1, exported: '2026-12-26T10:00:00.000Z', games })

const browser = await chromium.launch({ executablePath: process.env.CHROMIUM || '/nix/var/nix/profiles/default/bin/chromium', headless: true })

/** A page on a device with this progress */
async function device({ games, reader, sessions, android = false, width = 1280, lang = 'en' } = {}) {
  const context = await browser.newContext({ viewport: { width, height: 900 }, acceptDownloads: true, reducedMotion: 'reduce' })
  await context.addInitScript(([games, reader, sessions]) => {
    if (sessionStorage.getItem('prepared') || localStorage.getItem('prepared')) return
    localStorage.setItem('prepared', '1')
    if (games) localStorage.setItem('game_progress', JSON.stringify({ games }))
    if (reader) localStorage.setItem('lean-reader-v1', JSON.stringify(reader))
    // the console's current session is with its engine, the ones before it in the history
    if (sessions) {
      const [current, ...before] = sessions
      localStorage.setItem('lean-offline-desktop-console-v1', JSON.stringify(current))
      localStorage.setItem('lean-console-history-v1', JSON.stringify({ version: 1, sessions: before }))
    }
  }, [games, reader, sessions])
  // The app puts the bridge script at the start of <head>: it needs the document's element.
  if (android) await context.addInitScript(`window.messages=[];window.LeanBridge={postMessage:m=>window.messages.push(JSON.parse(m))};
    new MutationObserver((_,o)=>{o.disconnect();${bridge}\n}).observe(document,{childList:true})`)
  context.setDefaultTimeout(10000)
  const page = await context.newPage(), errors = []
  page.on('pageerror', e => errors.push(String(e)))
  const dialog = page.locator('dialog[open]')
  return {
    context, page, dialog, errors,
    open: async progress => { await page.goto(`${base}?lang=${lang}${progress ? '&progress=' + progress : ''}`); if (progress) await dialog.waitFor() },
    choose: async (text, name = 'lean-progress-2026-12-26.json') => {
      await dialog.locator('input[type=file]:enabled').setInputFiles({ name, mimeType: 'application/json', buffer: Buffer.from(text) })
    },
    stored: () => page.evaluate(() => ({ games: JSON.parse(localStorage.getItem('game_progress') ?? '{}').games, reader: JSON.parse(localStorage.getItem('lean-reader-v1')) })),
    // the console's sessions: the current one, and the history with the newest first
    sessions: () => page.evaluate(() => {
      const ids = value => (value?.sessions ?? []).map(s => s.id), read = key => JSON.parse(localStorage.getItem(key))
      return { current: read('lean-offline-desktop-console-v1')?.id, history: ids(read('lean-console-history-v1')) }
    }),
    row: title => dialog.locator('li', { hasText: title }),
    merge: dialog.getByLabel('Merge with my existing progress'),
    submit: name => dialog.getByRole('button', { name, exact: true }).click(),
    // Both waits are for what the dialog says in the end.
    done: () => dialog.locator('[role=status]').waitFor(),
    shot: name => shots && page.screenshot({ path: `${shots}/${name}.png` }),
    close: async () => { assert.deepEqual(errors, []); await context.close() },
  }
}
const mine = { games: { [NNG]: game({ 1: level(['rfl'], true), 2: level(['my draft'], false), 3: level(['my proof'], true), 4: level([], false) }, { inventory: ['rfl'], difficulty: 1 }), [LOGIC]: game({ 1: level(['x'], true) }) } }
const theirs = game({ 1: level(['their draft'], false), 2: level(['their proof'], true), 3: level(['their other proof'], true), 4: level(['their start'], false), 5: level(['rw [h]'], true) }, { inventory: ['rfl', 'rw'], difficulty: 0 })
const note = lessons[0].id

const tests = {
  async 'the menu exports the course and the games to one file'() {
    const d = await device({ ...mine, reader: notebook([0, 1], { notes: { [note]: 'my note' } }) })
    await d.open()
    await d.page.locator('[data-reading-course]').waitFor()
    await d.page.getByTitle('Open menu').click()
    await d.page.getByRole('button', { name: 'Export progress', exact: true }).click()
    await d.dialog.getByRole('button', { name: 'Export', exact: true }).waitFor()
    const rows = await d.dialog.locator('li').allInnerTexts()
    assert.match(rows[0], /^Tutorial \(2\/105 lessons\)/); assert.equal(rows.length, 3)
    await d.shot('export')
    const [download] = await Promise.all([d.page.waitForEvent('download'), d.submit('Export')])
    const file = JSON.parse(await readFile(await download.path(), 'utf8')), stored = await d.stored()
    assert.deepEqual([file.format, file.version], ['lean-offline-progress', 1])
    assert.deepEqual(Object.keys(file.games).sort(), [LOGIC, NNG, READER].sort())
    assert.equal(file.games[READER].notes[note], 'my note')
    assert.deepEqual(file.games[NNG], stored.games[NNG])
    await d.done(); assert.match(await d.dialog.innerText(), /Exported 3 games[^]*Tutorial \(2\/105 lessons\)/)
    // The same file starts an empty device.
    const other = await device()
    await other.open('import'); await other.choose(JSON.stringify(file)); await other.submit('Import'); await other.done()
    assert.deepEqual((await other.stored()).games, stored.games)
    assert.deepEqual((await other.stored()).reader, file.games[READER])
    await other.close(); await d.close()
  },
  async 'merging is on by default and keeps what is finished on either side'() {
    const d = await device({ ...mine, reader: notebook([0], { notes: { [note]: 'mine' }, language: 'ru' }) })
    await d.open('import')
    assert.equal(new URL(d.page.url()).searchParams.has('progress'), false)
    const text = appFile({ [READER]: notebook([1, 2], { notes: { [note]: 'theirs' } }), [NNG]: theirs })
    for (const time of ['first', 'again']) {
      await d.choose(text); await d.row('Tutorial').waitFor()
      assert.equal(await d.merge.isChecked(), true)
      if (time === 'first') { assert.match(await d.row('Tutorial').innerText(), /In the file: 2\/105 lessons\s+On this device now: 1\/105 lessons/); await d.shot('import-merge') }
      await d.submit('Import'); await d.done()
      assert.match(await d.dialog.innerText(), /Imported 2 games[^]*Tutorial \(3\/105 lessons\)/)
      const { games, reader } = await d.stored(), levels = games[NNG].data.Tutorial
      assert.deepEqual([1, 2, 3, 4, 5].map(n => [levels[n].proof[0], levels[n].completed]),
        [['rfl', true], ['their proof', true], ['my proof', true], ['their start', false], ['rw [h]', true]])
      assert.deepEqual([games[NNG].inventory, games[NNG].difficulty], [['rfl', 'rw'], 1])
      assert.deepEqual(games[LOGIC], mine.games[LOGIC])
      assert.equal(reader.notes[note], 'mine\n\ntheirs'); assert.equal(reader.language, 'ru')
      assert.deepEqual([0, 1, 2, 3].map(n => !!reader.lessons[lessons[n].id]?.complete), [true, true, true, false])
      if (time === 'first') await d.shot('imported')
      await d.page.keyboard.press('Escape'); await d.open('import')
    }
    await d.close()
  },
  async 'without merging the file replaces only the checked games'() {
    const d = await device({ ...mine, reader: notebook([0, 3], { notes: { [note]: 'mine' }, language: 'ru' }) })
    const theirNotebook = notebook([1])
    await d.open('import'); await d.choose(appFile({ [READER]: theirNotebook, [NNG]: theirs, [LOGIC]: game({ 1: level([], false) }) }))
    await d.merge.uncheck()
    assert.match(await d.dialog.innerText(), /will be replaced by the one in the file/)
    await d.dialog.locator('li').filter({ hasText: 'Tutorial' }).waitFor(); await d.shot('import-replace')
    await d.dialog.locator('li').last().locator('input').uncheck()
    await d.submit('Import'); await d.done()
    const { games, reader } = await d.stored()
    assert.deepEqual(games[NNG], theirs); assert.deepEqual(games[LOGIC], mine.games[LOGIC])
    assert.deepEqual(reader, { ...theirNotebook, language: 'ru' })
    // The next import merges again.
    await d.dialog.getByRole('button').first().click()
    await d.open('import'); await d.choose(appFile({ [NNG]: theirs })); await d.row('Natural Number Game').waitFor()
    assert.equal(await d.merge.isChecked(), true)
    await d.close()
  },
  async 'files of earlier versions are read'() {
    const d = await device(mine)
    await d.open('import')
    await d.choose(JSON.stringify(notebook([0, 1])), 'lean-reader-progress.json'); await d.submit('Import'); await d.done()
    assert.match(await d.dialog.innerText(), /Imported 1 game:[^]*Tutorial \(2\/105 lessons\)/)
    await d.page.keyboard.press('Escape'); await d.open('import')
    await d.choose(appFile({ [NNG]: theirs })); await d.submit('Import'); await d.done()
    await d.page.keyboard.press('Escape'); await d.open('import')
    // The website's file does not name its game.
    await d.choose(JSON.stringify(game({ 6: level(['simp'], true) })), 'leangame-leanprover-community-nng4-2026-12-01.json')
    await d.row('Natural Number Game').waitFor(); await d.submit('Import'); await d.done()
    const { games, reader } = await d.stored()
    assert.deepEqual([1, 2, 3, 5, 6].map(n => games[NNG].data.Tutorial[n].completed), Array(5).fill(true))
    assert.equal(Object.keys(reader.lessons).length, 2)
    await d.close()
  },
  async 'the dialogs wait for the catalog of games'() {
    const d = await device({ ...mine, reader: notebook([0]) })
    // The web edition answers this request with its own `fetch`: hold whichever is installed.
    await d.page.addInitScript(() => {
      const hold = get => async (...args) => {
        if (/api\/games$/.test(String(args[0]?.url ?? args[0]))) { window.waiting = true; await new Promise(r => { window.release = r }) }
        return get.apply(window, args)
      }
      let fetch = hold(window.fetch)
      Object.defineProperty(window, 'fetch', { get: () => fetch, set: f => { fetch = hold(f) } })
    })
    await d.open('export'); await d.page.waitForFunction(() => window.waiting)
    // The course is known by now, but an export without the games would be incomplete.
    await d.page.waitForFunction(() => window.leanReaderNotebook)
    assert.equal(await d.dialog.locator('li').count(), 0)
    assert.doesNotMatch(await d.dialog.innerText(), /There is no progress/)
    await d.page.evaluate(() => window.release()); await d.row('Natural Number Game').waitFor()
    assert.equal(await d.dialog.locator('li').count(), 3)
    await d.open('import'); await d.page.waitForFunction(() => window.waiting)
    assert.equal(await d.dialog.locator('input[type=file]').isDisabled(), true)
    await d.page.evaluate(() => window.release()); await d.dialog.locator('input[type=file]:enabled').waitFor()
    await d.close()
  },
  async 'what cannot be imported is named and changes nothing'() {
    const d = await device({ ...mine, reader: notebook([0]) })
    await d.open('import'); const before = await d.stored()
    const broken = notebook([1]); broken.lessons[lessons[1].id].attempts = -1
    await d.choose(appFile({ [READER]: broken, [NNG]: theirs, 'g/no/such-game': theirs }))
    await d.row('Tutorial').waitFor()
    assert.equal(await d.row('Tutorial').locator('input').isDisabled(), true)
    assert.match(await d.row('g/no/such-game').innerText(), /not in this app/)
    for (const bad of ['{', '{"format":"antt-reader"}', JSON.stringify({ format: 'lean-offline-progress', version: 2, games: {} })]) {
      await d.choose(bad); await d.dialog.locator('[role=alert]').waitFor()
      assert.equal(await d.dialog.getByRole('button', { name: 'Import', exact: true }).isDisabled(), true)
    }
    assert.deepEqual(await d.stored(), before)
    // Full storage: the notebook is refused, the game is stored, and the dialog says so.
    await d.page.evaluate(() => { const set = Storage.prototype.setItem; Storage.prototype.setItem = function (k, v) { if (k === 'lean-reader-v1') throw new Error('storage is full'); return set.call(this, k, v) } })
    await d.choose(appFile({ [READER]: notebook([1]), [NNG]: theirs })); await d.submit('Import'); await d.done()
    assert.match(await d.dialog.innerText(), /Imported 1 game:[^]*could not be imported:[^]*Tutorial: storage is full/)
    const after = await d.stored()
    assert.deepEqual(after.reader, before.reader); assert.equal(after.games[NNG].data.Tutorial[5].completed, true)
    await d.close()
  },
  async 'the reading course leads to the dialogs and shows what was imported'() {
    const d = await device({ reader: notebook([0], { last: { id: lessons[1].id, stage: 'read', exerciseId: 'read' } }) })
    const ready = () => d.page.waitForFunction(() => window.readerReady)
    await d.page.goto(base + 'reading/index.html?lang=en'); await ready()
    const second = await d.context.newPage()
    await second.goto(base + 'reading/index.html?lang=en'); await second.waitForFunction(() => window.readerReady)
    await d.page.locator('[data-route=settings]').click(); await d.shot('reader-settings')
    await d.page.locator('[data-export]').click(); await d.row('Tutorial').waitFor()
    await d.page.goBack(); await ready()
    await d.page.locator('[data-route=settings]').click(); await d.page.locator('[data-import]').click(); await d.dialog.waitFor()
    await d.choose(appFile({ [READER]: notebook([4, 5]) })); await d.submit('Import'); await d.done()
    await d.page.goBack(); await ready()
    assert.equal(await d.page.evaluate(() => completed()), 3)
    // A course page that was open meanwhile takes the import over instead of undoing it.
    await second.locator('.nav-item[data-route=learn]').first().click(); await second.waitForFunction(() => window.readerReady && completed() === 3)
    assert.equal(Object.values((await d.stored()).reader.lessons).filter(l => l.complete).length, 3)
    await d.close()
  },
  async 'Export in the reading course saves work that did not fit in storage'() {
    const d = await device({ ...mine, reader: notebook([0]), sessions: [session('now', 50), session('a', 10)] })
    await d.page.goto(base + 'reading/index.html?lang=en'); await d.page.waitForFunction(() => window.readerReady)
    await d.page.evaluate(() => { const set = Storage.prototype.setItem; window.free = () => { Storage.prototype.setItem = set }; Storage.prototype.setItem = () => { throw new Error('storage is full') } })
    await d.page.locator('[data-lesson]').first().click()
    await d.page.evaluate(id => { progress.notes[id] = 'did not fit'; save() }, note)
    await d.page.locator('#toast', { hasText: 'could not save' }).waitFor()
    await d.page.locator('[data-route=settings]').click()
    const [download] = await Promise.all([d.page.waitForEvent('download'), d.page.locator('[data-export]').click()])
    const file = JSON.parse(await readFile(await download.path(), 'utf8'))
    assert.equal(file.games[READER].notes[note], 'did not fit'); assert.deepEqual(file.games[NNG], (await d.stored()).games[NNG])
    assert.deepEqual(file.games[CONSOLE].sessions.map(s => s.id), ['now', 'a'])
    assert.match(d.page.url(), /reading\/index/)
    const other = await device()
    await other.open('import'); await other.choose(JSON.stringify(file)); await other.submit('Import'); await other.done()
    assert.equal((await other.stored()).reader.notes[note], 'did not fit'); await other.close()
    // With space again, the same button saves the work and leads to the app's dialog.
    await d.page.evaluate(() => window.free()); await d.page.locator('[data-export]').click(); await d.row('Tutorial').waitFor()
    assert.equal((await d.stored()).reader.notes[note], 'did not fit')
    await d.close()
  },
  async 'an unsaved note and an import from another tab are both kept while typing on'() {
    const d = await device({ reader: notebook([0], { last: { id: note, stage: 'solve', exerciseId: lessons[0].exercises[0].id } }) })
    await d.page.goto(base + 'reading/index.html?lang=en'); await d.page.waitForFunction(() => window.readerReady)
    const editor = d.page.locator('.reflection'); await editor.waitFor()
    await d.page.evaluate(() => { const set = Storage.prototype.setItem; window.free = () => { Storage.prototype.setItem = set }; Storage.prototype.setItem = () => { throw new Error('storage is full') } })
    await editor.fill('mine')
    const other = await d.context.newPage(); await other.goto(base + '?lang=en')
    await other.evaluate(([id]) => { const n = JSON.parse(localStorage.getItem('lean-reader-v1')); n.notes[id] = 'theirs'; localStorage.setItem('lean-reader-v1', JSON.stringify(n)) }, [note])
    await d.page.waitForFunction(() => localStorage.getItem('lean-reader-v1').includes('theirs'))
    await d.page.evaluate(() => { stale = true; dispatchEvent(new Event('focus')) })
    assert.equal(await editor.inputValue(), 'mine\n\ntheirs')
    await d.page.evaluate(() => window.free()); await editor.press('Control+End'); await editor.pressSequentially('!')
    assert.equal((await d.stored()).reader.notes[note], 'mine\n\ntheirs!')
    await d.close()
  },
  async 'the import dialog starts anew after another dialog replaced it'() {
    const d = await device({ ...mine, reader: notebook([0]), android: true })
    await d.open('export'); await d.submit('Export')
    const message = await d.page.waitForFunction(() => window.messages.find(m => m.type === 'download')).then(h => h.jsonValue())
    const menu = async entry => { await d.page.keyboard.press('Escape'); await d.dialog.waitFor({ state: 'detached' }); await d.page.getByTitle('Open menu').click(); await d.page.getByRole('button', { name: entry, exact: true }).click(); await d.dialog.waitFor() }
    await menu('Import progress'); await d.choose(appFile({ [NNG]: theirs })); await d.merge.uncheck()
    // Android reports the export only now.
    await d.page.evaluate(m => { window.leanOfflineExport = { status: 'saved', name: m.name, text: m.data }; dispatchEvent(new Event('leanoffline-export')) }, message)
    await d.dialog.getByText(/Exported 3 games/).waitFor()
    await menu('Import progress')
    assert.equal(await d.dialog.locator('li').count(), 0)
    await d.choose(appFile({ [NNG]: theirs })); await d.row('Natural Number Game').waitFor()
    assert.equal(await d.merge.isChecked(), true)
    await d.close()
  },
  async 'a lesson that was only opened is exported'() {
    const d = await device({ reader: notebook([], { last: { id: lessons[2].id, stage: 'read', exerciseId: 'read' } }) })
    await d.open('export'); await d.row('Tutorial').waitFor()
    assert.match(await d.row('Tutorial').innerText(), /0\/105 lessons/)
    await d.close()
  },
  async 'Android: the save dialog, and a file picked while the app was ended'() {
    const d = await device({ ...mine, reader: notebook([0]), android: true, width: 400 })
    await d.open('export'); await d.submit('Export')
    const message = await d.page.waitForFunction(() => window.messages.find(m => m.type === 'download')).then(h => h.jsonValue())
    assert.deepEqual(Object.keys(JSON.parse(message.data).games).sort(), [LOGIC, NNG, READER].sort())
    const deliver = (kind, value) => d.page.evaluate(([kind, value]) => { window['leanOffline' + kind] = value; dispatchEvent(new Event('leanoffline-' + kind.toLowerCase())) }, [kind, value])
    await deliver('Export', { status: 'saved', name: message.name, text: message.data }); await d.done()
    assert.match(await d.dialog.innerText(), /Exported 3 games/); await d.shot('android-exported')
    await d.page.keyboard.press('Escape'); await d.open()
    await d.page.locator('[data-reading-course]').waitFor()
    await deliver('Import', { name: 'lean-progress.json', text: appFile({ [READER]: notebook([1]) }) })
    await d.row('Tutorial').waitFor(); assert.equal(await d.merge.isChecked(), true); await d.shot('android-import')
    await d.submit('Import'); await d.done()
    assert.equal(Object.keys((await d.stored()).reader.lessons).length, 2)
    await d.close()
  },
  async 'every language has the new texts'() {
    const labels = new Set()
    const names = { fr: 'Tutoriel', ko: '튜토리얼', ru: 'Обучение', uk: 'Навчання', zh: '教程' }
    for (const lang of course.locales) {
      const name = names[lang] ?? 'Tutorial'
      const d = await device({ reader: notebook([0]), lang, width: 360 })
      await d.open()
      assert.equal(await d.page.locator('[data-reading-course]').innerText(), name)
      await d.open('import'); await d.choose(appFile({ [READER]: notebook([1]), [NNG]: theirs })); await d.row(name).waitFor()
      const box = d.dialog.locator('input[aria-describedby]'), effect = async () => d.dialog.locator(`[id="${await box.getAttribute('aria-describedby')}"]`).innerText()
      assert.equal(await box.isChecked(), true)
      const texts = [await d.dialog.locator(`label[for="${await box.getAttribute('id')}"]`).innerText(), await effect(), await d.row(name).innerText()]
      await d.shot('import-' + lang)
      await box.uncheck(); texts.push(await effect())
      assert.ok(texts.every(t => t.trim() && !/progressFiles|\{\{/.test(t)), lang + texts)
      labels.add(texts[0]).add(texts[1])
      assert.ok(await d.dialog.evaluate(e => e.scrollWidth <= e.clientWidth), lang + ' is too wide')
      await d.close()
    }
    assert.equal(labels.size, 2 * course.locales.length)
  },
}
Object.assign(tests, {
  async "the console's sessions are in the file and are merged by time"() {
    const d = await device({ ...mine, sessions: [session('now', 50), session('b', 30), session('a', 10)] })
    await d.open('export'); await d.row('Lean console').waitFor()
    const rows = await d.dialog.locator('li').allInnerTexts()
    assert.equal(rows.length, 3); assert.match(rows[2], /^Lean console \(sessions: 3\)/); await d.shot('console-export')
    const [download] = await Promise.all([d.page.waitForEvent('download'), d.submit('Export')])
    const file = JSON.parse(await readFile(await download.path(), 'utf8'))
    assert.deepEqual([file.games[CONSOLE].format, file.games[CONSOLE].version, file.games[CONSOLE].sessions.map(s => s.id)], [CONSOLE, 1, ['now', 'b', 'a']])
    assert.deepEqual(file.games[CONSOLE].sessions[1], session('b', 30))
    // the console is not counted as a game
    await d.done(); assert.match(await d.dialog.innerText(), /Exported 2 games[^]*Lean console \(sessions: 3\)/)
    // sessions that both have are kept once, the newer version of each; the current one stays the current one
    const theirs = [session('c', 40), session('b', 35, '#eval "newer"'), session('a', 5, '#eval "older"'), session('d', 1)]
    await d.open('import'); await d.choose(appFile({ [CONSOLE]: sessionsFile(theirs) }))
    assert.match(await d.row('Lean console').innerText(), /In the file: sessions: 4\s+On this device now: sessions: 3/)
    assert.doesNotMatch(await d.dialog.innerText(), /Games in the file/)
    assert.match(await d.dialog.innerText(), new RegExp(`keeps the sessions from here and from the file.*${MAX_SESSIONS}`)); await d.shot('console-import')
    await d.submit('Import'); await d.done(); assert.match(await d.dialog.innerText(), /Imported:\s+Lean console \(sessions: 5\)/)
    assert.deepEqual(await d.sessions(), { current: 'now', history: ['c', 'b', 'a', 'd'] })
    const history = await d.page.evaluate(() => JSON.parse(localStorage.getItem('lean-console-history-v1')).sessions.map(s => s.commands[0].text))
    assert.deepEqual(history, ['#eval 40', '#eval "newer"', '#eval 10', '#eval 1'])
    // without merging: the ones of the file instead of all here
    await d.open('import'); await d.choose(appFile({ [CONSOLE]: sessionsFile([session('x', 3)]), [NNG]: theirs.length ? game({ 1: level(['rfl'], true) }) : null }))
    await d.row('Lean console').waitFor(); await d.merge.uncheck()
    assert.match(await d.dialog.innerText(), /will be replaced by the one in the file\.\s+The console's sessions on this device will be replaced/)
    await d.submit('Import'); await d.done(); assert.match(await d.dialog.innerText(), /Imported 1 game:[^]*Lean console \(sessions: 1\)/)
    assert.deepEqual(await d.sessions(), { current: undefined, history: ['x'] })
    await d.close()
  },
  async "console sessions that cannot be read or stored are named"() {
    const d = await device({ ...mine, sessions: [session('now', 50)] })
    await d.open('import'); await d.choose(appFile({ [CONSOLE]: { format: CONSOLE, version: 2, sessions: [] }, [NNG]: theirs })); await d.row('Lean console').waitFor()
    assert.equal(await d.row('Lean console').locator('input').isDisabled(), true)
    await d.dialog.getByText('version 2 is not known').waitFor()
    await d.choose(appFile({ [CONSOLE]: { format: CONSOLE, version: 1, sessions: {} }, [NNG]: theirs })); await d.dialog.getByText("the list of the console's sessions is damaged").waitFor()
    // a damaged session must not pass for a file without it, which would replace the ones here
    await d.choose(appFile({ [CONSOLE]: sessionsFile([session('x', 3), {}]), [NNG]: theirs })); await d.dialog.getByText('session 2 of the console is damaged').waitFor()
    assert.equal(await d.row('Lean console').locator('input').isDisabled(), true)
    // nor one whose commands are damaged
    await d.choose(appFile({ [CONSOLE]: sessionsFile([{ commands: [{}] }]), [NNG]: theirs })); await d.dialog.getByText('session 1 of the console is damaged').waitFor()
    assert.equal(await d.row('Lean console').locator('input').isDisabled(), true); assert.equal((await d.sessions()).current, 'now')
    await d.page.evaluate(() => { const set = Storage.prototype.setItem; Storage.prototype.setItem = function (k, v) { if (k === 'lean-console-history-v1') throw new Error('storage is full'); return set.call(this, k, v) } })
    await d.choose(appFile({ [CONSOLE]: sessionsFile([session('x', 3)]), [NNG]: theirs })); await d.row('Lean console').waitFor(); await d.merge.uncheck()
    await d.submit('Import'); await d.done()
    assert.match(await d.dialog.innerText(), /Imported 1 game:[^]*Lean console/); assert.equal((await d.sessions()).current, 'now')
    await d.close()
  },
})
const wanted = process.argv.slice(2), failed = []
await Promise.all(Object.entries(tests).filter(([name]) => !wanted.length || wanted.some(w => name.includes(w))).map(async ([name, run]) => {
  try { await run(); console.log('passed:', name) } catch (e) { failed.push(name); console.log('FAILED:', name, '\n', e.stack?.split('\n').slice(0, 14).join('\n')) }
}))
await browser.close()
if (failed.length) process.exit(1)

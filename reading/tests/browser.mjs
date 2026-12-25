// READER_URL points at the actual shared reader assets, including under a subpath.
import assert from 'node:assert/strict'
import { readFile, mkdir, writeFile } from 'node:fs/promises'
const { chromium } = await import(process.env.PLAYWRIGHT_MODULE || '/tmp/antt-reader-testing/node_modules/playwright-core/index.mjs')
const base = process.env.READER_URL || 'http://localhost:8783/reading/index.html'
const output = process.env.READER_REPORT || '/home/user/leanapp/build/reading/browser'
await mkdir(output, { recursive: true })
const browser = await chromium.launch({ executablePath: process.env.CHROMIUM || '/nix/var/nix/profiles/default/bin/chromium', headless: true })
const data = await fetch(new URL('course.json', base)).then(r => r.json())
const all = data.chapters.flatMap(c => c.lessons)
const report = { languages: {}, errors: [], requests: [] }
const plain = s => s.replace(/`/g, '')
const key = e => e.items.map(i => i.group).join('')
const misplaced = e => String((e.items[0].group + 1) % e.groups.length) + key(e).slice(1)
// Playwright waits for rendered frames before every click. The complete pass
// makes the same visibility and hit test in the page instead. A few lessons in
// every language use the real pointer.
const press = locator => locator.evaluate(n => {
  n.scrollIntoView({ block: 'center', behavior: 'instant' })
  const r = n.getBoundingClientRect(), hit = document.elementFromPoint(r.x + r.width / 2, r.y + r.height / 2)
  if (n.disabled || !hit || !n.contains(hit)) throw Error('Not clickable: ' + n.outerHTML.slice(0, 200))
  n.focus()
  n.click()
})
async function answer(page, e, right, click) {
  if (e.kind === 'fill') return page.locator('[data-fragment]').fill(right ? e.accepted[0] : '__wrong_fragment__')
  if (e.kind !== 'sort') return click(page.locator(`[data-option="${right ? e.correct : (e.correct + 1) % 3}"]`))
  for (const [i, group] of [...(right ? key(e) : misplaced(e))].entries()) {
    const choice = page.locator(`[data-item="${i}"][data-group="${group}"]`)
    if (await choice.getAttribute('aria-pressed') === 'true') continue
    await click(choice)
    assert.equal(await choice.evaluate(n => n === document.activeElement), true, 'focus stays on the chosen group')
  }
}
async function checkLessons(lang, selected, part, pointer) {
  const click = pointer ? locator => locator.click() : press
  const context = await browser.newContext({ viewport: { width: 1440, height: 1000 }, reducedMotion: 'reduce' })
  const page = await context.newPage()
  page.on('pageerror', e => report.errors.push(String(e)))
  page.on('request', r => {
    const address = new URL(r.url())
    if (/^https?:$/.test(address.protocol)) assert.equal(address.origin, new URL(base).origin, r.url())
    report.requests.push(r.url())
  })
  const url = new URL(base); url.searchParams.set('lang', lang)
  await page.goto(url.href)
  await page.waitForFunction(() => window.readerReady)
  assert.equal(await page.locator('html').getAttribute('lang'), lang)
  assert.equal(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1), true)
  let questions = 0
  for (const lesson of selected) {
    await page.evaluate(id => openLesson(id), lesson.id)
    assert.equal(await page.locator('.lesson-title').textContent(), lesson.title[lang])
    assert.equal(await page.locator('.codebox pre').textContent(), lesson.code)
    assert.equal(await page.locator('[data-option],[data-fragment],[data-item]').count(), 0)
    assert.equal(await page.locator('.lesson-layout').evaluate(n => getComputedStyle(n).gridTemplateColumns.split(' ').length), 2)
    const cells = lesson.table ? [lesson.table.head, ...lesson.table.rows].flat().map(c => plain(c[lang])) : []
    assert.deepEqual(await page.locator('.lesson-table th,.lesson-table td').allTextContents(), cells)
    await click(page.locator('[data-ready]'))
    for (let index = 0; index < lesson.exercises.length; index++) {
      const e = lesson.exercises[index]
      assert.equal(await page.locator('.exercise h2').textContent(), plain(e.question[lang]))
      await click(page.locator('[data-check]'))
      assert.equal(await page.locator('.feedback').count(), 0, 'empty answers are not graded')
      await answer(page, e, false, click)
      await click(page.locator('[data-check]'))
      assert.equal(await page.locator('.feedback.wrong').count(), 1)
      const wrongFeedback = { fill: e.incorrect, sort: { [lang]: data.ui[lang].sortWrong } }[e.kind] || e.options[(e.correct + 1) % 3].feedback
      assert.ok((await page.locator('.feedback.wrong').textContent()).includes(plain(wrongFeedback[lang])))
      if (e.kind === 'sort') assert.deepEqual(await page.locator('.sort-item.wrong .sort-feedback').allTextContents(), [plain(e.items[0].feedback[lang])])
      for (let hint = 1; hint <= 3; hint++) {
        await click(page.locator('[data-hint]'))
        assert.equal(await page.locator('.hint').count(), hint)
        assert.ok((await page.locator('.hint').last().textContent()).includes(plain(e.hints[hint - 1][lang])))
      }
      await click(page.locator('[data-open-inventory]').first())
      await click(page.locator('[data-close]').first())
      assert.equal(await page.locator('.hint').count(), 3, 'inventory preserves hints and the question')
      assert.equal(await page.locator('.after').count(), 0)
      assert.equal(await page.locator('.codebox').count(), 1, 'a hidden proof stays hidden until the last answer')
      await answer(page, e, true, click)
      await click(page.locator('[data-check]'))
      assert.equal(await page.locator('.feedback:not(.wrong)').count(), 1)
      if (e.kind === 'sort') assert.equal(await page.locator('.sort-item.correct .sort-feedback').count(), e.items.length)
      questions++
      if (index < lesson.exercises.length - 1) await click(page.locator('[data-next]'))
    }
    assert.equal(await page.evaluate(id => progress.lessons[id].complete, lesson.id), true)
    assert.equal(await page.locator('.after').count(), lesson.after ? 1 : 0)
    if (lesson.proof) assert.equal(await page.locator('.codebox pre').nth(1).textContent(), lesson.proof)
  }
  const last = selected.at(-1)
  await page.locator('.reflection').fill('A note that stays on this device.')
  await page.reload(); await page.waitForFunction(() => window.readerReady)
  assert.equal(await page.locator('.reflection').inputValue(), 'A note that stays on this device.')
  assert.equal(await page.evaluate(id => progress.lessons[id].complete, last.id), true)
  await page.screenshot({ path: `${output}/${lang}${part}-desktop.png`, fullPage: true })
  await page.setViewportSize({ width: 390, height: 844 })
  assert.equal(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1), true)
  assert.equal(await page.locator('.lesson-layout').evaluate(n => getComputedStyle(n).gridTemplateColumns.split(' ').length), 1)
  assert.equal(await page.locator('[data-games]').count(), 1)
  const total = report.languages[lang] ||= { lessons: 0, questions: 0 }
  total.lessons += selected.length; total.questions += questions
  console.log(`${lang}${part}: ${selected.length} lessons, ${questions} questions, hints, inventory, saved notes and desktop/mobile layout passed`)
  await context.close()
}
try {
  // Independent parts run side by side. Every part has its own storage.
  const samples = [() => true, l => l.exercises.some(e => e.kind === 'fill'), l => l.table && l.exercises.some(e => e.kind === 'sort'), l => l.after && l.proof]
  const full = (process.env.READER_FULL_LANGUAGES || 'en,ru').split(','), size = Number(process.env.READER_PART || 18)
  const waiting = (process.env.READER_LANGUAGES?.split(',') || data.locales).flatMap(lang => [
    [lang, [...new Set(samples.map(sample => all.find(sample)))], '', true],
    ...full.includes(lang) ? Array.from({ length: Math.ceil(all.length / size) }, (_, i) => [lang, all.slice(i * size, (i + 1) * size), '-' + (i + 1), false]) : [],
  ])
  await Promise.all(Array.from({ length: Number(process.env.READER_WORKERS || 5) }, async () => { while (waiting.length) await checkLessons(...waiting.shift()) }))
  assert.deepEqual(report.errors, [])
  await writeFile(`${output}/results.json`, JSON.stringify(report, null, 2))
} finally { await browser.close() }

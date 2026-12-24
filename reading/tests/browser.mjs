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
try {
  for (const lang of data.locales) {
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
    const selected = (process.env.READER_FULL_LANGUAGES || 'en,ru').split(',').includes(lang)
      ? all : all.filter((l, i) => i === 0 || (l.exercises.some(e => e.kind === 'fill') && !all.slice(0, i).some(p => p.exercises.some(e => e.kind === 'fill'))))
    let questions = 0
    for (const lesson of selected) {
      await page.evaluate(id => openLesson(id), lesson.id)
      assert.equal(await page.locator('.lesson-title').textContent(), lesson.title[lang])
      assert.equal(await page.locator('.codebox pre').textContent(), lesson.code)
      assert.equal(await page.locator('[data-option],[data-fragment]').count(), 0)
      assert.equal(await page.locator('.lesson-layout').evaluate(n => getComputedStyle(n).gridTemplateColumns.split(' ').length), 2)
      await page.locator('[data-ready]').click()
      for (let index = 0; index < lesson.exercises.length; index++) {
        const e = lesson.exercises[index]
        assert.equal(await page.locator('.exercise h2').textContent(), plain(e.question[lang]))
        await page.locator('[data-check]').click()
        assert.equal(await page.locator('.feedback').count(), 0, 'empty answers are not graded')
        if (e.kind === 'fill') await page.locator('[data-fragment]').fill('__wrong_fragment__')
        else await page.locator(`[data-option="${(e.correct + 1) % 3}"]`).click()
        await page.locator('[data-check]').click()
        assert.equal(await page.locator('.feedback.wrong').count(), 1)
        const wrongFeedback = e.kind === 'fill' ? e.incorrect[lang] : e.options[(e.correct + 1) % 3].feedback[lang]
        assert.ok((await page.locator('.feedback.wrong').textContent()).includes(plain(wrongFeedback)))
        for (let hint = 1; hint <= 3; hint++) {
          await page.locator('[data-hint]').click()
          assert.equal(await page.locator('.hint').count(), hint)
          assert.ok((await page.locator('.hint').last().textContent()).includes(plain(e.hints[hint - 1][lang])))
        }
        await page.locator('[data-open-inventory]').first().click()
        await page.locator('[data-close]').first().click()
        assert.equal(await page.locator('.hint').count(), 3, 'inventory preserves hints and the question')
        if (e.kind === 'fill') await page.locator('[data-fragment]').fill(e.accepted[0])
        else await page.locator(`[data-option="${e.correct}"]`).click()
        await page.locator('[data-check]').click()
        assert.equal(await page.locator('.feedback:not(.wrong)').count(), 1)
        questions++
        if (index < lesson.exercises.length - 1) await page.locator('[data-next]').click()
      }
      assert.equal(await page.evaluate(id => progress.lessons[id].complete, lesson.id), true)
    }
    const last = selected.at(-1)
    await page.locator('.reflection').fill('A note that stays on this device.')
    await page.reload(); await page.waitForFunction(() => window.readerReady)
    assert.equal(await page.locator('.reflection').inputValue(), 'A note that stays on this device.')
    assert.equal(await page.evaluate(id => progress.lessons[id].complete, last.id), true)
    await page.screenshot({ path: `${output}/${lang}-desktop.png`, fullPage: true })
    await page.setViewportSize({ width: 390, height: 844 })
    assert.equal(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1), true)
    assert.equal(await page.locator('.lesson-layout').evaluate(n => getComputedStyle(n).gridTemplateColumns.split(' ').length), 1)
    assert.equal(await page.locator('[data-games]').count(), 1)
    report.languages[lang] = { lessons: selected.length, questions }
    console.log(`${lang}: ${selected.length} lessons, ${questions} questions, hints, inventory, saved notes and desktop/mobile layout passed`)
    await context.close()
  }
  assert.deepEqual(report.errors, [])
  await writeFile(`${output}/results.json`, JSON.stringify(report, null, 2))
} finally { await browser.close() }

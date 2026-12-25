// Exercise the shared assets on a narrow viewport, including the actual
// clipboard and temporary label. Browser.mjs separately tests every answer.
import assert from 'node:assert/strict'
import { mkdir, writeFile } from 'node:fs/promises'
const { chromium } = await import(process.env.PLAYWRIGHT_MODULE || '/tmp/antt-reader-testing/node_modules/playwright-core/index.mjs')
const base = process.env.READER_URL || 'http://localhost:8783/reading/index.html'
const out = process.env.READER_MOBILE_REPORT || '/home/user/leanapp/build/reading/mobile'
const report = {}
await mkdir(out, { recursive: true })

// A browser for each language: pages in the same browser share its clipboard.
async function check(language) {
  const browser = await chromium.launch({ executablePath: process.env.CHROMIUM || '/nix/var/nix/profiles/default/bin/chromium', headless: true })
  try {
    const context = await browser.newContext({
      viewport: { width: 360, height: 760 }, isMobile: true, hasTouch: true,
      permissions: ['clipboard-read', 'clipboard-write'], reducedMotion: 'reduce',
    })
    const page = await context.newPage()
    const errors = []
    page.on('pageerror', error => errors.push(String(error)))
    const url = new URL(base)
    url.searchParams.set('lang', language)
    await page.goto(url.href)
    await page.waitForFunction(() => window.readerReady)
    assert.equal(await page.locator('html').getAttribute('lang'), language)
    report[language] = await page.evaluate(async () => {
      await document.fonts.ready
      const overflow = []
      let questions = 0
      const measure = (id, stage) => {
        const width = document.documentElement.scrollWidth
        if (width > innerWidth + 1) overflow.push({ id, stage, width })
      }
      for (const lesson of lessons) {
        openLesson(lesson.id)
        measure(lesson.id, 'read')
        document.querySelector('[data-ready]').click()
        for (const [i, exercise] of lesson.exercises.entries()) {
          for (let j = 0; j < 3; j++) document.querySelector('[data-hint]').click()
          measure(lesson.id, exercise.id + ' hints')
          if (exercise.kind === 'fill') {
            const input = document.querySelector('[data-fragment]')
            input.value = exercise.accepted[0]
            input.dispatchEvent(new Event('input'))
          } else if (exercise.kind === 'sort') {
            for (const [item, { group }] of exercise.items.entries()) document.querySelector(`[data-item="${item}"][data-group="${group}"]`).click()
          } else {
            document.querySelector('[data-option="' + exercise.correct + '"]').click()
          }
          document.querySelector('[data-check]').click()
          if (!document.querySelector('.feedback:not(.wrong)')) throw Error(lesson.id + ' ' + exercise.id)
          measure(lesson.id, exercise.id + ' feedback')
          questions++
          if (i + 1 < lesson.exercises.length) document.querySelector('[data-next]').click()
        }
      }
      showInventory()
      measure('inventory', 'all')
      const rawBackticks = [...document.querySelectorAll('.term-card p')].filter(p => p.textContent.includes('`')).length
      return { lessons: lessons.length, questions, width: innerWidth, overflow, rawBackticks }
    })
    assert.deepEqual(report[language].overflow, [])
    assert.equal(report[language].rawBackticks, 0)
    await page.evaluate(() => openLesson('goal-view'))
    const copy = page.locator('[data-copy]').first()
    const initial = await copy.textContent()
    await copy.tap()
    await page.waitForFunction(() => document.querySelector('[data-copy]').textContent === tr('copied'))
    const confirmation = await copy.textContent()
    assert.notEqual(confirmation, initial)
    const expected = await page.locator('.codebox pre').textContent()
    assert.equal(await page.evaluate(() => navigator.clipboard.readText()), expected)
    await page.waitForFunction(() => document.querySelector('[data-copy]').textContent === tr('copy'))
    assert.equal(await copy.textContent(), initial)
    report[language].clipboard = { initial, confirmation, restored: true, exact: true }
    await page.evaluate(() => openLesson('both'))
    await page.locator('[data-ready]').tap()
    await page.locator('[data-option="1"]').tap()
    await page.locator('[data-check]').tap()
    await page.locator('[data-hint]').tap()
    await page.locator('[data-hint]').tap()
    assert.equal(await page.locator('.hint').count(), 2)
    assert.equal(await page.locator('.feedback.wrong').count(), 1)
    await page.screenshot({ path: out + '/' + language + '-interval.png', fullPage: true })
    await page.setViewportSize({ width: 1320, height: 900 })
    await page.evaluate(() => openLesson('split-goals'))
    await page.locator('[data-ready]').click()
    await page.locator('[data-hint]').click()
    await page.screenshot({ path: out + '/' + language + '-branches.png', fullPage: true })
    await page.locator('[data-term="constructor"]').click()
    await page.screenshot({ path: out + '/' + language + '-inventory.png' })
    assert.deepEqual(errors, [])
    await context.close()
    console.log(language, report[language])
  } finally {
    await browser.close()
  }
}

const waiting = (process.env.READER_MOBILE_LANGUAGES || 'en,ru').split(',')
await Promise.all(Array.from({ length: Number(process.env.READER_WORKERS || 5) }, async () => { while (waiting.length) await check(waiting.shift()) }))
await writeFile(out + '/results.json', JSON.stringify(report, null, 2) + '\n')

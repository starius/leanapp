// Exercise the packaged catalog -> reader -> catalog flow and browser file dialogs.
import assert from 'node:assert/strict'
import { mkdir, writeFile } from 'node:fs/promises'
const { chromium } = await import(process.env.PLAYWRIGHT_MODULE || '/tmp/antt-reader-testing/node_modules/playwright-core/index.mjs')
const base = process.env.BUNDLE_URL || 'http://localhost:8784/'
const output = process.env.READER_REPORT || '/home/user/leanapp/build/release-0.10.0/reader-integration'
await mkdir(output, { recursive: true })
const browser = await chromium.launch({ executablePath: process.env.CHROMIUM || '/nix/var/nix/profiles/default/bin/chromium', headless: true })
const report = { base, requests: [], errors: [] }
try {
  const context = await browser.newContext({ viewport: { width: 1440, height: 1000 }, permissions: ['clipboard-read', 'clipboard-write'], acceptDownloads: true, reducedMotion: 'reduce' })
  const page = await context.newPage()
  page.on('pageerror', e => report.errors.push(String(e)))
  page.on('request', r => {
    const u = new URL(r.url())
    if (/^https?:$/.test(u.protocol)) {
      assert.equal(u.origin, new URL(base).origin, 'Only bundled files are requested')
      assert.ok(u.pathname.startsWith(new URL(base).pathname), 'Static file outside the hosting prefix: ' + u.pathname)
      report.requests.push(r.url())
    }
  })
  await page.goto(base + '?lang=ru')
  const entry = page.locator('[data-reading-course]')
  await entry.waitFor()
  const groups = page.locator('[data-group]')
  await groups.first().waitFor()
  assert.equal(await page.evaluate(() => !!(document.querySelector('[data-reading-course]').compareDocumentPosition(document.querySelector('[data-group]')) & Node.DOCUMENT_POSITION_FOLLOWING)), true)
  const readerLink = new URL(await entry.getAttribute('href'), page.url())
  assert.equal(readerLink.pathname, new URL('reading/index.html', base).pathname)
  assert.equal(readerLink.searchParams.get('lang'), 'ru')
  const games = { games: { 'g/leanprover-community/nng4': { inventory: [], data: {}, readIntro: true, difficulty: 2 } } }
  await page.evaluate(value => localStorage.setItem('game_progress', JSON.stringify(value)), games)
  const beforeReader = report.requests.length
  await entry.click()
  await page.waitForFunction(() => window.readerReady)
  const data = await page.evaluate(() => data)
  assert.equal(data.locales.length, 10)
  const first = data.chapters[0].lessons[0]
  await page.locator('[data-lesson]').first().click()
  await page.locator('[data-ready]').click()
  const exercise = first.exercises[0]
  await page.locator(`[data-option="${exercise.correct}"]`).click()
  await page.locator('[data-check]').click()
  await page.locator('.reflection').fill('Packaged reader notebook check.')
  const expected = first.code
  await page.locator('.codebox code').first().click()
  await page.waitForFunction(() => document.querySelector('[data-copy]').textContent === tr('copied'))
  assert.equal(await page.evaluate(() => navigator.clipboard.readText()), expected)
  await page.evaluate(() => navigator.clipboard.writeText(''))
  await page.locator('[data-copy]').click()
  assert.equal(await page.evaluate(() => navigator.clipboard.readText()), expected)
  const language = await page.locator('html').getAttribute('lang')
  assert.equal(language, 'ru')
  assert.equal(await page.locator('[data-copy]').textContent(), data.ui[language].copied)
  await page.locator('[data-route="settings"]').click()
  // The app's dialogs export and import the notebook; web/tests/browser-progress.mjs tests them.
  for (const [button, progress] of [['[data-export]', 'export'], ['[data-import]', 'import']]) {
    const link = new URL(await page.locator(button).getAttribute('href'), page.url())
    assert.deepEqual([link.pathname, link.search], [new URL(base).pathname, `?lang=${language}&progress=${progress}`])
  }
  await page.reload(); await page.waitForFunction(() => window.readerReady)
  assert.equal(await page.evaluate(([id, eid]) => progress.lessons[id].exercises[eid].complete, [first.id, exercise.id]), true)
  assert.equal(await page.evaluate(id => progress.notes[id], first.id), 'Packaged reader notebook check.')
  assert.equal(await page.evaluate(() => localStorage.getItem('game_progress')), JSON.stringify(games))
  assert.ok(!report.requests.slice(beforeReader).some(u => /\/(?:engine|packs)\//.test(new URL(u).pathname)), 'The reader does not load the Lean engine or libraries')
  await page.locator('[data-language]').first().selectOption('pt-BR')
  assert.equal(await page.locator('html').getAttribute('lang'), 'pt-BR')
  await page.locator('nav [data-route="learn"]').click()
  await page.locator('[data-games]').click()
  await page.locator('[data-reading-course]').waitFor()
  assert.equal(new URL(page.url()).pathname, new URL(base).pathname)
  assert.equal(new URL(page.url()).searchParams.get('lang'), 'pt-BR')
  assert.equal(new URL(await entry.getAttribute('href'), page.url()).searchParams.get('lang'), 'pt-BR')
  assert.deepEqual(await page.evaluate(() => JSON.parse(localStorage.getItem('game_progress'))), games)
  await page.screenshot({ path: output + '/catalog.png', fullPage: true })
  // One name in the catalog's heading and button and everywhere in the course, in each language.
  report.names = {}
  const wanted = { fr: 'Tutoriel', ko: '튜토리얼', ru: 'Обучение', uk: 'Навчання', zh: '教程' }
  for (const lang of data.locales) {
    const name = wanted[lang] ?? 'Tutorial'
    await page.goto(base + '?lang=' + lang)
    const section = page.locator('section', { has: page.locator('[data-reading-course]') })
    await section.waitFor()
    assert.equal(await section.getByRole('heading').innerText(), name)
    assert.equal(await entry.innerText(), name)
    if (lang === 'ru') await section.screenshot({ path: output + '/catalog-section.png' })
    await entry.click(); await page.waitForFunction(() => window.readerReady)
    for (const route of ['learn', 'inventory', 'settings']) {
      await page.locator(`nav [data-route="${route}"]`).click()
      assert.equal(await page.title(), name)
      assert.equal(await page.locator('.brand').innerText(), 'L\n' + name)
      if (route !== 'learn') assert.equal(await page.locator('main .eyebrow').first().textContent(), name)
      assert.doesNotMatch(await page.locator('body').innerText(), /Lean Reader/)
      if (lang === 'ru') await page.screenshot({ path: output + `/${route}.png` })
    }
    report.names[lang] = name
  }
  report.language = language
  report.returnLanguage = 'pt-BR'
  report.notebookKept = true
  report.copy = true
  report.readerBeforeGameGroups = true
  report.readerStartsLean = false
  assert.deepEqual(report.errors, [])
  report.status = 'passed'
  await context.close()
} finally {
  await writeFile(output + '/results.json', JSON.stringify(report, null, 2))
  await browser.close()
}

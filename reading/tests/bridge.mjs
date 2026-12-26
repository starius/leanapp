// Chromium contract test for the reader and the actual APK bridge script.
// Only LeanBridge.postMessage and the activity's delivered results are simulated.
// This does not exercise Android WebView, its clipboard or its document provider.
import assert from 'node:assert/strict'
import { readFile } from 'node:fs/promises'
const { chromium } = await import(process.env.PLAYWRIGHT_MODULE || '/tmp/antt-reader-testing/node_modules/playwright-core/index.mjs')
const source = new URL('../../android/app/src/main/assets/web/bridge.js', import.meta.url)
const bridge = await readFile(source, 'utf8')
const reader = new URL(process.env.READER_URL || 'http://localhost:8784/reading/index.html')
reader.search = ''
const browser = await chromium.launch({ executablePath: process.env.CHROMIUM || '/nix/var/nix/profiles/default/bin/chromium', headless: true })
try {
  const context = await browser.newContext({
    viewport: { width: 360, height: 760 }, isMobile: true, hasTouch: true,
    reducedMotion: 'reduce', serviceWorkers: 'block',
  })
  const page = await context.newPage()
  const errors = []
  page.on('pageerror', e => errors.push(String(e)))
  // Match MainActivity.staticFile's injected script and message object.
  await page.addInitScript(() => {
    window.messages = []
    window.LeanBridge = { postMessage: message => window.messages.push(JSON.parse(message)) }
  })
  await page.route(new URL('/__app/bridge.js', reader).href, route =>
    route.fulfill({ contentType: 'text/javascript', body: bridge }))
  await page.route(url => url.pathname === reader.pathname, async route => {
    const response = await route.fetch()
    const html = await response.text()
    assert.ok(html.includes('<head>'))
    await route.fulfill({ response, body: html.replace('<head>', '<head><script src="/__app/bridge.js"></script>') })
  })
  await page.goto(reader.href + '?lang=ru')
  await page.waitForFunction(() => window.readerReady)
  assert.equal(await page.evaluate(() => window.__leanOfflineBridge), true)
  const first = await page.evaluate(() => lessons[0])
  await page.locator('[data-lesson]').first().tap()
  await page.locator('.codebox code').first().tap()
  await page.locator('.codebox .lean-offline-copied').waitFor()
  await page.locator('.codebox .lean-offline-copied').waitFor({ state: 'detached' })
  await page.locator('[data-copy]').first().tap()
  await page.waitForFunction(() => document.querySelector('[data-copy]').textContent === tr('copied'))
  assert.deepEqual(await page.evaluate(() => window.messages), [
    { type: 'copy', text: first.code.trim() }, { type: 'copy', text: first.code },
  ])
  await page.locator('[data-ready]').tap()
  await page.locator('[data-option="' + first.exercises[0].correct + '"]').tap()
  await page.locator('[data-check]').tap()
  await page.locator('.reflection').fill('test • заметка')
  await page.locator('[data-route="settings"]').tap()
  // Android serves the client at the root of its host.
  assert.equal(new URL(await page.locator('[data-export]').getAttribute('href'), 'https://app.invalid/reading/index.html').href, 'https://app.invalid/?lang=ru&progress=export')
  assert.equal(new URL(await page.locator('[data-import]').getAttribute('href'), 'https://app.invalid/reading/index.html').href, 'https://app.invalid/?lang=ru&progress=import')

  // Reopen the path that Android saves, without the URL's query parameters.
  await page.evaluate(() => localStorage.setItem('i18nextLng', 'en'))
  await page.goto(reader.href)
  await page.waitForFunction(() => window.readerReady)
  assert.equal(await page.locator('html').getAttribute('lang'), 'ru')
  assert.equal(await page.locator('.reflection').inputValue(), 'test • заметка')
  assert.equal(await page.evaluate(() => feedback?.correct), true)

  // The console covers this page. If Android ends the app meanwhile, the page comes back as it was.
  await page.route('**/console', route => route.abort('aborted'))
  const kept = () => page.evaluate(() => localStorage.getItem('lean-reader-return'))
  const openTermInConsole = async () => {
    await page.evaluate(() => { document.querySelector('#overlay').children.length && closeModal(); navigate('inventory'); instantScroll(0, 400) })
    const place = await page.evaluate(() => scrollY)
    assert.ok(place > 0)
    await page.locator('[data-term="function"], [data-term]').nth(4).evaluate(e => e.click())
    const term = await page.locator('#modal-title').innerText()
    await page.locator('#overlay [data-run]').tap()
    await page.waitForFunction(() => localStorage.getItem('lean-reader-return'))
    return { term, place }
  }
  const before = await openTermInConsole()
  await page.goto(reader.href); await page.waitForFunction(() => window.readerReady)
  assert.equal(await page.locator('#modal-title').innerText(), before.term)
  assert.ok(Math.abs(await page.evaluate(() => pageScroll()) - before.place) < 3)
  assert.equal(await kept(), null)
  await openTermInConsole()
  await page.evaluate(() => document.dispatchEvent(new Event('visibilitychange')))
  assert.equal(await kept(), null, 'the page is seen again as it was')

  // Leaving while the course still loads keeps the place in its list.
  let release; const held = new Promise(resolve => { release = resolve })
  await page.addInitScript(() => localStorage.setItem('lean-reader-view', JSON.stringify({ scroll: 321, opened: ['a'], openWorlds: ['b'] })))
  await page.route('**/course.json', async route => { await held; await route.continue() })
  await page.goto(reader.href, { waitUntil: 'domcontentloaded' })
  await page.evaluate(() => dispatchEvent(new Event('pagehide')))
  assert.deepEqual(await page.evaluate(() => JSON.parse(localStorage.getItem('lean-reader-view'))), { scroll: 321, opened: ['a'], openWorlds: ['b'] })
  release(); await page.waitForFunction(() => window.readerReady)
  assert.deepEqual(errors, [])
  console.log('Chromium bridge contract passed: two copy paths, links to the progress dialogs, bookmark, language, the way back from the console and the place in the list.')
} finally {
  await browser.close()
}

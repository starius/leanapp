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
  await page.locator('[data-export]').tap()
  const message = await page.evaluate(() => window.messages.at(-1))
  assert.deepEqual([message.type, message.name, message.mime], ['download', 'lean-reader-progress.json', 'application/json'])
  const exported = JSON.parse(message.data)
  assert.equal(exported.format, 'lean-reader')
  assert.equal(exported.notes[first.id], 'test • заметка')
  assert.equal(exported.lessons[first.id].exercises[first.exercises[0].id].complete, true)

  // Reopen the path that Android saves, without the URL's query parameters.
  await page.evaluate(() => localStorage.setItem('i18nextLng', 'en'))
  await page.goto(reader.href)
  await page.waitForFunction(() => window.readerReady)
  assert.equal(await page.locator('html').getAttribute('lang'), 'ru')
  assert.equal(await page.locator('.reflection').inputValue(), exported.notes[first.id])
  assert.equal(await page.evaluate(() => feedback?.correct), true)
  const deliver = (kind, payload) => page.evaluate(([kind, payload]) => {
    window['leanOffline' + kind] = payload
    dispatchEvent(new Event('leanoffline-' + kind.toLowerCase()))
  }, [kind, payload])
  const notice = async key => assert.equal(await page.locator('#toast').textContent(), await page.evaluate(k => tr(k), key))
  for (const [status, key] of [['saved', 'exported'], ['failed', 'exportFailed'], ['cancelled', 'exportCancelled']]) {
    await deliver('Export', { status, text: message.data })
    await notice(key)
    assert.equal(await page.evaluate(() => 'leanOfflineExport' in window), false)
  }
  // A game's export result is unrelated to this notebook.
  await deliver('Export', { status: 'saved', text: '{"format":"other"}' })
  await notice('exportCancelled')
  await deliver('Import', { name: 'read-error.json', error: 'unavailable' })
  await notice('fileReadWriteError')
  await deliver('Import', { name: 'wrong-game.json', text: '{"format":"other"}' })
  await notice('badImport')
  assert.equal(await page.locator('[data-merge]').count(), 0)

  // A restarted process may deliver both results while course.json is still loading.
  await page.evaluate(() => localStorage.removeItem('lean-reader-v1'))
  let release
  const gate = new Promise(resolve => { release = resolve })
  await page.route(new URL('course.json', reader).href, async route => {
    await gate
    await route.continue()
  }, { times: 1 })
  await page.goto(reader.href, { waitUntil: 'domcontentloaded' })
  assert.equal(await page.evaluate(() => !!window.readerReady), false)
  await deliver('Import', { name: message.name, text: message.data })
  await deliver('Export', { status: 'saved', text: message.data })
  release()
  await page.waitForFunction(() => window.readerReady)
  await notice('exported')
  await page.locator('[data-merge]').tap()
  assert.equal(await page.evaluate(id => progress.notes[id], first.id), exported.notes[first.id])
  assert.equal(await page.evaluate(() => 'leanOfflineImport' in window || 'leanOfflineExport' in window), false)
  await page.reload()
  await page.waitForFunction(() => window.readerReady)
  assert.equal(await page.locator('.reflection').inputValue(), exported.notes[first.id])
  assert.equal(await page.evaluate(() => feedback?.correct), true)
  assert.deepEqual(errors, [])
  console.log('Chromium bridge contract passed: two copy paths, bookmark, language, export outcomes, rejected imports, early restart events, merge and reload.')
} finally {
  await browser.close()
}

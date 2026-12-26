// The ways through a packaged web bundle: the place in the list of games, the phone's Back button,
// and a level's code in the Lean console with the way back.
//   PLAYWRIGHT_MODULE=… BUNDLE_URL=http://127.0.0.1:8000/ node web/tests/browser-navigation.mjs [name…]
// The app calls window.leanOfflineBack for the phone's Back, as here. Its layout, which the web
// edition does not use, is put into the client's script. `NAVIGATION_LEAN=skip` leaves out the
// test that waits for Lean, which takes about a minute.
import assert from 'node:assert/strict'
import { mkdir, mkdtemp, rm } from 'node:fs/promises'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
const { chromium } = await import(process.env.PLAYWRIGHT_MODULE || 'playwright-core')
const base = process.env.BUNDLE_URL || 'http://127.0.0.1:8000/'
const shots = process.env.NAVIGATION_SHOTS
if (shots) await mkdir(shots, { recursive: true })
const NNG = '/g/leanprover-community/nng4'
const options = { executablePath: process.env.CHROMIUM || '/nix/var/nix/profiles/default/bin/chromium', headless: true }
const browser = await chromium.launch(options)

async function device({ phone = false, games, lang = 'en', dark = false, normal = false } = {}) {
  const look = { viewport: phone ? { width: 390, height: 800 } : { width: 1280, height: 850 }, hasTouch: phone, colorScheme: dark ? 'dark' : 'light', reducedMotion: 'reduce' }
  // A context of `browser` is a private window, whose storage is in memory and can be too small for
  // Lean's libraries ("exceed its storage quota"). A normal window has them on disk.
  const profile = normal && await mkdtemp(join(tmpdir(), 'lean-navigation-'))
  const context = normal ? await chromium.launchPersistentContext(profile, { ...options, ...look }) : await browser.newContext(look)
  await context.addInitScript(([games, lang]) => {
    if (localStorage.getItem('prepared')) return
    localStorage.setItem('prepared', '1'); localStorage.setItem('i18nextLng', lang)
    if (games) localStorage.setItem('game_progress', JSON.stringify({ games }))
  }, [games, lang])
  let phoneLayout = 0
  if (phone) await context.route(/\/assets\/[^/]*\.js(\?.*)?$/, async route => {
    const response = await route.fetch(), body = await response.text()
    const changed = body.replace(/layout:(["'`])desktop\1/, 'layout:$1mobile$1')
    if (changed !== body) phoneLayout++
    await route.fulfill({ response, body: changed })
  })
  context.setDefaultTimeout(15000)
  const page = await context.newPage(), errors = [], log = []
  page.on('pageerror', e => errors.push(String(e)))
  page.on('console', m => { if (m.type() === 'error') log.push(m.text()) })
  const settle = () => page.waitForTimeout(400)
  return {
    context, page, log, settle,
    go: async path => { await page.goto(base + '#' + path); await page.locator('#boot-status').waitFor({ state: 'hidden' }); if (path === '/') await page.locator('[data-game]').first().waitFor(); await settle() },
    at: () => new URL(page.url()).hash.slice(1),
    /** The phone's Back: whether the page did something, and where it is then */
    back: async () => { const done = await page.evaluate(() => window.leanOfflineBack()); await settle(); return [done, new URL(page.url()).hash.slice(1)] },
    panel: side => page.locator(`button[aria-controls$="-${side}"]`).filter({ visible: true }).first(),
    open: side => page.locator(`[id$="-${side}"]`).filter({ visible: true }).count(),
    /** The game at the top of the list, and how far it is scrolled */
    top: () => page.evaluate(() => {
      const top = document.querySelector('main').getBoundingClientRect().top
      const tile = [...document.querySelectorAll('[data-game]')].find(e => e.getBoundingClientRect().bottom > top)
      return [tile.dataset.game, Math.round(top - tile.getBoundingClientRect().top)]
    }),
    shot: name => shots && page.screenshot({ path: `${shots}/${name}.png` }),
    close: async () => { assert.deepEqual(errors, []); if (phone) assert.ok(phoneLayout, 'no phone layout'); await context.close(); if (profile) await rm(profile, { recursive: true }) },
  }
}
const near = (got, wanted, message) => assert.ok(got[0] === wanted[0] && Math.abs(got[1] - wanted[1]) <= 2, `${message}: ${got} instead of ${wanted}`)
const level = (proof, completed = false) => ({ proof, selections: [], completed, help: [] })
const progress = (levels, readIntro = true) => ({ 'g/leanprover-community/nng4': { inventory: [], difficulty: 2, readIntro, data: { Tutorial: { readIntro: true, ...levels } } } })
const inConsole = page => page.waitForURL('**/console/index.html')
const sources = page => page.locator('#log .source').evaluateAll(list => list.map(e => e.textContent))

const tests = {
  async 'the list of games keeps its place'() {
    for (const phone of [false, true]) {
      const d = await device({ phone })
      await d.go('/'); await d.page.mouse.move(200, 400); await d.page.mouse.wheel(0, 1500); await d.page.waitForTimeout(600); await d.page.mouse.wheel(0, 70); await d.page.waitForTimeout(600)
      const place = await d.top(); assert.ok(place[1] > 0, 'inside a tile')
      await d.page.locator(`[data-game="${place[0]}"]`).evaluate(e => e.click()); await d.settle()
      assert.match(d.at(), /^\/g\//); assert.equal(await d.page.evaluate(() => document.querySelector('main').scrollTop), 0)
      assert.deepEqual(await d.back(), [true, '/']); near(await d.top(), place, 'back from the game')
      // the course is another page
      await d.page.goto(base + 'reading/index.html?lang=en'); await d.page.waitForFunction(() => window.readerReady)
      await d.page.goBack(); await d.page.locator('[data-game]').first().waitFor(); await d.page.waitForTimeout(800); near(await d.top(), place, 'back from the course')
      await d.page.reload(); await d.page.locator('[data-game]').first().waitFor(); await d.page.waitForTimeout(800); near(await d.top(), place, 'started again')
      // the top is a place as well
      await d.page.mouse.wheel(0, -5000); await d.page.waitForTimeout(600); await d.page.reload(); await d.page.locator('[data-game]').first().waitFor(); await d.page.waitForTimeout(600)
      assert.equal(await d.page.evaluate(() => document.querySelector('main').scrollTop), 0)
      await d.close()
    }
  },
  async "the phone's Back closes what is open, then goes one level up"() {
    const d = await device({ phone: true, games: progress({ 1: level(['rfl'], true) }, false) }), here = [true, NNG + '/tutorial/2']
    await d.go(NNG + '/tutorial/2'); await d.page.locator('[data-open-console]').waitFor()
    await d.panel('right').click(); await d.page.locator('[id$="-right"]').getByText('rw', { exact: true }).first().click()
    const text = d.page.locator('[id$="-right"]').getByRole('heading', { name: 'Summary' }); await text.waitFor(); await d.shot('inventory-text')
    assert.deepEqual(await d.back(), here); assert.equal(await text.count(), 0); assert.equal(await d.open('right'), 1)
    assert.deepEqual(await d.back(), here); assert.equal(await d.open('right'), 0); await d.shot('level')
    await d.page.getByTitle('Open menu').click(); await d.settle(); assert.deepEqual(await d.back(), here)
    assert.equal(await d.page.getByTitle('Open menu').count(), 1)
    assert.deepEqual(await d.back(), [true, NNG], 'a level: to the map of worlds')
    // on a first visit the introduction is over the map, and is what the page is for
    assert.equal(await d.open('left'), 1); await d.page.getByRole('button', { name: 'Start' }).filter({ visible: true }).click()
    await d.panel('right').click(); assert.deepEqual(await d.back(), [true, NNG]); assert.equal(await d.open('right'), 0)
    await d.panel('left').click(); assert.deepEqual(await d.back(), [true, NNG]); assert.equal(await d.open('left'), 0)
    assert.deepEqual(await d.back(), [true, '/'], 'the map: to the list of games')
    assert.deepEqual(await d.back(), [false, '/'], 'the list of games: the app goes to the background')
    await d.go(NNG + '/tutorial'); assert.deepEqual(await d.back(), [true, NNG], 'a world: to the map')
    await d.page.goto(base + '?progress=export#' + NNG); await d.page.locator('dialog[open]').waitFor()
    assert.deepEqual(await d.back(), [true, NNG]); assert.equal(await d.page.locator('dialog[open]').count(), 0)
    await d.close()
  },
  async 'a level opens in the console with its code, and one click leads back'() {
    for (const phone of [false, true]) {
      const d = await device({ phone, games: progress({ 3: level(['rw [two_eq_succ_one]']) }) })
      await d.go(NNG + '/tutorial/3'); await d.page.locator('[data-open-console]').waitFor()
      // on a phone the input waits for Lean
      if (!phone) await d.page.locator('textarea').first().fill('rw [one_eq')
      await d.page.locator('[data-open-console]').click(); await inConsole(d.page)
      const back = d.page.getByRole('button', { name: '← Back to the level: Tutorial World 3 · Natural Number Game' }); await back.waitFor()
      await d.page.waitForFunction(() => document.querySelectorAll('#log .source').length === 3)
      const [header, setup, code] = await sources(d.page)
      assert.match(header, /^import Game\.Metadata\n/); assert.match(setup, /namespace MyNat/)
      assert.equal(code, ['example : 2 = succ (succ 0) := by', '  rw [two_eq_succ_one]', ...(phone ? [] : ['  -- rw [one_eq'])].join('\n'))
      assert.equal(await d.page.locator('#log details[open]').count(), 0, 'the code before it is folded')
      // Lean checks it already: nothing asks to continue
      assert.equal(await d.page.locator('#continue-bar').isVisible(), false); await d.shot('console-' + (phone ? 'phone' : 'desktop'))
      await back.click(); await d.page.locator('[data-open-console]').waitFor()
      assert.equal(d.at(), NNG + '/tutorial/3')
      if (!phone) await d.page.waitForFunction(() => document.querySelector('textarea')?.value === 'rw [one_eq')
      const kept = await d.page.evaluate(() => JSON.parse(localStorage.getItem('game_progress')).games['g/leanprover-community/nng4'].data)
      assert.deepEqual(Object.values(kept)[0][3].proof, ['rw [two_eq_succ_one]'])
      await d.close()
    }
  },
  async 'the console starts anew and keeps the sessions before'() {
    const d = await device({ dark: true, games: progress({}) }), { page } = d
    await d.go(NNG + '/tutorial/3'); await page.locator('[data-open-console]').click(); await inConsole(page)
    await page.waitForFunction(() => document.querySelectorAll('#log .source').length === 3)
    await page.locator('#return').click(); await page.locator('[data-open-console]').waitFor()
    // from the menu: an empty session, and Back leads to where the menu was opened
    await page.getByTitle('Open menu').click(); await page.getByRole('button', { name: 'Lean console', exact: true }).click(); await inConsole(page)
    await page.waitForFunction(() => document.querySelector('#log')?.children.length && !document.querySelector('#log .command'))
    assert.equal(await page.locator('#return').isVisible(), false)
    await page.locator('#input').fill('#check Nat')
    const history = async () => { await page.locator('#menu-button').click(); await page.locator('#menu-sessions').click(); await page.locator('dialog#sessions[open]').waitFor() }
    await history(); const list = page.locator('#sessions .session')
    assert.equal(await list.count(), 1); assert.match(await list.first().innerText(), /Tutorial World 3 · Natural Number Game/); await d.shot('sessions-dark')
    // an old session is shown as it was and waits; what was typed goes to the history
    await list.first().click()
    await page.waitForFunction(() => document.querySelectorAll('#log .source').length === 3); await page.locator('#continue-bar').waitFor()
    if (await page.locator('dialog[open]').count()) await page.keyboard.press('Escape')
    await history(); assert.match(await list.first().innerText(), /#check Nat/); await page.keyboard.press('Escape')
    await page.locator('#back').click(); await page.locator('[data-open-console]').waitFor(); assert.equal(d.at(), NNG + '/tutorial/3')
    await d.close()
  },
  async 'a command taken back by Edit goes with its session'() {
    const d = await device(), { page } = d
    await page.addInitScript(() => localStorage.setItem('lean-offline-desktop-console-v1', localStorage.getItem('lean-offline-desktop-console-v1') ?? JSON.stringify({ id: 'old', header: '', commands: [{ text: '#eval 1' }, { text: 'theorem t : 1 = 1 := by' }] })))
    await page.goto(base + 'console/index.html'); await page.locator('#edit').waitFor()
    // Lean checks the rest before the reply, which can take a while: another session is opened meanwhile
    await page.evaluate(() => { const get = LeanBridge.onmessage; window.held = []; LeanBridge.onmessage = e => { if (window.held && JSON.parse(e.data).type === 'reply') window.held.push(e); else get(e) }; window.release = () => { const held = window.held; window.held = null; held.forEach(get) } })
    await page.locator('#edit').click(); await page.waitForFunction(() => document.querySelectorAll('#log .command').length === 1)
    await page.locator('#menu-button').click(); await page.locator('#menu-reset').click()
    await page.waitForFunction(() => !document.querySelector('#log .command')); await page.evaluate(() => window.release()); await d.settle()
    assert.equal(await page.locator('#input').inputValue(), '')
    const [kept] = await page.evaluate(() => JSON.parse(localStorage.getItem('lean-console-history-v1')).sessions)
    assert.deepEqual([kept.id, kept.commands.map(c => c.text), kept.draft], ['old', ['#eval 1'], 'theorem t : 1 = 1 := by'])
    await d.close()
  },
  async "every language has the console button's texts"() {
    const labels = new Set()
    for (const lang of ['de', 'en', 'es', 'fr', 'it', 'ko', 'pt-BR', 'ru', 'uk', 'zh']) {
      const d = await device({ phone: true, lang }), button = d.page.locator('[data-open-console]')
      await d.go(NNG + '/tutorial/3'); await button.waitFor(); await d.shot('button-' + lang)
      labels.add(await button.getAttribute('aria-label'))
      const fits = await button.evaluate(e => { const bar = e.parentElement.closest('div').getBoundingClientRect(), box = e.getBoundingClientRect(); return e.scrollWidth <= e.clientWidth && box.right <= innerWidth && bar.right <= innerWidth })
      assert.ok(fits, lang + ': too wide'); await d.close()
    }
    assert.equal(labels.size, 10); assert.ok(![...labels].some(l => /appBar/.test(l)))
  },
  async 'Lean checks the code of a level in the console'() {
    const d = await device({ normal: true, games: progress({ 3: level(['rw [two_eq_succ_one]', 'rw [one_eq_succ_zero]', 'rfl']) }) })
    await d.go(NNG + '/tutorial/3'); await d.page.locator('[data-open-console]').click(); await inConsole(d.page)
    // the level's Lean was still loading its libraries when the console's started
    const state = () => d.page.evaluate(() => JSON.parse(localStorage.getItem('lean-offline-desktop-console-v1')))
    await d.page.waitForFunction(() => { const s = JSON.parse(localStorage.getItem('lean-offline-desktop-console-v1')); return s && (s.error || s.commands.length && !s.busy) }, null, { timeout: 240000 })
    const { error, headerAnswer } = await state(); assert.equal(error, null, JSON.stringify([error, headerAnswer, d.log]))
    const last = await d.page.locator('#log .command').last().innerText()
    assert.match(last, /✓/); assert.equal(await d.page.locator('#log .sev1').count(), 0, last); await d.shot('console-checked')
    await d.close()
  },
}
if (process.env.NAVIGATION_LEAN === 'skip') {
  delete tests['Lean checks the code of a level in the console']
  console.log('skipped: Lean checks the code of a level in the console')
}
const wanted = process.argv.slice(2), failed = []
await Promise.all(Object.entries(tests).filter(([name]) => !wanted.length || wanted.some(w => name.includes(w))).map(async ([name, run]) => {
  try { await run(); console.log('passed:', name) } catch (e) { failed.push(name); console.log('FAILED:', name, '\n', e.stack?.split('\n').slice(0, 14).join('\n')) }
}))
await browser.close()
if (failed.length) process.exit(1)

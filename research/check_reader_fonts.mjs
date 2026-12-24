// Chromium check against locally served, generated Lean Reader assets.
// Only the local language files and bundled fonts are used.
import assert from 'node:assert/strict'
import { readFile, writeFile, mkdir } from 'node:fs/promises'
import { resolve } from 'node:path'

const { chromium } = await import(process.env.PLAYWRIGHT_MODULE || '/tmp/antt-reader-testing/node_modules/playwright-core/index.mjs')
const base = process.env.READER_URL || 'http://127.0.0.1:8841/index.html'
const out = resolve(process.env.READER_FONT_REPORT || '/home/user/leanapp/build/reading/font-review')
const coverage = JSON.parse(await readFile(new URL('../reading/coverage.json', import.meta.url)))
const browser = await chromium.launch({ executablePath: process.env.CHROMIUM || '/nix/var/nix/profiles/default/bin/chromium' })
const report = {}

try {
  await mkdir(out, { recursive: true })
  for (const [lang, face] of [['zh', 'SC'], ['ko', 'KR']]) {
    const page = await browser.newPage({ viewport: { width: 390, height: 750 }, reducedMotion: 'reduce' })
    const errors = [], requests = []
    page.on('console', m => { if (/Failed to decode|OTS parsing/.test(m.text())) errors.push(m.text()) })
    page.on('pageerror', error => errors.push(String(error)))
    page.on('request', r => { if (r.resourceType() === 'font') requests.push(r.url()) })
    const url = new URL(base)
    url.searchParams.set('lang', lang)
    await page.goto(url.href)
    await page.waitForFunction(() => window.readerReady)
    await page.evaluate(async () => {
      openLesson('both')
      document.querySelector('.lesson-title').getBoundingClientRect()
      await document.fonts.ready
    })
    const cdp = await page.context().newCDPSession(page)
    await cdp.send('DOM.enable')
    await cdp.send('CSS.enable')
    const { root } = await cdp.send('DOM.getDocument')
    const fonts = {}
    const platform = async selector => {
      const { nodeId } = await cdp.send('DOM.querySelector', { nodeId: root.nodeId, selector })
      assert(nodeId, selector)
      const result = await cdp.send('CSS.getPlatformFontsForNode', { nodeId })
      fonts[selector] = result.fonts
      return result.fonts
    }
    const usesSubset = f => f.isCustomFont && f.familyName === 'Lean Reader ' + face
    const nav = Array.from({ length: 4 }, (_, i) => '.nav-item:nth-child(' + (i + 1) + ') span')
    for (const selector of ['.lesson-title', '.prose', '.quiet', '.language', ...nav]) {
      const actual = await platform(selector)
      assert(actual.some(usesSubset), lang + ' missing bundled font for ' + selector)
    }
    const code = await platform('.codebox pre')
    assert(code.some(f => f.isCustomFont && f.familyName === 'DejaVu Sans Mono'))
    await page.screenshot({ path: out + '/bundled-' + lang + '.png' })
    await page.locator('.bottom-nav').screenshot({ path: out + '/nav-' + lang + '.png' })
    const text = coverage[lang].characters
    await page.evaluate(async sample => {
      const probe = document.createElement('p')
      probe.id = 'reader-font-probe'
      probe.textContent = sample
      document.body.append(probe)
      probe.getBoundingClientRect()
      await document.fonts.ready
    }, text)
    const probe = await platform('#reader-font-probe')
    assert.equal(probe.filter(usesSubset).reduce((sum, f) => sum + f.glyphCount, 0), [...text].length)
    assert.deepEqual(errors, [])
    assert(requests.every(s => new URL(s).origin === url.origin))
    assert(requests.some(s => s.endsWith('/fonts/reader-' + lang + '.woff2')))
    report[lang] = { fonts, requests, errors }
    console.log(lang, [...text].length, 'reader glyphs, all four tabs, prose and code verified')
    await page.close()
  }
} finally {
  await writeFile(out + '/platform.json', JSON.stringify(report, null, 2) + '\n')
  await browser.close()
}

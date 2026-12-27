import test from 'node:test'
import assert from 'node:assert/strict'
import { frame, Parser, Lsp } from '../runtime/lsp.mjs'
import { CAPACITY, Ring } from '../runtime/ring.mjs'
import { bundleUrl, staticPath, staticUrl, safePath } from '../runtime/paths.mjs'
import { BROWSER_ADVICE } from '../runtime/browser-support.mjs'
import { readFile } from 'node:fs/promises'

test('LSP byte framing survives split headers, split Unicode and several messages', () => {
  const expected = [{ id: 1, result: '∀ α → β 🦀' }, { method: 'diagnostics', params: [1] }]
  const data = expected.map(frame)
  const bytes = new Uint8Array(data.reduce((n, b) => n + b.length, 0))
  let offset = 0
  for (const b of data) { bytes.set(b, offset); offset += b.length }
  const actual = []
  const parser = new Parser(m => actual.push(m))
  for (const b of bytes) parser.push(Uint8Array.of(b))
  assert.deepEqual(actual, expected)
})
test('LSP resolves responses, reports errors and rejects pending work on stop', async () => {
  let sent
  const lsp = new Lsp(bytes => { sent = bytes })
  const first = lsp.request('test', {})
  let request
  new Parser(m => { request = m }).push(sent)
  lsp.parser.push(frame({ id: request.id, result: 42 }))
  assert.equal(await first, 42)
  const second = lsp.request('test', {})
  const rejection = assert.rejects(second, /Lean stopped/)
  lsp.close()
  await rejection
})
test('shared rings preserve bytes across wraparound and counter rollover', () => {
  const buffer = new SharedArrayBuffer(CAPACITY + 16)
  const producer = new Ring(buffer, 0), consumer = new Ring(buffer, 0)
  Atomics.store(producer.control, 0, -5); Atomics.store(producer.control, 1, -5)
  const bytes = new Uint8Array(CAPACITY).map((_, i) => i % 251)
  assert.ok(producer.write(bytes))
  assert.equal(producer.write(Uint8Array.of(1)), false)
  assert.deepEqual(consumer.read(), bytes)
  assert.ok(producer.write(Uint8Array.of(2, 3)))
  assert.deepEqual(consumer.read(), Uint8Array.of(2, 3))
})
test('static routes preserve case-sensitive world IDs and work independently of hosting prefix', () => {
  const manifest = { games: [{ owner: 'alice', repo: 'game', dir: 'games/alice/game' }] }
  assert.equal(staticPath(manifest, '/api/data/ALICE/GAME/level/Tutorial/1'), 'content/games/alice/game/.lake/gamedata/level__Tutorial__1.json')
  assert.equal(staticPath(manifest, '/api/i18n/alice/game/pt-BR'), 'content/games/alice/game/.i18n/pt-BR/Game.json')
  assert.equal(staticPath(manifest, '/api/data/alice/game/images/test.svg'), 'content/games/alice/game/.lake/gamedata/images/test.svg')
  for (const path of ['../secret', 'a/../../secret', 'a\\secret', 'a/./b']) assert.throws(() => safePath(path))
})
test('the page builds image URLs from its own manifest', () => {
  const base = new URL('http://localhost/nested/')
  const manifest = { games: [{ owner: 'alice', repo: 'game', dir: 'games/alice/game' }], contentVersion: 'v1' }
  assert.equal(staticUrl(manifest, base, '/api/data/alice/game/images/world%201.png'), 'http://localhost/nested/content/games/alice/game/.lake/gamedata/images/world%201.png?v=v1')
  assert.equal(staticUrl(manifest, base, '/api/data/bob/other/images/x.png'), null)
  assert.equal(staticUrl(manifest, base, '/api/data/alice/game/images/a%5Cb'), null)
})
test('mutable bundle files carry the content version, so that an HTTP cache cannot mix releases', () => {
  const base = new URL('http://localhost/nested/')
  assert.equal(bundleUrl({ contentVersion: '0123abcd' }, base, 'content/games/a/b/x.json').href, 'http://localhost/nested/content/games/a/b/x.json?v=0123abcd')
  assert.equal(bundleUrl({}, base, 'credits.json').href, 'http://localhost/nested/credits.json')
})

const { normalizeResult, writesSorry } = await import('../runtime/results.mjs')
test('silent tactic failure is an error; comments and quoted names do not count as sorry', () => {
  for (const source of ['-- sorry\nrfl', '/- a /- admit -/ sorry -/ rfl', '#print "sorry"', 'exact ns.sorry', 'sorry_name']) assert.equal(writesSorry(source), false, source)
  assert.equal(writesSorry('exact (by sorry)'), true)
  const result = normalizeResult({ steps: [{ tactic: '', goals: [{}], diagnostics: [] }, { tactic: 'bad', goals: [{}], diagnostics: [{severity:2,message:'declaration uses `sorry`'}] }], completed: false, completedWithWarnings: true }, ['bad'])
  assert.equal(result.completedWithWarnings, false)
  assert.equal(result.steps[1].diagnostics[0].severity, 1)
})

const { levelHeader, levelImports } = await import('../runtime/engine.mjs')
test('levels with equal plain imports reuse a document; richer headers stay separate', () => {
  assert.deepEqual(levelImports('import Game.Metadata\nimport Game.MyNat\nWorld "Tutorial"\nLevel 1'), ['Game.Metadata', 'Game.MyNat'])
  assert.deepEqual(levelImports('-- comment\nimport Game.Metadata -- note\nimport Game.MyNat\nLevel 2'), ['Game.Metadata', 'Game.MyNat'])
  for (const header of ['module\nimport X', '/- comment -/\nimport X', 'import X Y\nLevel 1', 'public import X\nLevel 1']) assert.equal(levelImports(header), null)
})
test('levels share a document only with the same text up to the last import', () => {
  assert.equal(levelHeader('import A\nimport B -- note\n\nLevel 1\nimport C'), 'import A\nimport B')
  assert.equal(levelHeader('import A\nimport B\nWorld "W"\nLevel 2'), 'import A\nimport B')
  // Lean's worker would end at the change from one of these to another
  assert.equal(levelHeader('\nimport A\nLevel 3'), '\nimport A')
  assert.equal(levelHeader('-- comment\nimport A\nLevel 4'), '-- comment\nimport A')
  assert.equal(levelHeader('World "W"\nLevel 1'), '')
  assert.equal(levelHeader('public import X\nLevel 1'), null)
})

test('start errors give the same browser advice', async () => {
  for (const file of ['isolation.mjs', 'library-worker.mjs']) {
    const source = await readFile(new URL('../runtime/' + file, import.meta.url), 'utf8')
    assert.ok(source.includes('BROWSER_ADVICE') || source.includes(BROWSER_ADVICE), file)
    assert.doesNotMatch(source, /Firefox|desktop Chrome /, file)
  }
})

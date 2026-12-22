import test from 'node:test'
import assert from 'node:assert/strict'
import { staticUrl } from '../runtime/paths.mjs'

// The worker's base is this file's directory: requests are file: URLs of the same (null) origin.
const handlers = {}
let openClients = []
globalThis.self = { addEventListener: (type, handler) => { handlers[type] = handler }, skipWaiting() {}, clients: { claim: async () => {}, matchAll: async () => openClients.map(id => ({ id })) } }
const base = new URL('../', import.meta.url)
let manifest = { games: [{ owner: 'alice', repo: 'test', dir: 'games/alice/test' }], contentVersion: 'c0ffee' }
const ISOLATION = { 'Cross-Origin-Opener-Policy': 'same-origin', 'Cross-Origin-Embedder-Policy': 'require-corp', 'Cross-Origin-Resource-Policy': 'same-origin' }
const fetched = [], served = []
let hostHeaders = {}
globalThis.fetch = async (resource, init) => {
  const url = String(resource instanceof Request ? resource.url : resource)
  fetched.push(url)
  if (url === new URL('runtime.json', base).href) return Response.json(manifest)
  const response = new Response('file', { status: 200, headers: hostHeaders })
  served.push(response)
  return response
}
await import('../service-worker.mjs')
const runtimeJson = () => fetched.filter(url => url.endsWith('/runtime.json')).length

async function respond(path, init, clientId = '') {
  let answer
  handlers.fetch({ request: new Request(new URL(path, 'file:///'), init), clientId, respondWith: p => { answer = p } })
  return answer
}

test('the service worker maps static API files and answers other /api/ paths itself', async () => {
  fetched.length = 0
  const file = await respond('/api/data/alice/test/game')
  assert.equal(file.status, 200)
  assert.equal(file.headers.get('Cross-Origin-Embedder-Policy'), 'require-corp')
  assert.ok(fetched.includes(new URL('content/games/alice/test/.lake/gamedata/game.json?v=c0ffee', base).href))
  for (const path of ['/api/lean/instances/x/stop', '/api/data/bob/none/game', '/api/data/alice/test/images/a%5Cb']) {
    fetched.length = 0
    const response = await respond(path)
    assert.equal(response.status, 404, path)
    assert.equal(response.headers.get('Cross-Origin-Opener-Policy'), 'same-origin')
    assert.deepEqual(fetched.filter(url => !url.endsWith('/runtime.json')), [], path)
  }
})

test('the service worker reads runtime.json once per activation or page load', async () => {
  handlers.activate({ waitUntil() {} })
  fetched.length = 0
  handlers.activate({ waitUntil() {} })
  for (let i = 0; i < 5; i++) assert.equal((await respond('/api/data/alice/test/images/cover.png')).status, 200)
  assert.equal(runtimeJson(), 1)
  await respond('/index.html', { mode: 'same-origin' })
  assert.equal(runtimeJson(), 1)
  // a navigation (a new page or reload) reads the current manifest
  const navigation = new Request(new URL('/index.html', 'file:///'))
  Object.defineProperty(navigation, 'mode', { value: 'navigate' })
  let answer
  handlers.fetch({ request: navigation, respondWith: p => { answer = p } })
  await answer
  await respond('/api/data/alice/test/images/cover.png')
  assert.equal(runtimeJson(), 2)
})

test('responses that carry the isolation headers pass unchanged; others get them', async () => {
  hostHeaders = ISOLATION
  served.length = 0
  const unchanged = await respond('/engine/x/lean.wasm')
  assert.equal(unchanged, served[0])
  hostHeaders = { 'Content-Type': 'application/wasm' }
  served.length = 0
  const wrapped = await respond('/engine/x/lean.wasm')
  assert.notEqual(wrapped, served[0])
  assert.equal(wrapped.headers.get('Content-Type'), 'application/wasm')
  for (const [name, value] of Object.entries(ISOLATION)) assert.equal(wrapped.headers.get(name), value)
})

test('each page keeps requesting files of the release it loaded, whatever other tabs load', async () => {
  const release = v => ({ games: [{ owner: 'alice', repo: 'test', dir: 'games/alice/test' }], contentVersion: v })
  const image = async client => {
    fetched.length = 0
    assert.equal((await respond('/api/data/alice/test/images/cover.png', undefined, client)).status, 200)
    return new URL(fetched.find(url => url.includes('/images/'))).searchParams.get('v')
  }
  const runtime = new URL('runtime.json', base).href
  openClients = ['A', 'B']
  manifest = release('v1')
  await (await respond(runtime, undefined, 'A')).json()
  // a new release, loaded by another tab, which also refreshes the worker's own manifest
  manifest = release('v2')
  const navigation = new Request(new URL('/index.html', 'file:///'))
  Object.defineProperty(navigation, 'mode', { value: 'navigate' })
  let answer
  handlers.fetch({ request: navigation, clientId: '', resultingClientId: 'B', respondWith: p => { answer = p } })
  await answer
  await (await respond(runtime, undefined, 'B')).json()
  assert.equal(await image('A'), 'v1')
  assert.equal(await image('B'), 'v2')
  assert.equal(await image('A'), 'v1')
  assert.equal(await image('C'), 'v2', 'a page that read no manifest gets the latest')
  // a closed page is forgotten when another page reads its manifest
  openClients = ['B']
  await (await respond(runtime, undefined, 'B')).json()
  await new Promise(resolve => setImmediate(resolve))
  assert.equal(await image('A'), 'v2')
})

// The simulated host serves every requested file: this shows which URL the old page requests (its
// release's, past the restarted worker), not that a replaced or removed file is still served.
test('after a restart with a manifest without its game, an old page still requests its release\'s image URLs', async () => {
  const old = { games: [{ owner: 'alice', repo: 'test', dir: 'games/alice/test' }], contentVersion: 'v1' }
  const image = staticUrl(old, base, '/api/data/alice/test/images/cover.png')
  // a fresh worker (a new module instance) whose manifest no longer lists the game
  manifest = { games: [], contentVersion: 'v2' }
  await import('../service-worker.mjs?restarted')
  fetched.length = 0
  let answer
  handlers.fetch({ request: new Request(image), clientId: 'old-page', respondWith: p => { answer = p } })
  assert.equal((await answer).status, 200)
  assert.deepEqual(fetched.filter(url => !url.endsWith('/runtime.json')), [new URL('content/games/alice/test/.lake/gamedata/images/cover.png?v=v1', base).href])
  // the same image by its API route would now be unknown
  assert.equal((await respond('/api/data/alice/test/images/cover.png', undefined, 'old-page')).status, 404)
})

import test from 'node:test'
import assert from 'node:assert/strict'

// The worker's base is this file's directory: requests are file: URLs of the same (null) origin.
const handlers = {}
globalThis.self = { addEventListener: (type, handler) => { handlers[type] = handler }, skipWaiting() {}, clients: { claim: async () => {} } }
const base = new URL('../', import.meta.url)
const manifest = { games: [{ owner: 'alice', repo: 'test', dir: 'games/alice/test' }], contentVersion: 'c0ffee' }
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

async function respond(path, init) {
  let answer
  handlers.fetch({ request: new Request(new URL(path, 'file:///'), init), respondWith: p => { answer = p } })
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

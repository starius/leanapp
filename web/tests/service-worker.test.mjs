import test from 'node:test'
import assert from 'node:assert/strict'

// The worker's base is this file's directory: requests are file: URLs of the same (null) origin.
const handlers = {}
globalThis.self = { addEventListener: (type, handler) => { handlers[type] = handler }, skipWaiting() {}, clients: { claim: async () => {} } }
const base = new URL('../', import.meta.url)
const manifest = { games: [{ owner: 'alice', repo: 'test', dir: 'games/alice/test' }] }
const fetched = []
globalThis.fetch = async (resource, init) => {
  const url = String(resource instanceof Request ? resource.url : resource)
  fetched.push(url)
  if (url === new URL('runtime.json', base).href) return Response.json(manifest)
  return new Response('file', { status: 200 })
}
await import('../service-worker.mjs')

async function respond(path) {
  let answer
  handlers.fetch({ request: new Request(new URL(path, 'file:///')), respondWith: p => { answer = p } })
  return answer
}

test('the service worker maps static API files and answers other /api/ paths itself', async () => {
  fetched.length = 0
  const file = await respond('/api/data/alice/test/game')
  assert.equal(file.status, 200)
  assert.equal(file.headers.get('Cross-Origin-Embedder-Policy'), 'require-corp')
  assert.ok(fetched.includes(new URL('content/games/alice/test/.lake/gamedata/game.json', base).href))
  for (const path of ['/api/lean/instances/x/stop', '/api/data/bob/none/game', '/api/data/alice/test/images/a%5Cb']) {
    fetched.length = 0
    const response = await respond(path)
    assert.equal(response.status, 404, path)
    assert.equal(response.headers.get('Cross-Origin-Opener-Policy'), 'same-origin')
    assert.deepEqual(fetched.filter(url => !url.endsWith('/runtime.json')), [], path)
  }
})

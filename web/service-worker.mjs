import { bundleUrl, staticPath } from './runtime/paths.mjs'
const base = new URL('./', import.meta.url)
const ISOLATION = { 'Cross-Origin-Opener-Policy': 'same-origin', 'Cross-Origin-Embedder-Policy': 'require-corp', 'Cross-Origin-Resource-Policy': 'same-origin' }
// The manifest, read once per worker start, activation and page load rather than per request.
let manifest
function refreshManifest() {
  const loading = manifest = fetch(new URL('runtime.json', base), { cache: 'no-cache' }).then(r => {
    if (!r.ok) throw new Error('runtime.json is missing')
    return r.json()
  })
  // a failed read is retried with the next request
  loading.catch(() => { if (manifest === loading) manifest = null })
}
self.addEventListener('install', () => self.skipWaiting())
self.addEventListener('activate', event => { refreshManifest(); event.waitUntil(self.clients.claim()) })
self.addEventListener('fetch', event => {
  if (event.request.cache === 'only-if-cached' && event.request.mode !== 'same-origin') return
  event.respondWith((async () => {
    let request = event.request
    const url = new URL(request.url)
    if (request.mode === 'navigate' || !manifest) refreshManifest()
    if (url.origin === base.origin && url.pathname.startsWith('/api/')) {
      let path = null, current
      try { current = await manifest; path = staticPath(current, url.pathname) } catch {}
      // The proof API lives in the page (runtime/api.mjs): no other /api/ request goes to the host.
      if (!path) return isolated(new Response(JSON.stringify({ error: 'Not found' }), { status: 404, headers: { 'Content-Type': 'application/json' } }))
      request = new Request(bundleUrl(current, base, path), request)
    }
    return isolated(await fetch(request))
  })())
})
/** Adds the isolation headers that a static host cannot send. */
function isolated(response) {
  if (response.type === 'opaque' || response.status === 0) return response
  // As from serve.py: unchanged, so that the browser can keep its caches (e.g. compiled Wasm).
  if (Object.entries(ISOLATION).every(([name, value]) => response.headers.get(name) === value)) return response
  const headers = new Headers(response.headers)
  for (const [name, value] of Object.entries(ISOLATION)) headers.set(name, value)
  return new Response(response.body, { status: response.status, statusText: response.statusText, headers })
}

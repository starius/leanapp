import { staticPath } from './runtime/paths.mjs'
const base = new URL('./', import.meta.url)
self.addEventListener('install', () => self.skipWaiting())
self.addEventListener('activate', event => event.waitUntil(self.clients.claim()))
self.addEventListener('fetch', event => {
  if (event.request.cache === 'only-if-cached' && event.request.mode !== 'same-origin') return
  event.respondWith((async () => {
    let request = event.request
    const url = new URL(request.url)
    if (url.origin === base.origin && url.pathname.startsWith('/api/')) {
      const manifest = await fetch(new URL('runtime.json', base), { cache: 'no-cache' }).then(r => r.json())
      let path = null
      try { path = staticPath(manifest, url.pathname) } catch {}
      // The proof API lives in the page (runtime/api.mjs): no other /api/ request goes to the host.
      if (!path) return isolated(new Response(JSON.stringify({ error: 'Not found' }), { status: 404, headers: { 'Content-Type': 'application/json' } }))
      request = new Request(new URL(path, base), request)
    }
    return isolated(await fetch(request))
  })())
})
function isolated(response) {
  if (response.type === 'opaque' || response.status === 0) return response
  const headers = new Headers(response.headers)
  headers.set('Cross-Origin-Opener-Policy', 'same-origin')
  headers.set('Cross-Origin-Embedder-Policy', 'require-corp')
  headers.set('Cross-Origin-Resource-Policy', 'same-origin')
  return new Response(response.body, { status: response.status, statusText: response.statusText, headers })
}

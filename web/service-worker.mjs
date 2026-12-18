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
      const path = staticPath(manifest, url.pathname)
      if (path) request = new Request(new URL(path, base), request)
    }
    const response = await fetch(request)
    if (response.type === 'opaque' || response.status === 0) return response
    const headers = new Headers(response.headers)
    headers.set('Cross-Origin-Opener-Policy', 'same-origin')
    headers.set('Cross-Origin-Embedder-Policy', 'require-corp')
    headers.set('Cross-Origin-Resource-Policy', 'same-origin')
    return new Response(response.body, { status: response.status, statusText: response.statusText, headers })
  })())
})

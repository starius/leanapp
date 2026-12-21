import { BROWSER_ADVICE } from './browser-support.mjs'
/** Enable shared memory on static hosts which cannot configure HTTP headers. */
export async function isolate(base) {
  if (!('serviceWorker' in navigator)) throw new Error('Open this page through http://localhost, rather than file://.')
  await navigator.serviceWorker.register(new URL('service-worker.mjs', base), { type: 'module', scope: base.pathname })
  await navigator.serviceWorker.ready
  const key = 'lean-isolation-reload:' + base.pathname
  if (!navigator.serviceWorker.controller || !crossOriginIsolated) {
    if (sessionStorage.getItem(key)) throw new Error('Shared WebAssembly memory is unavailable. ' + BROWSER_ADVICE)
    sessionStorage.setItem(key, '1'); location.reload(); return false
  }
  sessionStorage.removeItem(key)
  return true
}
